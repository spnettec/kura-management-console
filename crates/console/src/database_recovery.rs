//! Offline database backup and restore (SQLite and PostgreSQL) for the installation administrator.
use crate::{
    auth, console_settings,
    db::{self, DbKind, DbPool},
    http::ApiError,
    maintenance, settings_files as files, task_key_store,
};
use anyhow::{Context, Result, ensure};
use axum::{
    Json, Router,
    body::Body,
    extract::{Path as RoutePath, State},
    http::{HeaderMap, HeaderValue, StatusCode, header},
    response::IntoResponse,
    routing::{get, post},
};
use ring::{
    hmac,
    rand::{SecureRandom, SystemRandom},
};
use serde_json::{Value, json};
use sqlx::Row;
use std::{
    path::{Path, PathBuf},
    process::Stdio,
    sync::Arc,
    time::Duration,
};
use subtle::ConstantTimeEq;
use tokio::{
    fs::File,
    io::{AsyncReadExt, AsyncSeekExt, AsyncWriteExt},
    process::Command,
    sync::Mutex,
};
use tokio_util::io::ReaderStream;
use tower_http::{
    services::{ServeDir, ServeFile},
    set_header::SetResponseHeaderLayer,
};
use uuid::Uuid;

const MAGIC: &[u8] = b"YOFC-DB1\n";
const TAG_SIZE: u64 = 32;
const MAX_ARCHIVE: u64 = 1024 * 1024 * 1024;
const DATABASE_TIMEOUT: Duration = Duration::from_secs(600);

struct Database {
    kind: DbKind,
    url: String,
    public_url: String,
    password: Option<String>,
    name: String,
    sqlite_path: Option<PathBuf>,
}

impl Database {
    fn parse(url: String) -> Result<Self> {
        match DbKind::from_url(&url)? {
            DbKind::Sqlite => {
                let path = db::sqlite_path_from_url(&url)?
                    .context("database recovery requires a file-backed SQLite database")?;
                ensure!(
                    path.is_absolute(),
                    "SQLite recovery database path must be absolute"
                );
                let name = path
                    .file_name()
                    .and_then(|n| n.to_str())
                    .unwrap_or("console.db")
                    .to_owned();
                let public_url = format!("sqlite://{}", path.display());
                Ok(Self {
                    kind: DbKind::Sqlite,
                    url: public_url.clone(),
                    public_url,
                    password: None,
                    name,
                    sqlite_path: Some(path),
                })
            }
            DbKind::Postgres => {
                let mut parsed =
                    url::Url::parse(&url).map_err(|_| anyhow::anyhow!("invalid database URL"))?;
                ensure!(
                    matches!(parsed.scheme(), "postgres" | "postgresql")
                        && parsed.host().is_some()
                        && !parsed.username().is_empty()
                        && parsed.path().len() > 1
                        && !parsed.path()[1..].contains('/')
                        && parsed.fragment().is_none()
                        && parsed.query_pairs().all(|(key, _)| matches!(
                            key.as_ref(),
                            "sslmode" | "application_name" | "connect_timeout"
                        )),
                    "database recovery requires a single PostgreSQL URL with supported connection options"
                );
                let password = parsed
                    .password()
                    .map(|value| {
                        percent_encoding::percent_decode_str(value)
                            .decode_utf8()
                            .map(|text| text.into_owned())
                    })
                    .transpose()
                    .context("invalid database credential encoding")?;
                let name = percent_encoding::percent_decode_str(&parsed.path()[1..])
                    .decode_utf8()?
                    .into_owned();
                parsed
                    .set_password(None)
                    .map_err(|_| anyhow::anyhow!("invalid database URL"))?;
                Ok(Self {
                    kind: DbKind::Postgres,
                    url,
                    public_url: parsed.to_string(),
                    password,
                    name,
                    sqlite_path: None,
                })
            }
        }
    }

    fn tool(&self, program: &str) -> Command {
        let mut command = Command::new(program);
        command
            .env_clear()
            .env("PGCONNECT_TIMEOUT", "5")
            .env("LC_ALL", "C")
            .arg("--no-password")
            .arg("--dbname")
            .arg(&self.public_url)
            .stdin(Stdio::null())
            .stderr(Stdio::null())
            .kill_on_drop(true);
        if let Some(password) = &self.password {
            command.env("PGPASSWORD", password);
        }
        command
    }

