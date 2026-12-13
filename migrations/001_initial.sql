CREATE TABLE IF NOT EXISTS datasets (
    id UUID PRIMARY KEY,
    owner_sub TEXT NOT NULL,
    name TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS experiments (
    id UUID PRIMARY KEY,
    owner_sub TEXT NOT NULL,
    dataset_id UUID NOT NULL REFERENCES datasets(id),
    target_column TEXT NOT NULL,
    configuration JSONB NOT NULL DEFAULT '{}'::jsonb,
    state TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS models (
    id UUID PRIMARY KEY,
    owner_sub TEXT NOT NULL,
    experiment_id UUID NOT NULL REFERENCES experiments(id),
    artifact_path TEXT NOT NULL,
    manifest JSONB NOT NULL DEFAULT '{}'::jsonb,
    state TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

