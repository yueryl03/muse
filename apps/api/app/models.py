"""Persisted campaign, workflow, job, and asset records."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    false,
    func,
    true,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

JSON_COL = JSON().with_variant(JSONB(), "postgresql")

CAMPAIGN_STATUSES = (
    "draft",
    "planning",
    "awaiting_approval",
    "ready",
    "generating",
    "review",
    "delivered",
    "failed",
    "cancelled",
)
PLAN_STATUSES = ("draft", "pending_approval", "approved", "superseded")
JOB_STATUSES = ("queued", "running", "succeeded", "failed", "cancelled", "timed_out")
WORKFLOW_STATES = (
    "BriefAnalysis",
    "CreativePlanning",
    "PromptConstruction",
    "ModelSelection",
    "AwaitingPlanApproval",
    "MediaGeneration",
    "MultimodalEvaluation",
    "PromptRefinement",
    "AwaitingHumanReview",
    "Delivered",
    "Failed",
    "Cancelled",
)
ACTORS = ("system", "agent", "user")
COST_SOURCES = ("reported", "estimated", "simulated", "unknown")


def new_id() -> str:
    return str(uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _in(column: str, values: tuple[str, ...]) -> str:
    listed = ", ".join(f"'{value}'" for value in values)
    return f"{column} in ({listed})"


class Base(DeclarativeBase):
    pass


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaigns: Mapped[list["Campaign"]] = relationship(back_populates="workspace")


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint(_in("status", CAMPAIGN_STATUSES), name="ck_campaigns_status"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    workspace_id: Mapped[str] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft")
    product_description: Mapped[str] = mapped_column(Text, nullable=False)
    brand_identity: Mapped[str] = mapped_column(Text, nullable=False, default="")
    target_audience: Mapped[str] = mapped_column(Text, nullable=False, default="")
    marketing_objective: Mapped[str] = mapped_column(Text, nullable=False, default="")
    creative_style: Mapped[str] = mapped_column(String(64), nullable=False)
    aspect_ratio: Mapped[str] = mapped_column(String(8), nullable=False)
    output_format: Mapped[str] = mapped_column(String(32), nullable=False)
    budget_limit_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    workspace: Mapped[Workspace] = relationship(back_populates="campaigns")
    references: Mapped[list["ReferenceAsset"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="ReferenceAsset.created_at",
    )
    plans: Mapped[list["CreativePlan"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="CreativePlan.version",
    )
    workflow: Mapped["Workflow | None"] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        uselist=False,
    )
    jobs: Mapped[list["GenerationJob"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
    )
    assets: Mapped[list["Asset"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
    )


class ReferenceAsset(Base):
    __tablename__ = "reference_assets"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    filename: Mapped[str] = mapped_column(String(200), nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaign: Mapped[Campaign] = relationship(back_populates="references")


class CreativePlan(Base):
    __tablename__ = "creative_plans"
    __table_args__ = (
        CheckConstraint(_in("status", PLAN_STATUSES), name="ck_creative_plans_status"),
        CheckConstraint("origin in ('sample', 'live')", name="ck_creative_plans_origin"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    concept: Mapped[str] = mapped_column(Text, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    visual_direction: Mapped[str] = mapped_column(Text, nullable=False, default="")
    composition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    lighting: Mapped[str] = mapped_column(Text, nullable=False, default="")
    palette: Mapped[list] = mapped_column(JSON_COL, nullable=False, default=list)
    recommended_models: Mapped[list] = mapped_column(JSON_COL, nullable=False, default=list)
    origin: Mapped[str] = mapped_column(String(16), nullable=False, default="sample")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaign: Mapped[Campaign] = relationship(back_populates="plans")
    prompts: Mapped[list["GenerationPrompt"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        order_by="GenerationPrompt.id",
    )


class GenerationPrompt(Base):
    __tablename__ = "generation_prompts"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    creative_plan_id: Mapped[str] = mapped_column(
        ForeignKey("creative_plans.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(200), nullable=False)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False)
    positive_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    negative_prompt: Mapped[str | None] = mapped_column(Text)
    parameters: Mapped[dict] = mapped_column(JSON_COL, nullable=False, default=dict)

    plan: Mapped[CreativePlan] = relationship(back_populates="prompts")


class Workflow(Base):
    __tablename__ = "workflows"
    __table_args__ = (
        CheckConstraint(_in("state", WORKFLOW_STATES), name="ck_workflows_state"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), unique=True
    )
    state: Mapped[str] = mapped_column(String(40), nullable=False)
    iteration: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_iterations: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaign: Mapped[Campaign] = relationship(back_populates="workflow")
    events: Mapped[list["WorkflowEvent"]] = relationship(
        back_populates="workflow",
        cascade="all, delete-orphan",
        order_by="WorkflowEvent.created_at",
    )
    jobs: Mapped[list["GenerationJob"]] = relationship(back_populates="workflow")


class WorkflowEvent(Base):
    __tablename__ = "workflow_events"
    __table_args__ = (
        CheckConstraint(_in("actor", ACTORS), name="ck_workflow_events_actor"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    workflow_id: Mapped[str] = mapped_column(
        ForeignKey("workflows.id", ondelete="CASCADE"), index=True
    )
    from_state: Mapped[str | None] = mapped_column(String(40))
    to_state: Mapped[str] = mapped_column(String(40), nullable=False)
    actor: Mapped[str] = mapped_column(String(16), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON_COL, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    workflow: Mapped[Workflow] = relationship(back_populates="events")


class GenerationJob(Base):
    __tablename__ = "generation_jobs"
    __table_args__ = (
        CheckConstraint(_in("status", JOB_STATUSES), name="ck_generation_jobs_status"),
        CheckConstraint(
            "modality in ('image', 'video')", name="ck_generation_jobs_modality"
        ),
        CheckConstraint(
            f"cost_source is null or {_in('cost_source', COST_SOURCES)}",
            name="ck_generation_jobs_cost_source",
        ),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    workflow_id: Mapped[str | None] = mapped_column(
        ForeignKey("workflows.id", ondelete="SET NULL"), index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(200), nullable=False)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False)
    modality: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="queued")
    prompt_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    parameters: Mapped[dict] = mapped_column(JSON_COL, nullable=False, default=dict)
    reference_asset_ids: Mapped[list] = mapped_column(JSON_COL, nullable=False, default=list)
    estimated_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    actual_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    cost_source: Mapped[str | None] = mapped_column(String(16))
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    provider_request_id: Mapped[str | None] = mapped_column(String(200))
    error_code: Mapped[str | None] = mapped_column(String(64))
    error_message: Mapped[str | None] = mapped_column(Text)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaign: Mapped[Campaign] = relationship(back_populates="jobs")
    workflow: Mapped[Workflow | None] = relationship(back_populates="jobs")
    assets: Mapped[list["Asset"]] = relationship(back_populates="job")
    usage: Mapped[list["ApiUsage"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (
        CheckConstraint(
            "kind in ('image', 'video', 'audio')", name="ck_assets_kind"
        ),
        CheckConstraint("origin in ('sample', 'live')", name="ck_assets_origin"),
    )

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    campaign_id: Mapped[str] = mapped_column(
        ForeignKey("campaigns.id", ondelete="CASCADE"), index=True
    )
    job_id: Mapped[str | None] = mapped_column(
        ForeignKey("generation_jobs.id", ondelete="SET NULL"), index=True
    )
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    origin: Mapped[str] = mapped_column(String(16), nullable=False)
    layer_stack: Mapped[dict | None] = mapped_column(JSON_COL, nullable=True)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    favourite: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    campaign: Mapped[Campaign] = relationship(back_populates="assets")
    job: Mapped[GenerationJob | None] = relationship(back_populates="assets")
    evaluations: Mapped[list["Evaluation"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )
    feedback: Mapped[list["HumanFeedback"]] = relationship(
        back_populates="asset", cascade="all, delete-orphan"
    )


class Evaluation(Base):
    __tablename__ = "evaluations"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    asset_id: Mapped[str] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    evaluator_model: Mapped[str] = mapped_column(String(200), nullable=False)
    heuristic: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=true()
    )
    scores: Mapped[dict] = mapped_column(JSON_COL, nullable=False, default=dict)
    rationale: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    asset: Mapped[Asset] = relationship(back_populates="evaluations")


class HumanFeedback(Base):
    __tablename__ = "human_feedback"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    asset_id: Mapped[str] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    selected: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    comment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    asset: Mapped[Asset] = relationship(back_populates="feedback")


class ApiUsage(Base):
    __tablename__ = "api_usage"

    id: Mapped[str] = mapped_column(String(80), primary_key=True, default=new_id)
    job_id: Mapped[str] = mapped_column(
        ForeignKey("generation_jobs.id", ondelete="CASCADE"), index=True
    )
    provider: Mapped[str] = mapped_column(String(200), nullable=False)
    model_id: Mapped[str] = mapped_column(String(200), nullable=False)
    metric: Mapped[str] = mapped_column(String(64), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), nullable=False)
    cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    simulated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, server_default=func.now()
    )

    job: Mapped[GenerationJob] = relationship(back_populates="usage")