    async fn connect(&self) -> Result<DbPool> {
        db::connect_pool(&self.url, 1, false).await
    }
}

struct Recovery {
    root: PathBuf,
    directory: PathBuf,
    origin: String,
    token: String,
    backup_key: hmac::Key,
    source: Database,
    target: Option<Database>,
    key_path: PathBuf,
    installation: console_settings::Loaded,
    operation: Arc<Mutex<()>>,
    active_restore: std::sync::Mutex<Option<Uuid>>,
}

impl Recovery {
    fn authorize(&self, headers: &HeaderMap, mutation: bool) -> Result<(), ApiError> {
        let supplied = headers
            .get(header::AUTHORIZATION)
            .and_then(|value| value.to_str().ok())
            .and_then(|value| value.strip_prefix("Bearer "));
        if !supplied.is_some_and(|token| bool::from(token.as_bytes().ct_eq(self.token.as_bytes())))
        {
            return Err(ApiError::new(StatusCode::UNAUTHORIZED, "UNAUTHENTICATED"));
        }
        if mutation {
            auth::origin(headers, &self.origin)?;
        }
        Ok(())
    }

    fn mac(&self) -> hmac::Context {
        let mut checked = hmac::Context::with_key(&self.backup_key);
        checked.update(MAGIC);
        checked.update(self.installation.settings.installation_id.as_bytes());
        checked.update(self.installation.selection.digest.as_bytes());
        checked
    }

    fn record(&self, id: Uuid, suffix: &str) -> PathBuf {
        self.directory.join(format!("{id}.{suffix}.json"))
    }

    fn observation(&self, id: Uuid) -> Result<Option<Value>> {
        if !self.record(id, "intent").try_exists()? {
            return Ok(None);
        }
        let intent = files::read_private(&self.record(id, "intent"))?;
        let record: Value = serde_json::from_slice(&intent)?;
        if self.record(id, "applied").try_exists()? {
            let receipt = files::read_private(&self.record(id, "applied"))?;
            ensure!(
                receipt == auth::hash(&intent).as_bytes(),
                "restore receipt differs from original intent"
            );
            return Ok(Some(
                json!({"operationId":id,"state":"APPLIED","target":record["target"]}),
            ));
        }
        let state = if *self.active_restore.lock().expect("recovery status lock") == Some(id) {
            "PENDING"
        } else {
            "UNKNOWN"
        };
        Ok(Some(
            json!({"operationId":id,"state":state,"target":record["target"]}),
        ))
    }
}

fn private_error(_: impl std::fmt::Display) -> ApiError {
    ApiError::new(
        StatusCode::SERVICE_UNAVAILABLE,
        "DATABASE_RECOVERY_UNAVAILABLE",
    )
}

async fn bound_database(state: &Recovery, database: &Database) -> Result<String> {
    let pool = database.connect().await?;
    console_settings::verify_database(&pool, &state.installation).await?;
    crate::initial_setup::require_settled_tasks(&pool).await?;
    let cipher = task_key_store::recover(&pool, &state.key_path, &state.root).await?;
    ensure!(cipher.matches_storage(&pool).await?, "no matching task key");
    pool.close().await;
    Ok(cipher.fingerprint())
}

async fn identity(pool: &DbPool) -> Result<Value> {
    match pool {
        DbPool::Postgres(pg) => Ok(sqlx::query_scalar(
            "SELECT json_build_object('database',current_database(),
            'oid',(SELECT oid::text FROM pg_database WHERE datname=current_database()))",
        )
        .fetch_one(pg)
        .await?),
        DbPool::Sqlite(sq) => {
            let rows = sqlx::query("PRAGMA database_list").fetch_all(sq).await?;
            let path = rows
                .into_iter()
                .find(|r| r.get::<String, _>("name") == "main")
                .map(|r| r.get::<String, _>("file"))
                .unwrap_or_default();
            Ok(json!({"engine": "sqlite", "path": path}))
        }
    }
}

