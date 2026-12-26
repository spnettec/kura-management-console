// SPDX-License-Identifier: EPL-2.0
//! Convert only typed, bounded workspace messages into local bridge parameters.
use super::{v1::*, valid_pid};
use serde_json::{Value, json};

pub(super) fn query(r: &KuraCatalogRead) -> Option<Value> {
    if !r.snapshot_id.is_empty() {
        return None;
    }
    if r.method == "kura.workspace.topology" {
        return (r.workspace.is_none() && r.target.is_empty() && r.locale.is_empty())
            .then(|| json!({}));
    }
    let q = r.workspace.as_ref()?;
    if q.page > 100000 || q.q.len() > 512 || q.q.chars().any(char::is_control) {
        return None;
    }
    let mut result = json!({"page":q.page,"q":q.q});
    match r.method.as_str() {
        "kura.workspace.directory" if r.locale.is_empty() && r.target.is_empty() => {
            if let Some(driver) = &q.driver {
                if !driver.is_empty() && !valid_pid(driver) {
                    return None;
                }
                result["driver"] = json!(driver);
            }
        }
        "kura.workspace.detail"
            if q.driver.is_none()
                && valid_pid(&r.target)
                && matches!(r.locale.as_str(), "en" | "zh") =>
        {
            result["pid"] = json!(r.target);
            result["locale"] = json!(r.locale);
        }
        _ => return None,
    }
    Some(result)
}

pub(super) fn edit(r: &KuraAdminAction) -> Option<Value> {
    let e = r.workspace.as_ref()?;
    if !valid_pid(&e.revision) {
        return None;
    }
    let count = e.moves.len() + e.added.len() + e.removed.len();
    let body = match r.method.as_str() {
        "kura.workspace.properties"
            if valid_pid(&r.pid) && count == 0 && (1..=64).contains(&e.changes.len()) =>
        {
            if !e
                .changes
                .iter()
                .all(|(k, v)| valid_pid(k) && v.len() <= 16384)
            {
                return None;
            }
            json!({"pid":r.pid,"revision":e.revision,"changes":e.changes})
        }
        "kura.workspace.delta"
            if r.pid.is_empty() && e.changes.is_empty() && (1..=4096).contains(&count) =>
        {
            let mut seen = std::collections::HashSet::new();
            if !e.moves.iter().all(|m| {
                valid_pid(&m.pid) && seen.insert(&m.pid) && m.x.abs() <= 1e6 && m.y.abs() <= 1e6
            }) || !e.added.iter().chain(&e.removed).all(|l| {
                valid_pid(&l.emitter)
                    && valid_pid(&l.receiver)
                    && l.emitter_port >= 0
                    && l.receiver_port >= 0
            }) {
                return None;
            }
            json!({"revision":e.revision,"moves":e.moves,"added":e.added,"removed":e.removed})
        }
        _ => return None,
    };
    (serde_json::to_vec(&body).ok()?.len() <= 60000).then_some(body)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reads_are_typed_and_cannot_be_used_as_writes() {
        let mut r = KuraCatalogRead {
            method: "kura.workspace.detail".into(),
            target: "asset".into(),
            locale: "zh".into(),
            workspace: Some(WorkspaceQuery {
                driver: None,
                page: 1,
                q: "pressure".into(),
            }),
            ..Default::default()
        };
        assert_eq!(r.parameters().unwrap().1.unwrap()["pid"], "asset");
        for name in [
            "kura.workspace.delta",
            "kura.workspace.properties",
            "kura.inventory.bundles",
            "kura.workspace.topology",
        ] {
            r.method = name.into();
            assert!(!r.valid());
        }
    }
    #[test]
    fn edits_reject_mixed_operations_and_invalid_positions() {
        let mut r = KuraAdminAction {
            method: "kura.workspace.delta".into(),
            workspace: Some(WorkspaceEdit {
                revision: "r1".into(),
                moves: vec![WorkspaceMove {
                    pid: "a".into(),
                    x: 1.,
                    y: 2.,
                }],
                ..Default::default()
            }),
            ..Default::default()
        };
        assert!(r.valid());
        r.workspace.as_mut().unwrap().moves[0].x = f64::NAN;
        assert!(!r.valid());
        r.pid = "asset".into();
        r.method = "kura.workspace.properties".into();
        r.workspace
            .as_mut()
            .unwrap()
            .changes
            .insert("x".into(), "0".into());
        assert!(!r.valid());
        r.workspace.as_mut().unwrap().moves.clear();
        assert!(r.valid());
        r.method = "kura.factory.delete".into();
        assert!(!r.valid());
        assert!(serde_json::from_value::<WorkspaceMove>(json!({"pid":"p","y":1})).is_err());
    }
}
