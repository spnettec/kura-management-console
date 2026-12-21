-- An authorization key is not a gateway identity. No bearer token is stored.
CREATE TABLE mgmt_join_keys (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    token_hash TEXT UNIQUE,
    tenant_id TEXT NOT NULL,
    issued_by UUID NOT NULL REFERENCES mgmt_users(id),
    created_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,
    reusable BOOLEAN NOT NULL,
    disabled BOOLEAN NOT NULL DEFAULT FALSE,
    uses BIGINT NOT NULL DEFAULT 0
);
CREATE INDEX mgmt_join_list ON mgmt_join_keys(tenant_id, created_at);
CREATE TABLE mgmt_join_receipts (
    csr_hash TEXT PRIMARY KEY,
    key_id TEXT NOT NULL REFERENCES mgmt_join_keys(id),
    gateway_id TEXT NOT NULL UNIQUE REFERENCES mgmt_gateways(id),
    certificate_pem TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);
