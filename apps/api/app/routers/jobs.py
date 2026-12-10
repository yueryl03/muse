from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.deps import SessionDep
from app import gemini_layers
from app.images import GenerationError, execute_generation, provider_for, recorded_spend
from app.models import Asset, Campaign, CreativePlan, GenerationJob, ReferenceAsset, new_id, utcnow
from app.safety import prompt_blocked
from app.schemas import GenerationIn, JobOut, job_out

router = APIRouter(prefix="/v1")

CANCELLABLE = {"queued", "running"}
TERMINAL = {"succeeded", "failed", "timed_out"}


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(
    session: SessionDep,
    campaign_id: str | None = None,
    limit: int = 20,
) -> list[JobOut]:
    bounded = min(max(limit, 1), 50)
    query = select(GenerationJob).order_by(GenerationJob.created_at.desc()).limit(bounded)
    if campaign_id:
        query = query.where(GenerationJob.campaign_id == campaign_id)
    return [job_out(row) for row in session.scalars(query).all()]


@router.post("/generations", response_model=JobOut)
def create_generation(
    body: GenerationIn,
    response: Response,
    session: SessionDep,
    request: Request,
    background: BackgroundTasks,
    idempotency_key: str = Header(alias="Idempotency-Key"),
) -> JobOut:
    if "layer_source_id" in body.parameters:
        raise HTTPException(status_code=422, detail="Use the asset's decompose endpoint for layers.")
    return _enqueue(body, response, session, request, background, idempotency_key)


@router.post("/assets/{asset_id}/decompose", response_model=JobOut)
def decompose_asset(
    asset_id: str, response: Response, session: SessionDep, request: Request,
    background: BackgroundTasks, idempotency_key: str = Header(alias="Idempotency-Key"),
) -> JobOut:
    asset = session.get(Asset, asset_id)
    if asset is None or asset.kind != "image":
        raise HTTPException(status_code=404, detail="Source image not found.")
    provider = gemini_layers.layer_provider(request.app.state.settings)
    body = GenerationIn(
        campaign_id=asset.campaign_id, provider=provider or "Google Gemini",
        model_id=gemini_layers.OPENROUTER_MODEL if provider == "OpenRouter" else gemini_layers.MODEL,
        modality="image", prompt_snapshot=gemini_layers.PROMPT, parameters={"layer_source_id": asset.id},
    )
    return _enqueue(body, response, session, request, background, idempotency_key)


