"""Aggregates computed from stored jobs. Empty results stay empty."""

import math

from fastapi import APIRouter
from sqlalchemy import func, select

from app.deps import SessionDep
from app.evaluator import SCORE_KEYS, mean_score
from app.images import recorded_spend
from app.models import Evaluation, GenerationJob, Workflow

router = APIRouter(prefix="/v1")


def _percentile(values: list[int], fraction: float) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(fraction * len(ordered)) - 1))
    return ordered[index]


@router.get("/metrics")
def metrics(session: SessionDep) -> dict:
    jobs = session.scalars(select(GenerationJob)).all()
    counts = {status: 0 for status in ("succeeded", "failed", "timed_out", "cancelled", "running", "queued")}
    latencies: list[int] = []
    simulated = 0
    retries = 0
    for job in jobs:
        counts[job.status] = counts.get(job.status, 0) + 1
        if job.latency_ms is not None:
            latencies.append(job.latency_ms)
        if job.cost_source == "simulated":
            simulated += 1
        if job.attempt > 1:
            retries += job.attempt - 1
    terminal = counts["succeeded"] + counts["failed"] + counts["timed_out"] + counts["cancelled"]
    average = round(sum(latencies) / len(latencies), 1) if latencies else None
    model_rows = session.execute(
        select(GenerationJob.model_id, func.count())
        .group_by(GenerationJob.model_id)
        .order_by(func.count().desc(), GenerationJob.model_id)
    ).all()
    workflow_rows = session.execute(
        select(Workflow.state, func.count()).group_by(Workflow.state).order_by(Workflow.state)
    ).all()
    means: list[float] = []
    for scores in session.scalars(select(Evaluation.scores)).all():
        if not isinstance(scores, dict):
            continue
        try:
            parsed = {key: float(scores[key]) for key in SCORE_KEYS}
        except (KeyError, TypeError, ValueError):
            continue
        means.append(mean_score(parsed))
    return {
        "recorded": True,
        "jobs": len(jobs),
        "succeeded": counts["succeeded"],
        "failed": counts["failed"],
        "timed_out": counts["timed_out"],
        "cancelled": counts["cancelled"],
        "running": counts["running"] + counts["queued"],
        "success_rate": round(counts["succeeded"] / terminal, 4) if terminal else None,
        "latency_ms_avg": average,
        "latency_ms_p50": _percentile(latencies, 0.50),
        "latency_ms_p95": _percentile(latencies, 0.95),
        "spend_usd": float(recorded_spend(session)),
        "simulated_jobs": simulated,
        "retries": retries,
        "models": [{"model_id": model_id, "jobs": count} for model_id, count in model_rows],
        "evaluation_mean": round(sum(means) / len(means), 4) if means else None,
        "workflows": {state: count for state, count in workflow_rows},
    }
