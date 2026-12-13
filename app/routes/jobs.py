import hashlib
import json
from typing import Any

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from redis import Redis
from rq import Queue

from app.config import get_redis_url
from app.dependencies import get_owner_sub
from app.jobs.training import train_model_job
from app.ml.registry import (
    ALGORITHM_CATALOG,
    SUPPORTED_ALGORITHMS,
    validate_algorithm_request,
)
from app.repositories.datasets import get_dataset
from app.repositories.jobs import (
    cancel_owned_job,
    get_job,
    list_jobs,
    reserve_and_create_job,
)
from app.security.audit import record_audit
from app.security.principal import require_csrf
from app.security.rbac import require_any_role, require_role


router = APIRouter(tags=["jobs"])


class ExperimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str | None = None
    algorithm: str = Field(default="ridge")
    parameters: dict[str, Any] = Field(default_factory=dict)


@router.get("/api/algorithms")
def list_algorithms() -> dict:
    return {"algorithms": ALGORITHM_CATALOG}


@router.get("/api/jobs")
def list_training_jobs(
    request: Request,
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_any_role(request, {"lector", "analista"})
    return {"jobs": list_jobs(owner_sub)}


@router.post("/training")
@router.post("/api/experiments")
def submit_training(
    request: Request,
    dataset_id: str | None = None,
    algorithm: str = "ridge",
    body: ExperimentRequest | None = Body(default=None),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_csrf(request)
    require_role(request, "analista")
    if idempotency_key is None or not idempotency_key.strip():
        raise HTTPException(status_code=400, detail="Idempotency-Key es obligatorio.")
    if len(idempotency_key) > 128:
        raise HTTPException(status_code=400, detail="Idempotency-Key supera el limite.")

    effective_dataset_id = (body.dataset_id if body and body.dataset_id else dataset_id) or ""
    effective_algorithm = body.algorithm if body is not None else algorithm
    raw_parameters = body.parameters if body is not None else {}

    if not effective_dataset_id.strip():
        raise HTTPException(status_code=422, detail="dataset_id es obligatorio.")
    if effective_algorithm not in SUPPORTED_ALGORITHMS:
        raise HTTPException(status_code=422, detail="Algoritmo no permitido.")

    dataset = get_dataset(owner_sub, effective_dataset_id)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset no disponible.")

    row_count = int(dataset.get("row_count") or 0)
    dev_count = max(1, row_count - (400 if row_count >= 600 else max(1, int(round(row_count * 0.2)))))
    min_fold_train_size = max(1, int(dev_count * 4 // 5)) if dev_count >= 5 else 1
    try:
        validated_parameters = validate_algorithm_request(
            effective_algorithm,
            raw_parameters,
            min_fold_train_size=min_fold_train_size,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    request_hash = hashlib.sha256(
        json.dumps(
            {
                "dataset_id": effective_dataset_id,
                "algorithm": effective_algorithm,
                "parameters": validated_parameters,
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    job, created, reason = reserve_and_create_job(
        owner_sub=owner_sub,
        dataset_id=effective_dataset_id,
        idempotency_key=idempotency_key,
        request_hash=request_hash,
        algorithm=effective_algorithm,
        parameters=validated_parameters,
    )
    if reason == "idempotency_conflict":
        raise HTTPException(
            status_code=409,
            detail="Idempotency-Key reutilizada con contenido distinto.",
        )
    if reason == "quota_exceeded":
        raise HTTPException(status_code=429, detail="Cuota activa de trabajos excedida.")
    if not created:
        return job

    queue = Queue("training", connection=Redis.from_url(get_redis_url()))
    queue.enqueue(
        train_model_job,
        job["id"],
        owner_sub,
        effective_dataset_id,
        effective_algorithm,
        validated_parameters,
        job_timeout="5m",
        result_ttl=3600,
        retry=None,
    )
    record_audit(
        owner_sub,
        "training_requested",
        "job",
        job["id"],
        "pending",
    )
    return job


@router.get("/jobs/{job_id}")
@router.get("/api/jobs/{job_id}")
def read_training_job(
    request: Request,
    job_id: str,
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_any_role(request, {"lector", "analista"})
    job = get_job(owner_sub, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Trabajo no disponible.")
    return job


@router.post("/jobs/{job_id}/cancel")
@router.post("/api/jobs/{job_id}/cancel")
def cancel_training_job(
    request: Request,
    job_id: str,
    owner_sub: str = Depends(get_owner_sub),
) -> dict:
    require_csrf(request)
    require_role(request, "analista")
    if not cancel_owned_job(owner_sub, job_id):
        raise HTTPException(status_code=409, detail="Trabajo no cancelable o no disponible.")
    record_audit(owner_sub, "job_cancel", "job", job_id, "cancelled")
    return {"id": job_id, "state": "cancelled"}
