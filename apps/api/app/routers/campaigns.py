from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.deps import SessionDep, SettingsDep, StorageDep
from app.planner import PlanDraft, PlannerError, planner_for, routed
from app.models import (
    Campaign,
    CreativePlan,
    GenerationPrompt,
    ReferenceAsset,
    Workflow,
    WorkflowEvent,
    Workspace,
    new_id,
    utcnow,
)
from app.schemas import (
    CampaignIn,
    CampaignOut,
    CampaignPatch,
    PlanIn,
    ReferenceOut,
    ReviseIn,
    campaign_out,
)
from app.seed import WORKSPACE_ID
from app.uploads import UploadRejected, extension_for, inspect_image, safe_filename

router = APIRouter(prefix="/v1")

MAX_REFERENCES = 6
BLOCKED = {"generating", "failed", "cancelled"}


def campaign_options():
    return (
        selectinload(Campaign.references),
        selectinload(Campaign.workflow),
        selectinload(Campaign.plans).selectinload(CreativePlan.prompts),
    )


def load_campaign(session: Session, campaign_id: str) -> Campaign:
    campaign = session.scalar(
        select(Campaign).where(Campaign.id == campaign_id).options(*campaign_options())
    )
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    return campaign


def reload_campaign(session: Session, campaign_id: str) -> Campaign:
    session.flush()
    current = session.get(Campaign, campaign_id)
    if current is not None:
        session.expire(current)
    return load_campaign(session, campaign_id)


