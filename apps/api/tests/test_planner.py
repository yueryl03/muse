import json

from app.planner import ChatPlanner, PlanDraft
from tests.conftest import brief, build_client


class _Response:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict:
        return self._payload


class _Client:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.posts: list[dict] = []

    def post(self, url: str, headers: dict, json: dict) -> _Response:
        self.posts.append({"url": url, "headers": headers, "json": json})
        return _Response(200, self.payload)

    def close(self) -> None:
        return None


def test_demo_draft_is_a_sample_and_routes_seedream(tmp_path) -> None:
    with build_client(tmp_path) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        drafted = client.post(f"/v1/campaigns/{campaign_id}/plan/draft")
        assert drafted.status_code == 201
        body = drafted.json()
        assert body["status"] == "awaiting_approval"
        assert body["plan"]["origin"] == "sample"
        assert body["plan"]["prompts"][0]["model_id"] == "bytedance-seed/seedream-5-5"
        assert body["plan"]["prompts"][0]["negative_prompt"] is None
        assert body["revisions_used"] == 0
        approved = client.post(f"/v1/plans/{body['plan']['id']}/approve")
        assert approved.status_code == 200
        assert approved.json()["status"] == "ready"
        assert client.get("/v1/jobs", params={"campaign_id": campaign_id}).json() == []


def test_live_planning_requires_a_model(tmp_path) -> None:
    with build_client(tmp_path, muse_mode="live", llm_api_key="") as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        response = client.post(f"/v1/campaigns/{campaign_id}/plan/draft")
        assert response.status_code == 409
        assert client.get(f"/v1/campaigns/{campaign_id}").json()["plan"] is None


def test_chat_planner_requests_json_from_the_configured_model() -> None:
    client = _Client(
        {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {
                                "concept": "One candle, a wide field.",
                                "rationale": "The vessel should read before the wick.",
                                "visual_direction": "Warm paper and cedar.",
                                "composition": "Left third.",
                                "lighting": "Soft north light.",
                                "palette": ["#E7D7C1"],
                                "positive_prompt": "A soy candle in a cedar vessel.",
                            }
                        )
                    }
                }
            ]
        }
    )
    result = ChatPlanner(
        "test-key",
        "nvidia/nemotron-3.5-super-vl:free",
        "https://openrouter.ai/api/v1",
        client=client,  # type: ignore[arg-type]
    ).draft("Name: Cedar", [])
    assert client.posts[0]["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert client.posts[0]["headers"]["Authorization"] == "Bearer test-key"
    assert client.posts[0]["json"]["model"] == "nvidia/nemotron-3.5-super-vl:free"
    assert client.posts[0]["json"]["response_format"] == {"type": "json_object"}
    assert result.origin == "live"
    assert result.concept == "One candle, a wide field."


def test_revision_stops_after_two(tmp_path) -> None:
    with build_client(tmp_path) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        plan_id = client.post(f"/v1/campaigns/{campaign_id}/plan/draft").json()["plan"]["id"]
        first = client.post(f"/v1/plans/{plan_id}/revise", json={"note": "Warmer light."})
        assert first.status_code == 200
        assert first.json()["revisions_used"] == 1
        second_id = first.json()["plan"]["id"]
        second = client.post(f"/v1/plans/{second_id}/revise", json={"note": "Closer crop."})
        assert second.status_code == 200
        third = client.post(
            f"/v1/plans/{second.json()['plan']['id']}/revise",
            json={"note": "Again."},
        )
        assert third.status_code == 409


def test_live_draft_uses_the_injected_planner(tmp_path, monkeypatch) -> None:
    class Stub:
        def draft(self, brief: str, images: list[tuple[str, bytes]], note: str = "") -> PlanDraft:
            del brief, images, note
            return PlanDraft(
                concept="A quiet candle.",
                rationale="Leave the field empty.",
                visual_direction="Cedar and paper.",
                composition="Square.",
                lighting="Soft.",
                palette=["#F4EFE8"],
                positive_prompt="A cedar candle on warm paper.",
                provider="",
                model_id="",
                reason="",
                origin="live",
            )

    monkeypatch.setattr("app.routers.campaigns.planner_for", lambda settings: Stub())
    with build_client(
        tmp_path,
        muse_mode="live",
        llm_api_key="test-key",
        llm_base_url="https://openrouter.ai/api/v1",
        llm_model="nvidia/nemotron-3.5-super-vl:free",
    ) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        drafted = client.post(f"/v1/campaigns/{campaign_id}/plan/draft")
        assert drafted.status_code == 201
        assert drafted.json()["plan"]["origin"] == "live"
        assert drafted.json()["plan"]["prompts"][0]["provider"] == "OpenRouter"