async fn empty_target(target: &Database) -> Result<Value> {
    if target.kind == DbKind::Sqlite {
        let path = target
            .sqlite_path
            .as_ref()
            .context("SQLite restore target path required")?;
        if path.try_exists()? {
            let pool = db::connect_pool(&target.url, 1, false).await?;
            let has_tables: bool = match &pool {
                DbPool::Sqlite(sq) => sqlx::query_scalar(
                    "SELECT EXISTS(SELECT 1 FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%')",
                )
                .fetch_one(sq)
                .await?,
                _ => unreachable!(),
            };
            pool.close().await;
            ensure!(!has_tables, "dedicated empty SQLite restore database required");
        } else if let Some(parent) = path.parent() {
            ensure!(parent.is_dir(), "SQLite restore target directory missing");
        }
        return Ok(json!({"engine": "sqlite", "path": path.display().to_string()}));
    }
    let pool = target.connect().await?;
    let DbPool::Postgres(pg) = &pool else {
        unreachable!();
    };
    let allowed: bool = sqlx::query_scalar(
        "SELECT current_schema()='public'
           AND (SELECT NOT (rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls)
                FROM pg_roles WHERE rolname=current_user)
           AND NOT pg_has_role(current_user,'pg_execute_server_program','MEMBER')
           AND NOT pg_has_role(current_user,'pg_read_server_files','MEMBER')
           AND NOT pg_has_role(current_user,'pg_write_server_files','MEMBER')
           AND (SELECT datdba=(SELECT oid FROM pg_roles WHERE rolname=current_user)
                AND NOT EXISTS(SELECT 1 FROM aclexplode(COALESCE(datacl,acldefault('d',datdba)))
                    WHERE privilege_type='CONNECT' AND grantee<>datdba)
                FROM pg_database WHERE datname=current_database())
           AND NOT EXISTS(SELECT 1 FROM pg_namespace
                 WHERE nspname NOT IN ('public','information_schema') AND nspname NOT LIKE 'pg\\_%')
           AND NOT EXISTS(SELECT 1 FROM pg_class WHERE relnamespace='public'::regnamespace)
           AND NOT EXISTS(SELECT 1 FROM pg_proc WHERE pronamespace='public'::regnamespace)
           AND NOT EXISTS(SELECT 1 FROM pg_type WHERE typnamespace='public'::regnamespace)
           AND NOT EXISTS(SELECT 1 FROM pg_extension WHERE extname<>'plpgsql')
           AND NOT EXISTS(SELECT 1 FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid())"
    ).fetch_one(pg).await?;
    ensure!(
        allowed,
        "dedicated empty restore database and non-privileged role required"
    );
    let identity = identity(&pool).await?;
    pool.close().await;
    Ok(identity)
}

async fn spool(
    mut input: impl AsyncReadExt + Unpin,
    output: &mut File,
    max_bytes: u64,
    mut mac: Option<&mut hmac::Context>,
) -> Result<u64> {
    let mut total = 0;
    let mut buffer = vec![0; 65536];
    loop {
        let length = input.read(&mut buffer).await?;
        if length == 0 {
            return Ok(total);
        }
        total += length as u64;
        ensure!(total <= max_bytes, "archive exceeds allowed size");
        output.write_all(&buffer[..length]).await?;
        if let Some(mac) = mac.as_deref_mut() {
            mac.update(&buffer[..length]);
        }
    }
}

