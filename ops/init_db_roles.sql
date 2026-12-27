-- P1-03 / P1-04: Dual-Role PostgreSQL Privilege Separation for WORM Audit Trail
-- Run as PostgreSQL superuser AFTER initial Alembic migration with rbia_migrator:
--   psql -v ON_ERROR_STOP=1 -U postgres -d sfb_rbia -v runtime_pw='...' -f ops/init_db_roles.sql
--
-- 1. rbia_migrator (table owner): runs Alembic migrations & creates monthly partitions.
-- 2. rbia_runtime  (web API role): NO DDL rights, NO DROP TRIGGER rights,
--                  and strictly SELECT, INSERT only on audit_logs (WORM enforced).

\set ON_ERROR_STOP on

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rbia_runtime') THEN
        CREATE ROLE rbia_runtime LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE;
    END IF;
END $$;

REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO rbia_runtime;

-- Business tables: standard DML (no DDL / DROP / ALTER)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO rbia_runtime;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO rbia_runtime;

-- WORM Audit Trail: strictly append-only (NO UPDATE, DELETE, TRUNCATE, ALTER, DROP TRIGGER)
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON audit_logs FROM rbia_runtime;
REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON audit_logs FROM PUBLIC;
GRANT SELECT, INSERT ON audit_logs TO rbia_runtime;

DO $$
DECLARE
    part RECORD;
BEGIN
    FOR part IN
        SELECT inhrelid::regclass AS child_tbl
        FROM pg_inherits
        WHERE inhparent = 'public.audit_logs'::regclass
    LOOP
        EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON %s FROM rbia_runtime;', part.child_tbl);
        EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON %s FROM PUBLIC;', part.child_tbl);
        EXECUTE format('GRANT SELECT, INSERT ON %s TO rbia_runtime;', part.child_tbl);
    END LOOP;
END $$;

-- Ensure future tables created by migrator grant DML by default (audit_logs partitions must re-run REVOKE)
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO rbia_runtime;
ALTER DEFAULT PRIVILEGES IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO rbia_runtime;
