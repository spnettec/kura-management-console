-- Consolidated SQLite schema equivalent to PostgreSQL migrations 0001..0035.
-- Timestamps use fixed-width UTC RFC3339 millisecond format YYYY-MM-DDTHH:MM:SS.fffZ
-- so lexicographical comparisons (<, <=, >, >=, ORDER BY) match chronological order.
-- UUIDs are stored as canonical lowercase hyphenated text.
-- JSONB and uuid[] columns are stored as JSON text.

CREATE TABLE mgmt_users (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('viewer','operator','admin','recovery')),
    enabled BOOLEAN NOT NULL DEFAULT 1,
    must_change_password BOOLEAN NOT NULL DEFAULT 0
);

CREATE TABLE mgmt_sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES mgmt_users(id),
    csrf TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX mgmt_sessions_expires_at ON mgmt_sessions(expires_at);

CREATE TABLE mgmt_gateways (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    name TEXT NOT NULL,
    certificate_sha256 TEXT UNIQUE NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT 1,
    connection_epoch TEXT,
    agent_version TEXT,
    boot_id TEXT,
    capabilities TEXT NOT NULL DEFAULT '[]',
    last_seen TEXT,
    kura_available BOOLEAN NOT NULL DEFAULT 0,
    uptime_seconds INTEGER NOT NULL DEFAULT 0,
    sequence INTEGER NOT NULL DEFAULT 0,
    revision INTEGER NOT NULL DEFAULT 0,
    online_reported BOOLEAN NOT NULL DEFAULT 0,
    binding_generation INTEGER NOT NULL DEFAULT 1 CHECK (binding_generation >= 1),
    identity_bundle_token_hash TEXT,
    identity_bundle_ciphertext TEXT,
    identity_bundle_issued_at TEXT,
    identity_bundle_delivered_at TEXT,
    certificate_rotation_operation_id TEXT,
    certificate_rotation_pending_id TEXT
);

CREATE TABLE mgmt_tasks (
    id TEXT PRIMARY KEY,
    gateway_id TEXT NOT NULL REFERENCES mgmt_gateways(id),
    tenant_id TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES mgmt_users(id),
    operation INTEGER NOT NULL CHECK(operation BETWEEN 1 AND 54),
    idempotency_key TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'QUEUED',
    error TEXT,
    result TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    expires_at TEXT NOT NULL,
    lease_until TEXT,
    dispatch_epoch TEXT,
    input TEXT NOT NULL DEFAULT '{}',
    binding_generation INTEGER NOT NULL DEFAULT 0 CHECK (binding_generation >= 0),
    UNIQUE(actor_id, gateway_id, idempotency_key)
);
CREATE INDEX mgmt_tasks_gateway_expires ON mgmt_tasks(gateway_id, expires_at);
CREATE INDEX mgmt_tasks_active ON mgmt_tasks(tenant_id, gateway_id)
    WHERE state IN ('QUEUED','RUNNING');
CREATE INDEX mgmt_tasks_reconciliation ON mgmt_tasks(gateway_id, lease_until)
    WHERE state IN ('RUNNING','UNKNOWN');
CREATE INDEX mgmt_tasks_generation_dispatch ON mgmt_tasks(gateway_id, binding_generation, created_at)
    WHERE state IN ('QUEUED','RUNNING');

CREATE TABLE mgmt_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    target TEXT NOT NULL,
    revision INTEGER NOT NULL,
    data TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX mgmt_events_tenant_id ON mgmt_events(tenant_id, id);

CREATE TABLE mgmt_audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL,
    actor TEXT NOT NULL,
    operation TEXT NOT NULL,
    target TEXT NOT NULL,
    outcome TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE mgmt_task_crypto (
    singleton BOOLEAN PRIMARY KEY CHECK(singleton = 1),
    version INTEGER NOT NULL CHECK(version IN (1, 2)),
    key_check TEXT NOT NULL
);

