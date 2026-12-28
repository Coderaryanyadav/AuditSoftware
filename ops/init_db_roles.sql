-- Dual PostgreSQL role privilege separation for PRAMAAN WORM compliance.
-- Run as database superuser/owner during production provisioning:
--   rbia_migrator owns schema, migrations, and audit_logs partitions.
--   rbia_app has DML only on app tables and INSERT/SELECT only on audit_logs (NO UPDATE/DELETE/TRUNCATE/DDL).

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rbia_migrator') THEN
    CREATE ROLE rbia_migrator LOGIN;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rbia_app_runtime') THEN
    CREATE ROLE rbia_app_runtime LOGIN;
  END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO rbia_app_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO rbia_app_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO rbia_app_runtime;

-- Strict WORM enforcement on audit_logs for runtime role
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM rbia_app_runtime;
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM PUBLIC;
