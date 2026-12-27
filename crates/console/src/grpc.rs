use crate::{
    auth,
    db::{self, DbPool},
    task_crypto::TaskCipher,
    task_lifecycle::{self, apply_result, expire_tasks, reconciliation_batch},
};
use chrono::{DateTime, Duration as ChronoDuration, Utc};
use serde_json::{Value, json};
use std::{pin::Pin, sync::Arc, time::Duration};
use tokio::sync::{Semaphore, mpsc};
use tokio_stream::{Stream, wrappers::ReceiverStream};
use tonic::{Request, Response, Status, Streaming};
use uuid::Uuid;
use yofc_management_protocol::{
    ARTIFACT_CHUNK_BYTES, CONFIGURATION_UPDATE_CAPABILITY, CONFIGURATION_UPDATE_READINESS,
    PROTOCOL_MAJOR,
    v1::{agent_frame, console_frame, control_server::Control, *},
};

#[derive(Clone)]
pub struct ControlService {
    pub(crate) logs: crate::log_stream::Registry,
    pub(crate) gate: Arc<crate::maintenance::Gate>,
    pub pool: DbPool,
    // Shared with HTTP. Each DB operation holds a read guard through commit;
    // rotation takes the exclusive guard and durable DB binding lock.
    pub cipher: std::sync::Arc<tokio::sync::RwLock<TaskCipher>>,
    pub slots: Arc<Semaphore>,
    pub state_dir: std::path::PathBuf,
}
// Untrusted counters cannot break a heartbeat or turn absent data into a zero reading.
fn health_json(health: Option<HostHealth>) -> Value {
    const MAX_SAFE: u64 = (1 << 53) - 1;
    let Some(mut health) = health else { return Value::Null };
    health.cpu_basis_points = health.cpu_basis_points.filter(|n| *n <= 10_000);
    health.memory = health.memory.filter(|m| {
        (1..=MAX_SAFE).contains(&m.total_bytes) && m.available_bytes <= m.total_bytes
    });
    health.jvm = health.jvm.filter(|j| {
        j.rss_bytes <= MAX_SAFE && (j.processes > 0 || (j.rss_bytes == 0 && j.os_threads == 0))
    });
    if let Some(jvm) = &mut health.jvm {
        jvm.hotspot = jvm.hotspot.filter(|s| {
            (1..=jvm.processes).contains(&s.observed)
                && (1..=MAX_SAFE).contains(&s.heap_committed_bytes)
                && s.heap_used_bytes <= s.heap_committed_bytes
                && s.gc_collections <= MAX_SAFE
        });
    }
    json!(health)
}

struct GatewaySession {
    companions: crate::log_stream::ControlLease,
    gateway: String,
    tenant: String,
    fingerprint: String,
    epoch: Uuid,
    binding_generation: i64,
    reconcile: bool,
    configuration_update_readiness: bool,
}
fn internal(e: impl std::fmt::Display) -> Status {
    tracing::error!(error=%e,"control operation failed");
    Status::unavailable("INTERNAL")
}
pub(crate) fn transport_identity<T>(request: &Request<T>) -> Result<(Arc<Vec<rustls::pki_types::CertificateDer<'static>>>, tokio_util::sync::CancellationToken), Status> {
    if let Some(info) = request.extensions().get::<crate::tls_transport::GatewayTls>() {
        if info.epoch.is_cancelled() { return Err(Status::permission_denied("FORBIDDEN")); }
        return Ok((info.tls.peer_certs().ok_or(Status::unauthenticated("UNAUTHENTICATED"))?, info.epoch.clone()));
    }
    // Compatibility for explicit test servers using tonic's static TLS adapter.
    // The production incoming stream always supplies GatewayTls.
    #[cfg(test)]
    if let Some(certs) = request.peer_certs() {
        return Ok((certs, tokio_util::sync::CancellationToken::new()));
    }
    Err(Status::unauthenticated("UNAUTHENTICATED"))
}
// The Agent knows its local interface even through NAT. Older Agents
// supply no metadata, so distinguish their observed peer from a local IP.
fn connection_ip<T>(request: &Request<T>) -> (Option<String>, Option<String>) {
    let reported = request.metadata().get("x-yofc-gateway-ip")
        .and_then(|value| value.to_str().ok())
        .and_then(|value| value.parse::<std::net::IpAddr>().ok())
        .map(|ip| ip.to_canonical())
        .filter(|ip| !ip.is_unspecified() && !ip.is_multicast() && !ip.is_loopback()
            && *ip != std::net::IpAddr::V4(std::net::Ipv4Addr::BROADCAST));
    if let Some(ip) = reported {
        return (Some(ip.to_string()), Some("agent".into()));
    }
    let peer = request.extensions().get::<crate::tls_transport::GatewayTls>()
        .and_then(|info| info.tls.get_ref().remote_addr())
        .or_else(|| request.remote_addr());
    match peer {
        Some(addr) => (Some(addr.ip().to_canonical().to_string()), Some("peer".into())),
        None => (None, None),
    }
}