def _enqueue(
    body: GenerationIn, response: Response, session: SessionDep, request: Request,
    background: BackgroundTasks, idempotency_key: str,
) -> JobOut:
    source_id = body.parameters.get("layer_source_id")
    key = idempotency_key.strip()
    if not key or len(key) > 200:
        raise HTTPException(
            status_code=422,
            detail="Send an Idempotency-Key header of 1 to 200 characters.",
        )
    campaign = session.scalar(select(Campaign).where(Campaign.id == body.campaign_id).with_for_update())
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    existing = session.scalar(select(GenerationJob).where(GenerationJob.idempotency_key == key))
    if existing is not None:
        if existing.campaign_id != campaign.id or existing.parameters.get("layer_source_id") != source_id:
            raise HTTPException(status_code=409, detail="This key belongs to a different request.")
        response.status_code = 200
        return job_out(existing)
    if body.modality != "image":
        raise HTTPException(status_code=409, detail="Only still images can be generated in this milestone.")
    _require_approved(session, campaign)
    if body.reference_asset_ids:
        found = set(
            session.scalars(
                select(ReferenceAsset.id).where(
                    ReferenceAsset.campaign_id == campaign.id,
                    ReferenceAsset.id.in_(body.reference_asset_ids),
                )
            ).all()
        )
        if found != set(body.reference_asset_ids):
            raise HTTPException(
                status_code=422,
                detail="Reference images must belong to this campaign.",
            )
    settings = request.app.state.settings
    if "flux" in body.model_id.lower() and settings.mode == "live":
        raise HTTPException(
            status_code=409,
            detail="FLUX.2 pro is not configured. Live stills use Seedream through OpenRouter.",
        )
    if source_id:
        if not gemini_layers.layer_provider(settings):
            raise HTTPException(status_code=409, detail="Auto-separation needs live mode and an OpenRouter or Gemini API key.")
    else:
        try:
            provider_for(settings)
        except GenerationError as exc:
            raise HTTPException(status_code=409, detail=exc.message) from exc
    if settings.mode == "live":
        if prompt_blocked(body.prompt_snapshot):
            raise HTTPException(
                status_code=422,
                detail="This prompt cannot be sent to a live model.",
            )
        spent = recorded_spend(session)
        if spent >= Decimal(str(settings.muse_spend_limit_usd)):
            raise HTTPException(
                status_code=409,
                detail="This workspace has reached its live spend limit.",
            )
        window_start = utcnow() - timedelta(seconds=60)
        recent = session.scalar(
            select(func.count())
            .select_from(GenerationJob)
            .where(GenerationJob.created_at >= window_start)
        )
        if int(recent or 0) >= settings.muse_rate_limit_per_minute:
            raise HTTPException(
                status_code=429,
                detail="This workspace has reached its live request limit. Try again in a minute.",
            )
    active = session.scalar(
        select(GenerationJob.id).where(
            GenerationJob.campaign_id == campaign.id,
            GenerationJob.status.in_(("queued", "running")),
        )
    )
    if active is not None:
        raise HTTPException(
            status_code=409,
            detail="A generation is already running for this campaign.",
        )

    job = GenerationJob(
        id=new_id(),
        campaign_id=campaign.id,
        workflow_id=campaign.workflow.id if campaign.workflow is not None else None,
        idempotency_key=key,
        provider="OpenRouter" if settings.mode == "live" and not source_id else body.provider,
        model_id=(
            settings.openrouter_image_model.strip() or "bytedance-seed/seedream-5-5"
            if settings.mode == "live" and not source_id
            else body.model_id
        ),
        modality=body.modality,
        status="queued",
        prompt_snapshot=body.prompt_snapshot,
        parameters=body.parameters,
        reference_asset_ids=list(body.reference_asset_ids),
        attempt=0,
        max_attempts=1 if source_id else 3,
        created_at=utcnow(),
    )
    session.add(job)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raced = session.scalar(
            select(GenerationJob).where(GenerationJob.idempotency_key == key)
        )
        if raced is None:
            raise
        if raced.campaign_id != campaign.id or raced.parameters.get("layer_source_id") != source_id:
            raise HTTPException(status_code=409, detail="This key belongs to a different request.")
        response.status_code = 200
        return job_out(raced)
    session.commit()
    if settings.muse_auto_generate:
        background.add_task(
            execute_generation,
            job.id,
            request.app.state.session_factory,
            settings,
            request.app.state.storage,
        )
    response.status_code = 201
    return job_out(job)


def _require_approved(session: SessionDep, campaign: Campaign) -> None:
    plan = session.scalar(
        select(CreativePlan)
        .where(CreativePlan.campaign_id == campaign.id, CreativePlan.status == "approved")
        .order_by(CreativePlan.version.desc())
    )
    if plan is None or campaign.status not in {"ready", "review", "delivered", "generating", "failed"}:
        raise HTTPException(
            status_code=409,
            detail="Approve the creative plan before generating an image.",
        )


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: str, session: SessionDep) -> JobOut:
    job = session.get(GenerationJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job_out(job)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut)
def cancel_job(job_id: str, session: SessionDep) -> JobOut:
    job = session.get(GenerationJob, job_id, with_for_update=True)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.status in TERMINAL:
        raise HTTPException(status_code=409, detail="This job has already finished.")
    if job.status in CANCELLABLE:
        job.status = "cancelled"
        job.finished_at = utcnow()
        session.flush()
    return job_out(job)
