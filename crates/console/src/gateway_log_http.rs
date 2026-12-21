use super::{ApiError, App, auth, db, require_admin};
use crate::log_stream::Failure;
use axum::{
    Json,
    extract::{
        Path, Query, State,
        rejection::{JsonRejection, PathRejection, QueryRejection},
    },
    http::{HeaderMap, StatusCode},
};
use base64::{Engine, engine::general_purpose::URL_SAFE_NO_PAD};
use chrono::{DateTime, Utc};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use uuid::Uuid;
use yofc_management_protocol::v1::LogSource;

// Descending stable order at equal timestamps: task UUID, audit id, event id.
// Use the last visible record as the boundary, never a shifting row offset.
#[derive(Serialize, Deserialize, Clone, Copy)]
#[serde(deny_unknown_fields)]
struct Boundary {
    at: DateTime<Utc>,
    task: Uuid,
    audit: i64,
    event: i64,
}
impl Boundary {
    fn first() -> Self {
        Self {
            at: DateTime::from_timestamp(253402300799, 0).unwrap(),
            task: Uuid::max(),
            audit: i64::MAX,
            event: i64::MAX,
        }
    }
    fn encode(&self) -> String {
        URL_SAFE_NO_PAD.encode(serde_json::to_vec(self).expect("log position"))
    }
    fn decode(raw: &str) -> Result<Self, ApiError> {
        let invalid = || ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT");
        if raw.len() > 512 {
            return Err(invalid());
        }
        serde_json::from_slice(&URL_SAFE_NO_PAD.decode(raw).map_err(|_| invalid())?)
            .map_err(|_| invalid())
    }
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct CenterPage {
    cursor: Option<String>,
}

pub(super) async fn center(
    State(app): State<App>,
    headers: HeaderMap,
    path: Result<Path<String>, PathRejection>,
    query: Result<Query<CenterPage>, QueryRejection>,
) -> Result<Json<Value>, ApiError> {
    let Path(id) = path?;
    let p = auth::principal(&app.pool, &headers).await?;
    if !p.can_query() {
        return Err(ApiError::forbidden());
    }
    let Query(page) = query?;
    let before = page
        .cursor
        .as_deref()
        .map(Boundary::decode)
        .transpose()?
        .unwrap_or_else(Boundary::first);
    let tenant = &p.tenant_id;
    let exists: bool =
        db::query_scalar("SELECT EXISTS(SELECT 1 FROM mgmt_gateways WHERE tenant_id=$1 AND id=$2)")
            .bind(tenant)
            .bind(&id)
            .fetch_one(&app.pool)
            .await?;
    if !exists {
        return Err(ApiError::new(StatusCode::NOT_FOUND, "NOT_FOUND"));
    }
    // Do not decrypt payloads, results or confirmation tokens in the activity feed.
    let tasks=db::query("SELECT id,operation,state,created_at FROM mgmt_tasks WHERE tenant_id=$1 AND gateway_id=$2 AND (created_at,id)<($3,$4) ORDER BY created_at DESC,id DESC LIMIT 101")
        .bind(tenant).bind(&id).bind(before.at).bind(before.task).fetch_all(&app.pool).await?;
    let mut rows = Vec::new();
    for row in tasks {
        let at = row.get::<DateTime<Utc>, _>("created_at");
        let task = row.get::<Uuid, _>("id");
        rows.push((Boundary{at,task,..Boundary::first()},json!({"kind":"task","id":task,
            "operation":row.get::<i32,_>("operation"),"state":row.get::<String,_>("state"),"at":at})));
    }
    for row in db::query("SELECT id,operation,outcome,created_at FROM mgmt_audit WHERE tenant_id=$1 AND target=$2 AND operation IN ('gateway.register','gateway.logs.agent','gateway.logs.kura','gateway.logs.application') AND (created_at,id)<($3,$4) ORDER BY created_at DESC,id DESC LIMIT 101")
        .bind(tenant).bind(&id).bind(before.at).bind(before.audit).fetch_all(&app.pool).await?{
        let at=row.get::<DateTime<Utc>,_>("created_at");
        rows.push((Boundary{at,task:Uuid::nil(),audit:row.get("id"),event:i64::MAX},
            json!({"kind":row.get::<String,_>("operation"),"state":row.get::<String,_>("outcome"),"at":at})));
    }
    // The center retains a bounded ring of 10,001 events. Compare adjacent
    // heartbeats before paginating so a page break cannot invent a connection.
    let events=db::query("SELECT id,data,created_at FROM mgmt_events WHERE tenant_id=$1 AND target=$2 AND kind='gateway' AND (created_at,id)<($3,$4) ORDER BY created_at DESC,id DESC LIMIT 10001")
        .bind(tenant).bind(&id).bind(before.at).bind(before.event).fetch_all(&app.pool).await?;
    let mut previous = None;
    for row in events.into_iter().rev() {
        let v = row.get::<Value, _>("data");
        let Some(online) = v["online"].as_bool() else {
            continue;
        };
        let bridge = online && v["kuraAvailable"].as_bool() == Some(true);
        let connected = v["connected"].as_bool() == Some(true);
        // Older deployments have no connection marker. A bounded sample's first
        // heartbeat is only evidence of a heartbeat, never of a reconnection.
        let kind = if !online {
            (previous != Some((false, false))).then_some("offline")
        } else if connected || matches!(previous, Some((false, _))) {
            Some("online")
        } else if previous.is_none() {
            Some("heartbeat")
        } else if previous != Some((online, bridge)) {
            Some(if bridge { "bridgeUp" } else { "bridgeDown" })
        } else {
            None
        };
        previous = Some((online, bridge));
        if let Some(kind) = kind {
            let at = row.get::<DateTime<Utc>, _>("created_at");
            rows.push((
                Boundary {
                    at,
                    task: Uuid::nil(),
                    audit: 0,
                    event: row.get("id"),
                },
                json!({"kind":kind,"at":at}),
            ));
        }
    }
    rows.sort_by_key(|(key, _)| std::cmp::Reverse(key.at));
    let next = (rows.len() > 100).then(|| rows[99].0.encode());
    let items: Vec<Value> = rows.into_iter().take(100).map(|(_, row)| row).collect();
    Ok(Json(json!({"items":items,"nextCursor":next})))
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct ReadLogs {
    source: Source,
    cursor: Option<String>,
}
#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
enum Source {
    Agent,
    Kura,
    Application,
}

pub(super) async fn service(
    State(app): State<App>,
    headers: HeaderMap,
    path: Result<Path<String>, PathRejection>,
    body: Result<Json<ReadLogs>, JsonRejection>,
) -> Result<Json<Value>, ApiError> {
    let Path(id) = path?;
    let p = auth::principal(&app.pool, &headers).await?;
    require_admin(&p)?;
    auth::csrf(&headers, &p, &app.origin())?;
    let Json(input) = body?;
    let (source, operation) = match input.source {
        Source::Agent => (LogSource::AgentJournal, "gateway.logs.agent"),
        Source::Kura => (LogSource::KuraJournal, "gateway.logs.kura"),
        Source::Application => (LogSource::KuraApplication, "gateway.logs.application"),
    };
    let row = db::query(
        "SELECT enabled,connection_epoch,last_seen FROM mgmt_gateways WHERE tenant_id=$1 AND id=$2",
    )
    .bind(&p.tenant_id)
    .bind(&id)
    .fetch_optional(&app.pool)
    .await?
    .ok_or(ApiError::new(StatusCode::NOT_FOUND, "NOT_FOUND"))?;
    let offline = || ApiError::new(StatusCode::CONFLICT, "OFFLINE");
    let epoch = row
        .get::<Option<Uuid>, _>("connection_epoch")
        .filter(|_| {
            row.get::<bool, _>("enabled")
                && row
                    .get::<Option<DateTime<Utc>>, _>("last_seen")
                    .is_some_and(|last| Utc::now() - last < chrono::Duration::seconds(15))
        })
        .ok_or_else(offline)?;
    let cursor = input.cursor.unwrap_or_default();
    if cursor.len() > 512
        || !cursor
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b":;=_-".contains(&b))
    {
        return Err(ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT"));
    }
    let result = app.logs.read(epoch, source, cursor).await;
    // The gateway may have unbound, reconnected or been disabled during the read.
    let current:bool=db::query_scalar("SELECT EXISTS(SELECT 1 FROM mgmt_gateways WHERE tenant_id=$1 AND id=$2 AND enabled AND connection_epoch=$3)")
        .bind(&p.tenant_id).bind(&id).bind(epoch).fetch_one(&app.pool).await?;
    if !current {
        return Err(offline());
    }
    let active = auth::principal(&app.pool, &headers).await?;
    require_admin(&active)?;
    if active.id != p.id || active.tenant_id != p.tenant_id {
        return Err(ApiError::forbidden());
    }
    db::audit(
        &app.pool,
        &p.tenant_id,
        &p.id.to_string(),
        operation,
        &id,
        if result.is_ok() {
            "SUCCEEDED"
        } else {
            "FAILED"
        },
    )
    .await
    .map_err(|_| ApiError::new(StatusCode::SERVICE_UNAVAILABLE, "INTERNAL"))?;
    let data = result.map_err(|failure| match failure {
        Failure::Expired => ApiError::new(StatusCode::CONFLICT, "LOG_CURSOR_EXPIRED"),
        Failure::Missing => ApiError::new(StatusCode::CONFLICT, "UNSUPPORTED"),
        Failure::Busy => ApiError::new(StatusCode::TOO_MANY_REQUESTS, "RESOURCE_EXHAUSTED"),
        Failure::Unavailable => ApiError::new(StatusCode::SERVICE_UNAVAILABLE, "LOG_UNAVAILABLE"),
    })?;
    Ok(Json(
        json!({"lines":data.lines,"truncated":data.truncated,"nextCursor":(!data.next_cursor.is_empty()).then_some(data.next_cursor),"at":Utc::now()}),
    ))
}
