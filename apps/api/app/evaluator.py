"""Heuristic scores for a generated still. Scores are judgements, not ground truth."""

import base64
import json
from dataclasses import dataclass

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Campaign, CreativePlan, Evaluation, WorkflowEvent, new_id, utcnow

CHAT = "/chat/completions"
PASS_MEAN = 0.7
SCORE_KEYS = (
    "prompt_adherence",
    "product_fidelity",
    "brand_consistency",
    "composition",
    "aesthetic_quality",
    "channel_suitability",
)


class EvaluationError(Exception):
    def __init__(self, message: str, *, code: str = "provider_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


@dataclass
class EvaluationDraft:
    evaluator_model: str
    scores: dict[str, float]
    rationale: str


def mean_score(scores: dict[str, float]) -> float:
    return round(sum(scores[key] for key in SCORE_KEYS) / len(SCORE_KEYS), 4)


def passed(scores: dict[str, float]) -> bool:
    return mean_score(scores) >= PASS_MEAN


class MockEvaluator:
    """Demo scores. Never described as a vision-model review."""

    def evaluate(self, brief: str, image: tuple[str, bytes]) -> EvaluationDraft:
        del brief, image
        return EvaluationDraft(
            evaluator_model="sample",
            scores={key: 0.84 for key in SCORE_KEYS},
            rationale=(
                "Sample scores. No vision model was called. "
                "These numbers are heuristic labels for the demo, not a measured review."
            ),
        )


class VisionEvaluator:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = client

    def evaluate(self, brief: str, image: tuple[str, bytes]) -> EvaluationDraft:
        media_type, data = image
        encoded = base64.b64encode(data).decode()
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=90)
        try:
            response = client.post(
                f"{self.base_url}{CHAT}",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": _SYSTEM},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": brief},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:{media_type};base64,{encoded}"},
                                },
                            ],
                        },
                    ],
                    "response_format": {"type": "json_object"},
                },
            )
        except httpx.TimeoutException as exc:
            raise EvaluationError("The evaluator timed out.", code="timeout") from exc
        except httpx.HTTPError as exc:
            raise EvaluationError("The evaluator could not be reached.") from exc
        finally:
            if owns_client:
                client.close()
        if response.status_code in {401, 403}:
            raise EvaluationError("The evaluator rejected the API key.", code=str(response.status_code))
        if response.status_code >= 400:
            raise EvaluationError(_error_message(response), code=str(response.status_code))
        return _from_model(_message_text(response.json()), self.model)


def evaluator_for(settings: Settings) -> MockEvaluator | VisionEvaluator:
    if settings.mode != "live":
        return MockEvaluator()
    key = settings.llm_api_key.strip()
    model = settings.llm_vision_model.strip()
    base = settings.llm_base_url.strip()
    if not key or not model or not base:
        raise EvaluationError(
            "Live evaluation needs LLM_BASE_URL, LLM_API_KEY, and LLM_VISION_MODEL.",
            code="missing_key",
        )
    return VisionEvaluator(key, model, base)


def brief_for(campaign: Campaign, prompt: str) -> str:
    return "\n".join(
        [
            f"Product: {campaign.product_description}",
            f"Brand: {campaign.brand_identity}",
            f"Audience: {campaign.target_audience}",
            f"Objective: {campaign.marketing_objective}",
            f"Style: {campaign.creative_style}",
            f"Ratio: {campaign.aspect_ratio}",
            f"Prompt: {prompt}",
        ]
    )


