from dataclasses import dataclass
from decimal import Decimal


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
        self.cost_usd: Decimal | None = None
        self.provider_request_id: str | None = None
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
    layers: list[tuple[str, bytes]] | None = None


def reported_cost(body: dict) -> tuple[Decimal | None, str]:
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
