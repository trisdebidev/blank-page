-- Blueprint for a new database: tables and indexes.
-- Triggers live in init_triggers.sql.
-- Changes to an existing database also need a file under migrations/.
-- The application does not run those files.

CREATE TABLE IF NOT EXISTS profiles (
    id SERIAL PRIMARY KEY,
    unique_identifier UUID NOT NULL DEFAULT gen_random_uuid(),
    email VARCHAR(250) NOT NULL,
    firstname VARCHAR(100) NOT NULL,
    lastname VARCHAR(100) NOT NULL,
    password_hash VARCHAR(256) NOT NULL DEFAULT '',
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT profiles_unique_identifier_key UNIQUE (unique_identifier)
);

CREATE UNIQUE INDEX IF NOT EXISTS profiles_email_lower_key ON profiles (LOWER(email));

-- One row per sign-in bucket (an email or a client address), keyed by a hash.
-- Shared by every application worker.
CREATE TABLE IF NOT EXISTS signin_attempts (
    bucket CHAR(64) PRIMARY KEY,
    attempts INTEGER NOT NULL DEFAULT 0,
    window_start TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS signin_attempts_window_start_idx ON signin_attempts (window_start);
