"""Image generation through a mock provider or OpenRouter Seedream."""

import base64
import io
import time
from dataclasses import dataclass
from decimal import Decimal

import httpx
from PIL import Image, ImageDraw
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.evaluator import settle_evaluation
from app.logging_config import log
from app.models import ApiUsage, Asset, Campaign, GenerationJob, WorkflowEvent, utcnow
from app.safety import prompt_blocked
from app.storage import LocalStorage
from app.uploads import inspect_image, sniff_image

OPENROUTER_IMAGES = "/images"


class GenerationError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str = "provider_error",
        timed_out: bool = False,
        retryable: bool = False,
    ) -> None:
        self.message = message
        self.code = code
        self.timed_out = timed_out
        self.retryable = retryable or timed_out
        super().__init__(message)


@dataclass
class ImageResult:
    data: bytes
    media_type: str
    width: int
    height: int
    origin: str
    cost_usd: Decimal | None
    cost_source: str | None
    provider_request_id: str | None


class MockImageProvider:
    """Demo output. Never described as a live generation."""

    def generate(self, prompt: str) -> ImageResult:
        image = Image.new("RGB", (640, 800), (243, 238, 230))
        draw = ImageDraw.Draw(image)
        draw.rectangle((48, 48, 592, 752), outline=(122, 92, 69), width=2)
        draw.text((72, 80), "Sample", fill=(30, 26, 22))
        draw.text((72, 120), _clip(prompt, 70), fill=(90, 80, 70))
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        return ImageResult(
            data=buffer.getvalue(),
            media_type="image/png",
            width=640,
            height=800,
            origin="sample",
            cost_usd=None,
            cost_source="simulated",
            provider_request_id=None,
        )


class OpenRouterImageProvider:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://openrouter.ai/api/v1",
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self._client = client

    def generate(self, prompt: str) -> ImageResult:
        owns_client = self._client is None
        client = self._client or httpx.Client(timeout=120, follow_redirects=True)
        try:
            try:
                response = client.post(
                    f"{self.base_url}{OPENROUTER_IMAGES}",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "response_format": "url",
                    },
                )
            except httpx.TimeoutException as exc:
                raise GenerationError(
                    "OpenRouter timed out before returning an image.",
                    code="timeout",
                    timed_out=True,
                ) from exc
            except httpx.HTTPError as exc:
                raise GenerationError(
                    "OpenRouter could not be reached.",
                    retryable=True,
                ) from exc
            if response.status_code >= 400:
                raise GenerationError(
                    _provider_error(response),
                    code=_error_code(response),
                    timed_out=response.status_code == 408,
                    retryable=response.status_code in {408, 429, 500, 502, 503, 504},
                )
            body = response.json()
            image = _first_image(body)
            if image.get("url"):
                downloaded = _download(client, str(image["url"]))
            elif image.get("b64_json"):
                try:
                    downloaded = base64.b64decode(image["b64_json"])
                except (ValueError, TypeError) as exc:
                    raise GenerationError("OpenRouter returned an image that could not be read.") from exc
            else:
                raise GenerationError("OpenRouter returned an image with no url or b64_json.")
            sniffed = sniff_image(downloaded)
            if sniffed is None:
                raise GenerationError("OpenRouter returned a file that is not a JPEG, PNG, or WebP image.")
            media_type, width, height = inspect_image(downloaded, sniffed)
            cost, source = _cost(body)
            request_id = body.get("id")
            return ImageResult(
                data=downloaded,
                media_type=media_type,
                width=width,
                height=height,
                origin="live",
                cost_usd=cost,
                cost_source=source,
                provider_request_id=str(request_id) if request_id else None,
            )
        finally:
            if owns_client:
                client.close()


def provider_for(settings: Settings) -> MockImageProvider | OpenRouterImageProvider:
    if settings.mode != "live":
        return MockImageProvider()
    key = settings.openrouter_api_key.strip()
    if not key:
        raise GenerationError(
            "Live image generation needs OPENROUTER_API_KEY.",
            code="missing_key",
        )
    model = settings.openrouter_image_model.strip() or "bytedance-seed/seedream-5-5"
    return OpenRouterImageProvider(key, model, settings.openrouter_base_url)


def recorded_spend(session: Session) -> Decimal:
    total = session.scalar(
        select(func.coalesce(func.sum(GenerationJob.actual_cost_usd), 0)).where(
            GenerationJob.cost_source.in_(("reported", "estimated"))
        )
    )
    return Decimal(str(total or 0))