CREATE TABLE mgmt_transfer_signers (
    key_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    public_key_sha256 TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'ACTIVE'
        CHECK (status IN ('ACTIVE','REVOKED')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    revoked_at TEXT
);
CREATE INDEX mgmt_transfer_signers_tenant_status
    ON mgmt_transfer_signers(tenant_id, status);

CREATE TABLE mgmt_transfer_approvals (
    id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    gateway_id TEXT NOT NULL REFERENCES mgmt_gateways(id),
    expected_generation INTEGER NOT NULL CHECK (expected_generation >= 1),
    to_generation INTEGER NOT NULL CHECK (to_generation = expected_generation + 1),
    new_gateway_id TEXT NOT NULL,
    new_endpoint TEXT NOT NULL,
    new_client_ca_sha256 TEXT NOT NULL,
    new_client_certificate_sha256 TEXT NOT NULL,
    requested_by TEXT NOT NULL REFERENCES mgmt_users(id),
    approved_by TEXT REFERENCES mgmt_users(id),
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING','APPROVED','REJECTED','ISSUED','REVOKED')),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    approved_at TEXT,
    closed_at TEXT
);
CREATE UNIQUE INDEX mgmt_transfer_approvals_one_active_gateway
    ON mgmt_transfer_approvals(gateway_id)
    WHERE status IN ('PENDING','APPROVED');
CREATE INDEX mgmt_transfer_approvals_tenant_status
    ON mgmt_transfer_approvals(tenant_id, status);

CREATE TABLE mgmt_transfer_issuances (
    transfer_id TEXT PRIMARY KEY,
    approval_id TEXT NOT NULL UNIQUE REFERENCES mgmt_transfer_approvals(id),
    signer_key_id TEXT NOT NULL REFERENCES mgmt_transfer_signers(key_id),
    issued_by TEXT NOT NULL REFERENCES mgmt_users(id),
    issued_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    revoked_at TEXT,
    revoked_by TEXT REFERENCES mgmt_users(id)
);

CREATE TABLE mgmt_console_installation (
    singleton BOOLEAN PRIMARY KEY CHECK (singleton = 1),
    installation_id TEXT NOT NULL UNIQUE,
    setup_operation_id TEXT NOT NULL UNIQUE,
    config_digest TEXT NOT NULL CHECK (length(config_digest) = 64 AND config_digest NOT GLOB '*[^0-9a-f]*'),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE mgmt_gateway_certificate_rotation_ids (
    operation_id TEXT PRIMARY KEY,
    gateway_id TEXT NOT NULL REFERENCES mgmt_gateways(id),
    tenant_id TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX mgmt_gateway_certificate_rotation_ids_by_gateway
    ON mgmt_gateway_certificate_rotation_ids(gateway_id, tenant_id);

CREATE TABLE mgmt_gateway_certificate_rotations (
    operation_id TEXT PRIMARY KEY REFERENCES mgmt_gateway_certificate_rotation_ids(operation_id),
    gateway_id TEXT NOT NULL REFERENCES mgmt_gateways(id),
    tenant_id TEXT NOT NULL,
    previous_certificate_sha256 TEXT NOT NULL CHECK(length(previous_certificate_sha256) = 64 AND previous_certificate_sha256 NOT GLOB '*[^0-9a-f]*'),
    certificate_sha256 TEXT CHECK(certificate_sha256 IS NULL OR (length(certificate_sha256) = 64 AND certificate_sha256 NOT GLOB '*[^0-9a-f]*')),
    certificate_pem_sha256 TEXT NOT NULL CHECK(length(certificate_pem_sha256) = 64 AND certificate_pem_sha256 NOT GLOB '*[^0-9a-f]*'),
    bundle_requested BOOLEAN NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('PENDING','REJECTED','APPLIED')),
    rejection_code TEXT,
    accepted_revision INTEGER,
    actor TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    accepted_at TEXT,
    receipt_version INTEGER NOT NULL DEFAULT 1,
    previous_binding_generation INTEGER,
    binding_generation INTEGER,
    CHECK ((state='APPLIED' AND certificate_sha256 IS NOT NULL AND accepted_revision IS NOT NULL AND accepted_revision>=1 AND accepted_at IS NOT NULL AND rejection_code IS NULL)
        OR (state='REJECTED' AND rejection_code IS NOT NULL AND accepted_revision IS NULL AND accepted_at IS NULL)
        OR (state='PENDING' AND rejection_code IS NULL AND accepted_revision IS NULL AND accepted_at IS NULL)),
    CHECK (
        (receipt_version = 1 AND previous_binding_generation IS NULL AND binding_generation IS NULL)
        OR (receipt_version = 2 AND previous_binding_generation >= 1
            AND previous_binding_generation IS NOT NULL
            AND ((previous_binding_generation < 9223372036854775807
                AND binding_generation IS NOT NULL
                AND binding_generation = previous_binding_generation + 1)
                OR (previous_binding_generation = 9223372036854775807
                    AND binding_generation IS NULL AND state = 'REJECTED')))
    )
);
CREATE UNIQUE INDEX mgmt_gateway_certificate_one_pending
    ON mgmt_gateway_certificate_rotations(gateway_id) WHERE state='PENDING';

CREATE TABLE ca_operation_approvals (
    id              TEXT PRIMARY KEY,
    tenant_id       TEXT NOT NULL,
    operation_id    TEXT NOT NULL,
    operation_kind  TEXT NOT NULL CHECK (operation_kind IN ('generation-activate','generation-revoke','batch-import')),
    generation_id   TEXT,
    approver        TEXT NOT NULL,
    approved_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    status          TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected','expired')),
    approver_id     TEXT REFERENCES mgmt_users(id),
    UNIQUE (tenant_id, operation_id, approver, operation_kind)
);
CREATE INDEX idx_ca_approvals_operation
    ON ca_operation_approvals(tenant_id, operation_id, status);
CREATE UNIQUE INDEX ca_activation_distinct_admin
    ON ca_operation_approvals(operation_id, approver_id)
    WHERE operation_kind = 'generation-activate' AND approver_id IS NOT NULL;

CREATE TABLE ca_quorum_policy (
    tenant_id       TEXT PRIMARY KEY,
    quorum_size     INTEGER NOT NULL DEFAULT 2 CHECK (quorum_size >= 1),
    total_approvers INTEGER NOT NULL DEFAULT 3 CHECK (total_approvers >= quorum_size),
    revision        INTEGER NOT NULL DEFAULT 0 CHECK (revision >= 0),
    custodian_ids   TEXT,
    CHECK (
        custodian_ids IS NULL OR
        (revision > 0 AND quorum_size >= 2 AND json_valid(custodian_ids) AND json_type(custodian_ids) = 'array' AND json_array_length(custodian_ids) = total_approvers)
    )
);

CREATE TABLE ca_activation_proposals (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    generation_id TEXT NOT NULL,
    expected_generation TEXT NOT NULL,
    pending_revision TEXT NOT NULL CHECK (length(pending_revision) = 64 AND pending_revision NOT GLOB '*[^0-9a-f]*'),
    policy_revision INTEGER NOT NULL DEFAULT 0 CHECK (policy_revision >= 0)
);

CREATE TABLE ca_policy_proposals (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    expected_revision INTEGER NOT NULL CHECK (expected_revision >= 0),
    required_count INTEGER NOT NULL CHECK (required_count >= 2),
    custodian_ids TEXT NOT NULL CHECK (json_valid(custodian_ids) AND json_type(custodian_ids) = 'array' AND json_array_length(custodian_ids) >= required_count),
    approval_required_count INTEGER NOT NULL CHECK (approval_required_count >= 2),
    applied_approver_ids TEXT CHECK (applied_approver_ids IS NULL OR (json_valid(applied_approver_ids) AND json_type(applied_approver_ids) = 'array' AND json_array_length(applied_approver_ids) >= approval_required_count))
);

CREATE TABLE ca_policy_approvals (
    operation_id TEXT NOT NULL REFERENCES ca_policy_proposals(operation_id),
    approver_id TEXT NOT NULL REFERENCES mgmt_users(id),
    approved_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (operation_id, approver_id)
);

CREATE TABLE ca_signing_requests (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    manifest_sha256 TEXT NOT NULL CHECK (length(manifest_sha256) = 64 AND manifest_sha256 NOT GLOB '*[^0-9a-f]*'),
    entries TEXT NOT NULL CHECK (json_valid(entries) AND json_type(entries) = 'array' AND json_array_length(entries) BETWEEN 2 AND 32),
    UNIQUE (operation_id, tenant_id, manifest_sha256)
);

CREATE TABLE ca_enrollment_batches (
    operation_id TEXT PRIMARY KEY,
    tenant_id TEXT NOT NULL,
    ca_fingerprint TEXT NOT NULL CHECK (length(ca_fingerprint) = 64 AND ca_fingerprint NOT GLOB '*[^0-9a-f]*'),
    ca_generation TEXT,
    policy_revision INTEGER NOT NULL CHECK (policy_revision >= 0),
    required_count INTEGER NOT NULL CHECK (required_count >= 2),
    entries TEXT NOT NULL CHECK (json_valid(entries) AND json_type(entries) = 'array' AND json_array_length(entries) BETWEEN 2 AND 32),
    decision_approver_ids TEXT CHECK (decision_approver_ids IS NULL OR (json_valid(decision_approver_ids) AND json_type(decision_approver_ids) = 'array' AND json_array_length(decision_approver_ids) >= required_count)),
    rejection_code TEXT CHECK (rejection_code IN ('GATEWAY_CONFLICT', 'CERTIFICATE_INVALID', 'RENEWAL_FENCED')),
    signing_manifest_sha256 TEXT,
    CHECK (rejection_code IS NULL OR decision_approver_ids IS NOT NULL),
    FOREIGN KEY (operation_id, tenant_id, signing_manifest_sha256)
        REFERENCES ca_signing_requests(operation_id, tenant_id, manifest_sha256)
);

CREATE TABLE ca_enrollment_batch_approvals (
    operation_id TEXT NOT NULL REFERENCES ca_enrollment_batches(operation_id),
    approver_id TEXT NOT NULL REFERENCES mgmt_users(id),
    approved_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (operation_id, approver_id)
);
