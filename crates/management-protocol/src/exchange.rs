// SPDX-License-Identifier: EPL-2.0
//! Only file staging and inspection are possible on the transient connection.
//! Applying a preview always requires a separate, durable admin command.
use super::{canonical_uuid, valid_pid};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize)]
#[serde(tag = "action", rename_all = "camelCase", deny_unknown_fields)]
pub enum Exchange {
    Snapshots {},
    Selection {
        snapshot: String,
    },
    Download {
        scope: String,
        format: String,
        #[serde(default)]
        snapshot: String,
        #[serde(default)]
        pids: Vec<String>,
        #[serde(default)]
        pid: String,
    },
    Fetch {
        token: String,
        offset: u32,
    },
    Begin {
        size: u32,
    },
    Append {
        token: String,
        offset: u32,
        data: String,
    },
    Preview {
        token: String,
        scope: String,
        format: String,
        #[serde(default)]
        pid: String,
        #[serde(default)]
        selection: String,
        #[serde(default)]
        inspect: bool,
        #[serde(default)]
        replace: bool,
        #[serde(default)]
        empty: bool,
    },
    Receipt {
        id: String,
    },
}

pub fn operation(id: &str) -> bool {
    id.strip_prefix("op-").is_some_and(canonical_uuid)
}
fn shape(scope: &str, format: &str, pid: &str) -> bool {
    match scope {
        "device" | "wires" => matches!(format, "xml" | "json") && pid.is_empty(),
        "channels" => format == "csv" && valid_pid(pid),
        _ => false,
    }
}
impl Exchange {
    pub fn valid(&self) -> bool {
        use Exchange::*;
        let snapshot_id = |s: &str| {
            !s.is_empty() && s.bytes().all(|v| v.is_ascii_digit()) && s.parse::<i64>().is_ok()
        };
        match self {
            Snapshots {} => true,
            Selection { snapshot } => snapshot_id(snapshot),
            Download {
                scope,
                format,
                pid,
                snapshot,
                pids,
            } => {
                shape(scope, format, pid)
                    && if scope == "device" {
                        snapshot_id(snapshot)
                            && pids.len() <= 4096
                            && pids.iter().all(|s| valid_pid(s))
                    } else {
                        snapshot.is_empty() && pids.is_empty()
                    }
            }
            Begin { size } => (1..=48 * 1024 * 1024).contains(size),
            Fetch { token, offset } => canonical_uuid(token) && *offset < 48 * 1024 * 1024,
            Append {
                token,
                offset,
                data,
            } => {
                canonical_uuid(token)
                    && *offset < 48 * 1024 * 1024
                    && (4..=524288).contains(&data.len())
                    && data
                        .bytes()
                        .all(|c| c.is_ascii_alphanumeric() || matches!(c, b'+' | b'/' | b'='))
            }
            Preview {
                token,
                scope,
                format,
                pid,
                selection,
                inspect,
                replace,
                empty,
            } => {
                canonical_uuid(token)
                    && shape(scope, format, pid)
                    && (scope == "channels" || !(*replace || *empty))
                    && (scope == "device" || (!*inspect && selection.is_empty()))
                    && (!*inspect || selection.is_empty())
                    && selection.len() <= 10000
                    && selection.bytes().all(|c| matches!(c, b'0' | b'1'))
            }
            Receipt { id } => operation(id),
        }
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_mutation_on_file_transport() {
        for bad in [
            r#"{"action":"apply"}"#,
            r#"{"action":"begin","size":53,"method":"write"}"#,
        ] {
            assert!(serde_json::from_str::<Exchange>(bad).is_err());
        }
        assert!(
            !Exchange::Begin {
                size: 48 * 1024 * 1024 + 1
            }
            .valid()
        );
        assert!(
            !Exchange::Append {
                token: "".into(),
                offset: 0,
                data: "QQ==".into()
            }
            .valid()
        );
        assert!(!shape("channels", "xml", "asset"));
        assert!(!shape("device", "json", "asset"));
    }
}