async fn signed_backup(state: &Recovery) -> Result<(File, u64)> {
    let fingerprint = bound_database(state, &state.source).await?;
    let mut output = File::from_std(tempfile::tempfile_in(&state.directory)?);
    output.write_all(MAGIC).await?;
    output.write_all(fingerprint.as_bytes()).await?;
    let mut mac = state.mac();
    mac.update(fingerprint.as_bytes());
    let total = match state.source.kind {
        DbKind::Sqlite => {
            let snapshot_path = state
                .directory
                .join(format!("backup-{}.sqlite", Uuid::new_v4()));
            let pool = state.source.connect().await?;
            let vacuum_res = match &pool {
                DbPool::Sqlite(sq) => {
                    sqlx::query("VACUUM INTO ?1")
                        .bind(snapshot_path.to_string_lossy().as_ref())
                        .execute(sq)
                        .await
                }
                _ => unreachable!(),
            };
            pool.close().await;
            if let Err(err) = vacuum_res {
                let _ = std::fs::remove_file(&snapshot_path);
                return Err(err.into());
            }
            let snap_file = File::open(&snapshot_path).await;
            let _ = std::fs::remove_file(&snapshot_path);
            let total = spool(
                snap_file?,
                &mut output,
                MAX_ARCHIVE - MAGIC.len() as u64 - 64 - TAG_SIZE,
                Some(&mut mac),
            )
            .await?;
            ensure!(total > 0, "SQLite backup failed");
            total
        }
        DbKind::Postgres => {
            let mut command = state.source.tool("pg_dump");
            let mut child = command
                .args([
                    "--format=custom",
                    "--no-owner",
                    "--no-privileges",
                    "--no-tablespaces",
                    "--no-publications",
                    "--no-subscriptions",
                    "--lock-wait-timeout=5000",
                ])
                .stdout(Stdio::piped())
                .spawn()?;
            let total = spool(
                child.stdout.take().context("missing backup stream")?,
                &mut output,
                MAX_ARCHIVE - MAGIC.len() as u64 - 64 - TAG_SIZE,
                Some(&mut mac),
            )
            .await?;
            ensure!(
                total > 0 && child.wait().await?.success(),
                "PostgreSQL backup failed"
            );
            total
        }
    };
    output.write_all(mac.sign().as_ref()).await?;
    output.seek(std::io::SeekFrom::Start(0)).await?;
    Ok((output, total + MAGIC.len() as u64 + 64 + TAG_SIZE))
}

async fn authenticated_archive(state: &Recovery, body: Body) -> Result<(File, String, String)> {
    use tokio_stream::StreamExt;
    let input = tokio_util::io::StreamReader::new(
        body.into_data_stream()
            .map(|chunk| chunk.map_err(std::io::Error::other)),
    );
    let mut archive = File::from_std(tempfile::tempfile_in(&state.directory)?);
    let length = spool(input, &mut archive, MAX_ARCHIVE, None).await?;
    ensure!(
        length > MAGIC.len() as u64 + 64 + TAG_SIZE,
        "archive is incomplete"
    );
    archive.rewind().await?;
    let mut magic = [0; MAGIC.len()];
    archive.read_exact(&mut magic).await?;
    ensure!(magic == MAGIC, "archive has a different format");
    let mut fingerprint = [0; 64];
    archive.read_exact(&mut fingerprint).await?;
    ensure!(
        fingerprint.iter().all(u8::is_ascii_hexdigit),
        "invalid key fingerprint"
    );
    let mut mac = state.mac();
    mac.update(&fingerprint);
    let mut payload = File::from_std(tempfile::tempfile_in(&state.directory)?);
    let bytes = length - MAGIC.len() as u64 - 64 - TAG_SIZE;
    ensure!(
        spool(
            (&mut archive).take(bytes),
            &mut payload,
            bytes,
            Some(&mut mac)
        )
        .await?
            == bytes,
        "archive is incomplete"
    );
    let mut tag = [0; TAG_SIZE as usize];
    archive.read_exact(&mut tag).await?;
    ensure!(
        bool::from(mac.sign().as_ref().ct_eq(&tag)),
        "archive authentication failed"
    );
    payload.rewind().await?;
    Ok((
        payload,
        String::from_utf8(fingerprint.to_vec())?,
        hex::encode(tag),
    ))
}