#[test]
fn gateway_ip_accepts_only_addresses_and_canonicalizes_mapped_v4() {
    let mut request = Request::new(());
    for invalid in ["", "bad", "10.0.0.1:42", "::", "224.0.0.1", "127.0.0.1", "10.0.1.1,10.0.1.2"] {
        request.metadata_mut().insert("x-yofc-gateway-ip", invalid.parse().unwrap());
        assert_eq!(connection_ip(&request), (None, None));
    }
    for (raw, expected) in [("::ffff:192.0.2.11", "192.0.2.11"), ("2001:db8::5", "2001:db8::5")] {
        request.metadata_mut().insert("x-yofc-gateway-ip", raw.parse().unwrap());
        assert_eq!(connection_ip(&request), (Some(expected.into()), Some("agent".into())));
    }
}

#[tonic::async_trait]
impl Control for ControlService {
    type ConnectStream = Pin<Box<dyn Stream<Item = Result<ConsoleFrame, Status>> + Send>>;
    type DownloadArtifactStream = Pin<Box<dyn Stream<Item = Result<ArtifactChunk, Status>> + Send>>;
    async fn connect(
        &self,
        request: Request<Streaming<AgentFrame>>,
    ) -> Result<Response<Self::ConnectStream>, Status> {
        let permit = self
            .slots
            .clone()
            .try_acquire_owned()
            .map_err(|_| Status::resource_exhausted("RESOURCE_EXHAUSTED"))?;
        let (certs, transport_epoch) = transport_identity(&request)?;
        let leaf = certs
            .first()
            .ok_or(Status::unauthenticated("UNAUTHENTICATED"))?;
        let fingerprint = auth::hash(leaf.as_ref());
        let row = db::query(
            "SELECT id,tenant_id,binding_generation FROM mgmt_gateways WHERE certificate_sha256=$1 AND enabled",
        )
        .bind(&fingerprint)
        .fetch_optional(&self.pool)
        .await
        .map_err(internal)?
        .ok_or(Status::permission_denied("FORBIDDEN"))?;
        let gateway: String = row.get("id");
        let tenant: String = row.get("tenant_id");
        let binding_generation: i64 = row.get("binding_generation");
        let (ip, ip_source) = connection_ip(&request);
        let mut input = request.into_inner();
        let frame = tokio::time::timeout(Duration::from_secs(5), input.message())
            .await
            .map_err(|_| Status::deadline_exceeded("TIMEOUT"))??
            .ok_or(Status::invalid_argument("hello required"))?;
        let Some(agent_frame::Payload::Hello(hello)) = frame.payload else {
            return Err(Status::invalid_argument("hello required"));
        };
        if hello.protocol_major != PROTOCOL_MAJOR {
            return Err(Status::failed_precondition("PROTOCOL_MISMATCH"));
        }
        if hello.gateway_id != gateway {
            return Err(Status::permission_denied("FORBIDDEN"));
        }
        // A durable binding generation must be positive and exactly match the
        // registered generation. Zero identifies a pre-handshake agent and is rejected.
        if hello.binding_generation == 0
            || hello.binding_generation > i64::MAX as u64
            || hello.binding_generation as i64 != binding_generation
        {
            return Err(Status::permission_denied("FORBIDDEN"));
        }
        let binding_generation = hello.binding_generation as i64;
        if hello.agent_version.len() > 128
            || hello.boot_id.len() > 64
            || hello.capabilities.len() > 32
            || hello.capabilities.iter().any(|s| s.len() > 128)
        {
            return Err(Status::resource_exhausted("RESOURCE_EXHAUSTED"));
        }
        let reconcile = hello.capabilities.iter().any(|s| s == "task.reconcile.v1");
        let configuration_update_readiness = hello.capabilities.iter()
            .any(|name| name == CONFIGURATION_UPDATE_READINESS);
        let mut capabilities = hello.capabilities;
        if configuration_update_readiness {
            // On negotiated streams the first heartbeat establishes current readiness.
            capabilities.retain(|name| name != CONFIGURATION_UPDATE_CAPABILITY);
        }
        let epoch = Uuid::new_v4();
        let admission = self.gate.enter().map_err(|_|Status::unavailable("MAINTENANCE"))?;
        let mut transaction = self.pool.begin().await.map_err(internal)?;
        // Old queued or running work is not leased by a newer binding generation.
        let owned = db::query(
            "UPDATE mgmt_gateways SET connection_epoch=$2,agent_version=$3,boot_id=$4,capabilities=$5,
                sequence=0,health='null',online_reported=false,connection_ip=$7,ip_source=$8
             WHERE id=$1 AND binding_generation=$6 AND enabled RETURNING id",
        )
        .bind(&gateway).bind(epoch).bind(hello.agent_version).bind(hello.boot_id)
        .bind(json!(capabilities)).bind(binding_generation).bind(ip).bind(ip_source)
        .fetch_optional(&mut transaction).await.map_err(internal)?;
        if owned.is_none() {
            return Err(Status::permission_denied("FORBIDDEN"));
        }
        task_lifecycle::on_connect(&mut transaction, &gateway, binding_generation)
            .await
            .map_err(internal)?;
        transaction.commit().await.map_err(internal)?;
        drop(admission);
        let binding_generation = hello.binding_generation as i64;
        let (tx, rx) = mpsc::channel(8);
        let pool = self.pool.clone();
        let cipher = self.cipher.clone();
        let gate = self.gate.clone();
        let log_session = self.logs.control(epoch);
        tokio::spawn(async move {
            let _permit = permit;
            let work = run_stream(
                &pool,
                &cipher,
                &gate,
                GatewaySession {
                    companions: log_session,
                    gateway,
                    tenant,
                    fingerprint,
                    epoch,
                    binding_generation,
                    reconcile,
                    configuration_update_readiness,
                },
                &mut input,
                &tx,
            );
            let result = tokio::select! {
                biased;
                _ = transport_epoch.cancelled() => Err(Status::permission_denied("FORBIDDEN")),
                result = work => result,
            };
            if let Err(error) = result {
                let _ = tx.try_send(Err(error));
            }
        });
        Ok(Response::new(Box::pin(ReceiverStream::new(rx))))
    }

