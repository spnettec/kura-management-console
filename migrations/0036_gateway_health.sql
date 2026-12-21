-- Keep one current sample per registration, never a growing per-heartbeat history.
ALTER TABLE mgmt_gateways ADD COLUMN health JSONB NOT NULL DEFAULT 'null'::jsonb;
