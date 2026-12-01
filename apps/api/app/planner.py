"""Creative direction through a sample planner or an OpenAI-compatible chat model."""

import base64
import json
from dataclasses import dataclass

import httpx

from app.config import Settings

CHAT = "/chat/completions"


class PlannerError(Exception):
    def __init__(self, message: str, *, code: str = "provider_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


@dataclass
class PlanDraft:
    concept: str
    rationale: str
    visual_direction: str
    composition: str
    lighting: str
    palette: list[str]
    positive_prompt: str
    provider: str
    model_id: str
    reason: str
    origin: str


def still_route(settings: Settings, *, sample: bool) -> tuple[str, str, str]:
    model = settings.openrouter_image_model.strip() or "bytedance-seed/seedream-5-5"
    if sample:
        return (
            "OpenRouter",
            model,
            "Demo stills use a labelled Seedream sample. Generating an image is a separate step.",
        )
    return (
        "OpenRouter",
        model,
        "Live stills use Seedream through OpenRouter. This model does not take a negative prompt.",
    )


class MockPlanner:
    def draft(self, brief: str, images: list[tuple[str, bytes]], note: str = "") -> PlanDraft:
        del images
        extra = f" Revision note: {note.strip()}" if note.strip() else ""
        return PlanDraft(
            concept=f"Sample direction. Place the product in a quiet frame so the offer reads first.{extra}",
            rationale="This direction was written in the studio without calling a planner model.",
            visual_direction=brief[:500],
            composition="Set the product on the left third and leave the remaining field clear.",
            lighting="Soft and even.",
            palette=["#F7F4EF", "#1E1A16"],
            positive_prompt=f"Product photograph. {brief[:800]}",
            provider="",
            model_id="",
            reason="",
            origin="sample",
        )


class ChatPlanner:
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

    def draft(self, brief: str, images: list[tuple[str, bytes]], note: str = "") -> PlanDraft:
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
                        {"role": "user", "content": _user_content(brief, images, note)},
                    ],
                    "response_format": {"type": "json_object"},
                },
            )
        except httpx.TimeoutException as exc:
            raise PlannerError("The planner timed out.", code="timeout") from exc
        except httpx.HTTPError as exc:
            raise PlannerError("The planner could not be reached.") from exc
        finally:
            if owns_client:
                client.close()
        if response.status_code in {401, 403}:
            raise PlannerError("The planner rejected the API key.", code=str(response.status_code))
        if response.status_code >= 400:
            raise PlannerError(_error_message(response), code=str(response.status_code))
        return _from_model(_message_text(response.json()))


def planner_for(settings: Settings) -> MockPlanner | ChatPlanner:
    if settings.mode != "live":
        return MockPlanner()
    key = settings.llm_api_key.strip()
    model = settings.llm_model.strip()
    base = settings.llm_base_url.strip()
    if not key or not model or not base:
        raise PlannerError(
            "Live planning needs LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL.",
            code="missing_key",
        )
    return ChatPlanner(key, model, base)


def routed(settings: Settings, draft: PlanDraft) -> PlanDraft:
    provider, model_id, reason = still_route(settings, sample=draft.origin == "sample")
    draft.provider = provider
    draft.model_id = model_id
    draft.reason = reason
    return draft


_SYSTEM = (
    "You are the creative director for a product campaign. "
    "Reply with one JSON object and no other text. "
    "Keys: concept, rationale, visual_direction, composition, lighting, palette, positive_prompt. "
    "palette is an array of up to six short colour names or hex codes. "
    "positive_prompt is one still-image prompt faithful to the product and any attached reference images. "
    "Do not choose a model id and do not include a negative prompt."
)


def _user_content(brief: str, images: list[tuple[str, bytes]], note: str) -> str | list[dict]:
    text = brief.strip()
    if note.strip():
        text = f"{text}\n\nRevise the direction using this note:\n{note.strip()}"
    if not images:
        return text
    parts: list[dict] = [{"type": "text", "text": text}]
    for media_type, data in images[:4]:
        encoded = base64.b64encode(data).decode()
        parts.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:{media_type};base64,{encoded}"},
            }
        )
    return parts


def _message_text(body: object) -> str:
    if not isinstance(body, dict):
        raise PlannerError("The planner returned an unexpected response.")
    choices = body.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        raise PlannerError("The planner returned no direction.")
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
    raise PlannerError("The planner returned no direction.")


def _from_model(text: str) -> PlanDraft:
    payload = _json_object(text)
    concept = _text(payload, "concept")
    prompt = _text(payload, "positive_prompt")
    if not concept or not prompt:
        raise PlannerError("The planner returned a direction that could not be read.")
    palette = payload.get("palette")
    colours: list[str] = []
    if isinstance(palette, list):
        for item in palette:
            if isinstance(item, str) and item.strip():
                colours.append(item.strip()[:32])
            if len(colours) == 6:
                break
    if not colours:
        colours = ["#F7F4EF", "#1E1A16"]
    return PlanDraft(
        concept=concept[:8000],
        rationale=_text(payload, "rationale")[:8000],
        visual_direction=_text(payload, "visual_direction")[:8000],
        composition=_text(payload, "composition")[:8000],
        lighting=_text(payload, "lighting")[:8000],
        palette=colours,
        positive_prompt=prompt[:20000],
        provider="",
        model_id="",
        reason="",
        origin="live",
    )


def _text(payload: dict, key: str) -> str:
    value = payload.get(key)
    if isinstance(value, str):
        return value.strip()
    return ""


def _json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise PlannerError("The planner returned a direction that could not be read.")
    try:
        payload = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise PlannerError("The planner returned a direction that could not be read.") from exc
    if not isinstance(payload, dict):
        raise PlannerError("The planner returned a direction that could not be read.")
    return payload


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return f"The planner returned status {response.status_code}."
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict) and error.get("message"):
        return str(error["message"])[:500]
    return f"The planner returned status {response.status_code}."