def execute_generation(
    job_id: str,
    factory: sessionmaker[Session],
    settings: Settings,
    storage: LocalStorage,
) -> None:
    session = factory()
    try:
        job = session.get(GenerationJob, job_id)
        if job is None or job.status in {"cancelled", "succeeded", "failed", "timed_out"}:
            return
        job.status = "running"
        job.started_at = utcnow()
        job.attempt = 0
        campaign = session.get(Campaign, job.campaign_id)
        if campaign is not None and campaign.status == "ready":
            campaign.status = "generating"
            campaign.updated_at = utcnow()
        if campaign is not None:
            _move_workflow(session, campaign, "MediaGeneration", "system")
        session.commit()

        started = time.perf_counter()
        result: ImageResult | None = None
        error: GenerationError | None = None
        while True:
            session.refresh(job)
            if job.status == "cancelled":
                session.commit()
                return
            blocked = _preflight(session, job, settings)
            if blocked is not None:
                error = blocked
                job.attempt += 1
                session.commit()
                break
            job.attempt += 1
            session.commit()
            try:
                result = provider_for(settings).generate(job.prompt_snapshot)
                error = None
                break
            except GenerationError as exc:
                error = exc
            except Exception:
                log.info(
                    "generation failed",
                    extra={"path": f"/v1/jobs/{job_id}", "job_id": job_id, "attempt": job.attempt},
                )
                error = GenerationError("Image generation failed before a file was saved.")
            if not error.retryable or job.attempt >= job.max_attempts:
                break
            log.info(
                "generation retry",
                extra={
                    "path": f"/v1/jobs/{job_id}",
                    "job_id": job_id,
                    "attempt": job.attempt,
                    "error_code": error.code,
                },
            )
            time.sleep(min(8.0, 0.5 * (2 ** (job.attempt - 1))))
        if error is not None or result is None:
            _fail(
                session,
                job,
                error or GenerationError("Image generation failed before a file was saved."),
                started,
            )
            return

        session.refresh(job)
        if job.status == "cancelled":
            return
        media_type, width, height = inspect_image(result.data, result.media_type)
        extension = { "image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp" }[media_type]
        asset_id = f"{job.id}-image"
        key = f"assets/{job.campaign_id}/{asset_id}{extension}"
        storage.save(key, result.data)
        session.add(
            Asset(
                id=asset_id,
                campaign_id=job.campaign_id,
                job_id=job.id,
                kind="image",
                origin=result.origin,
                storage_key=key,
                mime_type=media_type,
                width=width,
                height=height,
                favourite=False,
                created_at=utcnow(),
            )
        )
        job.status = "succeeded"
        job.finished_at = utcnow()
        job.latency_ms = int((time.perf_counter() - started) * 1000)
        job.actual_cost_usd = result.cost_usd
        job.cost_source = result.cost_source
        job.provider_request_id = result.provider_request_id
        job.model_id = _model_id(settings, job.model_id)
        session.add(
            ApiUsage(
                job_id=job.id,
                provider=job.provider,
                model_id=job.model_id,
                metric="images",
                quantity=Decimal("1"),
                cost_usd=result.cost_usd,
                simulated=result.origin == "sample",
                recorded_at=utcnow(),
            )
        )
        session.flush()
        if campaign is not None:
            session.refresh(campaign)
            campaign.status = "review"
            campaign.updated_at = utcnow()
            settle_evaluation(
                session,
                campaign,
                asset_id,
                (media_type, result.data),
                job.prompt_snapshot,
                settings,
            )
        session.commit()
    finally:
        session.close()


def _preflight(session: Session, job: GenerationJob, settings: Settings) -> GenerationError | None:
    if settings.mode != "live":
        return None
    if prompt_blocked(job.prompt_snapshot):
        return GenerationError(
            "This prompt cannot be sent to a live model.",
            code="blocked",
        )
    if recorded_spend(session) >= Decimal(str(settings.muse_spend_limit_usd)):
        return GenerationError(
            "This workspace has reached its live spend limit.",
            code="spend_limit",
        )
    return None


def _fail(session: Session, job: GenerationJob, exc: GenerationError, started: float) -> None:
    session.refresh(job)
    if job.status == "cancelled":
        session.commit()
        return
    job.status = "timed_out" if exc.timed_out else "failed"
    job.error_code = exc.code
    job.error_message = exc.message[:500]
    job.finished_at = utcnow()
    job.latency_ms = int((time.perf_counter() - started) * 1000)
    campaign = session.get(Campaign, job.campaign_id)
    if campaign is not None and campaign.status == "generating":
        campaign.status = "failed"
        campaign.updated_at = utcnow()
        _move_workflow(session, campaign, "Failed", "system")
    session.commit()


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


def _model_id(settings: Settings, requested: str) -> str:
    if settings.mode != "live":
        return requested
    return settings.openrouter_image_model.strip() or requested


def _clip(value: str, limit: int) -> str:
    text = " ".join(value.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _first_image(body: object) -> dict:
    if not isinstance(body, dict):
        raise GenerationError("OpenRouter returned an unexpected response.")
    data = body.get("data")
    if not isinstance(data, list) or not data or not isinstance(data[0], dict):
        raise GenerationError("OpenRouter returned no image.")
    return data[0]


def _download(client: httpx.Client, url: str) -> bytes:
    try:
        response = client.get(url)
    except httpx.TimeoutException as exc:
        raise GenerationError(
            "The image URL timed out.",
            code="timeout",
            timed_out=True,
        ) from exc
    except httpx.HTTPError as exc:
        raise GenerationError(
            "The image URL could not be downloaded.",
            retryable=True,
        ) from exc
    if response.status_code != 200 or not response.content:
        raise GenerationError(
            "The image URL could not be downloaded.",
            retryable=response.status_code in {408, 429, 500, 502, 503, 504},
            timed_out=response.status_code == 408,
        )
    return response.content


def _cost(body: dict) -> tuple[Decimal | None, str]:
    usage = body.get("usage")
    raw = None
    if isinstance(usage, dict):
        raw = usage.get("cost")
    if raw is None:
        raw = body.get("cost")
    if raw is None:
        return None, "unknown"
    try:
        return Decimal(str(raw)), "reported"
    except (ArithmeticError, ValueError):
        return None, "unknown"


def _error_code(response: httpx.Response) -> str:
    message = _provider_error(response).lower()
    if "moderation" in message or "content policy" in message:
        return "moderation"
    return str(response.status_code)


def _provider_error(response: httpx.Response) -> str:
    if response.status_code in {401, 403}:
        return "OpenRouter rejected the API key."
    try:
        body = response.json()
    except ValueError:
        return f"OpenRouter returned status {response.status_code}."
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, dict) and error.get("message"):
        return str(error["message"])[:500]
    if isinstance(error, str) and error.strip():
        return error.strip()[:500]
    return f"OpenRouter returned status {response.status_code}."