async fn restore_archive(
    state: &Recovery,
    target: &Database,
    mut archive: File,
    fingerprint: &str,
    expected: &Value,
) -> Result<()> {
    // Only an archive authenticated for this installation is consumed,
    // and the destination was validated as an empty, isolated database.
    ensure!(
        empty_target(target).await? == *expected,
        "restore target changed after acceptance"
    );
    match target.kind {
        DbKind::Sqlite => {
            let dest = target
                .sqlite_path
                .as_ref()
                .context("SQLite restore destination path required")?;
            let tmp = dest
                .parent()
                .context("SQLite restore destination needs a parent directory")?
                .join(format!(".restore-{}.sqlite", Uuid::new_v4()));
            let mut out = File::create(&tmp).await?;
            tokio::io::copy(&mut archive, &mut out).await?;
            out.sync_all().await?;
            drop(out);
            #[cfg(unix)]
            {
                use std::os::unix::fs::PermissionsExt;
                std::fs::set_permissions(&tmp, std::fs::Permissions::from_mode(0o600))?;
            }
            std::fs::rename(&tmp, dest)?;
            let _ = std::fs::remove_file(format!("{}-wal", dest.display()));
            let _ = std::fs::remove_file(format!("{}-shm", dest.display()));
        }
        DbKind::Postgres => {
            let status = target
                .tool("pg_restore")
                .args([
                    "--format=custom",
                    "--single-transaction",
                    "--exit-on-error",
                    "--no-owner",
                    "--no-privileges",
                    "--no-tablespaces",
                    "--no-publications",
                    "--no-subscriptions",
                ])
                .stdin(Stdio::from(archive.into_std().await))
                .stdout(Stdio::null())
                .status()
                .await?;
            ensure!(status.success(), "PostgreSQL restore failed");
        }
    }
    ensure!(
        bound_database(state, target).await? == fingerprint,
        "restored task key differs from the archive"
    );
    let pool = target.connect().await?;
    ensure!(
        identity(&pool).await? == *expected,
        "restored database identity changed"
    );
    db::query("DELETE FROM mgmt_sessions")
        .execute(&pool)
        .await?;
    pool.close().await;
    Ok(())
}

pub(crate) async fn verify_cutover(root: &Path, pool: &DbPool) -> Result<()> {
    let directory = root.join("database-recovery");
    if !directory.try_exists()? {
        return Ok(());
    }
    let records = std::fs::read_dir(&directory)?;
    let mut selected = None;
    for entry in records {
        let path = entry?.path();
        let Some(id) = path
            .file_name()
            .and_then(|name| name.to_str())
            .and_then(|name| name.strip_suffix(".intent.json"))
        else {
            continue;
        };
        let id = Uuid::parse_str(id)?;
        let intent = files::read_private(&path)?;
        let record: Value = serde_json::from_slice(&intent)?;
        if selected.is_none() {
            selected = Some(identity(pool).await?);
        }
        if selected.as_ref() == Some(&record["target"]) {
            let receipt = files::read_private(&directory.join(format!("{id}.applied.json")))
                .context(
                    "selected database has an unresolved restore; inspect the original record",
                )?;
            ensure!(
                receipt == auth::hash(&intent).as_bytes(),
                "selected database restore receipt differs"
            );
        }
    }
    Ok(())
}

async fn status(
    State(state): State<Arc<Recovery>>,
    headers: HeaderMap,
) -> Result<Json<Value>, ApiError> {
    state.authorize(&headers, false)?;
    Ok(Json(
        json!({"installationId":state.installation.settings.installation_id,
                    "targetDatabase":state.target.as_ref().map(|value| &value.name),"maxArchiveBytes":MAX_ARCHIVE}),
    ))
}

async fn backup(
    State(state): State<Arc<Recovery>>,
    headers: HeaderMap,
) -> Result<impl IntoResponse, ApiError> {
    state.authorize(&headers, true)?;
    let _operation = state
        .operation
        .try_lock()
        .map_err(|_| ApiError::new(StatusCode::CONFLICT, "BUSY"))?;
    let (file, length) = tokio::time::timeout(DATABASE_TIMEOUT, signed_backup(&state))
        .await
        .map_err(private_error)?
        .map_err(private_error)?;
    Ok((
        [
            (
                header::CONTENT_TYPE,
                HeaderValue::from_static("application/octet-stream"),
            ),
            (
                header::CONTENT_DISPOSITION,
                HeaderValue::from_static("attachment; filename=\"console-database.yofcdb\""),
            ),
            (
                header::CONTENT_LENGTH,
                HeaderValue::from_str(&length.to_string()).map_err(private_error)?,
            ),
        ],
        Body::from_stream(ReaderStream::new(file)),
    ))
}

