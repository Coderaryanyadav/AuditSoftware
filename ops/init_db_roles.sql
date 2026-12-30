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

-- Strict schema lock: runtime role has zero DDL / CREATE privileges
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM rbia_app_runtime;

GRANT USAGE ON SCHEMA public TO rbia_app_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO rbia_app_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO rbia_app_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE rbia_migrator IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO rbia_app_runtime;
ALTER DEFAULT PRIVILEGES FOR ROLE rbia_migrator IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO rbia_app_runtime;

-- Strict WORM enforcement on audit_logs and every monthly partition for runtime role
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM rbia_app_runtime;
REVOKE UPDATE, DELETE, TRUNCATE ON audit_logs FROM PUBLIC;

DO $$
DECLARE
  part_rec record;
BEGIN
  FOR part_rec IN
    SELECT c.relname
    FROM pg_inherits i
    JOIN pg_class c ON c.oid = i.inhrelid
    JOIN pg_class p ON p.oid = i.inhparent
    WHERE p.relname = 'audit_logs'
  LOOP
    EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE ON TABLE %I FROM rbia_app_runtime', part_rec.relname);
    EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE ON TABLE %I FROM PUBLIC', part_rec.relname);
  END LOOP;
END
$$;
