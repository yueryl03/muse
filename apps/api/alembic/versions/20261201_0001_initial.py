"""Initial campaign, workflow, job, and asset schema."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261201_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON = postgresql.JSONB(astext_type=sa.Text())


def upgrade() -> None:
    op.create_table(
        "workspaces",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "campaigns",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("workspace_id", sa.String(80), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("product_description", sa.Text(), nullable=False),
        sa.Column("brand_identity", sa.Text(), nullable=False),
        sa.Column("target_audience", sa.Text(), nullable=False),
        sa.Column("marketing_objective", sa.Text(), nullable=False),
        sa.Column("creative_style", sa.String(64), nullable=False),
        sa.Column("aspect_ratio", sa.String(8), nullable=False),
        sa.Column("output_format", sa.String(32), nullable=False),
        sa.Column("budget_limit_usd", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status in ('draft', 'planning', 'awaiting_approval', 'ready', 'generating', 'review', 'delivered', 'failed', 'cancelled')",
            name="ck_campaigns_status",
        ),
    )
    op.create_index("ix_campaigns_workspace_id", "campaigns", ["workspace_id"])
    op.create_table(
        "reference_assets",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("campaign_id", sa.String(80), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False),
        sa.Column("filename", sa.String(200), nullable=False),
        sa.Column("content_type", sa.String(64), nullable=False),
        sa.Column("width", sa.Integer()),
        sa.Column("height", sa.Integer()),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_reference_assets_campaign_id", "reference_assets", ["campaign_id"])
    op.create_table(
        "creative_plans",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("campaign_id", sa.String(80), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("concept", sa.Text(), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("visual_direction", sa.Text(), nullable=False),
        sa.Column("composition", sa.Text(), nullable=False),
        sa.Column("lighting", sa.Text(), nullable=False),
        sa.Column("palette", JSON, nullable=False),
        sa.Column("recommended_models", JSON, nullable=False),
        sa.Column("origin", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status in ('draft', 'pending_approval', 'approved', 'superseded')",
            name="ck_creative_plans_status",
        ),
        sa.CheckConstraint("origin in ('sample', 'live')", name="ck_creative_plans_origin"),
    )
    op.create_index("ix_creative_plans_campaign_id", "creative_plans", ["campaign_id"])
    op.create_table(
        "generation_prompts",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("creative_plan_id", sa.String(80), sa.ForeignKey("creative_plans.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(200), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("positive_prompt", sa.Text(), nullable=False),
        sa.Column("negative_prompt", sa.Text()),
        sa.Column("parameters", JSON, nullable=False),
    )
    op.create_index("ix_generation_prompts_creative_plan_id", "generation_prompts", ["creative_plan_id"])
    op.create_table(
        "workflows",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("campaign_id", sa.String(80), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("state", sa.String(40), nullable=False),
        sa.Column("iteration", sa.Integer(), nullable=False),
        sa.Column("max_iterations", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "state in ('BriefAnalysis', 'CreativePlanning', 'PromptConstruction', 'ModelSelection', 'AwaitingPlanApproval', 'MediaGeneration', 'MultimodalEvaluation', 'PromptRefinement', 'AwaitingHumanReview', 'Delivered', 'Failed', 'Cancelled')",
            name="ck_workflows_state",
        ),
        sa.UniqueConstraint("campaign_id", name="uq_workflows_campaign_id"),
    )
    op.create_table(
        "workflow_events",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("workflow_id", sa.String(80), sa.ForeignKey("workflows.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_state", sa.String(40)),
        sa.Column("to_state", sa.String(40), nullable=False),
        sa.Column("actor", sa.String(16), nullable=False),
        sa.Column("payload", JSON, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("actor in ('system', 'agent', 'user')", name="ck_workflow_events_actor"),
    )
    op.create_index("ix_workflow_events_workflow_id", "workflow_events", ["workflow_id"])
    op.create_table(
        "generation_jobs",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("campaign_id", sa.String(80), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("workflow_id", sa.String(80), sa.ForeignKey("workflows.id", ondelete="SET NULL")),
        sa.Column("idempotency_key", sa.String(200), nullable=False),
        sa.Column("provider", sa.String(200), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("modality", sa.String(16), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("prompt_snapshot", sa.Text(), nullable=False),
        sa.Column("parameters", JSON, nullable=False),
        sa.Column("reference_asset_ids", JSON, nullable=False),
        sa.Column("estimated_cost_usd", sa.Numeric(12, 4)),
        sa.Column("actual_cost_usd", sa.Numeric(12, 4)),
        sa.Column("cost_source", sa.String(16)),
        sa.Column("latency_ms", sa.Integer()),
        sa.Column("provider_request_id", sa.String(200)),
        sa.Column("error_code", sa.String(64)),
        sa.Column("error_message", sa.Text()),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status in ('queued', 'running', 'succeeded', 'failed', 'cancelled', 'timed_out')",
            name="ck_generation_jobs_status",
        ),
        sa.CheckConstraint("modality in ('image', 'video')", name="ck_generation_jobs_modality"),
        sa.CheckConstraint(
            "cost_source is null or cost_source in ('reported', 'estimated', 'simulated', 'unknown')",
            name="ck_generation_jobs_cost_source",
        ),
        sa.UniqueConstraint("idempotency_key", name="uq_generation_jobs_idempotency_key"),
    )
    op.create_index("ix_generation_jobs_campaign_id", "generation_jobs", ["campaign_id"])
    op.create_index("ix_generation_jobs_workflow_id", "generation_jobs", ["workflow_id"])
    op.create_table(
        "assets",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("campaign_id", sa.String(80), sa.ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False),
        sa.Column("job_id", sa.String(80), sa.ForeignKey("generation_jobs.id", ondelete="SET NULL")),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("origin", sa.String(16), nullable=False),
        sa.Column("storage_key", sa.String(500), nullable=False),
        sa.Column("mime_type", sa.String(64), nullable=False),
        sa.Column("width", sa.Integer()),
        sa.Column("height", sa.Integer()),
        sa.Column("duration_ms", sa.Integer()),
        sa.Column("favourite", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("kind in ('image', 'video', 'audio')", name="ck_assets_kind"),
        sa.CheckConstraint("origin in ('sample', 'live')", name="ck_assets_origin"),
    )
    op.create_index("ix_assets_campaign_id", "assets", ["campaign_id"])
    op.create_index("ix_assets_job_id", "assets", ["job_id"])
    op.create_table(
        "evaluations",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("asset_id", sa.String(80), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("evaluator_model", sa.String(200), nullable=False),
        sa.Column("heuristic", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("scores", JSON, nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_evaluations_asset_id", "evaluations", ["asset_id"])
    op.create_table(
        "human_feedback",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("asset_id", sa.String(80), sa.ForeignKey("assets.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("selected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_human_feedback_asset_id", "human_feedback", ["asset_id"])
    op.create_table(
        "api_usage",
        sa.Column("id", sa.String(80), primary_key=True),
        sa.Column("job_id", sa.String(80), sa.ForeignKey("generation_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(200), nullable=False),
        sa.Column("model_id", sa.String(200), nullable=False),
        sa.Column("metric", sa.String(64), nullable=False),
        sa.Column("quantity", sa.Numeric(14, 4), nullable=False),
        sa.Column("cost_usd", sa.Numeric(12, 4)),
        sa.Column("simulated", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_api_usage_job_id", "api_usage", ["job_id"])


def downgrade() -> None:
    for name in (
        "api_usage",
        "human_feedback",
        "evaluations",
        "assets",
        "generation_jobs",
        "workflow_events",
        "workflows",
        "generation_prompts",
        "creative_plans",
        "reference_assets",
        "campaigns",
        "workspaces",
    ):
        op.drop_table(name)
