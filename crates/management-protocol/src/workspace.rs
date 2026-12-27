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
    if r.method != "kura.workspace.write" && (!e.driver.is_empty() || !e.entries.is_empty()) {
        return None;
    }
    let body = match r.method.as_str() {
        "kura.workspace.apply"
            if super::exchange::operation(&r.pid)
                && super::valid_sha256_hex(&e.revision)
                && count == 0
                && e.changes.is_empty() =>
        {
            json!({"id":r.pid,"fingerprint":e.revision})
        }
        "kura.workspace.write"
            if valid_pid(&r.pid)
                && valid_pid(&e.driver)
                && count == 0
                && e.changes.is_empty()
                && (1..=16).contains(&e.entries.len()) =>
        {
            let mut seen = std::collections::HashSet::new();
            let mut points = serde_json::Map::new();
            for (index, entry) in e.entries.iter().enumerate() {
                if !valid_pid(&entry.channel)
                    || !seen.insert(&entry.channel)
                    || !valid_pid(&entry.r#type)
                    || entry.value.len() > 16384
                {
                    return None;
                }
                points.insert(index.to_string(), json!(entry));
            }
            json!({"pid":r.pid,"revision":e.revision,"driver":e.driver,"entries":points})
        }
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

impl LiveQuery {
    pub fn read_parameters(&self) -> Option<(&'static str, Value)> {
        if !super::canonical_uuid(&self.id) {
            return None;
        }
        if !self.exchange_json.is_empty() {
            if self.exchange_json.len() > 700000
                || !self.pid.is_empty()
                || !self.channels.is_empty()
                || !self.cursor.is_empty()
                || self.export_page.is_some()
            {
                return None;
            }
            let v: super::exchange::Exchange = serde_json::from_slice(&self.exchange_json).ok()?;
            return v.valid().then(|| ("kura.workspace.exchange", json!(v)));
        }
        if let Some(page) = self.export_page {
            return (page <= 204
                && valid_pid(&self.pid)
                && self.channels.is_empty()
                && self.cursor.is_empty())
            .then(|| {
                (
                    "kura.workspace.detail",
                    json!({"pid":self.pid,"page":page,"q":"","locale":"en"}),
                )
            });
        }
        if self.pid.is_empty()
            && self.channels.is_empty()
            && (self.cursor.is_empty() || super::canonical_uuid(&self.cursor))
        {
            return Some(("kura.workspace.activity", json!({"cursor":self.cursor})));
        }
        let mut names = std::collections::HashSet::new();
        if self.cursor.is_empty()
            && valid_pid(&self.pid)
            && (1..=20).contains(&self.channels.len())
            && self
                .channels
                .iter()
                .all(|s| valid_pid(s) && names.insert(s))
        {
            return Some((
                "kura.workspace.sample",
                json!({"pid":self.pid,"channels":self.channels}),
            ));
        }
        None
    }
}

#[cfg(test)]
mod io_tests {
    use super::*;
    #[test]
    fn live_is_read_only_and_disjoint() {
        let mut q = LiveQuery {
            id: uuid::Uuid::new_v4().to_string(),
            ..Default::default()
        };
        assert_eq!(q.read_parameters().unwrap().0, "kura.workspace.activity");
        q.pid = "asset".into();
        assert!(q.read_parameters().is_none());
        q.export_page = Some(0);
        assert_eq!(q.read_parameters().unwrap().0, "kura.workspace.detail");
        q.channels.push("a".into());
        assert!(q.read_parameters().is_none());
        q.export_page = None;
        assert_eq!(q.read_parameters().unwrap().0, "kura.workspace.sample");
        q.channels.push("a".into());
        assert!(q.read_parameters().is_none());
    }

    #[test]
    fn write_requires_unique_points_and_a_driver() {
        let point = PointWrite {
            channel: "p".into(),
            r#type: "LONG".into(),
            value: "9007199254740993".into(),
        };
        let mut action = KuraAdminAction {
            method: "kura.workspace.write".into(),
            pid: "asset".into(),
            workspace: Some(WorkspaceEdit {
                revision: "r1".into(),
                entries: vec![point.clone()],
                ..Default::default()
            }),
            ..Default::default()
        };
        assert!(!action.valid());
        action.workspace.as_mut().unwrap().driver = "d".into();
        assert_eq!(
            action.parameters().unwrap().1["entries"]["0"]["value"],
            "9007199254740993"
        );
        action.workspace.as_mut().unwrap().entries.push(point);
        assert!(!action.valid());
        action.method = "kura.workspace.properties".into();
        assert!(!action.valid());
    }
}
