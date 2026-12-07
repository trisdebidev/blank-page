-- Add the shared sign-in attempt counters. Safe to run more than once.
-- The application does not run this file. Apply it to a database that already exists.

CREATE TABLE IF NOT EXISTS signin_attempts (
    bucket CHAR(64) PRIMARY KEY,
    attempts INTEGER NOT NULL DEFAULT 0,
    window_start TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS signin_attempts_window_start_idx ON signin_attempts (window_start);