async fn read_operation(
    State(state): State<Arc<Recovery>>,
    RoutePath(id): RoutePath<Uuid>,
    headers: HeaderMap,
) -> Result<Json<Value>, ApiError> {
    state.authorize(&headers, false)?;
    Ok(Json(state.observation(id).map_err(private_error)?.ok_or(
        ApiError::new(StatusCode::NOT_FOUND, "NOT_FOUND"),
    )?))
}

async fn restore(
    State(state): State<Arc<Recovery>>,
    RoutePath(id): RoutePath<Uuid>,
    headers: HeaderMap,
    body: Body,
) -> Result<(StatusCode, Json<Value>), ApiError> {
    state.authorize(&headers, true)?;
    if id.is_nil() {
        return Err(ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT"));
    }
    if let Some(record) = state.observation(id).map_err(private_error)? {
        return Ok((StatusCode::OK, Json(record)));
    }
    let permit = state
        .operation
        .clone()
        .try_lock_owned()
        .map_err(|_| ApiError::new(StatusCode::CONFLICT, "BUSY"))?;
    if let Some(record) = state.observation(id).map_err(private_error)? {
        return Ok((StatusCode::OK, Json(record)));
    }
    let target = state.target.as_ref().ok_or(ApiError::new(
        StatusCode::CONFLICT,
        "DATABASE_RESTORE_TARGET_REQUIRED",
    ))?;
    for entry in std::fs::read_dir(&state.directory).map_err(private_error)? {
        let path = entry.map_err(private_error)?.path();
        if let Some(raw) = path
            .file_name()
            .and_then(|name| name.to_str())
            .and_then(|name| name.strip_suffix(".intent.json"))
        {
            let original = Uuid::parse_str(raw).map_err(private_error)?;
            if !state
                .record(original, "applied")
                .try_exists()
                .map_err(private_error)?
            {
                return Err(ApiError::new(
                    StatusCode::CONFLICT,
                    "DATABASE_RESTORE_UNRESOLVED",
                ));
            }
        }
    }
    let (file, fingerprint, tag) =
        tokio::time::timeout(DATABASE_TIMEOUT, authenticated_archive(&state, body))
            .await
            .map_err(private_error)?
            .map_err(|_| ApiError::new(StatusCode::BAD_REQUEST, "DATABASE_ARCHIVE_INVALID"))?;
    if !task_key_store::has_retained_key(&state.key_path, &state.root, &fingerprint)
        .map_err(private_error)?
    {
        return Err(ApiError::new(
            StatusCode::CONFLICT,
            "DATABASE_ARCHIVE_KEY_UNAVAILABLE",
        ));
    }
    let target_identity = empty_target(target)
        .await
        .map_err(|_| ApiError::new(StatusCode::CONFLICT, "DATABASE_RESTORE_TARGET_NOT_EMPTY"))?;
    let original = serde_json::to_vec(&json!({"operationId": id, "target":target_identity,
        "archiveTag":tag,"taskKeyFingerprint":fingerprint}))
    .map_err(private_error)?;
    {
        let mut active = state.active_restore.lock().expect("recovery status lock");
        files::publish_new(&state.record(id, "intent"), &original).map_err(private_error)?;
        *active = Some(id);
    }
    tokio::spawn(async move {
        let _permit = permit;
        let target = state.target.as_ref().expect("restore target established");
        match tokio::time::timeout(
            DATABASE_TIMEOUT,
            restore_archive(&state, target, file, &fingerprint, &target_identity),
        )
        .await
        {
            Ok(Ok(()))
                if files::publish_new(
                    &state.record(id, "applied"),
                    auth::hash(&original).as_bytes(),
                )
                .is_ok() =>
            {
                ()
            }
            _ => {
                tracing::error!(operation_id=%id, "database restore outcome requires original target review")
            }
        }
        *state.active_restore.lock().expect("recovery status lock") = None;
    });
    Ok((
        StatusCode::ACCEPTED,
        Json(json!({"operationId":id,"state":"PENDING"})),
    ))
}

pub(crate) async fn serve() -> Result<()> {
    let root = console_settings::state_dir()?;
    let _lease = files::lease(&root)?;
    let gate = maintenance::Gate::for_state(&root)?;
    let _permit = gate.enter_offline_database_recovery()?;
    let (url, key_path, installation) = console_settings::connection()?;
    let installation =
        installation.context("database recovery requires the original configured installation")?;
    crate::initial_setup::maintenance_records(&root)?;
    ensure!(
        !root.join("pending/task-data.key").try_exists()?,
        "settle the original pending task key before recovery"
    );
    let config = crate::config::Config::overrides(installation.settings.config.clone())?;
    let (origin, web_tls) = crate::tls_runtime::maintenance_web_config(&config)?;
    let source = Database::parse(url)?;
    let target = crate::config::setting("CONSOLE_DATABASE_RESTORE_URL")?
        .map(Database::parse)
        .transpose()?;
    ensure!(
        target
            .as_ref()
            .is_none_or(|db| db.public_url != source.public_url),
        "restore target must differ from the source"
    );
    let directory = root.join("database-recovery");
    files::directory(&directory)?;
    let key_path_backup = directory.join("archive.key");
    if !key_path_backup.try_exists()? {
        let mut bytes = [0u8; 32];
        SystemRandom::new()
            .fill(&mut bytes)
            .map_err(|_| anyhow::anyhow!("cannot generate backup key"))?;
        files::publish_new(&key_path_backup, &bytes)?;
    }
    let bytes = files::read_private(&key_path_backup)?;
    ensure!(bytes.len() == 32, "invalid database recovery key");
    let token = auth::random_token();
    let app = Arc::new(Recovery {
        root,
        directory,
        origin,
        token,
        backup_key: hmac::Key::new(hmac::HMAC_SHA256, &bytes),
        source,
        target,
        key_path: PathBuf::from(key_path),
        installation,
        operation: Arc::new(Mutex::new(())),
        active_restore: std::sync::Mutex::new(None),
    });
    let router = Router::new()
        .route("/", get(|| async { axum::response::Redirect::temporary("/database-recovery") }))
        .route_service("/database-recovery", ServeFile::new(format!("{}/index.html", config.web_dir)))
        .nest_service("/assets", ServeDir::new(format!("{}/assets", config.web_dir)))
        .route("/health/live", get(|| async { Json(json!({"status":"database-recovery"})) }))
        .route("/api/database-recovery/status", get(status))
        .route("/api/database-recovery/backup", post(backup))
        .route("/api/database-recovery/operations/{id}", get(read_operation).post(restore))
        .layer(SetResponseHeaderLayer::overriding(header::CACHE_CONTROL, HeaderValue::from_static("no-store")))
        .layer(SetResponseHeaderLayer::overriding(header::X_CONTENT_TYPE_OPTIONS, HeaderValue::from_static("nosniff")))
        .layer(SetResponseHeaderLayer::overriding(header::CONTENT_SECURITY_POLICY, HeaderValue::from_static(
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")))
        .with_state(app.clone());
    let listener = crate::listeners::bind(config.http_addr)?;
    let tls = axum_server::tls_rustls::RustlsConfig::from_config(web_tls);
    files::publish_replace(&app.directory.join("access.token"), app.token.as_bytes())?;
    let handle = axum_server::Handle::new();
    let mut terminate = tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())?;
    let server = axum_server::from_tcp_rustls(listener, tls)?
        .handle(handle.clone())
        .serve(router.into_make_service());
    tokio::pin!(server);
    let stopping = async {
        tokio::select! {
            interrupt = tokio::signal::ctrl_c() => interrupt,
            _ = terminate.recv() => Ok(()),
        }
    };
    tokio::select! {
        result = &mut server => result?,
        signal = stopping => {
            signal?;
            handle.graceful_shutdown(Some(Duration::from_secs(30)));
            server.await?;
            // An accepted restore also owns the operation lock after its
            // HTTP response. Keep the installation lease through its receipt.
            let _operation = app.operation.lock().await;
        }
    }
    Ok(())
}
