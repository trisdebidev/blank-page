-- Add the profile password hash. Safe to run more than once.
-- The application does not run this file. Apply it to a database that already exists.

ALTER TABLE profiles
    ADD COLUMN IF NOT EXISTS password_hash VARCHAR(256) NOT NULL DEFAULT '';
