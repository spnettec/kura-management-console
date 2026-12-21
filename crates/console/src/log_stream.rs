//! Agent companion channels. Only a live Control epoch can own a reader. No DB
//! payloads, queued tasks, replays or fallback to a previous binding.
use crate::{
    auth, db,
    grpc::{ControlService, transport_identity},
};
use std::{
    collections::HashMap,
    sync::{Arc, Mutex},
    time::Duration,
};
use tokio::sync::{mpsc, oneshot};
use tokio_stream::wrappers::ReceiverStream;
use tonic::{Request, Response, Status, Streaming};
use uuid::Uuid;
use yofc_management_protocol::v1::{
    BridgeAck, BridgeObservation, LogQuery, LogReply, LogSource,
    bridge_monitor_server::BridgeMonitor, gateway_logs_server::GatewayLogs,
};

type Read = (LogSource, String, oneshot::Sender<LogReply>);
#[derive(Clone, Default)]
pub(crate) struct Registry(Arc<Mutex<HashMap<Uuid, Companions>>>);

#[derive(Default)]
struct Companions {
    reader: Option<mpsc::Sender<Read>>,
    bridge: Option<(std::time::Instant, &'static str)>,
}
pub(crate) struct ControlLease(Registry, Uuid);
impl Drop for ControlLease {
    fn drop(&mut self) {
        self.0.0.lock().unwrap().remove(&self.1);
    }
}
#[derive(Debug, PartialEq)]
pub(crate) enum Failure {
    Missing,
    Busy,
    Expired,
    Unavailable,
}
impl Registry {
    pub(crate) fn control(&self, epoch: Uuid) -> ControlLease {
        self.0.lock().unwrap().insert(epoch, Companions::default());
        ControlLease(self.clone(), epoch)
    }
    fn attach(&self, epoch: Uuid) -> Result<mpsc::Receiver<Read>, Status> {
        let mut map = self.0.lock().unwrap();
        let slot = map
            .get_mut(&epoch)
            .ok_or_else(|| Status::unavailable("OFFLINE"))?;
        if slot.reader.as_ref().is_some_and(|tx| !tx.is_closed()) {
            return Err(Status::already_exists("CONFLICT"));
        }
        let (tx, rx) = mpsc::channel(1);
        slot.reader = Some(tx);
        Ok(rx)
    }
    pub(crate) async fn read(
        &self,
        epoch: Uuid,
        source: LogSource,
        cursor: String,
    ) -> Result<LogReply, Failure> {
        let (tx, rx) = oneshot::channel();
        self.0
            .lock()
            .unwrap()
            .get(&epoch)
            .and_then(|slot| slot.reader.as_ref())
            .ok_or(Failure::Missing)?
            .try_send((source, cursor, tx))
            .map_err(|e| {
                if matches!(e, mpsc::error::TrySendError::Full(_)) {
                    Failure::Busy
                } else {
                    Failure::Missing
                }
            })?;
        let reply = tokio::time::timeout(Duration::from_secs(7), rx)
            .await
            .map_err(|_| Failure::Unavailable)?
            .map_err(|_| Failure::Unavailable)?;
        if reply.cursor_expired {
            Err(Failure::Expired)
        } else if reply.unavailable {
            Err(Failure::Unavailable)
        } else {
            Ok(reply)
        }
    }
}

impl ControlLease {
    // The sidecar can explain a missing bridge, never grant a capability or
    // override the actual registration reported on the control session.
    pub(crate) fn with_bridge(
        &self,
        mut health: serde_json::Value,
        connected: bool,
    ) -> serde_json::Value {
        let observed = self
            .0
            .0
            .lock()
            .unwrap()
            .get(&self.1)
            .and_then(|slot| slot.bridge);
        if !connected && health.is_object() {
            if let Some((_, status)) =
                observed.filter(|(at, _)| at.elapsed() < Duration::from_secs(20))
            {
                health["bridgeStatus"] = status.into();
            }
        }
        health
    }
}
impl Registry {
    fn report(&self, epoch: Uuid, installed: bool, authorized: bool) -> Result<(), Status> {
        let status = match (installed, authorized) {
            (false, false) => "NOT_INSTALLED",
            (true, false) => "UNAUTHORIZED",
            (true, true) => "DISCONNECTED",
            _ => return Err(Status::invalid_argument("INVALID_ARGUMENT")),
        };
        let mut map = self.0.lock().unwrap();
        let slot = map.get_mut(&epoch).ok_or(Status::unavailable("OFFLINE"))?;
        slot.bridge = Some((std::time::Instant::now(), status));
        Ok(())
    }
}
#[tonic::async_trait]
impl BridgeMonitor for ControlService {
    async fn report(
        &self,
        request: Request<BridgeObservation>,
    ) -> Result<Response<BridgeAck>, Status> {
        let (certs, revoked) = transport_identity(&request)?;
        let cert = auth::hash(
            certs
                .first()
                .ok_or(Status::unauthenticated("UNAUTHENTICATED"))?
                .as_ref(),
        );
        let data = request.into_inner();
        let generation = i64::try_from(data.binding_generation)
            .map_err(|_| Status::invalid_argument("INVALID_ARGUMENT"))?;
        if generation < 1 || data.gateway_id.len() > 128 {
            return Err(Status::invalid_argument("INVALID_ARGUMENT"));
        }
        let _permit = self
            .gate
            .enter()
            .map_err(|_| Status::unavailable("MAINTENANCE"))?;
        let row=db::query("SELECT connection_epoch FROM mgmt_gateways WHERE enabled AND certificate_sha256=$1 AND id=$2 AND binding_generation=$3")
            .bind(&cert).bind(&data.gateway_id).bind(generation).fetch_optional(&self.pool).await
            .map_err(|_|Status::unavailable("INTERNAL"))?.ok_or(Status::permission_denied("FORBIDDEN"))?;
        if revoked.is_cancelled() {
            return Err(Status::permission_denied("FORBIDDEN"));
        }
        let epoch = row
            .get::<Option<Uuid>, _>("connection_epoch")
            .ok_or(Status::unavailable("OFFLINE"))?;
        self.logs.report(epoch, data.installed, data.authorized)?;
        Ok(Response::new(BridgeAck {}))
    }
}

#[tonic::async_trait]
impl GatewayLogs for ControlService {
    type WatchStream = ReceiverStream<Result<LogQuery, Status>>;
    async fn watch(
        &self,
        request: Request<Streaming<LogReply>>,
    ) -> Result<Response<Self::WatchStream>, Status> {
        let (certs, revoked) = transport_identity(&request)?;
        let cert = auth::hash(
            certs
                .first()
                .ok_or(Status::unauthenticated("UNAUTHENTICATED"))?
                .as_ref(),
        );
        let mut input = request.into_inner();
        let hello = tokio::time::timeout(Duration::from_secs(5), input.message())
            .await
            .map_err(|_| Status::deadline_exceeded("TIMEOUT"))??
            .ok_or(Status::invalid_argument("INVALID_ARGUMENT"))?;
        let Ok(generation) = i64::try_from(hello.binding_generation) else {
            return Err(Status::invalid_argument("INVALID_ARGUMENT"));
        };
        if generation < 1
            || hello.gateway_id.len() > 128
            || !hello.id.is_empty()
            || !hello.lines.is_empty()
            || hello.unavailable
            || hello.truncated
            || hello.cursor_expired
            || !hello.next_cursor.is_empty()
        {
            return Err(Status::invalid_argument("INVALID_ARGUMENT"));
        }
        let _permit = self
            .gate
            .enter()
            .map_err(|_| Status::unavailable("MAINTENANCE"))?;
        let row=db::query("SELECT connection_epoch FROM mgmt_gateways WHERE enabled AND certificate_sha256=$1 AND id=$2 AND binding_generation=$3")
            .bind(&cert).bind(&hello.gateway_id).bind(generation).fetch_optional(&self.pool).await
            .map_err(|_|Status::unavailable("INTERNAL"))?.ok_or(Status::permission_denied("FORBIDDEN"))?;
        let epoch = row
            .get::<Option<Uuid>, _>("connection_epoch")
            .ok_or(Status::unavailable("OFFLINE"))?;
        let mut reads = self.logs.attach(epoch)?;
        let (tx, rx) = mpsc::channel(1);
        tokio::spawn(async move {
            let serve = async {
                loop {
                    let Some((source, cursor, reply)) = tokio::select! (
                        r=reads.recv()=>r,
                        _=input.message()=>break,
                    ) else {
                        break;
                    };
                    if reply.is_closed() {
                        continue;
                    }
                    let id = Uuid::new_v4().to_string();
                    if tx
                        .try_send(Ok(LogQuery {
                            id: id.clone(),
                            source: source as i32,
                            cursor: cursor.clone(),
                        }))
                        .is_err()
                    {
                        break;
                    }
                    let Ok(Ok(Some(data))) =
                        tokio::time::timeout(Duration::from_secs(6), input.message()).await
                    else {
                        break;
                    };
                    if data.id != id
                        || !data.gateway_id.is_empty()
                        || data.binding_generation != 0
                        || data.next_cursor.len() > 512
                        || (!data.next_cursor.is_empty()
                            && (data.next_cursor == cursor || data.lines.is_empty()))
                        || data.lines.len() > 100
                        || data.lines.iter().any(|line| line.len() > 8192)
                    {
                        break;
                    }
                    let _ = reply.send(data);
                }
            };
            tokio::select! {biased; _=revoked.cancelled()=>(), _=tx.closed()=>(), _=serve=>() }
        });
        Ok(Response::new(ReceiverStream::new(rx)))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn observations_expire_and_cannot_establish_a_bridge() {
        let registry = Registry::default();
        let id = Uuid::new_v4();
        assert!(registry.report(id, true, true).is_err());
        let session = registry.control(id);
        let status = |connected| session.with_bridge(serde_json::json!({}), connected);
        assert!(registry.report(id, false, true).is_err());
        for (installed, authorized, name) in [
            (false, false, "NOT_INSTALLED"),
            (true, false, "UNAUTHORIZED"),
            (true, true, "DISCONNECTED"),
        ] {
            registry.report(id, installed, authorized).unwrap();
            assert_eq!(status(false)["bridgeStatus"], name);
            assert!(status(true).get("bridgeStatus").is_none());
        }
        registry
            .0
            .lock()
            .unwrap()
            .get_mut(&id)
            .unwrap()
            .bridge
            .as_mut()
            .unwrap()
            .0 -= Duration::from_secs(21);
        assert!(status(false).get("bridgeStatus").is_none());
        drop(session);
        assert!(registry.report(id, true, true).is_err());
    }
    #[tokio::test]
    async fn isolated_and_never_replayed() {
        let registry = Registry::default();
        let id = Uuid::new_v4();
        assert!(registry.attach(id).is_err());
        let session = registry.control(id);
        let mut reader = registry.attach(id).unwrap();
        assert!(registry.attach(id).is_err());
        let read = registry.read(id, LogSource::AgentJournal, String::new());
        let respond = async {
            let (source, cursor, send) = reader.recv().await.unwrap();
            assert_eq!(source, LogSource::AgentJournal);
            assert!(cursor.is_empty());
            send.send(LogReply {
                lines: vec!["line".into()],
                ..Default::default()
            })
            .unwrap();
        };
        let (result, _) = tokio::join!(read, respond);
        assert_eq!(result.unwrap().lines, ["line"]);
        drop(session);
        assert!(reader.recv().await.is_none());
        assert_eq!(
            registry
                .read(id, LogSource::AgentJournal, String::new())
                .await
                .unwrap_err(),
            Failure::Missing
        );
    }
}
