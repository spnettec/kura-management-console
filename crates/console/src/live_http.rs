// SPDX-License-Identifier: EPL-2.0
use super::*;
use yofc_management_protocol::{LIVE_CAPABILITY, v1::LiveQuery};

#[derive(Deserialize)]
#[serde(tag = "kind", rename_all = "camelCase", deny_unknown_fields)]
pub(super) enum Read {
    Activity,
    Exchange {
        request: yofc_management_protocol::exchange::Exchange,
    },
    Sample {
        pid: String,
        channels: Vec<String>,
    },
    Export {
        pid: String,
        page: u32,
    },
}

fn unavailable() -> ApiError {
    ApiError::new(StatusCode::SERVICE_UNAVAILABLE, "KURA_UNAVAILABLE")
}
async fn check(app: &App, headers: &HeaderMap, id: &str, exchange: bool) -> Result<Uuid, ApiError> {
    let p = auth::principal(&app.pool, headers).await?;
    require_admin(&p)?;
    auth::csrf(headers, &p, &app.origin())?;
    let row=db::query("SELECT connection_epoch,capabilities,last_seen FROM mgmt_gateways WHERE tenant_id=$1 AND id=$2 AND enabled AND online_reported AND kura_available")
        .bind(&p.tenant_id).bind(id).fetch_optional(&app.pool).await?.ok_or_else(unavailable)?;
    let caps = row.get::<Value, _>("capabilities");
    let active = row
        .get::<Option<DateTime<Utc>>, _>("last_seen")
        .is_some_and(|t| Utc::now() - t < chrono::Duration::seconds(15));
    if exchange
        && !caps.as_array().is_some_and(|v| {
            v.iter()
                .any(|x| x == yofc_management_protocol::EXCHANGE_CAPABILITY)
        })
    {
        return Err(ApiError::new(StatusCode::BAD_REQUEST, "UNSUPPORTED"));
    }
    if !active
        || ![LIVE_CAPABILITY, "kura.catalog.read.v1", "kura.workspace.v1"]
            .iter()
            .all(|c| caps.as_array().is_some_and(|v| v.iter().any(|x| x == c)))
    {
        return Err(unavailable());
    }
    row.get::<Option<Uuid>, _>("connection_epoch")
        .ok_or_else(unavailable)
}
fn query() -> LiveQuery {
    LiveQuery {
        id: Uuid::new_v4().to_string(),
        ..Default::default()
    }
}
async fn fetch(epoch: Uuid, q: LiveQuery) -> Result<Value, ApiError> {
    if q.read_parameters().is_none() {
        return Err(ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT"));
    }
    let reply = crate::live::request(epoch, q)
        .await
        .ok_or_else(unavailable)?;
    if !reply.error.is_empty() {
        return Err(match reply.error.as_str() {
            "FORBIDDEN" => ApiError::new(StatusCode::FORBIDDEN, "FORBIDDEN"),
            "RESOURCE_EXHAUSTED" => {
                ApiError::new(StatusCode::PAYLOAD_TOO_LARGE, "RESOURCE_EXHAUSTED")
            }
            "UNSUPPORTED" => ApiError::new(StatusCode::BAD_REQUEST, "UNSUPPORTED"),
            _ => unavailable(),
        });
    }
    serde_json::from_slice(&reply.json).map_err(|_| unavailable())
}
pub(super) async fn read(
    State(app): State<App>,
    headers: HeaderMap,
    path: Result<Path<String>, PathRejection>,
    body: Result<Json<Read>, JsonRejection>,
) -> Result<Response, ApiError> {
    let Path(id) = path?;
    let Json(input) = body?;
    let exchange = matches!(input, Read::Exchange { .. });
    let epoch = check(&app, &headers, &id, exchange).await?;
    let mut q = query();
    match input {
        Read::Exchange { request } => {
            q.exchange_json = serde_json::to_vec(&request)
                .map_err(|_| ApiError::new(StatusCode::BAD_REQUEST, "INVALID_ARGUMENT"))?;
        }
        Read::Sample { pid, channels } => {
            q.pid = pid;
            q.channels = channels;
        }
        Read::Export { pid, page } => {
            q.pid = pid;
            q.export_page = Some(page);
        }
        Read::Activity => {
            let permit = app
                .sse_slots
                .clone()
                .try_acquire_owned()
                .map_err(|_| unavailable())?;
            let first = fetch(epoch, q).await?;
            let stream = async_stream::stream! {
                let _permit=permit;
                let mut result=first;
                loop {
                    if check(&app,&headers,&id,false).await.ok()!=Some(epoch){break}
                    let Some(cursor)=result["cursor"].as_str() else { break };
                    let batch=&result["batch"];
                    if !batch["pulses"].is_array(){break}
                    yield Ok::<_,std::convert::Infallible>(Event::default().data(batch.to_string()));
                    tokio::time::sleep(Duration::from_millis(180)).await;
                    let Ok(next)=fetch(epoch,LiveQuery{cursor:cursor.to_owned(),..query()}).await else{break};
                    result=next;
                }
            };
            return Ok((
                [(header::CACHE_CONTROL, "no-store, no-transform")],
                Sse::new(stream),
            )
                .into_response());
        }
    }
    let value = fetch(epoch, q).await?;
    if check(&app, &headers, &id, exchange).await? != epoch {
        return Err(unavailable());
    }
    Ok(([(header::CACHE_CONTROL, "no-store")], Json(value)).into_response())
}
