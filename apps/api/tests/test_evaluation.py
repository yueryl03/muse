import json

from app.benchmark import main, run_benchmark, to_csv
from app.evaluator import EvaluationDraft, EvaluationError, SCORE_KEYS, VisionEvaluator
from app.models import Campaign
from tests.conftest import brief, build_client, image_bytes, plan_body


class _Response:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload


class _Chat:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.posts: list[dict] = []

    def post(self, url: str, headers: dict, json: dict) -> _Response:
        self.posts.append({"url": url, "headers": headers, "json": json})
        return _Response(200, self.payload)

    def close(self) -> None:
        return None


def _ready(client, name: str = "Field test") -> str:
    campaign_id = client.post("/v1/campaigns", json=brief(name=name)).json()["id"]
    plan = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
    plan_id = plan["plan"]["id"]
    assert client.post(f"/v1/plans/{plan_id}/approve").status_code == 200
    return campaign_id


def _generate(client, campaign_id: str, key: str) -> dict:
    created = client.post(
        "/v1/generations",
        json={
            "campaign_id": campaign_id,
            "provider": "OpenRouter",
            "model_id": "bytedance-seed/seedream-5-5",
            "modality": "image",
            "prompt_snapshot": "A linen shirt on a warm ground.",
        },
        headers={"Idempotency-Key": key},
    )
    assert created.status_code == 201
    return created.json()


def _workflow(client, campaign_id: str):
    db = client.app.state.session_factory()
    try:
        campaign = db.get(Campaign, campaign_id)
        return campaign.workflow.state, campaign.workflow.iteration, campaign.workflow.error
    finally:
        db.close()


def test_vision_request_uses_the_chat_api_and_rejects_a_score_above_one() -> None:
    scores = {key: 0.5 for key in SCORE_KEYS}
    scores["rationale"] = "The shirt reads, and the ground stays quiet."
    client = _Chat({"choices": [{"message": {"content": json.dumps(scores)}}]})
    draft = VisionEvaluator("test-key", "vision-test", "https://llm.example/v1", client=client).evaluate(  # type: ignore[arg-type]
        "Product: linen shirt",
        ("image/png", image_bytes("PNG")),
    )
    assert client.posts[0]["url"] == "https://llm.example/v1/chat/completions"
    assert client.posts[0]["json"]["model"] == "vision-test"
    assert draft.scores["prompt_adherence"] == 0.5
    assert draft.evaluator_model == "vision-test"

    client.payload = {"choices": [{"message": {"content": json.dumps({**scores, "composition": 4})}}]}
    try:
        VisionEvaluator("test-key", "vision-test", "https://llm.example/v1", client=client).evaluate(  # type: ignore[arg-type]
            "Product: linen shirt",
            ("image/png", image_bytes("PNG")),
        )
    except EvaluationError as exc:
        assert "outside 0 to 1" in exc.message
    else:
        raise AssertionError("expected a score outside 0 to 1")


