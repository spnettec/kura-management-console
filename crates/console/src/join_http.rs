//! Administrator-issued enrollment grants. Client keys are generated on the
//! gateway. Each accepted CSR and certificate binding commit together.
use super::{ApiError, App, require_admin};
use crate::{auth, db, gateway_registration};
use axum::{
    Json,
    extract::{Path, State, rejection::JsonRejection},
    http::{HeaderMap, StatusCode, header},
    response::{IntoResponse, Response},
};
use base64::{Engine, engine::general_purpose::STANDARD};
use chrono::{DateTime, Duration, Utc};
use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    fs,
    net::IpAddr,
    path::{Path as FilePath, PathBuf},
    process::Command,
};
use tokio::sync::Semaphore;
use uuid::Uuid;
type Reply = Result<Json<Value>, ApiError>;
static SIGNERS: Semaphore = Semaphore::const_new(3);
fn invalid() -> ApiError {
    ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT")
}
fn unavailable() -> ApiError {
    ApiError::new(StatusCode::SERVICE_UNAVAILABLE, "JOIN_UNAVAILABLE")
}
fn refused() -> ApiError {
    ApiError::new(StatusCode::FORBIDDEN, "JOIN_DENIED")
}
fn conflict() -> ApiError {
    ApiError::new(StatusCode::CONFLICT, "CONFLICT")
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Release {
    origin: String,
    endpoint: String,
    pin: String,
    pub(super) version: String,
    pub(super) architecture: String,
    pub(super) agent: String,
    logs: String,
}
fn directory() -> Result<PathBuf, ApiError> {
    std::env::var_os("CONSOLE_JOIN_DIR")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .ok_or_else(unavailable)
}
fn release() -> Result<(PathBuf, Release), ApiError> {
    let root = directory()?;
    let r: Release =
        serde_json::from_slice(&fs::read(root.join("release.json")).map_err(|_| unavailable())?)
            .map_err(|_| unavailable())?;
    for addr in [&r.origin, &r.endpoint] {
        let u = url::Url::parse(addr).map_err(|_| unavailable())?;
        if u.scheme() != "https" || u.origin().ascii_serialization() != *addr || u.host().is_none()
        {
            return Err(unavailable());
        }
    }
    if STANDARD.decode(&r.pin).map_or(true, |v| v.len() != 32)
        || !matches!(r.architecture.as_str(), "arm64" | "amd64")
        || [&r.agent, &r.logs]
            .iter()
            .any(|h| h.len() != 64 || !h.bytes().all(|v| v.is_ascii_hexdigit()))
    {
        return Err(unavailable());
    }
    Ok((root, r))
}
pub(super) fn signed_release() -> Option<Release> {
    let (root, r) = release().ok()?;
    (root.join("agent.sig").is_file() && root.join("agent-update.pem").is_file()).then_some(r)
}
pub(super) async fn admin(app: &App, h: &HeaderMap, write: bool) -> Result<auth::Principal, ApiError> {
    let p = auth::principal(&app.pool, h).await?;
    require_admin(&p)?;
    if write {
        auth::csrf(h, &p, &app.origin())?;
    }
    Ok(p)
}

pub(super) async fn list(State(app): State<App>, h: HeaderMap) -> Reply {
    let p = admin(&app, &h, false).await?;
    let rows=db::query("SELECT id,name,reusable,created_at,expires_at,disabled,uses FROM mgmt_join_keys WHERE tenant_id=$1 AND token_hash IS NOT NULL ORDER BY created_at DESC,id")
        .bind(&p.tenant_id).fetch_all(&app.pool).await?;
    let items:Vec<_>=rows.into_iter().map(|r|json!({"id":r.get::<String,_>("id"),"name":r.get::<String,_>("name"),
        "reusable":r.get::<bool,_>("reusable"),"disabled":r.get::<bool,_>("disabled"),"uses":r.get::<i64,_>("uses"),
        "createdAt":r.get::<DateTime<Utc>,_>("created_at"),"expiresAt":r.get::<Option<DateTime<Utc>>,_>("expires_at")})).collect();
    let installer=release().ok().map(|(_,r)|json!({"origin":r.origin,"pin":r.pin,"version":r.version,"architecture":r.architecture}));
    Ok(Json(
        json!({"items":items,"installer":installer,"now":Utc::now()}),
    ))
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Create {
    name: String,
    reusable: bool,
    minutes: i64,
}
pub(super) async fn issue(
    State(app): State<App>,
    h: HeaderMap,
    body: Result<Json<Create>, JsonRejection>,
) -> Reply {
    let p = admin(&app, &h, true).await?;
    let Json(input) = body?;
    let (_, config) = release()?;
    let name = input.name.trim();
    if name.is_empty()
        || name.len() > 128
        || name.chars().any(char::is_control)
        || !matches!(input.minutes, 0 | 15 | 60 | 1440 | 10080 | 43200 | 129600)
    {
        return Err(invalid());
    }
    let id = Uuid::new_v4().to_string();
    // The target and server pin travel with the key. No request to the
    // previous center is needed to register elsewhere.
    let target = base64::engine::general_purpose::URL_SAFE_NO_PAD
        .encode(format!("{}\n{}", config.origin, config.pin));
    let secret = format!("yfg_{}.{}", auth::random_token(), target);
    let now = Utc::now();
    let end = (input.minutes != 0).then(|| now + Duration::minutes(input.minutes));
    let mut tx = app.pool.begin().await?;
    db::query("INSERT INTO mgmt_join_keys(id,name,token_hash,tenant_id,issued_by,created_at,expires_at,reusable) VALUES($1,$2,$3,$4,$5,$6,$7,$8)")
      .bind(&id).bind(name).bind(auth::hash(secret.as_bytes())).bind(&p.tenant_id).bind(p.id).bind(now).bind(end).bind(input.reusable).execute(&mut tx).await?;
    db::audit(
        &mut tx,
        &p.tenant_id,
        &p.username,
        "gateway.key.create",
        &id,
        "SUCCEEDED",
    )
    .await?;
    tx.commit().await?;
    Ok(Json(json!({"id":id,"authKey":secret,"expiresAt":end})))
}
async fn change(app: App, h: HeaderMap, id: String, remove: bool) -> Reply {
    let p = admin(&app, &h, true).await?;
    let mut tx = app.pool.begin().await?;
    let q = if remove {
        "UPDATE mgmt_join_keys SET disabled=TRUE,token_hash=NULL WHERE tenant_id=$1 AND id=$2 AND token_hash IS NOT NULL"
    } else {
        "UPDATE mgmt_join_keys SET disabled=TRUE WHERE tenant_id=$1 AND id=$2 AND token_hash IS NOT NULL"
    };
    if db::query(q)
        .bind(&p.tenant_id)
        .bind(&id)
        .execute(&mut tx)
        .await?
        .rows_affected()
        != 1
    {
        return Err(ApiError::new(StatusCode::NOT_FOUND, "NOT_FOUND"));
    }
    db::audit(
        &mut tx,
        &p.tenant_id,
        &p.username,
        if remove {
            "gateway.key.delete"
        } else {
            "gateway.key.disable"
        },
        &id,
        "SUCCEEDED",
    )
    .await?;
    tx.commit().await?;
    Ok(Json(json!({"id":id})))
}
pub(super) async fn remove(State(app): State<App>, h: HeaderMap, Path(id): Path<String>) -> Reply {
    change(app, h, id, true).await
}
pub(super) async fn disable(State(app): State<App>, h: HeaderMap, Path(id): Path<String>) -> Reply {
    change(app, h, id, false).await
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Rename {
    name: String,
}
pub(super) async fn rename(
    State(app): State<App>,
    h: HeaderMap,
    Path(id): Path<String>,
    body: Result<Json<Rename>, JsonRejection>,
) -> Reply {
    let p = admin(&app, &h, true).await?;
    let Json(input) = body?;
    let name = input.name.trim();
    gateway_registration::validate(&id, &p.tenant_id, name).map_err(|_| invalid())?;
    let mut tx = app.pool.begin().await?;
    let row=db::query("UPDATE mgmt_gateways SET name=$1, revision=revision+1 WHERE tenant_id=$2 AND id=$3 RETURNING revision")
        .bind(name).bind(&p.tenant_id).bind(&id).fetch_optional(&mut tx).await?.ok_or(ApiError::new(StatusCode::NOT_FOUND,"NOT_FOUND"))?;
    let rev: i64 = row.get("revision");
    db::audit(
        &mut tx,
        &p.tenant_id,
        &p.username,
        "gateway.rename",
        &id,
        "SUCCEEDED",
    )
    .await?;
    db::event(
        &mut tx,
        &p.tenant_id,
        "gateway",
        &id,
        rev,
        json!({"id":id,"name":name}),
    )
    .await?;
    tx.commit().await?;
    Ok(Json(json!({"id":id,"name":name})))
}

fn sign(root: &FilePath, csr: &str, id: &str) -> Result<String, ApiError> {
    let tmp = tempfile::tempdir().map_err(|_| unavailable())?;
    fs::write(tmp.path().join("client.csr"), csr).map_err(|_| unavailable())?;
    fs::write(tmp.path().join("profile"),"basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n").map_err(|_|unavailable())?;
    // No CSR-supplied extensions or names are copied, including SAN and CA bits.
    let out = Command::new("openssl")
        .current_dir(tmp.path())
        .args(["x509", "-req", "-in", "client.csr", "-CA"])
        .arg(root.join("issuer.pem"))
        .arg("-CAkey")
        .arg(root.join("issuer.key"))
        .args([
            "-subj",
            &format!("/CN={id}"),
            "-days",
            "365",
            "-sha256",
            "-set_serial",
            &format!("0x{}", Uuid::new_v4().simple()),
            "-extfile",
            "profile",
        ])
        .output()
        .map_err(|_| unavailable())?;
    if !out.status.success() {
        return Err(invalid());
    }
    String::from_utf8(out.stdout).map_err(|_| unavailable())
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Redeem {
    auth_key: String,
    csr: String,
    ip: IpAddr,
}
pub(super) async fn redeem(
    State(app): State<App>,
    body: Result<Json<Redeem>, JsonRejection>,
) -> Reply {
    let Json(r) = body?;
    if !(70..=1024).contains(&r.auth_key.len())
        || !r.auth_key.starts_with("yfg_")
        || r.ip.is_unspecified()
        || r.ip.is_multicast()
        || r.csr.len() > 4096
        || !r.csr.starts_with("-----BEGIN CERTIFICATE REQUEST-----")
        || !r
            .csr
            .trim_end()
            .ends_with("-----END CERTIFICATE REQUEST-----")
    {
        return Err(invalid());
    }
    let (root, config) = release()?;
    let digest = auth::hash(r.auth_key.as_bytes());
    let csr = auth::hash(r.csr.trim().as_bytes());
    let _permit = SIGNERS
        .try_acquire()
        .map_err(|_| ApiError::new(StatusCode::TOO_MANY_REQUESTS, "RESOURCE_EXHAUSTED"))?;
    // Reject invalid keys before taking a writer lock. Recheck the grant and
    // issuer inside the transaction. A write first also serializes SQLite.
    if db::query("SELECT id FROM mgmt_join_keys WHERE token_hash=$1")
        .bind(&digest)
        .fetch_optional(&app.pool)
        .await?
        .is_none()
    {
        return Err(refused());
    }
    let mut tx = app.pool.begin().await?;
    let key=db::query("UPDATE mgmt_join_keys SET uses=uses WHERE token_hash=$1 AND NOT disabled AND (expires_at IS NULL OR expires_at>$2) AND EXISTS (SELECT 1 FROM mgmt_users u WHERE u.id=mgmt_join_keys.issued_by AND u.tenant_id=mgmt_join_keys.tenant_id AND u.enabled AND u.role='admin') RETURNING id,tenant_id,reusable,uses")
        .bind(&digest).bind(Utc::now()).fetch_optional(&mut tx).await?.ok_or_else(refused)?;
    let tenant: String = key.get("tenant_id");
    let grant: String = key.get("id");
    let reply = |id: String, cert: String| {
        Json(json!({"id":id,"certificatePem":cert,"endpoint":config.endpoint}))
    };
    if let Some(receipt) = db::query(
        "SELECT gateway_id,certificate_pem,key_id FROM mgmt_join_receipts WHERE csr_hash=$1",
    )
    .bind(&csr)
    .fetch_optional(&mut tx)
    .await?
    {
        if receipt.get::<String, _>("key_id") != grant {
            return Err(conflict());
        }
        tx.commit().await?;
        return Ok(reply(
            receipt.get("gateway_id"),
            receipt.get("certificate_pem"),
        ));
    }
    if !key.get::<bool, _>("reusable") && key.get::<i64, _>("uses") != 0 {
        return Err(refused());
    }
    let id = Uuid::new_v4().to_string();
    let name = r.ip.to_string();
    let subject = id.clone();
    let cert = tokio::task::spawn_blocking(move || sign(&root, &r.csr, &subject))
        .await
        .map_err(|_| unavailable())??;
    let fingerprint = gateway_registration::certificate_sha256(&cert).map_err(|_| invalid())?;
    gateway_registration::register_in_transaction(
        &mut tx,
        &id,
        &tenant,
        &name,
        &fingerprint,
        &format!("join:{grant}"),
    )
    .await?;
    db::query("INSERT INTO mgmt_join_receipts(csr_hash,key_id,gateway_id,certificate_pem,created_at) VALUES($1,$2,$3,$4,$5)")
        .bind(csr).bind(&grant).bind(&id).bind(&cert).bind(Utc::now()).execute(&mut tx).await?;
    db::query("UPDATE mgmt_join_keys SET uses=uses+1 WHERE id=$1")
        .bind(&grant)
        .execute(&mut tx)
        .await?;
    tx.commit().await?;
    Ok(reply(id, cert))
}

pub(super) async fn installer() -> Result<Response, ApiError> {
    let (root, r) = release()?;
    let ca = fs::read(root.join("server-ca.pem")).map_err(|_| unavailable())?;
    let update_key = installer_key(&root)?;
    let body = include_str!("installer.sh")
        .replace("@ORIGIN@", &r.origin)
        .replace("@CA@", &STANDARD.encode(ca))
        .replace("@UPDATE_KEY@", &STANDARD.encode(update_key))
        .replace("@ARCH@", &r.architecture)
        .replace("@AGENT@", &r.agent)
        .replace("@LOGS@", &r.logs);
    Ok((
        [(header::CONTENT_TYPE, "text/x-shellscript; charset=utf-8")],
        body,
    )
        .into_response())
}
fn installer_key(root: &std::path::Path) -> Result<Vec<u8>, ApiError> {
    // A deliberately unsigned legacy directory has none of the three files.
    // Never turn partial, unreadable or damaged release metadata into that mode.
    let key = root.join("agent-update.pem");
    let mut available = 0;
    for path in [&key, &root.join("agent.sig"), &root.join("logs.sig")] {
        match fs::symlink_metadata(path) {
            Ok(m) if m.is_file() && (1..=4096).contains(&m.len()) => available += 1,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => (),
            _ => return Err(unavailable()),
        }
    }
    match available {
        0 => Ok(Vec::new()),
        3 => fs::read(key).ok().filter(|v| !v.is_empty()).ok_or_else(unavailable),
        _ => Err(unavailable()),
    }
}
pub(super) async fn package(Path(name): Path<String>) -> Result<Response, ApiError> {
    if !matches!(name.as_str(), "agent.deb" | "agent.sig" | "logs.deb" | "logs.sig" | "server-ca.pem") {
        return Err(ApiError::new(StatusCode::NOT_FOUND, "NOT_FOUND"));
    }
    let data = tokio::fs::read(directory()?.join(name))
        .await
        .map_err(|_| unavailable())?;
    Ok((
        [(
            header::CONTENT_TYPE,
            "application/vnd.debian.binary-package",
        )],
        data,
    )
        .into_response())
}

#[test]
fn incomplete_release_cannot_produce_an_unsigned_installer() {
    let dir = tempfile::tempdir().unwrap();
    let root = dir.path();
    assert_eq!(installer_key(root).ok(), Some(Vec::new()));
    fs::write(root.join("agent.sig"), b"sig").unwrap();
    assert!(installer_key(root).is_err());
    fs::write(root.join("agent-update.pem"), b"public").unwrap();
    assert!(installer_key(root).is_err());
    fs::write(root.join("logs.sig"), b"sig").unwrap();
    assert_eq!(installer_key(root).ok().as_deref(), Some(&b"public"[..]));
    fs::write(root.join("agent-update.pem"), b"").unwrap();
    assert!(installer_key(root).is_err());
    fs::remove_file(root.join("agent-update.pem")).unwrap();
    std::os::unix::fs::symlink("missing", root.join("agent-update.pem")).unwrap();
    assert!(installer_key(root).is_err());
}

#[derive(Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Leave {
    id: String,
    certificate_pem: String,
    signature: String,
}

// A gateway can retire only its own current certificate. A signed notice is
// safe to queue when the former center is offline. It grants no other access.
pub(super) async fn leave(
    State(app): State<App>,
    body: Result<Json<Leave>, JsonRejection>,
) -> Reply {
    use ring::signature::{ECDSA_P256_SHA256_ASN1, UnparsedPublicKey};
    use x509_cert::der::Decode;
    let Json(input) = body?;
    if !crate::transfer::valid_identifier(&input.id) || input.signature.len() > 128 {
        return Err(invalid());
    }
    let pem = &input.certificate_pem;
    let fp = gateway_registration::certificate_sha256(pem).map_err(|_| invalid())?;
    let der = rustls_pemfile::certs(&mut pem.as_bytes())
        .next()
        .ok_or_else(invalid)?
        .map_err(|_| invalid())?;
    let cert = x509_cert::Certificate::from_der(der.as_ref()).map_err(|_| invalid())?;
    let key = cert
        .tbs_certificate()
        .subject_public_key_info()
        .subject_public_key
        .as_bytes()
        .ok_or_else(invalid)?;
    let msg = format!(
        "YOFC-GATEWAY-LEAVE-v1\n{}\n{}",
        input.id,
        auth::hash(der.as_ref())
    );
    let sig = STANDARD.decode(input.signature).map_err(|_| invalid())?;
    UnparsedPublicKey::new(&ECDSA_P256_SHA256_ASN1, key)
        .verify(msg.as_bytes(), &sig)
        .map_err(|_| refused())?;
    let mut tx = app.pool.begin().await?;
    let row=db::query("UPDATE mgmt_gateways SET enabled=FALSE,online_reported=FALSE,kura_available=FALSE,revision=revision+1,binding_generation=binding_generation+1 WHERE id=$1 AND certificate_sha256=$2 AND enabled RETURNING tenant_id,revision")
        .bind(&input.id).bind(&fp).fetch_optional(&mut tx).await?;
    if let Some(row) = row {
        let tenant: String = row.get("tenant_id");
        let revision: i64 = row.get("revision");
        db::audit(
            &mut tx,
            &tenant,
            &input.id,
            "gateway.leave",
            &input.id,
            "SUCCEEDED",
        )
        .await?;
        db::event(
            &mut tx,
            &tenant,
            "gateway",
            &input.id,
            revision,
            json!({"id":input.id,"enabled":false}),
        )
        .await?;
    }
    tx.commit().await?;
    Ok(Json(json!({"received":true})))
}