    async fn check_transfer_revocation(
        &self,
        request: Request<TransferRevocationCheck>,
    ) -> Result<Response<TransferRevocationStatus>, Status> {
        // Gateway identity comes from the mTLS leaf certificate, never from the payload.
        let (certs, _transport_epoch) = transport_identity(&request)?;
        let leaf = certs
            .first()
            .ok_or(Status::unauthenticated("UNAUTHENTICATED"))?;
        let fingerprint = auth::hash(leaf.as_ref());
        let row = db::query(
            "SELECT id,tenant_id FROM mgmt_gateways WHERE certificate_sha256=$1 AND enabled",
        )
        .bind(&fingerprint)
        .fetch_optional(&self.pool)
        .await
        .map_err(internal)?
        .ok_or(Status::permission_denied("FORBIDDEN"))?;
        let gateway: String = row.get("id");
        let tenant: String = row.get("tenant_id");
        let transfer_id = Uuid::parse_str(request.get_ref().transfer_id.trim())
            .map_err(|_| Status::invalid_argument("INVALID_ARGUMENT"))?;
        let issuance = db::query(
            "SELECT i.revoked_at FROM mgmt_transfer_issuances i \
             JOIN mgmt_transfer_approvals a ON a.id=i.approval_id \
             WHERE i.transfer_id=$1 AND a.gateway_id=$2",
        )
        .bind(transfer_id)
        .bind(&gateway)
        .fetch_optional(&self.pool)
        .await
        .map_err(internal)?;
        let status = match issuance {
            Some(row) => {
                if row.get::<Option<DateTime<Utc>>, _>("revoked_at").is_some() {
                    "REVOKED"
                } else {
                    "ACTIVE"
                }
            }
            // Unknown ids stay unknown: a consumer must fail closed.
            None => return Err(Status::not_found("NOT_FOUND")),
        };
        db::audit(
            &self.pool,
            &tenant,
            &gateway,
            "transfer.revocation.check",
            &transfer_id.to_string(),
            status,
        )
        .await
        .map_err(internal)?;
        Ok(Response::new(TransferRevocationStatus {
            status: status.into(),
        }))
    }

