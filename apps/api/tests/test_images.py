import base64

import httpx

from app.images import OpenRouterImageProvider
from tests.conftest import brief, build_client, image_bytes, plan_body


class _Response:
    def __init__(self, status_code: int, payload: dict | None = None, content: bytes = b"") -> None:
        self.status_code = status_code
        self._payload = payload or {}
        self.content = content

    def json(self) -> dict:
        return self._payload


class _Client:
    def __init__(self, png: bytes) -> None:
        self.png = png
        self.posts: list[dict] = []
        self.gets: list[str] = []

    def post(self, url: str, headers: dict, json: dict) -> _Response:
        self.posts.append({"url": url, "headers": headers, "json": json})
        return _Response(
            200,
            {"id": "gen_1", "data": [{"url": "https://cdn.example/image.png"}], "usage": {"cost": 0.04}},
        )

    def get(self, url: str) -> _Response:
        self.gets.append(url)
        return _Response(200, content=self.png)

    def close(self) -> None:
        return None


def test_openrouter_request_matches_the_images_api() -> None:
    png = image_bytes("PNG")
    client = _Client(png)
    result = OpenRouterImageProvider(
        "test-key",
        "bytedance-seed/seedream-5-5",
        client=client,  # type: ignore[arg-type]
    ).generate("A linen shirt on a warm ground.")

    assert client.posts == [
        {
            "url": "https://openrouter.ai/api/v1/images",
            "headers": {
                "Authorization": "Bearer test-key",
                "Content-Type": "application/json",
            },
            "json": {
                "model": "bytedance-seed/seedream-5-5",
                "prompt": "A linen shirt on a warm ground.",
                "response_format": "url",
            },
        }
    ]
    assert client.gets == ["https://cdn.example/image.png"]
    assert result.origin == "live"
    assert result.media_type == "image/png"
    assert result.cost_usd is not None
    assert result.cost_source == "reported"
    assert result.provider_request_id == "gen_1"
    assert result.data == png


def test_openrouter_follows_the_image_redirect() -> None:
    png = image_bytes("PNG")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/images"):
            return httpx.Response(
                200,
                json={"id": "gen_redirect", "data": [{"url": "https://cdn.example/image"}]},
            )
        if request.url.path == "/image":
            return httpx.Response(302, headers={"location": "https://cdn.example/file"})
        if request.url.path == "/file":
            return httpx.Response(200, content=png)
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    result = OpenRouterImageProvider(
        "test-key",
        "bytedance-seed/seedream-5-5",
        client=client,
    ).generate("A candle")
    assert result.data == png
    client.close()


def test_openrouter_accepts_base64_images() -> None:
    png = image_bytes("PNG")
    client = _Client(png)
    client.post = lambda url, headers, json: _Response(  # type: ignore[method-assign]
        200,
        {"data": [{"b64_json": base64.b64encode(png).decode()}]},
    )
    result = OpenRouterImageProvider(
        "test-key",
        "bytedance-seed/seedream-5-5",
        client=client,  # type: ignore[arg-type]
    ).generate("A candle")
    assert result.data == png
    assert result.cost_source == "unknown"


def test_demo_generation_saves_a_sample_image(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
        assert client.post(f"/v1/plans/{plan['plan']['id']}/approve").status_code == 200
        created = client.post(
            "/v1/generations",
            json={
                "campaign_id": campaign_id,
                "provider": "Ark",
                "model_id": "dola-seedream-5-5-261028",
                "modality": "image",
                "prompt_snapshot": "A linen shirt on a warm ground.",
            },
            headers={"Idempotency-Key": "demo-image"},
        )
        assert created.status_code == 201
        job = client.get(f"/v1/jobs/{created.json()['id']}").json()
        assert job["status"] == "succeeded"
        assert job["cost_source"] == "simulated"
        assets = client.get("/v1/assets", params={"campaign_id": campaign_id}).json()
        assert assets[0]["origin"] == "sample"
        downloaded = client.get(f"/v1/assets/{assets[0]['id']}/file")
        assert downloaded.status_code == 200
        assert downloaded.content.startswith(b"\x89PNG")


def test_live_generation_requires_a_key(tmp_path) -> None:
    with build_client(tmp_path, muse_mode="live", openrouter_api_key="") as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
        client.post(f"/v1/plans/{plan['plan']['id']}/approve")
        response = client.post(
            "/v1/generations",
            json={
                "campaign_id": campaign_id,
                "provider": "OpenRouter",
                "model_id": "bytedance-seed/seedream-5-5",
                "modality": "image",
                "prompt_snapshot": "A linen shirt.",
            },
            headers={"Idempotency-Key": "needs-key"},
        )
        assert response.status_code == 409
        assert "OPENROUTER_API_KEY" in response.json()["detail"]


def test_live_flux_is_refused(tmp_path) -> None:
    with build_client(tmp_path, muse_mode="live", openrouter_api_key="test-key") as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
        client.post(f"/v1/plans/{plan['plan']['id']}/approve")
        response = client.post(
            "/v1/generations",
            json={
                "campaign_id": campaign_id,
                "provider": "Black Forest Labs",
                "model_id": "flux-2-pro",
                "modality": "image",
                "prompt_snapshot": "A linen shirt.",
            },
            headers={"Idempotency-Key": "flux"},
        )
        assert response.status_code == 409


def test_generation_before_approval_is_refused(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    response = client.post(
        "/v1/generations",
        json={
            "campaign_id": campaign_id,
            "provider": "OpenRouter",
            "model_id": "bytedance-seed/seedream-5-5",
            "modality": "image",
            "prompt_snapshot": "A linen shirt.",
        },
        headers={"Idempotency-Key": "too-soon"},
    )
    assert response.status_code == 409


def test_rejected_key_does_not_store_a_sample(tmp_path, monkeypatch) -> None:
    class Rejecting:
        def post(self, url: str, headers: dict, json: dict) -> _Response:
            return _Response(401, {"error": {"message": "nope"}})

        def close(self) -> None:
            return None

    monkeypatch.setattr(
        "app.images.provider_for",
        lambda settings: OpenRouterImageProvider(
            "test-key",
            "bytedance-seed/seedream-5-5",
            client=Rejecting(),  # type: ignore[arg-type]
        ),
    )
    with build_client(
        tmp_path,
        muse_mode="live",
        muse_auto_generate=True,
        openrouter_api_key="test-key",
    ) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
        client.post(f"/v1/plans/{plan['plan']['id']}/approve")
        created = client.post(
            "/v1/generations",
            json={
                "campaign_id": campaign_id,
                "provider": "OpenRouter",
                "model_id": "bytedance-seed/seedream-5-5",
                "modality": "image",
                "prompt_snapshot": "A linen shirt.",
            },
            headers={"Idempotency-Key": "bad-key"},
        )
        assert created.status_code == 201
        job = client.get(f"/v1/jobs/{created.json()['id']}").json()
        assert job["status"] == "failed"
        assert job["model_id"] == "bytedance-seed/seedream-5-5"
        assert client.get("/v1/assets", params={"campaign_id": campaign_id}).json() == []
