//! Approval of a specific client CA activation. The CA signing key stays external.
use crate::{
    auth::Principal,
    ca_policy,
    db::{self, DbPool, DbTransaction},
    tls_runtime::ActivationRequest,
};
use anyhow::Result;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Target {
    pub operation_id: Uuid,
    pub generation_id: Uuid,
    pub expected_generation: Uuid,
    pub pending_revision: String,
}

impl Target {
    pub fn new(request: &ActivationRequest, generation_id: Uuid) -> Self {
        Self {
            operation_id: request.operation_id,
            generation_id,
            expected_generation: request.expected_generation,
            pending_revision: request.pending_revision.clone(),
        }
    }
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub(crate) struct Status {
    operation_id: Uuid,
    generation_id: Uuid,
    expected_generation: Uuid,
    pending_revision: String,
    policy_revision: i64,
    stale: bool,
    approved_count: i64,
    required_count: i16,
    quorum_met: bool,
}

impl Status {
    pub fn authorizes(&self, target: &Target) -> bool {
        self.operation_id == target.operation_id
            && self.generation_id == target.generation_id
            && self.expected_generation == target.expected_generation
            && self.pending_revision == target.pending_revision
            && self.quorum_met
    }
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(crate) struct Evidence {
    tenant_id: String,
    required_count: i16,
    approver_ids: Vec<Uuid>,
}

impl Evidence {
    pub fn valid(&self) -> bool {
        self.required_count >= 2
            && self.approver_ids.len() >= self.required_count as usize
            && self.approver_ids.windows(2).all(|ids| ids[0] < ids[1])
    }
}

/// Owns the database locks through durable publication of the exact TLS target.
pub(crate) struct Authorization {
    target: Target,
    evidence: Option<Evidence>,
    _locks: Option<DbTransaction<'static>>,
}

impl Authorization {
    pub fn matches(&self, target: &Target) -> bool {
        self.target == *target
    }

    pub fn evidence(&self) -> Option<&Evidence> {
        self.evidence.as_ref()
    }

