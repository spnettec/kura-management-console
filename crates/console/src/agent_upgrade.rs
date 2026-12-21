//! Agent upgrades replace the process that owns the control stream. Persist
//! intent before dispatch, never lease twice, and check the new Hello against
//! the independent package helper's receipt on the next authenticated stream.
use super::{
    ApiError, App,
    join_http::{self, Release},
};
use crate::db::{self, DbPool, DbRow, DbTransaction};
use axum::{
    Json,
    extract::{Path, State, rejection::JsonRejection},
    http::{HeaderMap, StatusCode},
};
use chrono::{DateTime, Utc};
use serde::Deserialize;
use serde_json::{Value, json};
use std::cmp::Ordering;
use uuid::Uuid;
use yofc_management_protocol::v1::{AgentUpgrade, AgentUpgradeReport};

// Debian Policy version ordering. No external process on the dashboard path.
fn part(mut a: &[u8], mut b: &[u8]) -> Ordering {
    fn rank(c: Option<&u8>) -> i16 {
        match c.copied() {
            Some(b'~') => -1,
            None | Some(b'0'..=b'9') => 0,
            Some(ch) if ch.is_ascii_alphabetic() => ch as i16,
            Some(ch) => ch as i16 + 256,
        }
    }
    while !a.is_empty() || !b.is_empty() {
        while matches!(a.first(),Some(c) if !c.is_ascii_digit())
            || matches!(b.first(),Some(c) if !c.is_ascii_digit())
        {
            let order = rank(a.first()).cmp(&rank(b.first()));
            if order != Ordering::Equal {
                return order;
            }
            a = &a[1..];
            b = &b[1..];
        }
        while a.first() == Some(&b'0') {
            a = &a[1..];
        }
        while b.first() == Some(&b'0') {
            b = &b[1..];
        }
        let na = a.iter().take_while(|c| c.is_ascii_digit()).count();
        let nb = b.iter().take_while(|c| c.is_ascii_digit()).count();
        let order = na.cmp(&nb).then_with(|| a[..na].cmp(&b[..nb]));
        if order != Ordering::Equal {
            return order;
        }
        a = &a[na..];
        b = &b[nb..];
    }
    Ordering::Equal
}
fn newer(target: &str, current: &str) -> bool {
    fn split(s: &str) -> [&[u8]; 3] {
        let (epoch, rest) = s.split_once(':').unwrap_or(("0", s));
        let (version, revision) = rest.rsplit_once('-').unwrap_or((rest, "0"));
        [epoch.as_bytes(), version.as_bytes(), revision.as_bytes()]
    }
    !current.is_empty()
        && split(target)
            .into_iter()
            .zip(split(current))
            .map(|(a, b)| part(a, b))
            .find(|o| *o != Ordering::Equal)
            == Some(Ordering::Greater)
}

