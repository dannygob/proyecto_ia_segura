CREATE TABLE IF NOT EXISTS training_jobs (
    id UUID PRIMARY KEY,
    owner_sub TEXT NOT NULL,
    dataset_id UUID NOT NULL REFERENCES datasets(id),
    idempotency_key TEXT NOT NULL,
    request_hash TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    state TEXT NOT NULL,
    message TEXT,
    started_at TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(owner_sub, idempotency_key)
);

CREATE INDEX IF NOT EXISTS training_jobs_owner_state_idx
    ON training_jobs(owner_sub, state);

ALTER TABLE models
    ALTER COLUMN experiment_id DROP NOT NULL;

