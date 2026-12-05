"""Request and response bodies for the campaign API."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import Campaign, CreativePlan, GenerationJob

StyleId = Literal[
    "luxury-editorial",
    "minimalist",
    "cinematic",
    "lifestyle",
    "product-photography",
    "social-advertising",
]
AspectRatio = Literal["1:1", "4:5", "3:4", "16:9", "9:16"]
OutputFormat = Literal["still", "image-set", "short-video"]
CampaignStatus = Literal[
    "draft",
    "planning",
    "awaiting_approval",
    "ready",
    "generating",
    "review",
    "delivered",
    "failed",
    "cancelled",
]


def _strip(value: str) -> str:
    return value.strip()


def _money(value: Decimal | float | int | str) -> Decimal:
    quantized = Decimal(str(value)).quantize(Decimal("0.01"))
    if quantized < 0 or quantized > Decimal("1000000"):
        raise ValueError("Budget must be between 0 and 1000000 USD.")
    return quantized


class CampaignIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    product_description: str = Field(min_length=1, max_length=8000)
    brand_identity: str = Field(default="", max_length=8000)
    target_audience: str = Field(default="", max_length=8000)
    marketing_objective: str = Field(default="", max_length=8000)
    creative_style: StyleId
    aspect_ratio: AspectRatio
    output_format: OutputFormat
    budget_limit_usd: Decimal = Field(ge=0, le=1_000_000)

    @field_validator(
        "name",
        "product_description",
        "brand_identity",
        "target_audience",
        "marketing_objective",
    )
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip(value)

    @field_validator("budget_limit_usd", mode="before")
    @classmethod
    def budget(cls, value: Decimal | float | int | str) -> Decimal:
        return _money(value)


class CampaignPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    product_description: str | None = Field(default=None, min_length=1, max_length=8000)
    brand_identity: str | None = Field(default=None, max_length=8000)
    target_audience: str | None = Field(default=None, max_length=8000)
    marketing_objective: str | None = Field(default=None, max_length=8000)
    creative_style: StyleId | None = None
    aspect_ratio: AspectRatio | None = None
    output_format: OutputFormat | None = None
    budget_limit_usd: Decimal | None = Field(default=None, ge=0, le=1_000_000)

    @field_validator(
        "name",
        "product_description",
        "brand_identity",
        "target_audience",
        "marketing_objective",
    )
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _strip(value)

    @field_validator("budget_limit_usd", mode="before")
    @classmethod
    def budget(cls, value: Decimal | float | int | str | None) -> Decimal | None:
        if value is None:
            return None
        return _money(value)


class PromptIn(BaseModel):
    provider: str = Field(min_length=1, max_length=200)
    model_id: str = Field(min_length=1, max_length=200)
    positive_prompt: str = Field(min_length=1, max_length=20000)
    negative_prompt: str | None = Field(default=None, max_length=20000)
    parameters: dict = Field(default_factory=dict)

    @field_validator("provider", "model_id", "positive_prompt")
    @classmethod
    def strip_required(cls, value: str) -> str:
        return _strip(value)

    @field_validator("negative_prompt")
    @classmethod
    def blank_negative(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ModelRecommendationIn(BaseModel):
    provider: str = Field(min_length=1, max_length=200)
    model_id: str = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("provider", "model_id", "reason")
    @classmethod
    def strip_required(cls, value: str) -> str:
        return _strip(value)


class PlanIn(BaseModel):
    concept: str = Field(min_length=1, max_length=8000)
    rationale: str = Field(default="", max_length=8000)
    visual_direction: str = Field(default="", max_length=8000)
    composition: str = Field(default="", max_length=8000)
    lighting: str = Field(default="", max_length=8000)
    palette: list[str] = Field(default_factory=list, max_length=12)
    recommended_models: list[ModelRecommendationIn] = Field(default_factory=list, max_length=8)
    prompts: list[PromptIn] = Field(default_factory=list, max_length=8)
    status: Literal["draft", "pending_approval"] = "pending_approval"

    @field_validator("concept", "rationale", "visual_direction", "composition", "lighting")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip(value)

    @field_validator("palette")
    @classmethod
    def palette_items(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            colour = item.strip()
            if not colour or len(colour) > 32:
                raise ValueError("Palette entries must be 1 to 32 characters.")
            cleaned.append(colour)
        return cleaned


class GenerationIn(BaseModel):
    campaign_id: str = Field(min_length=1, max_length=80)
    provider: str = Field(min_length=1, max_length=200)
    model_id: str = Field(min_length=1, max_length=200)
    modality: Literal["image", "video"]
    prompt_snapshot: str = Field(min_length=1, max_length=20000)
    parameters: dict = Field(default_factory=dict)
    reference_asset_ids: list[str] = Field(default_factory=list, max_length=6)

    @field_validator("provider", "model_id", "prompt_snapshot", "campaign_id")
    @classmethod
    def strip_required(cls, value: str) -> str:
        return _strip(value)


class ReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    content_type: str
    width: int | None
    height: int | None
    byte_size: int
    created_at: datetime


class PromptOut(BaseModel):
    provider: str
    model_id: str
    positive_prompt: str
    negative_prompt: str | None
    parameters: dict


class PlanOut(BaseModel):
    id: str
    version: int
    status: str
    origin: str
    concept: str
    rationale: str
    visual_direction: str
    composition: str
    lighting: str
    palette: list[str]
    recommended_models: list[dict]
    prompts: list[PromptOut]
    created_at: datetime


class CampaignOut(BaseModel):
    id: str
    workspace_id: str
    name: str
    status: CampaignStatus
    product_description: str
    brand_identity: str
    target_audience: str
    marketing_objective: str
    creative_style: str
    aspect_ratio: str
    output_format: str
    budget_limit_usd: float
    created_at: datetime
    updated_at: datetime
    references: list[ReferenceOut]
    plan: PlanOut | None
    revisions_used: int = 0
    revisions_max: int = 2


class ReviseIn(BaseModel):
    note: str = Field(default="", max_length=4000)

    @field_validator("note")
    @classmethod
    def strip_note(cls, value: str) -> str:
        return _strip(value)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    workflow_id: str | None
    idempotency_key: str
    provider: str
    model_id: str
    modality: str
    status: str
    prompt_snapshot: str
    parameters: dict
    reference_asset_ids: list
    estimated_cost_usd: float | None
    actual_cost_usd: float | None
    cost_source: str | None
    latency_ms: int | None
    provider_request_id: str | None
    error_code: str | None
    error_message: str | None
    attempt: int
    max_attempts: int
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime

    @field_validator("estimated_cost_usd", "actual_cost_usd", mode="before")
    @classmethod
    def money_out(cls, value: Decimal | float | None) -> float | None:
        if value is None:
            return None
        return float(value)


class AssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    campaign_id: str
    job_id: str | None
    kind: str
    origin: str
    mime_type: str
    width: int | None
    height: int | None
    duration_ms: int | None
    favourite: bool
    created_at: datetime


def latest_plan(campaign: Campaign) -> CreativePlan | None:
    current = [plan for plan in campaign.plans if plan.status != "superseded"]
    if not current:
        return None
    return max(current, key=lambda plan: plan.version)


def plan_out(plan: CreativePlan) -> PlanOut:
    return PlanOut(
        id=plan.id,
        version=plan.version,
        status=plan.status,
        origin=plan.origin,
        concept=plan.concept,
        rationale=plan.rationale,
        visual_direction=plan.visual_direction,
        composition=plan.composition,
        lighting=plan.lighting,
        palette=list(plan.palette or []),
        recommended_models=list(plan.recommended_models or []),
        prompts=[
            PromptOut(
                provider=prompt.provider,
                model_id=prompt.model_id,
                positive_prompt=prompt.positive_prompt,
                negative_prompt=prompt.negative_prompt,
                parameters=dict(prompt.parameters or {}),
            )
            for prompt in plan.prompts
        ],
        created_at=plan.created_at,
    )


def campaign_out(campaign: Campaign) -> CampaignOut:
    plan = latest_plan(campaign)
    return CampaignOut(
        id=campaign.id,
        workspace_id=campaign.workspace_id,
        name=campaign.name,
        status=campaign.status,  # type: ignore[arg-type]
        product_description=campaign.product_description,
        brand_identity=campaign.brand_identity,
        target_audience=campaign.target_audience,
        marketing_objective=campaign.marketing_objective,
        creative_style=campaign.creative_style,
        aspect_ratio=campaign.aspect_ratio,
        output_format=campaign.output_format,
        budget_limit_usd=float(campaign.budget_limit_usd),
        created_at=campaign.created_at,
        updated_at=campaign.updated_at,
        references=[ReferenceOut.model_validate(item) for item in campaign.references],
        plan=plan_out(plan) if plan else None,
        revisions_used=campaign.workflow.iteration if campaign.workflow is not None else 0,
        revisions_max=campaign.workflow.max_iterations if campaign.workflow is not None else 2,
    )


def job_out(job: GenerationJob) -> JobOut:
    return JobOut.model_validate(job)


class EvaluationOut(BaseModel):
    id: str
    asset_id: str
    evaluator_model: str
    heuristic: bool
    scores: dict[str, float]
    mean: float
    passed: bool
    rationale: str
    created_at: datetime


class FeedbackIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    selected: bool = False
    comment: str = Field(default="", max_length=4000)

    @field_validator("comment")
    @classmethod
    def strip_comment(cls, value: str) -> str:
        return _strip(value)


class FeedbackOut(BaseModel):
    id: str
    asset_id: str
    rating: int
    selected: bool
    comment: str
    created_at: datetime
    campaign_status: str
    workflow_state: str | None
    refinement: Literal["accepted", "available", "limit"]


class FeedbackBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rating: int
    selected: bool
    comment: str
    created_at: datetime


class ComparisonIn(BaseModel):
    asset_ids: list[str] = Field(min_length=2, max_length=4)

    @field_validator("asset_ids")
    @classmethod
    def strip_ids(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip() for item in value]
        if any(not item for item in cleaned):
            raise ValueError("Each asset id is required.")
        return cleaned


class ComparisonSide(BaseModel):
    asset: AssetOut
    provider: str | None
    model_id: str | None
    latency_ms: int | None
    cost_usd: float | None
    cost_source: str | None
    evaluation: EvaluationOut | None
    feedback: FeedbackBrief | None


class ComparisonOut(BaseModel):
    campaign_id: str
    heuristic: bool
    sides: list[ComparisonSide]