    async fn download_artifact(
        &self,
        request: Request<ArtifactDownloadRequest>,
    ) -> Result<Response<Self::DownloadArtifactStream>, Status> {
        let (certs, transport_epoch) = transport_identity(&request)?;
        let leaf = certs
            .first()
            .ok_or(Status::unauthenticated("UNAUTHENTICATED"))?;
        let fingerprint = auth::hash(leaf.as_ref());
        let row = db::query(
            "SELECT id,tenant_id,capabilities,connection_epoch FROM mgmt_gateways WHERE certificate_sha256=$1 AND enabled",
        )
        .bind(&fingerprint)
        .fetch_optional(&self.pool)
        .await
        .map_err(internal)?
        .ok_or(Status::permission_denied("FORBIDDEN"))?;
        let gateway: String = row.get("id");
        let tenant: String = row.get("tenant_id");

        let req = request.into_inner();
        let command_id = Uuid::parse_str(&req.command_id)
            .map_err(|_| Status::invalid_argument("INVALID_ARGUMENT"))?;
        let artifact_uuid = Uuid::parse_str(&req.artifact_id)
            .map_err(|_| Status::invalid_argument("INVALID_ARGUMENT"))?;
        if artifact_uuid.to_string() != req.artifact_id {
            return Err(Status::invalid_argument("INVALID_ARGUMENT"));
        }

        let _admission = self
            .gate
            .enter()
            .map_err(|_| Status::unavailable("MAINTENANCE"))?;
        let cipher = self.cipher.read().await;
        let mut tx = self.pool.begin().await.map_err(internal)?;
        cipher.lock_storage(&mut tx).await.map_err(internal)?;
        let task_row = db::query(
            "SELECT id,tenant_id,gateway_id,operation,input,dispatch_epoch FROM mgmt_tasks \
             WHERE id=$1 AND gateway_id=$2 AND tenant_id=$3 AND operation IN (50,54) AND state='RUNNING' AND expires_at>now()",
        )
        .bind(command_id)
        .bind(&gateway)
        .bind(&tenant)
        .fetch_optional(&mut tx)
        .await
        .map_err(internal)?
        .ok_or(Status::permission_denied("FORBIDDEN"))?;
        let task_op: i32 = task_row.get("operation");
        let payload = cipher.open_row(&task_row, "input").map_err(internal)?;
        tx.commit().await.map_err(internal)?;
        drop(cipher);

        let expected_artifact = if task_op == 54 {
            let caps: Vec<String> = serde_json::from_value(row.get::<Value, _>("capabilities"))
                .unwrap_or_default();
            let upgrade: yofc_management_protocol::v1::KuraPackageUpgrade =
                serde_json::from_value(payload["kuraPackageUpgrade"].clone())
                    .map_err(|_| Status::permission_denied("FORBIDDEN"))?;
            let epoch = row.get::<Option<Uuid>, _>("connection_epoch");
            if epoch.is_none() || task_row.get::<Option<Uuid>, _>("dispatch_epoch") != epoch
                || !upgrade.valid() || !upgrade.requires_signature() || !upgrade.supported_by(&caps)
            {
                return Err(Status::permission_denied("FORBIDDEN"));
            }
            payload["kuraPackageUpgrade"]["artifactId"].as_str()
        } else {
            payload["kuraDeploymentInstallUpload"]["artifactId"].as_str()
        };
        if expected_artifact != Some(req.artifact_id.as_str()) {
            return Err(Status::permission_denied("FORBIDDEN"));
        }

        let mut file = if task_op == 54 {
            crate::deployment_artifacts::open_deb(&self.state_dir, &req.artifact_id).await
        } else {
            crate::deployment_artifacts::open(&self.state_dir, &req.artifact_id).await
        }
        .map_err(|_| Status::not_found("NOT_FOUND"))?;
        let (stream_tx, stream_rx) = mpsc::channel(4);
        tokio::spawn(async move {
            use tokio::io::AsyncReadExt;
            let mut buf = vec![0u8; ARTIFACT_CHUNK_BYTES];
            let mut offset: u64 = 0;
            loop {
                if transport_epoch.is_cancelled() {
                    let _ = stream_tx
                        .send(Err(Status::permission_denied("FORBIDDEN")))
                        .await;
                    return;
                }
                match file.read(&mut buf).await {
                    Ok(0) => {
                        let _ = stream_tx
                            .send(Ok(ArtifactChunk {
                                offset,
                                data: Vec::new(),
                                eof: true,
                            }))
                            .await;
                        return;
                    }
                    Ok(n) => {
                        let chunk = ArtifactChunk {
                            offset,
                            data: buf[..n].to_vec(),
                            eof: false,
                        };
                        offset += n as u64;
                        if stream_tx.send(Ok(chunk)).await.is_err() {
                            return;
                        }
                    }
                    Err(err) => {
                        let _ = stream_tx.send(Err(internal(err))).await;
                        return;
                    }
                }
            }
        });
        Ok(Response::new(Box::pin(ReceiverStream::new(stream_rx))))
    }
}
fn gateway_supports_operation(
    capabilities: &[String],
    operation: i32,
    dispatch_epoch: Option<Uuid>,
    current_epoch: Uuid,
) -> bool {
    let has = |cap: &str| capabilities.iter().any(|c| c == cap);
    if (matches!(operation, 24..=29 | 54)
        || matches!(operation, 31..=33)
        || matches!(operation, 34..=37))
        && dispatch_epoch != Some(current_epoch)
    {
        return false;
    }
    match operation {
        12 => has("kura.configuration.update"),
        13 | 14 => has("kura.snapshot.write"),
        15..=19 => has("ordinary.boot.v1"),
        20..=22 => has("recovery.ordinary.v1"),
        29 => has("recovery.ordinary.cancel.v1") && has("recovery.ordinary.v1"),
        23 => has("system.control.v1"),
        24 | 25 => has("system.control.v1") && has("service.restart.v1"),
        26 | 27 => has("system.control.v1") && has("system.reboot.v1"),
        28 => has("system.control.v1"),
        30..=33 => has("firewall.remote.v1"),
        34..=37 => has("nm.remote.v1"),
        38 | 39 | 44 | 45 | 46 | 48 => has("firewall.imported.original.v1"),
        40 | 41 | 42 | 43 | 47 => {
            dispatch_epoch == Some(current_epoch)
                && has("firewall.imported.original.v1")
                && has("firewall.imported.write.v1")
        }
        49 => has("kura.catalog.read.v1"),
        50..=52 => has("kura.deployment.write.v1"),
        53 => has("kura.admin.write.v1"),
        54 => has("system.package.upgrade.v1"),
        _ => true,
    }
}

