-- Reconciled additive PostgreSQL schema; {member_id_type} is resolved from users.id
-- by the existing ANEIRA database helper. No new database or auth system.
CREATE TABLE IF NOT EXISTS sleep_suite_member_profiles (
    member_id {member_id_type} PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    profile JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS sleep_suite_saved_mixes (
    member_id {member_id_type} NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mix_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY(member_id, mix_id)
);
CREATE TABLE IF NOT EXISTS sleep_suite_session_logs (
    member_id {member_id_type} NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    log_id TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY(member_id, log_id)
);
CREATE INDEX IF NOT EXISTS idx_sleep_logs_member_started ON sleep_suite_session_logs(member_id,created_at);