    #[cfg(test)]
    pub fn for_fixture(target: Target) -> Self {
        Self { target, evidence: None, _locks: None }
    }
}

pub(crate) async fn approve(pool: &DbPool, actor: &Principal, target: &Target) -> Result<Option<Status>> {
    let mut tx = pool.begin().await?;
    let policy = ca_policy::lock_for_activation(&mut tx, &actor.tenant_id).await?;
    if !policy.permits(actor.id) || !ca_policy::eligible(&mut tx, &actor.tenant_id, &[actor.id]).await? {
        return Ok(None);
    }
    db::query(
        "INSERT INTO ca_activation_proposals(operation_id,tenant_id,generation_id,expected_generation,pending_revision,policy_revision)
         VALUES($1,$2,$3,$4,$5,$6) ON CONFLICT DO NOTHING",
    )
    .bind(target.operation_id)
    .bind(&actor.tenant_id)
    .bind(target.generation_id)
    .bind(target.expected_generation)
    .bind(&target.pending_revision)
    .bind(policy.revision)
    .execute(&mut tx)
    .await?;
    let recorded = matching_revision(&mut tx, &actor.tenant_id, target.operation_id, policy.revision).await?;
    if recorded.as_ref() != Some(target) {
        return Ok(None);
    }
    let written = db::query(
        "INSERT INTO ca_operation_approvals(id,tenant_id,operation_id,operation_kind,generation_id,approver,approver_id,status)
         SELECT $5,tenant_id,$1,'generation-activate',$2,username,id,'approved'
         FROM mgmt_users WHERE id=$3 AND tenant_id=$4
         ON CONFLICT DO NOTHING",
    )
    .bind(target.operation_id)
    .bind(target.generation_id)
    .bind(actor.id)
    .bind(&actor.tenant_id)
    .bind(Uuid::new_v4())
    .execute(&mut tx)
    .await?;
    if written.rows_affected() == 1 {
        db::audit(
            &mut tx,
            &actor.tenant_id,
            &actor.username,
            "settings.client-ca.approve",
            &target.operation_id.to_string(),
            "SUCCEEDED",
        )
        .await?;
    }
    tx.commit().await?;
    status(pool, &actor.tenant_id, target.operation_id).await
}

pub(crate) async fn status(pool: &DbPool, tenant: &str, id: Uuid) -> Result<Option<Status>> {
    let row = db::query(
        "SELECT p.generation_id,p.expected_generation,p.pending_revision,
             p.policy_revision,COALESCE(q.revision,0) AS current_revision,
             q.quorum_size,q.custodian_ids
         FROM ca_activation_proposals p LEFT JOIN ca_quorum_policy q ON q.tenant_id=p.tenant_id
         WHERE p.operation_id=$1 AND p.tenant_id=$2",
    )
    .bind(id)
    .bind(tenant)
    .fetch_optional(pool)
    .await?;
    let Some(row) = row else {
        return Ok(None);
    };
    let generation_id: Uuid = row.get("generation_id");
    let expected_generation: Uuid = row.get("expected_generation");
    let pending_revision: String = row.get("pending_revision");
    let policy_revision: i64 = row.get("policy_revision");
    let current_revision: i64 = row.get("current_revision");
    let required_count: i16 = row.get::<Option<i16>, _>("quorum_size").unwrap_or(2).max(2);
    let custodian_ids: Option<Vec<Uuid>> = row.get("custodian_ids");
    let stale = policy_revision != current_revision;
    let approved_count: i64 = if let Some(ids) = custodian_ids {
        db::query_scalar(
            "SELECT COUNT(DISTINCT a.approver_id)
             FROM ca_operation_approvals a JOIN mgmt_users u ON u.id=a.approver_id
             WHERE a.tenant_id=$1 AND a.operation_id=$2
               AND a.generation_id=$3 AND a.operation_kind='generation-activate'
               AND a.status='approved' AND u.tenant_id=$1 AND u.enabled
               AND u.role='admin' AND NOT u.must_change_password
               AND u.id=ANY($4)",
        )
        .bind(tenant)
        .bind(id)
        .bind(generation_id)
        .bind(ids)
        .fetch_one(pool)
        .await?
    } else {
        db::query_scalar(
            "SELECT COUNT(DISTINCT a.approver_id)
             FROM ca_operation_approvals a JOIN mgmt_users u ON u.id=a.approver_id
             WHERE a.tenant_id=$1 AND a.operation_id=$2
               AND a.generation_id=$3 AND a.operation_kind='generation-activate'
               AND a.status='approved' AND u.tenant_id=$1 AND u.enabled
               AND u.role='admin' AND NOT u.must_change_password",
        )
        .bind(tenant)
        .bind(id)
        .bind(generation_id)
        .fetch_one(pool)
        .await?
    };
    Ok(Some(Status {
        operation_id: id,
        generation_id,
        expected_generation,
        pending_revision,
        policy_revision,
        stale,
        approved_count,
        required_count,
        quorum_met: !stale && approved_count >= i64::from(required_count),
    }))
}

async fn matching_revision(
    tx: &mut DbTransaction<'_>, tenant: &str, id: Uuid, revision: i64,
) -> Result<Option<Target>> {
    let row = db::query(
        "SELECT operation_id,generation_id,expected_generation,pending_revision FROM ca_activation_proposals
         WHERE operation_id=$1 AND tenant_id=$2 AND policy_revision=$3 FOR SHARE",
    )
    .bind(id)
    .bind(tenant)
    .bind(revision)
    .fetch_optional(tx)
    .await?;
    Ok(row.map(|r| Target {
        operation_id: r.get("operation_id"),
        generation_id: r.get("generation_id"),
        expected_generation: r.get("expected_generation"),
        pending_revision: r.get("pending_revision"),
    }))
}

pub(crate) async fn check_activation_quorum(
    pool: &DbPool,
    actor: &Principal,
    target: Target,
) -> Result<Option<Authorization>> {
    let tenant = &actor.tenant_id;
    let mut tx = pool.begin().await?;
    let policy = ca_policy::lock_for_activation(&mut tx, tenant).await?;
    let proposal = matching_revision(&mut tx, tenant, target.operation_id, policy.revision).await?;
    if proposal.as_ref() != Some(&target) {
        return Ok(None);
    }
    let approver_ids: Vec<Uuid> = if let Some(ids) = &policy.custodian_ids {
        db::query_scalar(
            "SELECT u.id FROM ca_operation_approvals a JOIN mgmt_users u ON u.id=a.approver_id
             WHERE a.tenant_id=$1 AND a.operation_id=$2 AND a.generation_id=$3
               AND a.operation_kind='generation-activate' AND a.status='approved'
               AND u.tenant_id=$1 AND u.enabled AND u.role='admin' AND NOT u.must_change_password
               AND u.id=ANY($4)
             ORDER BY u.id FOR SHARE OF a,u",
        )
        .bind(tenant)
        .bind(target.operation_id)
        .bind(target.generation_id)
        .bind(ids)
        .fetch_all(&mut tx)
        .await?
    } else {
        db::query_scalar(
            "SELECT u.id FROM ca_operation_approvals a JOIN mgmt_users u ON u.id=a.approver_id
             WHERE a.tenant_id=$1 AND a.operation_id=$2 AND a.generation_id=$3
               AND a.operation_kind='generation-activate' AND a.status='approved'
               AND u.tenant_id=$1 AND u.enabled AND u.role='admin' AND NOT u.must_change_password
             ORDER BY u.id FOR SHARE OF a,u",
        )
        .bind(tenant)
        .bind(target.operation_id)
        .bind(target.generation_id)
        .fetch_all(&mut tx)
        .await?
    };
    let required_count = policy.required_count;
    if approver_ids.len() < required_count as usize {
        return Ok(None);
    }
    let eligible_actor: Option<Uuid> = db::query_scalar(
        "SELECT id FROM mgmt_users WHERE id=$1 AND tenant_id=$2
         AND enabled AND role='admin' AND NOT must_change_password FOR SHARE",
    )
    .bind(actor.id)
    .bind(tenant)
    .fetch_optional(&mut tx).await?;
    if eligible_actor.is_none() {
        return Ok(None);
    }
    Ok(Some(Authorization {
        target,
        evidence: Some(Evidence { tenant_id: tenant.clone(), required_count, approver_ids }),
        _locks: Some(tx),
    }))
}
