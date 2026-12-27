// SPDX-License-Identifier: EPL-2.0
//! Only short-lived reads travel here. A reply can satisfy one outstanding
//! request on its original authenticated connection, never another epoch.
use std::{
    collections::HashMap,
    sync::{LazyLock, Mutex},
    time::Duration,
};
use tokio::sync::{mpsc, oneshot};
use uuid::Uuid;
use yofc_management_protocol::v1::{ConsoleFrame, LiveQuery, LiveReply, console_frame};

type Sender = mpsc::Sender<Result<ConsoleFrame, tonic::Status>>;
struct Session {
    tx: Sender,
    pending: HashMap<String, oneshot::Sender<LiveReply>>,
}
static SESSIONS: LazyLock<Mutex<HashMap<Uuid, Session>>> = LazyLock::new(Default::default);
pub struct Lease(Uuid);
impl Drop for Lease {
    fn drop(&mut self) {
        SESSIONS.lock().unwrap().remove(&self.0);
    }
}
pub fn connect(epoch: Uuid, tx: Sender) -> Lease {
    SESSIONS.lock().unwrap().insert(
        epoch,
        Session {
            tx,
            pending: HashMap::new(),
        },
    );
    Lease(epoch)
}
pub fn deliver(epoch: Uuid, reply: LiveReply) {
    if let Some(sender) = SESSIONS
        .lock()
        .unwrap()
        .get_mut(&epoch)
        .and_then(|s| s.pending.remove(&reply.id))
    {
        let _ = sender.send(reply);
    }
}
struct Pending(Uuid, String);
impl Drop for Pending {
    fn drop(&mut self) {
        if let Some(session) = SESSIONS.lock().unwrap().get_mut(&self.0) {
            session.pending.remove(&self.1);
        }
    }
}
pub async fn request(epoch: Uuid, q: LiveQuery) -> Option<LiveReply> {
    q.read_parameters()?;
    let seconds = if q.exchange_json.is_empty() { 7 } else { 95 };
    let (tx, rx) = oneshot::channel();
    let _guard = Pending(epoch, q.id.clone());
    {
        let mut sessions = SESSIONS.lock().unwrap();
        let s = sessions.get_mut(&epoch)?;
        if s.pending.len() >= 4 {
            return None;
        }
        s.pending.insert(q.id.clone(), tx);
        s.tx.try_send(Ok(ConsoleFrame {
            payload: Some(console_frame::Payload::Live(q)),
        }))
        .ok()?;
    }
    tokio::time::timeout(Duration::from_secs(seconds), rx)
        .await
        .ok()?
        .ok()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[tokio::test]
    async fn binds_response_to_connection_and_releases_on_disconnect() {
        let (tx, mut rx) = mpsc::channel(1);
        let epoch = Uuid::new_v4();
        let lease = connect(epoch, tx);
        let id = Uuid::new_v4().to_string();
        let read = tokio::spawn(request(
            epoch,
            LiveQuery {
                id: id.clone(),
                ..Default::default()
            },
        ));
        rx.recv().await.unwrap().unwrap();
        deliver(
            Uuid::new_v4(),
            LiveReply {
                id,
                ..Default::default()
            },
        );
        drop(lease);
        assert!(read.await.unwrap().is_none());
    }

    #[tokio::test]
    async fn cancellation_frees_a_slot_and_late_reply_cannot_satisfy_next_read() {
        let (tx, mut rx) = mpsc::channel(4);
        let epoch = Uuid::new_v4();
        let _lease = connect(epoch, tx);
        let make = || LiveQuery {
            id: Uuid::new_v4().to_string(),
            ..Default::default()
        };
        let mut reads = Vec::new();
        for _ in 0..4 {
            let q = make();
            reads.push((q.id.clone(), tokio::spawn(request(epoch, q))));
            rx.recv().await.unwrap().unwrap();
        }
        assert!(request(epoch, make()).await.is_none());
        let (old, task) = reads.pop().unwrap();
        task.abort();
        assert!(task.await.unwrap_err().is_cancelled());
        let next = make();
        let id = next.id.clone();
        let pending = tokio::spawn(request(epoch, next));
        rx.recv().await.unwrap().unwrap();
        deliver(
            epoch,
            LiveReply {
                id: old,
                ..Default::default()
            },
        );
        deliver(
            epoch,
            LiveReply {
                id: id.clone(),
                ..Default::default()
            },
        );
        assert_eq!(pending.await.unwrap().unwrap().id, id);
        for (_, read) in reads {
            read.abort();
        }
    }
}
