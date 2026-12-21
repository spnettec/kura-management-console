-- Display-only metadata for the current authenticated control stream.
-- Never use it for authorization, device identity or outbound connections.
ALTER TABLE mgmt_gateways ADD COLUMN connection_ip TEXT;
ALTER TABLE mgmt_gateways ADD COLUMN ip_source TEXT;