async fn run_stream(
    pool: &DbPool,
    ciphers: &Arc<tokio::sync::RwLock<TaskCipher>>,
    gate: &crate::maintenance::Gate,
    session: GatewaySession,
    input: &mut Streaming<AgentFrame>,
    tx: &mpsc::Sender<Result<ConsoleFrame, Status>>,
) -> Result<(), Status> {
    let gateway = session.gateway.as_str();
    let tenant = session.tenant.as_str();
    let fingerprint = session.fingerprint.as_str();
    let epoch = session.epoch;
    let binding_generation = session.binding_generation;
    let reconcile = session.reconcile;
    tx.send(Ok(ConsoleFrame {
        payload: Some(console_frame::Payload::Welcome(Welcome {
            connection_epoch: epoch.to_string(),
            heartbeat_seconds: 5,
        })),
    }))
    .await
    .map_err(|_| Status::cancelled("disconnected"))?;
    let mut tick = tokio::time::interval(Duration::from_secs(1));
    let _live = crate::live::connect(epoch, tx.clone());
    let mut last_heartbeat = tokio::time::Instant::now();
    loop {
        tokio::select! {
            _=tx.closed()=>return Ok(()),
            frame=input.message()=>{
                let Some(frame)=frame? else{return Ok(())};
                let _admission=gate.wait_enter().await.map_err(|_|Status::unavailable("MAINTENANCE"))?;
                // Every message checks current certificate assignment, disablement and connection ownership.
                let current:bool=db::query_scalar("SELECT EXISTS(SELECT 1 FROM mgmt_gateways WHERE id=$1 AND enabled AND connection_epoch=$2 AND certificate_sha256=$3 AND binding_generation=$4)").bind(gateway).bind(epoch).bind(fingerprint).bind(binding_generation).fetch_one(pool).await.map_err(internal)?;
                if !current{return Err(Status::permission_denied("FORBIDDEN"));}
                match frame.payload {
                    Some(agent_frame::Payload::Heartbeat(h))=>{
                        if h.sequence>i64::MAX as u64 || h.uptime_seconds>i64::MAX as u64{return Err(Status::invalid_argument("INVALID_ARGUMENT"));}
                        let mut transaction=pool.begin().await.map_err(internal)?;
                        let existing = db::query(
                            "SELECT capabilities FROM mgmt_gateways WHERE id=$1 AND connection_epoch=$2 AND sequence<$3 AND enabled AND certificate_sha256=$4 AND binding_generation=$5 FOR UPDATE",
                        )
                        .bind(gateway)
                        .bind(epoch)
                        .bind(h.sequence as i64)
                        .bind(fingerprint)
                        .bind(binding_generation)
                        .fetch_optional(&mut transaction)
                        .await
                        .map_err(internal)?;
                        let Some(existing) = existing else {
                            return Err(Status::invalid_argument("CONFLICT"));
                        };
                        let mut caps: Vec<String> = serde_json::from_value(existing.get::<Value, _>("capabilities")).unwrap_or_default();
                        if let Some(ready) = session.configuration_update_readiness.then_some(h.kura_available && h.configuration_update_ready == Some(true)) {
                            if ready {
                                if !caps.iter().any(|c| c == CONFIGURATION_UPDATE_CAPABILITY) {
                                    caps.push(CONFIGURATION_UPDATE_CAPABILITY.to_owned());
                                }
                            } else {
                                caps.retain(|c| c != CONFIGURATION_UPDATE_CAPABILITY);
                            }
                        }
                        let updated = db::query(
                            "UPDATE mgmt_gateways SET last_seen=now(), kura_available=$3, uptime_seconds=$4,
                                sequence=$5, revision=revision+1, online_reported=true, capabilities=$6, health=$9
                             WHERE id=$1 AND connection_epoch=$2 AND sequence<$5
                               AND enabled AND certificate_sha256=$7 AND binding_generation=$8
                             RETURNING revision")
                            .bind(gateway).bind(epoch).bind(h.kura_available).bind(h.uptime_seconds as i64)
                            .bind(h.sequence as i64).bind(json!(caps))
                            .bind(fingerprint).bind(binding_generation)
                            .bind(session.companions.with_bridge(health_json(h.health), h.kura_available))
                            .fetch_optional(&mut transaction).await.map_err(internal)?;
                        let Some(updated)=updated else{return Err(Status::invalid_argument("CONFLICT"))};
                        last_heartbeat=tokio::time::Instant::now();
                        db::event(&mut transaction,tenant,"gateway",gateway,updated.get("revision"),json!({"online":true,"kuraAvailable":h.kura_available,"connected":h.sequence==1})).await.map_err(internal)?;
                        transaction.commit().await.map_err(internal)?;
                    }
                    Some(agent_frame::Payload::AgentUpgradeReport(r))=>{
                        crate::http::agent_upgrade::report(pool,tenant,gateway,epoch,binding_generation,r).await.map_err(internal)?;
                    }
                    Some(agent_frame::Payload::Live(r))=>crate::live::deliver(epoch,r),
                    Some(agent_frame::Payload::Result(r))=>{
                        let cipher = ciphers.read().await;
                        apply_result(pool,&cipher,gateway,tenant,epoch,r).await?;
                    }
                    _=>return Err(Status::invalid_argument("INVALID_ARGUMENT")),
                }
            }
            _=tick.tick()=>{
                let _admission=match gate.enter(){
                    Ok(permit)=>permit,
                    Err(error) if matches!(error.downcast_ref::<crate::maintenance::Blocked>(),Some(crate::maintenance::Blocked::Busy))=>continue,
                    Err(_)=>return Err(Status::unavailable("MAINTENANCE")),
                };
                if last_heartbeat.elapsed()>Duration::from_secs(15){return Err(Status::deadline_exceeded("TIMEOUT"));}
                let current:bool=db::query_scalar("SELECT EXISTS(SELECT 1 FROM mgmt_gateways WHERE id=$1 AND enabled AND connection_epoch=$2 AND certificate_sha256=$3)").bind(gateway).bind(epoch).bind(fingerprint).fetch_one(pool).await.map_err(internal)?;
                if !current{return Err(Status::permission_denied("FORBIDDEN"));}
                // Only reads may be leased again. Uncertain writes use receipt queries.
                let cipher = ciphers.read().await;
                let mut transaction=pool.begin().await.map_err(internal)?;
                cipher.lock_storage(&mut transaction).await.map_err(internal)?;
                // Serialize task admission against reconnect/disablement before
                // locking tasks, using the same gateway -> task lock order as receipts.
                let owned=db::query("SELECT id,capabilities,agent_upgrade FROM mgmt_gateways WHERE id=$1 AND enabled AND connection_epoch=$2 AND binding_generation=$3 FOR UPDATE")
                    .bind(gateway).bind(epoch).bind(binding_generation).fetch_optional(&mut transaction).await.map_err(internal)?;
                let Some(owned) = owned else {return Err(Status::permission_denied("FORBIDDEN"));};
                if let Some(upgrade)=crate::http::agent_upgrade::dispatch(&mut transaction,tenant,gateway,epoch,binding_generation,owned.get("agent_upgrade")).await.map_err(internal)? {
                    transaction.commit().await.map_err(internal)?;
                    tx.try_send(Ok(ConsoleFrame{payload:Some(console_frame::Payload::AgentUpgrade(upgrade))})).map_err(|_|Status::resource_exhausted("RESOURCE_EXHAUSTED"))?;
                    continue;
                }
                let gw_caps: Vec<String> = serde_json::from_value(owned.get::<Value, _>("capabilities")).unwrap_or_default();
                let running_count: i64 = db::query_scalar(
                    "SELECT count(*) FROM mgmt_tasks WHERE gateway_id=$1 AND state='RUNNING' AND lease_until>now() AND dispatch_epoch=$2",
                )
                .bind(gateway)
                .bind(epoch)
                .fetch_one(&mut transaction)
                .await
                .map_err(internal)?;
                let row = if running_count < 2 {
                    let candidates = db::query(
                        "SELECT id,operation,dispatch_epoch FROM mgmt_tasks \
                         WHERE gateway_id=$1 AND binding_generation=$2 \
                           AND (state='QUEUED' OR (state='RUNNING' AND operation IN (1,2,3,4,8,9,11,15,20,23,30,34,38,39,45,46,48,49))) \
                           AND expires_at>now() AND (lease_until IS NULL OR lease_until<now()) \
                         ORDER BY created_at LIMIT 32 FOR UPDATE SKIP LOCKED",
                    )
                    .bind(gateway)
                    .bind(binding_generation)
                    .fetch_all(&mut transaction)
                    .await
                    .map_err(internal)?;
                    let picked = candidates.into_iter().find(|c| {
                        let op: i32 = c.get("operation");
                        let dep: Option<Uuid> = c.get("dispatch_epoch");
                        gateway_supports_operation(&gw_caps, op, dep, epoch)
                    });
                    if let Some(candidate) = picked {
                        let task_id: Uuid = candidate.get("id");
                        let op: i32 = candidate.get("operation");
                        let lease_secs = match op {
                            54 => 300,
                            50 => 120,
                            _ => 10,
                        };
                        let lease_until = Utc::now() + ChronoDuration::seconds(lease_secs);
                        db::query(
                            "UPDATE mgmt_tasks SET state='RUNNING',lease_until=$2,dispatch_epoch=$3 WHERE id=$1 RETURNING id,tenant_id,gateway_id,operation,expires_at,idempotency_key,input",
                        )
                        .bind(task_id)
                        .bind(lease_until)
                        .bind(epoch)
                        .fetch_optional(&mut transaction)
                        .await
                        .map_err(internal)?
                    } else {
                        None
                    }
                } else {
                    None
                };
                let payload = row.as_ref().map(|r| cipher.open_row(r,"input")).transpose().map_err(internal)?;
                if let Some(ref r)=row {
                    db::event(&mut transaction,tenant,"task",&r.get::<Uuid,_>("id").to_string(),0,json!({"state":"RUNNING"})).await.map_err(internal)?;
                }
                transaction.commit().await.map_err(internal)?;
                if let (Some(r),Some(payload))=(row,payload) {
                    let command=ReadCommand{kura_package_upgrade:payload.get("kuraPackageUpgrade").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_admin_action:payload.get("kuraAdminAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_catalog_read:payload.get("kuraCatalogRead").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_deployment_install_upload:payload.get("kuraDeploymentInstallUpload").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_deployment_install_url:payload.get("kuraDeploymentInstallUrl").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_deployment_uninstall:payload.get("kuraDeploymentUninstall").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,imported_firewall:payload.get("importedFirewall").filter(|v|!v.is_null()).map(|v|serde_json::from_value::<yofc_management_protocol::imported::Envelope>(v.clone()).and_then(|v|v.to_wire().map_err(serde::de::Error::custom))).transpose().map_err(internal)?,firewall_change:payload.get("firewallChange").filter(|v|!v.is_null()).map(crate::firewall_tasks::wire_change).transpose().map_err(internal)?,firewall_action:payload.get("firewallAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,nm_change:payload.get("nmChange").filter(|v|!v.is_null()).map(crate::nm_tasks::wire_change).transpose().map_err(internal)?,nm_action:payload.get("nmAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,system_control_action:payload.get("systemControlAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,ordinary_handoff_action:payload.get("ordinaryHandoffAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,ordinary_boot_action:payload.get("ordinaryBootAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_snapshot_rollback:payload.get("kuraSnapshotRollback").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_snapshot_save:payload.get("kuraSnapshotSave").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_configuration_update:payload.get("kuraConfigurationUpdate").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,kura_configuration:payload.get("kuraConfiguration").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,network_takeover:payload.get("networkTakeover").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,network_change:payload.get("networkChange").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,network_action:payload.get("networkAction").filter(|v|!v.is_null()).map(|v|serde_json::from_value(v.clone())).transpose().map_err(internal)?,command_id:r.get::<Uuid,_>("id").to_string(),operation:r.get("operation"),expires_at_unix_ms:r.get::<DateTime<Utc>,_>("expires_at").timestamp_millis(),idempotency_key:r.get("idempotency_key")};
                    tx.try_send(Ok(ConsoleFrame{payload:Some(console_frame::Payload::Command(command))})).map_err(|_|Status::resource_exhausted("RESOURCE_EXHAUSTED"))?;
                }
                if reconcile {
                    let ids=reconciliation_batch(pool,gateway,epoch,binding_generation).await.map_err(internal)?;
                    if !ids.is_empty() {
                        tx.try_send(Ok(ConsoleFrame{payload:Some(console_frame::Payload::TaskQuery(TaskQuery{command_ids:ids}))})).map_err(|_|Status::resource_exhausted("RESOURCE_EXHAUSTED"))?;
                    }
                }
            }
        }
    }
}
pub async fn maintenance(
    pool: DbPool,
    gate: Arc<crate::maintenance::Gate>,
    state_dir: std::path::PathBuf,
) {
    let mut tick = tokio::time::interval(Duration::from_secs(5));
    loop {
        tick.tick().await;
        crate::deployment_artifacts::prune(&state_dir, Duration::from_secs(3600));
        let Ok(_admission)=gate.enter() else{continue};
        let result: anyhow::Result<()>=async {
            let mut transaction=pool.begin().await?;
            let cutoff = Utc::now() - ChronoDuration::seconds(15);
            let rows=db::query("UPDATE mgmt_gateways SET online_reported=false,revision=revision+1 WHERE online_reported AND (NOT enabled OR last_seen<$1) RETURNING id,tenant_id,revision").bind(cutoff).fetch_all(&mut transaction).await?;
            for r in rows{db::event(&mut transaction,&r.get::<String,_>("tenant_id"),"gateway",&r.get::<String,_>("id"),r.get("revision"),json!({"online":false})).await?;}
            expire_tasks(&mut transaction).await?;
            transaction.commit().await?;
            db::query("DELETE FROM mgmt_events WHERE id<(SELECT coalesce(max(id),0)-10000 FROM mgmt_events)").execute(&pool).await?;
            db::query("DELETE FROM mgmt_sessions WHERE expires_at<now()").execute(&pool).await?;
            Ok(())
        }.await;
        if let Err(e) = result {
            tracing::error!(error=%e,"maintenance failed");
        }
    }
}

#[cfg(test)]
mod health_tests {
    use super::*;

    #[test]
    fn bad_counters_are_individually_unavailable() {
        assert_eq!(health_json(None), Value::Null);
        let raw = HostHealth {
            cpu_basis_points: Some(10001),
            memory: Some(MemoryUsage { total_bytes: 2, available_bytes: 3 }),
            jvm: Some(JvmUsage {
                processes: 1, rss_bytes: 42, os_threads: 2,
                hotspot: Some(HotspotUsage { observed: 2, heap_used_bytes: 16, heap_committed_bytes: 8, ..Default::default() }),
            }),
        };
        let safe = health_json(Some(raw));
        assert!(safe["cpuBasisPoints"].is_null() && safe["memory"].is_null());
        assert!(safe["jvm"]["hotspot"].is_null());
        assert_eq!(safe["jvm"]["rssBytes"], 42);
    }

    #[test]
    fn software_operations_are_never_leased_on_another_connection() {
        let caps = vec![yofc_management_protocol::SYSTEM_PACKAGE_UPGRADE_CAPABILITY.into()];
        let current = Uuid::new_v4();
        assert!(gateway_supports_operation(&caps, 54, Some(current), current));
        assert!(!gateway_supports_operation(&caps, 54, Some(Uuid::new_v4()), current));
        assert!(!gateway_supports_operation(&caps, 54, None, current));
    }
}
