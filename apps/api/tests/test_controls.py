from app.images import GenerationError, MockImageProvider
from app.models import ApiUsage, GenerationJob
from tests.conftest import brief, build_client, plan_body


def _ready(client, name: str = "Field test") -> str:
    campaign_id = client.post("/v1/campaigns", json=brief(name=name)).json()["id"]
    plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
    assert client.post(f"/v1/plans/{plan['plan']['id']}/approve").status_code == 200
    return campaign_id


def _generate(client, campaign_id: str, key: str, prompt: str = "A linen shirt on a warm ground."):
    return client.post(
        "/v1/generations",
        json={
            "campaign_id": campaign_id,
            "provider": "OpenRouter",
            "model_id": "bytedance-seed/seedream-5-5",
            "modality": "image",
            "prompt_snapshot": prompt,
        },
        headers={"Idempotency-Key": key},
    )


def test_metrics_are_empty_until_a_job_is_stored(client) -> None:
    body = client.get("/v1/metrics").json()
    assert body["recorded"] is True
    assert body["jobs"] == 0
    assert body["success_rate"] is None
    assert body["latency_ms_avg"] is None
    assert body["models"] == []
    assert body["evaluation_mean"] is None
    assert body["spend_usd"] == 0


def test_demo_generation_records_usage_and_metrics(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign_id = _ready(client)
        created = _generate(client, campaign_id, "usage")
        assert created.status_code == 201
        job = client.get(f"/v1/jobs/{created.json()['id']}").json()
        assert job["status"] == "succeeded"
        assert job["attempt"] == 1
        metrics = client.get("/v1/metrics").json()
        assert metrics["jobs"] == 1
        assert metrics["succeeded"] == 1
        assert metrics["success_rate"] == 1
        assert metrics["simulated_jobs"] == 1
        assert metrics["spend_usd"] == 0
        assert metrics["retries"] == 0
        assert metrics["latency_ms_avg"] is not None
        assert metrics["evaluation_mean"] == 0.84
        assert metrics["models"][0]["jobs"] == 1
        db = client.app.state.session_factory()
        try:
            usage = db.query(ApiUsage).one()
            assert usage.simulated is True
            assert usage.metric == "images"
            assert usage.cost_usd is None
        finally:
            db.close()


def test_rate_limit_and_a_refused_prompt_do_not_call_the_provider(tmp_path, monkeypatch) -> None:
    calls = {"count": 0}

    class Counting:
        def generate(self, prompt: str):
            calls["count"] += 1
            return MockImageProvider().generate(prompt)

    monkeypatch.setattr("app.images.provider_for", lambda settings: Counting())
    with build_client(
        tmp_path,
        muse_mode="live",
        muse_auto_generate=False,
        openrouter_api_key="test-key",
        muse_rate_limit_per_minute=1,
        muse_spend_limit_usd=25,
    ) as client:
        blocked = _generate(client, _ready(client, "Blocked"), "blocked", "a csam scene")
        assert blocked.status_code == 422
        assert client.get("/v1/jobs").json() == []

        first = _ready(client, "One")
        second = _ready(client, "Two")
        assert _generate(client, first, "one").status_code == 201
        limited = _generate(client, second, "two")
        assert limited.status_code == 429
        assert len(client.get("/v1/jobs").json()) == 1
    assert calls["count"] == 0


def test_live_spend_limit_refuses_before_a_job(tmp_path) -> None:
    with build_client(
        tmp_path,
        muse_mode="live",
        openrouter_api_key="test-key",
        muse_spend_limit_usd=0,
        muse_auto_generate=False,
    ) as client:
        response = _generate(client, _ready(client), "spend")
        assert response.status_code == 409
        assert "spend limit" in response.json()["detail"]
        assert client.get("/v1/jobs").json() == []


def test_retry_then_save_and_timeout_stops_at_the_attempt_cap(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("app.images.time.sleep", lambda seconds: None)

    class Flaky:
        def __init__(self) -> None:
            self.calls = 0

        def generate(self, prompt: str):
            self.calls += 1
            if self.calls < 3:
                raise GenerationError("OpenRouter asked us to slow down.", code="429", retryable=True)
            return MockImageProvider().generate(prompt)

    flaky = Flaky()
    monkeypatch.setattr("app.images.provider_for", lambda settings: flaky)
    with build_client(tmp_path, muse_auto_generate=True) as client:
        created = _generate(client, _ready(client, "Retry"), "retry")
        job = client.get(f"/v1/jobs/{created.json()['id']}").json()
        assert job["status"] == "succeeded"
        assert job["attempt"] == 3
        assert client.get("/v1/metrics").json()["retries"] == 2
    assert flaky.calls == 3

    class TimingOut:
        def generate(self, prompt: str):
            raise GenerationError(
                "OpenRouter timed out before returning an image.",
                code="timeout",
                timed_out=True,
            )

    monkeypatch.setattr("app.images.provider_for", lambda settings: TimingOut())
    with build_client(tmp_path, muse_auto_generate=True) as client:
        created = _generate(client, _ready(client, "Timeout"), "timeout")
        job = client.get(f"/v1/jobs/{created.json()['id']}").json()
        assert job["status"] == "timed_out"
        assert job["attempt"] == 3
        assert client.get("/v1/assets", params={"campaign_id": job["campaign_id"]}).json() == []
        db = client.app.state.session_factory()
        try:
            stored = db.get(GenerationJob, job["id"])
            assert stored is not None
            assert stored.max_attempts == 3
        finally:
            db.close()