fn state(update: &Value) -> &str {
    let age = Utc::now().timestamp() - update["started"].as_i64().unwrap_or(0);
    match update["state"].as_str().unwrap_or("IDLE") {
        "QUEUED" if age > 45 => "FAILED",
        "RUNNING" if age > 540 => "UNKNOWN",
        s => s,
    }
}
pub(crate) fn busy(update: &Value) -> bool {
    matches!(state(update), "QUEUED" | "RUNNING")
}
fn eligibility(current: &str, caps: &Value, release: Option<&Release>) -> &'static str {
    let Some(r) = release else {
        return "UNAVAILABLE";
    };
    let Some(arch) = caps
        .as_array()
        .into_iter()
        .flatten()
        .filter_map(Value::as_str)
        .find_map(|cap| cap.strip_prefix("agent.update.v1."))
    else {
        return "LEGACY";
    };
    if r.architecture != arch {
        "ARCHITECTURE"
    } else if newer(&r.version, current) {
        "AVAILABLE"
    } else {
        "CURRENT"
    }
}
pub(super) fn view(row: &DbRow, online: bool, release: Option<&Release>) -> Value {
    let current = row
        .get::<Option<String>, _>("agent_version")
        .unwrap_or_default();
    let prev = row.get::<Value, _>("agent_upgrade");
    let reason = eligibility(&current, &row.get::<Value, _>("capabilities"), release);
    json!({"availableVersion":release.map(|r|&r.version),"sha256":release.map(|r|&r.agent),
        "canUpgrade":online && !busy(&prev) && state(&prev)!="UNKNOWN" && reason=="AVAILABLE",
        "reason":reason,"state":state(&prev),"targetVersion":prev["target"],"error":prev["error"]})
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Request {
    expected_version: String,
    target_version: String,
    sha256: String,
}
fn conflict() -> ApiError {
    ApiError::new(StatusCode::CONFLICT, "CONFLICT")
}

pub(super) async fn start(
    State(app): State<App>,
    h: HeaderMap,
    Path(id): Path<String>,
    body: Result<Json<Request>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let p = join_http::admin(&app, &h, true).await?;
    let Json(input) = body?;
    let release = join_http::signed_release().ok_or_else(conflict)?;
    let mut tx = app.pool.begin().await?;
    crate::gateway_certificate::maintenance_guard(&mut tx, &p.tenant_id, &id).await?;
    let row = db::query(
        "SELECT * FROM mgmt_gateways WHERE id=$1 AND tenant_id=$2 AND enabled FOR UPDATE",
    )
    .bind(&id)
    .bind(&p.tenant_id)
    .fetch_optional(&mut tx)
    .await?
    .ok_or_else(conflict)?;
    let online = row.get::<bool, _>("online_reported")
        && row
            .get::<Option<DateTime<Utc>>, _>("last_seen")
            .is_some_and(|at| Utc::now() - at < chrono::Duration::seconds(15));
    let epoch = row
        .get::<Option<Uuid>, _>("connection_epoch")
        .ok_or_else(conflict)?;
    if view(&row, online, Some(&release))["canUpgrade"] != true
        || row.get::<Option<String>, _>("agent_version").as_ref() != Some(&input.expected_version)
        || release.version != input.target_version
        || release.agent != input.sha256
    {
        return Err(conflict());
    }
    let active:bool=db::query_scalar("SELECT EXISTS(SELECT 1 FROM mgmt_tasks WHERE gateway_id=$1 AND state IN ('QUEUED','RUNNING'))").bind(&id).fetch_one(&mut tx).await?;
    if active || crate::gateway_certificate::pending_writes(&mut tx, &id).await? {
        return Err(conflict());
    }
    let uid = Uuid::new_v4();
    let update = json!({"id":uid,"state":"QUEUED","source":input.expected_version,"target":release.version,
        "sha256":release.agent,"started":Utc::now().timestamp(),"epoch":epoch,
        "generation":row.get::<i64,_>("binding_generation")});
    save(&mut tx, &p.tenant_id, &id, &p.username, &update).await?;
    tx.commit().await?;
    Ok(Json(json!({"id":uid,"state":"QUEUED"})))
}

async fn save(
    tx: &mut DbTransaction<'_>,
    tenant: &str,
    gateway: &str,
    actor: &str,
    update: &Value,
) -> anyhow::Result<()> {
    let row=db::query("UPDATE mgmt_gateways SET agent_upgrade=$2,revision=revision+1 WHERE id=$1 AND tenant_id=$3 RETURNING revision")
        .bind(gateway).bind(update.clone()).bind(tenant).fetch_one(&mut *tx).await?;
    let outcome = update["state"].as_str().unwrap_or("UNKNOWN");
    db::audit(&mut *tx, tenant, actor, "agent.upgrade", gateway, outcome).await?;
    db::event(&mut *tx,tenant,"gateway",gateway,row.get("revision"),
        json!({"id":gateway,"agentUpgrade":outcome,"request":update["id"],"targetVersion":update["target"]})).await?;
    Ok(())
}

pub(crate) async fn dispatch(
    tx: &mut DbTransaction<'_>,
    tenant: &str,
    gateway: &str,
    epoch: Uuid,
    generation: i64,
    mut update: Value,
) -> anyhow::Result<Option<AgentUpgrade>> {
    if update["state"] != "QUEUED" {
        return Ok(None);
    }
    if update["epoch"] != epoch.to_string() || update["generation"] != generation || !busy(&update)
    {
        update["state"] = json!("FAILED");
        save(tx, tenant, gateway, "system", &update).await?;
        return Ok(None);
    }
    update["state"] = json!("RUNNING");
    save(tx, tenant, gateway, "system", &update).await?;
    Ok(Some(AgentUpgrade {
        id: serde_json::from_value(update["id"].clone())?,
        expected_version: serde_json::from_value(update["source"].clone())?,
        target_version: serde_json::from_value(update["target"].clone())?,
        sha256: serde_json::from_value(update["sha256"].clone())?,
    }))
}
fn outcome(
    update: &Value,
    epoch: Uuid,
    generation: i64,
    version: &str,
    r: &AgentUpgradeReport,
) -> Option<&'static str> {
    if update["id"] != r.id
        || update["generation"] != generation
        || !matches!(update["state"].as_str(), Some("RUNNING" | "UNKNOWN"))
    {
        return None;
    }
    match r.state.as_str() {
        "SUCCEEDED" if update["epoch"] != epoch.to_string() && update["target"] == version => {
            Some("SUCCEEDED")
        }
        "FAILED" => Some("FAILED"),
        _ if update["state"] == "UNKNOWN" => None,
        _ => Some("UNKNOWN"),
    }
}
pub(crate) async fn report(
    pool: &DbPool,
    tenant: &str,
    gateway: &str,
    epoch: Uuid,
    generation: i64,
    r: AgentUpgradeReport,
) -> anyhow::Result<()> {
    let mut tx = pool.begin().await?;
    let Some(row)=db::query("SELECT agent_upgrade,agent_version FROM mgmt_gateways WHERE tenant_id=$1 AND id=$2 AND enabled AND connection_epoch=$3 AND binding_generation=$4 FOR UPDATE")
        .bind(tenant).bind(gateway).bind(epoch).bind(generation).fetch_optional(&mut tx).await? else {return Ok(())};
    let mut update = row.get::<Value, _>("agent_upgrade");
    let version = row
        .get::<Option<String>, _>("agent_version")
        .unwrap_or_default();
    if let Some(result) = outcome(&update, epoch, generation, &version, &r) {
        update["state"] = json!(result);
        if matches!(
            r.error.as_str(),
            "CONFLICT" | "VERIFICATION" | "PREPARE" | "DOWNLOAD" | "INSTALL"
        ) {
            update["error"] = json!(r.error);
        }
        save(&mut tx, tenant, gateway, "system", &update).await?;
    }
    tx.commit().await?;
    Ok(())
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn debian_order() {
        for (a, b) in [
            ("0.1.0~r415.update10-1", "0.1.0~r415.update9-1"),
            ("1", "1~rc1"),
            ("1:1", "20.0"),
            ("1-10", "1-2"),
            ("1+fix", "1a"),
        ] {
            assert!(newer(a, b));
            assert!(!newer(b, a));
        }
        assert!(!newer("1.0-0", "1.0"));
        assert!(!newer("1-02", "1-2"));
    }
    #[test]
    fn must_reconnect_and_prove_version() {
        let old = Uuid::new_v4();
        let new = Uuid::new_v4();
        let update = json!({"epoch":old,"state":"RUNNING","generation":1,"id":"abc","target":"2"});
        let r = AgentUpgradeReport {
            id: "abc".into(),
            state: "SUCCEEDED".into(),
            error: String::new(),
        };
        assert_eq!(outcome(&update, old, 1, "2", &r), Some("UNKNOWN"));
        assert_eq!(outcome(&update, new, 1, "1", &r), Some("UNKNOWN"));
        assert_eq!(outcome(&update, new, 2, "2", &r), None);
        assert_eq!(outcome(&update, new, 1, "2", &r), Some("SUCCEEDED"));
    }
}