def load_plan(session: SessionDep, plan_id: str) -> CreativePlan:
    plan = session.scalar(
        select(CreativePlan)
        .where(CreativePlan.id == plan_id)
        .options(selectinload(CreativePlan.prompts))
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Creative plan not found.")
    return plan


def workspace_id(session: SessionDep) -> str:
    workspace = session.get(Workspace, WORKSPACE_ID)
    if workspace is None:
        workspace = session.scalar(select(Workspace).limit(1))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not ready.")
    return workspace.id


def start_workflow(session: SessionDep, campaign_id: str) -> Workflow:
    now = utcnow()
    workflow = Workflow(
        campaign_id=campaign_id,
        state="BriefAnalysis",
        iteration=0,
        max_iterations=2,
        created_at=now,
        updated_at=now,
    )
    session.add(workflow)
    session.flush()
    session.add(
        WorkflowEvent(
            workflow_id=workflow.id,
            from_state=None,
            to_state="BriefAnalysis",
            actor="system",
            payload={},
            created_at=now,
        )
    )
    return workflow


def move_workflow(session: SessionDep, workflow: Workflow, to_state: str, actor: str) -> None:
    if workflow.state == to_state:
        return
    now = utcnow()
    session.add(
        WorkflowEvent(
            workflow_id=workflow.id,
            from_state=workflow.state,
            to_state=to_state,
            actor=actor,
            payload={},
            created_at=now,
        )
    )
    workflow.state = to_state
    workflow.updated_at = now


def apply_plan(session: Session, plan: CreativePlan, body: PlanIn) -> None:
    plan.concept = body.concept
    plan.rationale = body.rationale
    plan.visual_direction = body.visual_direction
    plan.composition = body.composition
    plan.lighting = body.lighting
    plan.palette = list(body.palette)
    plan.recommended_models = [item.model_dump() for item in body.recommended_models]
    plan.prompts.clear()
    session.flush()
    for index, prompt in enumerate(body.prompts):
        plan.prompts.append(
            GenerationPrompt(
                id=f"{plan.id}:{index:02d}",
                creative_plan_id=plan.id,
                provider=prompt.provider,
                model_id=prompt.model_id,
                positive_prompt=prompt.positive_prompt,
                negative_prompt=prompt.negative_prompt,
                parameters=dict(prompt.parameters),
            )
        )


def _compose(
    campaign: Campaign,
    settings: SettingsDep,
    storage: StorageDep,
    note: str,
    plan: CreativePlan | None = None,
) -> PlanDraft:
    try:
        planner = planner_for(settings)
    except PlannerError as exc:
        raise HTTPException(status_code=409, detail=exc.message) from exc
    brief = _brief_text(campaign, plan)
    try:
        draft = planner.draft(brief, _reference_bytes(campaign, storage), note)
    except PlannerError as exc:
        status = 409 if exc.code == "missing_key" else 502
        raise HTTPException(status_code=status, detail=exc.message) from exc
    return routed(settings, draft)


def _brief_text(campaign: Campaign, plan: CreativePlan | None) -> str:
    lines = [
        f"Name: {campaign.name}",
        f"Product: {campaign.product_description}",
        f"Brand: {campaign.brand_identity}",
        f"Audience: {campaign.target_audience}",
        f"Objective: {campaign.marketing_objective}",
        f"Style: {campaign.creative_style}",
        f"Aspect ratio: {campaign.aspect_ratio}",
        f"Format: {campaign.output_format}",
    ]
    if plan is not None:
        lines.append(f"Current concept: {plan.concept}")
        if plan.prompts:
            lines.append(f"Current prompt: {plan.prompts[0].positive_prompt}")
    return "\n".join(lines)


def _reference_bytes(campaign: Campaign, storage: StorageDep) -> list[tuple[str, bytes]]:
    images: list[tuple[str, bytes]] = []
    for reference in campaign.references:
        try:
            path = storage.path_for(reference.storage_key)
        except ValueError:
            continue
        if path.is_file():
            images.append((reference.content_type, path.read_bytes()))
    return images


def _save_draft(session: SessionDep, campaign: Campaign, draft: PlanDraft) -> None:
    for existing in campaign.plans:
        if existing.status != "superseded":
            existing.status = "superseded"
    version = max((plan.version for plan in campaign.plans), default=0) + 1
    now = utcnow()
    plan = CreativePlan(
        id=new_id(),
        campaign_id=campaign.id,
        version=version,
        status="pending_approval",
        origin=draft.origin,
        concept=draft.concept,
        rationale=draft.rationale,
        visual_direction=draft.visual_direction,
        composition=draft.composition,
        lighting=draft.lighting,
        palette=list(draft.palette),
        recommended_models=[
            {"provider": draft.provider, "model_id": draft.model_id, "reason": draft.reason}
        ],
        created_at=now,
    )
    session.add(plan)
    session.flush()
    plan.prompts.append(
        GenerationPrompt(
            id=f"{plan.id}:00",
            creative_plan_id=plan.id,
            provider=draft.provider,
            model_id=draft.model_id,
            positive_prompt=draft.positive_prompt,
            negative_prompt=None,
            parameters={},
        )
    )
    campaign.status = "awaiting_approval"
    campaign.updated_at = now


def _advance_to_approval(session: SessionDep, campaign: Campaign) -> None:
    workflow = campaign.workflow
    if workflow is None:
        return
    move_workflow(session, workflow, "CreativePlanning", "agent")
    move_workflow(session, workflow, "PromptConstruction", "agent")
    move_workflow(session, workflow, "ModelSelection", "system")
    move_workflow(session, workflow, "AwaitingPlanApproval", "system")


def ensure_editable(campaign: Campaign) -> None:
    if campaign.status in BLOCKED:
        raise HTTPException(
            status_code=409,
            detail="This campaign cannot change its creative plan in its current state.",
        )


@router.get("/campaigns", response_model=list[CampaignOut])
def list_campaigns(session: SessionDep) -> list[CampaignOut]:
    rows = session.scalars(
        select(Campaign)
        .options(*campaign_options())
        .order_by(Campaign.updated_at.desc(), Campaign.id)
    ).all()
    return [campaign_out(row) for row in rows]


@router.post("/campaigns", response_model=CampaignOut, status_code=201)
def create_campaign(body: CampaignIn, session: SessionDep) -> CampaignOut:
    now = utcnow()
    campaign = Campaign(
        workspace_id=workspace_id(session),
        name=body.name,
        status="draft",
        product_description=body.product_description,
        brand_identity=body.brand_identity,
        target_audience=body.target_audience,
        marketing_objective=body.marketing_objective,
        creative_style=body.creative_style,
        aspect_ratio=body.aspect_ratio,
        output_format=body.output_format,
        budget_limit_usd=body.budget_limit_usd,
        created_at=now,
        updated_at=now,
    )
    session.add(campaign)
    session.flush()
    start_workflow(session, campaign.id)
    return campaign_out(load_campaign(session, campaign.id))


@router.get("/campaigns/{campaign_id}", response_model=CampaignOut)
def get_campaign(campaign_id: str, session: SessionDep) -> CampaignOut:
    return campaign_out(load_campaign(session, campaign_id))


@router.patch("/campaigns/{campaign_id}", response_model=CampaignOut)
def patch_campaign(campaign_id: str, body: CampaignPatch, session: SessionDep) -> CampaignOut:
    campaign = load_campaign(session, campaign_id)
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        return campaign_out(campaign)
    for key, value in changes.items():
        setattr(campaign, key, value)
    campaign.updated_at = utcnow()
    session.flush()
    return campaign_out(load_campaign(session, campaign.id))


@router.post("/campaigns/{campaign_id}/references", response_model=ReferenceOut, status_code=201)
async def add_reference(
    campaign_id: str,
    session: SessionDep,
    settings: SettingsDep,
    storage: StorageDep,
    file: UploadFile = File(...),
) -> ReferenceOut:
    campaign = load_campaign(session, campaign_id)
    if len(campaign.references) >= MAX_REFERENCES:
        raise HTTPException(
            status_code=409,
            detail="A campaign can keep up to 6 reference images.",
        )
    data = await _read_limited(file, settings.muse_max_upload_bytes)
    try:
        media_type, width, height = inspect_image(data, file.content_type)
    except UploadRejected as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    reference_id = new_id()
    key = f"references/{campaign.id}/{reference_id}{extension_for(media_type)}"
    storage.save(key, data)
    reference = ReferenceAsset(
        id=reference_id,
        campaign_id=campaign.id,
        storage_key=key,
        filename=safe_filename(file.filename),
        content_type=media_type,
        width=width,
        height=height,
        byte_size=len(data),
        created_at=utcnow(),
    )
    campaign.updated_at = utcnow()
    session.add(reference)
    session.flush()
    return ReferenceOut.model_validate(reference)


@router.get("/references/{reference_id}/file")
def reference_file(reference_id: str, session: SessionDep, storage: StorageDep) -> FileResponse:
    reference = session.get(ReferenceAsset, reference_id)
    if reference is None:
        raise HTTPException(status_code=404, detail="Reference image not found.")
    try:
        path = storage.path_for(reference.storage_key)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Reference image not found.") from exc
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Reference image not found.")
    return FileResponse(path, media_type=reference.content_type, filename=reference.filename)


@router.post("/campaigns/{campaign_id}/plan", response_model=CampaignOut, status_code=201)
def create_plan(campaign_id: str, body: PlanIn, session: SessionDep) -> CampaignOut:
    campaign = load_campaign(session, campaign_id)
    ensure_editable(campaign)
    for existing in campaign.plans:
        if existing.status != "superseded":
            existing.status = "superseded"
    version = max((plan.version for plan in campaign.plans), default=0) + 1
    now = utcnow()
    plan = CreativePlan(
        id=new_id(),
        campaign_id=campaign.id,
        version=version,
        status=body.status,
        origin="sample",
        concept=body.concept,
        rationale=body.rationale,
        visual_direction=body.visual_direction,
        composition=body.composition,
        lighting=body.lighting,
        palette=list(body.palette),
        recommended_models=[],
        created_at=now,
    )
    session.add(plan)
    apply_plan(session, plan, body)
    campaign.status = "awaiting_approval" if body.status == "pending_approval" else "draft"
    campaign.updated_at = now
    if campaign.workflow is not None and body.status == "pending_approval":
        move_workflow(session, campaign.workflow, "AwaitingPlanApproval", "user")
    session.flush()
    return campaign_out(reload_campaign(session, campaign.id))


@router.post("/campaigns/{campaign_id}/plan/draft", response_model=CampaignOut, status_code=201)
def draft_plan(
    campaign_id: str,
    session: SessionDep,
    request_settings: SettingsDep,
    storage: StorageDep,
) -> CampaignOut:
    campaign = load_campaign(session, campaign_id)
    ensure_editable(campaign)
    draft = _compose(campaign, request_settings, storage, "")
    _save_draft(session, campaign, draft)
    _advance_to_approval(session, campaign)
    session.flush()
    return campaign_out(reload_campaign(session, campaign.id))


@router.post("/plans/{plan_id}/revise", response_model=CampaignOut)
def revise_plan(
    plan_id: str,
    body: ReviseIn,
    session: SessionDep,
    request_settings: SettingsDep,
    storage: StorageDep,
) -> CampaignOut:
    plan = load_plan(session, plan_id)
    if plan.status == "superseded":
        raise HTTPException(status_code=409, detail="This creative plan has been replaced.")
    campaign = load_campaign(session, plan.campaign_id)
    ensure_editable(campaign)
    workflow = campaign.workflow
    if workflow is None or workflow.iteration >= workflow.max_iterations:
        raise HTTPException(status_code=409, detail="This direction has already been revised twice.")
    draft = _compose(campaign, request_settings, storage, body.note, plan)
    _save_draft(session, campaign, draft)
    workflow.iteration += 1
    move_workflow(session, workflow, "PromptRefinement", "agent")
    move_workflow(session, workflow, "AwaitingPlanApproval", "system")
    session.flush()
    return campaign_out(reload_campaign(session, campaign.id))


@router.patch("/plans/{plan_id}", response_model=CampaignOut)
def patch_plan(plan_id: str, body: PlanIn, session: SessionDep) -> CampaignOut:
    plan = load_plan(session, plan_id)
    if plan.status == "superseded":
        raise HTTPException(status_code=409, detail="This creative plan has been replaced.")
    campaign = load_campaign(session, plan.campaign_id)
    ensure_editable(campaign)
    apply_plan(session, plan, body)
    plan.status = "pending_approval"
    now = utcnow()
    campaign.status = "awaiting_approval"
    campaign.updated_at = now
    if campaign.workflow is not None:
        move_workflow(session, campaign.workflow, "AwaitingPlanApproval", "user")
    session.flush()
    return campaign_out(reload_campaign(session, campaign.id))


@router.post("/plans/{plan_id}/approve", response_model=CampaignOut)
def approve_plan(plan_id: str, session: SessionDep) -> CampaignOut:
    plan = load_plan(session, plan_id)
    if plan.status == "superseded":
        raise HTTPException(status_code=409, detail="This creative plan has been replaced.")
    campaign = load_campaign(session, plan.campaign_id)
    ensure_editable(campaign)
    now = utcnow()
    plan.status = "approved"
    campaign.status = "ready"
    campaign.updated_at = now
    if campaign.workflow is not None:
        session.add(
            WorkflowEvent(
                workflow_id=campaign.workflow.id,
                from_state=campaign.workflow.state,
                to_state=campaign.workflow.state,
                actor="user",
                payload={"approved": True},
                created_at=now,
            )
        )
    session.flush()
    return campaign_out(reload_campaign(session, campaign.id))


async def _read_limited(file: UploadFile, limit: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        block = await file.read(1024 * 1024)
        if not block:
            break
        total += len(block)
        if total > limit:
            label = f"{limit // 1_000_000}MB" if limit % 1_000_000 == 0 else f"{limit} bytes"
            raise HTTPException(
                status_code=413,
                detail=f"Reference images must be {label} or smaller.",
            )
        chunks.append(block)
    if total == 0:
        raise HTTPException(
            status_code=415,
            detail="Upload a JPEG, PNG, or WebP image. The file was empty.",
        )
    return b"".join(chunks)
