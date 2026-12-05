"""Heuristic evaluation, human feedback, and side-by-side comparison."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.deps import SessionDep
from app.evaluator import SCORE_KEYS, mean_score, passed
from app.models import Asset, Campaign, Evaluation, GenerationJob, HumanFeedback, WorkflowEvent, new_id, utcnow
from app.schemas import (
    AssetOut,
    ComparisonIn,
    ComparisonOut,
    ComparisonSide,
    EvaluationOut,
    FeedbackBrief,
    FeedbackIn,
    FeedbackOut,
)

router = APIRouter(prefix="/v1")


def evaluation_out(row: Evaluation) -> EvaluationOut:
    scores = {key: float(row.scores[key]) for key in SCORE_KEYS}
    return EvaluationOut(
        id=row.id,
        asset_id=row.asset_id,
        evaluator_model=row.evaluator_model,
        heuristic=row.heuristic,
        scores=scores,
        mean=mean_score(scores),
        passed=passed(scores),
        rationale=row.rationale,
        created_at=row.created_at,
    )


def _latest_evaluation(session: SessionDep, asset_id: str) -> Evaluation | None:
    return session.scalar(
        select(Evaluation)
        .where(Evaluation.asset_id == asset_id)
        .order_by(Evaluation.created_at.desc(), Evaluation.id.desc())
    )


def _latest_feedback(session: SessionDep, asset_id: str) -> HumanFeedback | None:
    return session.scalar(
        select(HumanFeedback)
        .where(HumanFeedback.asset_id == asset_id)
        .order_by(HumanFeedback.created_at.desc(), HumanFeedback.id.desc())
    )


@router.get("/assets/{asset_id}/evaluation", response_model=EvaluationOut)
def get_evaluation(asset_id: str, session: SessionDep) -> EvaluationOut:
    asset = session.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    row = _latest_evaluation(session, asset_id)
    if row is None:
        raise HTTPException(status_code=404, detail="No heuristic score was recorded for this image.")
    return evaluation_out(row)


@router.post("/assets/{asset_id}/feedback", response_model=FeedbackOut)
def add_feedback(asset_id: str, body: FeedbackIn, session: SessionDep) -> FeedbackOut:
    asset = session.scalar(
        select(Asset).where(Asset.id == asset_id).options(selectinload(Asset.campaign).selectinload(Campaign.workflow))
    )
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found.")
    campaign = asset.campaign
    if body.selected and campaign.status not in {"review", "delivered"}:
        raise HTTPException(
            status_code=409,
            detail="Select an output after an image is in review.",
        )
    if not body.selected and campaign.status != "review":
        raise HTTPException(
            status_code=409,
            detail="Request changes while the campaign is in review.",
        )

    if body.selected:
        previous = session.scalars(
            select(HumanFeedback)
            .join(Asset, HumanFeedback.asset_id == Asset.id)
            .where(Asset.campaign_id == campaign.id, HumanFeedback.selected.is_(True))
        ).all()
        for row in previous:
            row.selected = False

    feedback = HumanFeedback(
        id=new_id(),
        asset_id=asset.id,
        rating=body.rating,
        selected=body.selected,
        comment=body.comment,
        created_at=utcnow(),
    )
    session.add(feedback)
    refinement = _apply_feedback(session, campaign, body)
    session.flush()
    workflow = campaign.workflow
    return FeedbackOut(
        id=feedback.id,
        asset_id=feedback.asset_id,
        rating=feedback.rating,
        selected=feedback.selected,
        comment=feedback.comment,
        created_at=feedback.created_at,
        campaign_status=campaign.status,
        workflow_state=workflow.state if workflow is not None else None,
        refinement=refinement,
    )


def _apply_feedback(session: SessionDep, campaign: Campaign, body: FeedbackIn) -> str:
    workflow = campaign.workflow
    now = utcnow()
    if body.selected:
        campaign.status = "delivered"
        campaign.updated_at = now
        _move_workflow(session, campaign, "Delivered", "user")
        return "accepted"
    if workflow is not None and workflow.iteration < workflow.max_iterations:
        workflow.iteration += 1
        _move_workflow(session, campaign, "PromptRefinement", "user")
        return "available"
    _move_workflow(session, campaign, "AwaitingHumanReview", "user")
    return "limit"


def _move_workflow(session: SessionDep, campaign: Campaign, to_state: str, actor: str) -> None:
    workflow = campaign.workflow
    if workflow is None or workflow.state == to_state:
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


@router.post("/comparisons", response_model=ComparisonOut)
def compare_assets(body: ComparisonIn, session: SessionDep) -> ComparisonOut:
    if len(set(body.asset_ids)) != len(body.asset_ids):
        raise HTTPException(status_code=422, detail="List each image once.")
    rows = session.scalars(select(Asset).where(Asset.id.in_(body.asset_ids))).all()
    by_id = {row.id: row for row in rows}
    if set(by_id) != set(body.asset_ids):
        raise HTTPException(status_code=404, detail="Asset not found.")
    campaigns = {row.campaign_id for row in rows}
    if len(campaigns) != 1:
        raise HTTPException(status_code=422, detail="Compared images must belong to one campaign.")
    sides: list[ComparisonSide] = []
    for asset_id in body.asset_ids:
        asset = by_id[asset_id]
        job = session.get(GenerationJob, asset.job_id) if asset.job_id else None
        evaluation = _latest_evaluation(session, asset.id)
        feedback = _latest_feedback(session, asset.id)
        sides.append(
            ComparisonSide(
                asset=AssetOut.model_validate(asset),
                provider=job.provider if job is not None else None,
                model_id=job.model_id if job is not None else None,
                latency_ms=job.latency_ms if job is not None else None,
                cost_usd=float(job.actual_cost_usd) if job is not None and job.actual_cost_usd is not None else None,
                cost_source=job.cost_source if job is not None else None,
                evaluation=evaluation_out(evaluation) if evaluation is not None else None,
                feedback=FeedbackBrief.model_validate(feedback) if feedback is not None else None,
            )
        )
    return ComparisonOut(campaign_id=rows[0].campaign_id, heuristic=True, sides=sides)