def test_demo_generation_records_sample_scores(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign_id = _ready(client)
        _generate(client, campaign_id, "scored")
        assets = client.get("/v1/assets", params={"campaign_id": campaign_id}).json()
        evaluation = client.get(f"/v1/assets/{assets[0]['id']}/evaluation")
        assert evaluation.status_code == 200
        body = evaluation.json()
        assert body["heuristic"] is True
        assert body["evaluator_model"] == "sample"
        assert body["passed"] is True
        assert set(body["scores"]) == set(SCORE_KEYS)
        assert "No vision model was called" in body["rationale"]
        assert _workflow(client, campaign_id)[0] == "AwaitingHumanReview"
        jobs = client.get("/v1/jobs", params={"campaign_id": campaign_id}).json()
        assert len(jobs) == 1


def test_low_score_revises_the_prompt_without_another_image(tmp_path, monkeypatch) -> None:
    class Low:
        def evaluate(self, brief: str, image: tuple[str, bytes]) -> EvaluationDraft:
            del brief, image
            return EvaluationDraft(
                evaluator_model="sample",
                scores={key: 0.2 for key in SCORE_KEYS},
                rationale="The product is too small in the frame.",
            )

    monkeypatch.setattr("app.evaluator.evaluator_for", lambda settings: Low())
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign_id = _ready(client)
        _generate(client, campaign_id, "low")
        state, iteration, error = _workflow(client, campaign_id)
        assert state == "PromptRefinement"
        assert iteration == 1
        assert error is None
        campaign = client.get(f"/v1/campaigns/{campaign_id}").json()
        assert campaign["status"] == "review"
        assert "Heuristic review:" in campaign["plan"]["prompts"][0]["positive_prompt"]
        assert len(client.get("/v1/jobs", params={"campaign_id": campaign_id}).json()) == 1


def test_live_evaluation_without_a_vision_model_does_not_invent_scores(tmp_path, monkeypatch) -> None:
    png = image_bytes("PNG")

    class Provider:
        def generate(self, prompt: str):
            del prompt
            from app.images import ImageResult
            from decimal import Decimal

            return ImageResult(
                data=png,
                media_type="image/png",
                width=8,
                height=6,
                origin="live",
                cost_usd=Decimal("0.04"),
                cost_source="reported",
                provider_request_id="gen_1",
            )

    monkeypatch.setattr("app.images.provider_for", lambda settings: Provider())
    with build_client(
        tmp_path,
        muse_mode="live",
        muse_auto_generate=True,
        openrouter_api_key="test-key",
        llm_api_key="",
        llm_base_url="",
        llm_vision_model="",
    ) as client:
        campaign_id = _ready(client)
        created = _generate(client, campaign_id, "live-score")
        job = client.get(f"/v1/jobs/{created['id']}").json()
        assert job["status"] == "succeeded"
        assets = client.get("/v1/assets", params={"campaign_id": campaign_id}).json()
        assert client.get(f"/v1/assets/{assets[0]['id']}/evaluation").status_code == 404
        state, _iteration, error = _workflow(client, campaign_id)
        assert state == "AwaitingHumanReview"
        assert error is not None
        assert "LLM_VISION_MODEL" in error


def test_feedback_accepts_or_requests_another_pass(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign_id = _ready(client)
        _generate(client, campaign_id, "review")
        asset_id = client.get("/v1/assets", params={"campaign_id": campaign_id}).json()[0]["id"]
        changes = client.post(
            f"/v1/assets/{asset_id}/feedback",
            json={"rating": 2, "selected": False, "comment": "Move the shirt closer."},
        )
        assert changes.status_code == 200
        assert changes.json()["refinement"] == "available"
        assert changes.json()["workflow_state"] == "PromptRefinement"
        assert client.get(f"/v1/campaigns/{campaign_id}").json()["status"] == "review"

        selected = client.post(
            f"/v1/assets/{asset_id}/feedback",
            json={"rating": 5, "selected": True, "comment": ""},
        )
        assert selected.status_code == 200
        assert selected.json()["refinement"] == "accepted"
        assert client.get(f"/v1/campaigns/{campaign_id}").json()["status"] == "delivered"
        blocked = client.post(
            f"/v1/assets/{asset_id}/feedback",
            json={"rating": 1, "selected": False, "comment": "Again."},
        )
        assert blocked.status_code == 409


def test_comparison_uses_recorded_jobs(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        first = _ready(client, "First")
        second = _ready(client, "Second")
        _generate(client, first, "a")
        _generate(client, first, "b")
        _generate(client, second, "c")
        first_assets = [row["id"] for row in client.get("/v1/assets", params={"campaign_id": first}).json()]
        other = client.get("/v1/assets", params={"campaign_id": second}).json()[0]["id"]
        mixed = client.post("/v1/comparisons", json={"asset_ids": [first_assets[0], other]})
        assert mixed.status_code == 422
        compared = client.post("/v1/comparisons", json={"asset_ids": first_assets[:2]})
        assert compared.status_code == 200
        body = compared.json()
        assert body["heuristic"] is True
        assert body["campaign_id"] == first
        assert len(body["sides"]) == 2
        assert body["sides"][0]["latency_ms"] is not None
        assert body["sides"][0]["cost_source"] == "simulated"
        assert body["sides"][0]["evaluation"]["heuristic"] is True
        assert body["sides"][0]["cost_usd"] is None


def test_benchmark_exports_csv_and_json(tmp_path) -> None:
    with build_client(tmp_path, muse_auto_generate=True) as client:
        rows = run_benchmark(client)
    assert len(rows) == 3
    exported = to_csv(rows)
    assert exported.splitlines()[0].startswith("campaign,model_id,origin")
    assert "prompt_adherence" in exported
    main(["--out", str(tmp_path / "bench")])
    saved = json.loads((tmp_path / "bench" / "benchmark.json").read_text())
    assert saved["heuristic"] is True
    assert len(saved["rows"]) == 3
    assert (tmp_path / "bench" / "benchmark.csv").is_file()
