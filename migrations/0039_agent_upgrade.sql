-- Keep the last request across control stream and center restarts.
ALTER TABLE mgmt_gateways ADD COLUMN agent_upgrade JSONB NOT NULL DEFAULT 'null';
