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