def settle_evaluation(
    session: Session,
    campaign: Campaign,
    asset_id: str,
    image: tuple[str, bytes],
    prompt: str,
    settings: Settings,
) -> None:
    """Score a saved still and move the workflow. A weak score does not start another job."""

    _move_workflow(session, campaign, "MultimodalEvaluation", "agent")
    try:
        draft = evaluator_for(settings).evaluate(brief_for(campaign, prompt), image)
    except EvaluationError as exc:
        _hold_for_review(session, campaign, exc.message)
        return
    except Exception:
        _hold_for_review(session, campaign, "Evaluation failed before scores were saved.")
        return

    session.add(
        Evaluation(
            id=new_id(),
            asset_id=asset_id,
            evaluator_model=draft.evaluator_model,
            heuristic=True,
            scores=draft.scores,
            rationale=draft.rationale,
            created_at=utcnow(),
        )
    )
    workflow = campaign.workflow
    if workflow is not None:
        workflow.error = None
    if passed(draft.scores):
        _move_workflow(session, campaign, "AwaitingHumanReview", "system")
        return
    if (
        workflow is not None
        and workflow.iteration < workflow.max_iterations
    ):
        workflow.iteration += 1
        _revise_prompt(session, campaign, draft.rationale)
        _move_workflow(session, campaign, "PromptRefinement", "agent")
        return
    _move_workflow(session, campaign, "AwaitingHumanReview", "system")


def _hold_for_review(session: Session, campaign: Campaign, message: str) -> None:
    workflow = campaign.workflow
    if workflow is not None:
        workflow.error = message[:500]
    _move_workflow(session, campaign, "AwaitingHumanReview", "system")


def _revise_prompt(session: Session, campaign: Campaign, rationale: str) -> None:
    plan = session.scalar(
        select(CreativePlan)
        .where(CreativePlan.campaign_id == campaign.id, CreativePlan.status == "approved")
        .order_by(CreativePlan.version.desc())
    )
    if plan is None or not plan.prompts:
        return
    prompt = plan.prompts[0]
    if "Heuristic review:" in prompt.positive_prompt:
        return
    note = f" Heuristic review: {' '.join(rationale.split())[:240]}"
    prompt.positive_prompt = f"{prompt.positive_prompt}{note}"[:20000]


def _move_workflow(session: Session, campaign: Campaign, to_state: str, actor: str) -> None:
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


_SYSTEM = (
    "You score one campaign still against its brief. "
    "Reply with one JSON object and no other text. "
    "Keys: prompt_adherence, product_fidelity, brand_consistency, composition, "
    "aesthetic_quality, channel_suitability, rationale. "
    "Each score is a number from 0 to 1. "
    "rationale is one short paragraph. "
    "These scores are heuristic judgements, not measurements."
)


def _message_text(body: object) -> str:
    if not isinstance(body, dict):
        raise EvaluationError("The evaluator returned an unexpected response.")
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise EvaluationError("The evaluator returned no scores.")
    message = choices[0].get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str) and content.strip():
        return content
    if isinstance(content, list):
        text = " ".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        )
        if text.strip():
            return text
    raise EvaluationError("The evaluator returned no scores.")


def _from_model(text: str, model: str) -> EvaluationDraft:
    payload = _json_object(text)
    scores = {key: _unit(payload, key) for key in SCORE_KEYS}
    rationale = payload.get("rationale")
    if not isinstance(rationale, str) or not rationale.strip():
        raise EvaluationError("The evaluator returned scores that could not be read.")
    return EvaluationDraft(
        evaluator_model=model,
        scores=scores,
        rationale=rationale.strip()[:4000],
    )


def _unit(payload: dict, key: str) -> float:
    value = payload.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EvaluationError("The evaluator returned scores that could not be read.")
    number = float(value)
    if number < 0 or number > 1:
        raise EvaluationError("The evaluator returned a score outside 0 to 1.")
    return round(number, 4)


def _json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise EvaluationError("The evaluator returned scores that could not be read.")
    try:
        payload = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise EvaluationError("The evaluator returned scores that could not be read.") from exc
    if not isinstance(payload, dict):
        raise EvaluationError("The evaluator returned scores that could not be read.")
    return payload


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return f"The evaluator returned status {response.status_code}."
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict) and error.get("message"):
        return str(error["message"])[:500]
    return f"The evaluator returned status {response.status_code}."
