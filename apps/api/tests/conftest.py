import io
from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.config import Settings
from app.main import create_app
from app.models import Base


def brief(**overrides: object) -> dict:
    body: dict = {
        "name": "Field test",
        "product_description": "A linen shirt with a horn button.",
        "brand_identity": "Quiet utility.",
        "target_audience": "Independent shops.",
        "marketing_objective": "Announce the spring shirt.",
        "creative_style": "minimalist",
        "aspect_ratio": "1:1",
        "output_format": "still",
        "budget_limit_usd": 12,
    }
    body.update(overrides)
    return body


def plan_body(**overrides: object) -> dict:
    body: dict = {
        "concept": "One shirt on an open ground.",
        "rationale": "The button and the cloth need to read.",
        "visual_direction": "Warm seamless ground.",
        "composition": "Square, shirt centred.",
        "lighting": "Soft and even.",
        "palette": ["#F7F4EF", "#1E1A16"],
        "recommended_models": [
            {
                "provider": "Ark",
                "model_id": "dola-seedream-5-5-261028",
                "reason": "The brief can take a reference image.",
            }
        ],
        "prompts": [
            {
                "provider": "Ark",
                "model_id": "dola-seedream-5-5-261028",
                "positive_prompt": "Minimalist product photograph of a linen shirt.",
                "negative_prompt": "wrinkles, mannequin",
            }
        ],
    }
    body.update(overrides)
    return body


def image_bytes(fmt: str) -> bytes:
    image = Image.new("RGB", (8, 6), (20, 40, 60))
    buffer = io.BytesIO()
    image.save(buffer, format=fmt)
    return buffer.getvalue()


@contextmanager
def build_client(tmp_path, **overrides: object) -> Iterator[TestClient]:
    values: dict[str, object] = {
        "muse_mode": "demo",
        "database_url": f"sqlite:///{tmp_path}/muse.db",
        "storage_dir": str(tmp_path / "storage"),
        "muse_seed_samples": False,
        "muse_max_upload_bytes": 8_000_000,
        "openrouter_api_key": "",
        "llm_api_key": "",
        "muse_auto_generate": False,
    }
    values.update(overrides)
    settings = Settings(_env_file=None, **values)  # type: ignore[arg-type]
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as client:
        yield client


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    with build_client(tmp_path) as client:
        yield client


@pytest.fixture
def session(client: TestClient) -> Iterator[Session]:
    factory = client.app.state.session_factory
    db = factory()
    try:
        yield db
    finally:
        db.close()
