"""The single demo workspace, and the labelled sample campaigns."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Campaign,
    CreativePlan,
    GenerationPrompt,
    Workflow,
    WorkflowEvent,
    Workspace,
    utcnow,
)

WORKSPACE_ID = "ws-muse"
WORKSPACE_NAME = "Muse Studio"


def seed_workspace(session: Session) -> Workspace:
    existing = session.get(Workspace, WORKSPACE_ID)
    if existing is not None:
        return existing
    workspace = Workspace(id=WORKSPACE_ID, name=WORKSPACE_NAME, created_at=utcnow())
    session.add(workspace)
    session.flush()
    return workspace


def seed_sample_campaigns(session: Session) -> None:
    count = session.scalar(select(func.count()).select_from(Campaign))
    if count:
        return
    for spec in SAMPLE_CAMPAIGNS:
        _insert_sample(session, spec)
    session.flush()


def _at(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _insert_sample(session: Session, spec: dict) -> None:
    created = _at(spec["updated_at"])
    campaign = Campaign(
        id=spec["id"],
        workspace_id=WORKSPACE_ID,
        name=spec["name"],
        status=spec["status"],
        product_description=spec["product_description"],
        brand_identity=spec["brand_identity"],
        target_audience=spec["target_audience"],
        marketing_objective=spec["marketing_objective"],
        creative_style=spec["creative_style"],
        aspect_ratio=spec["aspect_ratio"],
        output_format=spec["output_format"],
        budget_limit_usd=Decimal(spec["budget"]),
        created_at=created,
        updated_at=created,
    )
    plan_spec = spec["plan"]
    plan = CreativePlan(
        id=f"{spec['id']}-plan",
        campaign_id=spec["id"],
        version=1,
        status=plan_spec["status"],
        concept=plan_spec["concept"],
        rationale=plan_spec["rationale"],
        visual_direction=plan_spec["visual_direction"],
        composition=plan_spec["composition"],
        lighting=plan_spec["lighting"],
        palette=plan_spec["palette"],
        recommended_models=plan_spec["recommended_models"],
        origin="sample",
        created_at=created,
    )
    prompts = []
    for index, prompt in enumerate(plan_spec["prompts"]):
        prompts.append(
            GenerationPrompt(
                id=f"{plan.id}:{index:02d}",
                creative_plan_id=plan.id,
                provider=prompt["provider"],
                model_id=prompt["model_id"],
                positive_prompt=prompt["positive_prompt"],
                negative_prompt=prompt["negative_prompt"],
                parameters={},
            )
        )
    workflow = Workflow(
        id=f"{spec['id']}-workflow",
        campaign_id=spec["id"],
        state=spec["workflow_state"],
        iteration=0,
        max_iterations=2,
        created_at=created,
        updated_at=created,
    )
    event = WorkflowEvent(
        id=f"{spec['id']}-event",
        workflow_id=workflow.id,
        from_state=None,
        to_state=spec["workflow_state"],
        actor="system",
        payload={"origin": "sample"},
        created_at=created,
    )
    session.add(campaign)
    session.add(plan)
    session.add_all(prompts)
    session.add(workflow)
    session.add(event)


SAMPLE_CAMPAIGNS = [
    {
        "id": "atelier-no-12",
        "name": "Atelier No. 12",
        "status": "awaiting_approval",
        "workflow_state": "AwaitingPlanApproval",
        "product_description": "A 50ml fluted glass perfume with a matte charcoal cap and a cream letterpress label.",
        "brand_identity": "Warm stone, unlacquered brass, and a serif wordmark.",
        "target_audience": "Department store beauty buyers and the brand's existing clients.",
        "marketing_objective": "Launch the extrait concentration with a print and paid social set.",
        "creative_style": "luxury-editorial",
        "aspect_ratio": "4:5",
        "output_format": "image-set",
        "budget": "40.00",
        "updated_at": "2026-11-28T09:00:00+00:00",
        "plan": {
            "status": "pending_approval",
            "concept": "Treat the bottle as a magazine cover: one object, a stone ground, and enough quiet for the name.",
            "rationale": "The extrait needs to feel rarer than the eau de parfum already in market. A crowded lifestyle scene would pull attention off the glass.",
            "visual_direction": "Editorial still life. Fluted glass, matte charcoal cap, cream label. Warm stone and a hint of brass. No flowers.",
            "composition": "4:5 frame. Bottle on the left third, cap fully visible, label square to camera. The right field stays empty for the collection name.",
            "lighting": "Soft north light with a warm rim along the right edge of the glass so the fluting reads.",
            "palette": ["#F3EEE6", "#1E1A16", "#7A5C45", "#C4A484"],
            "recommended_models": [
                {
                    "provider": "Ark",
                    "model_id": "dola-seedream-5-5-261028",
                    "reason": "Reference images of the bottle and cap are available, and Seedream accepts reference images.",
                },
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "reason": "A second still model gives the team a comparison on the same brief.",
                },
            ],
            "prompts": [
                {
                    "provider": "Ark",
                    "model_id": "dola-seedream-5-5-261028",
                    "positive_prompt": "Luxury editorial photograph of a 50ml fluted glass perfume, matte charcoal cap, cream letterpress label, faithful to the reference images. Warm stone ground, hint of unlacquered brass, generous empty field on the right. Soft north light, warm rim on the glass. Aspect ratio 4:5.",
                    "negative_prompt": "flowers, extra bottles, warped label, glossy cap, cluttered tabletop",
                },
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "positive_prompt": "Luxury editorial product photograph, fluted perfume bottle with a matte charcoal cap and cream label. Stone ground, brass accent, empty field for type. Soft north light and a warm rim. Keep the bottle geometry faithful to the reference. Aspect ratio 4:5.",
                    "negative_prompt": "misshapen glass, unreadable label, plastic highlights, crowded props",
                },
            ],
        },
    },
    {
        "id": "hale-stoneware",
        "name": "Hale stoneware",
        "status": "delivered",
        "workflow_state": "Delivered",
        "product_description": "A low pouring bowl in speckled oatmeal clay with a raw foot.",
        "brand_identity": "Quiet utility. No logo on the vessel. Paper band only.",
        "target_audience": "Design-led home shops and their mailing list.",
        "marketing_objective": "Announce the autumn firing to the wholesale list.",
        "creative_style": "minimalist",
        "aspect_ratio": "1:1",
        "output_format": "still",
        "budget": "18.00",
        "updated_at": "2026-11-21T11:00:00+00:00",
        "plan": {
            "status": "approved",
            "concept": "One bowl, an open ground, and the clay doing the talking.",
            "rationale": "Wholesale buyers need the profile and the speckle. A styled room would hide the foot.",
            "visual_direction": "Minimalist catalogue frame. Oatmeal clay, raw foot, seamless warm ground.",
            "composition": "Square frame. Bowl centred, foot visible, no props.",
            "lighting": "Even light with a faint contact shadow.",
            "palette": ["#F7F4EF", "#E7E1D8", "#1E1A16", "#8A8178"],
            "recommended_models": [
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "reason": "The frame is prompt-led and the object is simple.",
                }
            ],
            "prompts": [
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "positive_prompt": "Minimalist product photograph of a low speckled oatmeal stoneware pouring bowl, raw foot visible, seamless warm ground, faint contact shadow. No logo. Square frame.",
                    "negative_prompt": "glossy glaze, pattern, hands, flowers, warped rim",
                }
            ],
        },
    },
    {
        "id": "northline-field",
        "name": "Northline Field",
        "status": "review",
        "workflow_state": "AwaitingHumanReview",
        "product_description": "A 38mm field watch with a black dial, bronze hands, and a leather strap.",
        "brand_identity": "Instrument maker. Navy, bronze, and plain type.",
        "target_audience": "Men and women who buy tools they intend to keep.",
        "marketing_objective": "Support a short film and a homepage hero.",
        "creative_style": "cinematic",
        "aspect_ratio": "16:9",
        "output_format": "short-video",
        "budget": "80.00",
        "updated_at": "2026-11-26T18:30:00+00:00",
        "plan": {
            "status": "approved",
            "concept": "The watch as an instrument on a dark bench, ready to move into a six-second push-in.",
            "rationale": "The film needs a still that can survive as a first frame. The dial must stay legible.",
            "visual_direction": "Cinematic low key. Black dial, bronze hands, leather strap falling out of the pool of light.",
            "composition": "16:9. Dial on the right third. Space on the left for a later title.",
            "lighting": "One practical pool of light, falloff into charcoal.",
            "palette": ["#141210", "#3A342E", "#C4A484", "#F3EEE6"],
            "recommended_models": [
                {
                    "provider": "Ark",
                    "model_id": "dola-seedream-5-5-261028",
                    "reason": "Dial and case references need to hold through the still.",
                }
            ],
            "prompts": [
                {
                    "provider": "Ark",
                    "model_id": "dola-seedream-5-5-261028",
                    "positive_prompt": "Cinematic product still of a 38mm field watch, black dial, bronze hands, leather strap, faithful to the reference. Dark bench, one practical light, 16:9, empty field on the left.",
                    "negative_prompt": "extra watches, chrome sports case, unreadable indices, neon grade",
                }
            ],
        },
    },
    {
        "id": "lumen-serum",
        "name": "Lumen serum",
        "status": "draft",
        "workflow_state": "BriefAnalysis",
        "product_description": "A 30ml frosted glass dropper of pale green serum with a white collar.",
        "brand_identity": "Clinical calm. Ivory, sage, and a small sans wordmark.",
        "target_audience": "Skincare shoppers comparing textures on a product page.",
        "marketing_objective": "Replace the current pack shot on the product page.",
        "creative_style": "product-photography",
        "aspect_ratio": "1:1",
        "output_format": "still",
        "budget": "12.00",
        "updated_at": "2026-11-29T08:10:00+00:00",
        "plan": {
            "status": "draft",
            "concept": "A clear pack shot the page can crop without losing the dropper.",
            "rationale": "The current photograph clips the bulb. The replacement has to show the full object and the sage liquid.",
            "visual_direction": "Seamless ivory ground, frosted glass, pale sage liquid, white collar.",
            "composition": "Square. Bottle vertical and fully in frame, including the bulb.",
            "lighting": "Large soft source, neutral, faint contact shadow.",
            "palette": ["#F6F3EE", "#FFFFFF", "#C9D5CC", "#1E1A16"],
            "recommended_models": [
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "reason": "Catalogue clarity is the requirement, and the brief is a single object.",
                }
            ],
            "prompts": [
                {
                    "provider": "Black Forest Labs",
                    "model_id": "flux-2-pro",
                    "positive_prompt": "Studio product photograph of a 30ml frosted glass dropper bottle, pale sage serum, white collar, full bulb in frame, seamless ivory ground, neutral soft light. Square.",
                    "negative_prompt": "cropped bulb, coloured gel light, water droplets, extra bottles",
                }
            ],
        },
    },
]
