import base64
import io

import httpx
import pytest
from PIL import Image

from app import gemini_layers
from app.images import GenerationError
from app.layers import LayerStyle, png, render
from app.models import Asset
from app.storage import LocalStorage
from tests.conftest import build_client
from tests.test_controls import _generate, _ready


def decoded(response):
    assert response.status_code == 200, response.text[:100] if response.status_code != 200 else ""
    return Image.open(io.BytesIO(response.content)).convert("RGBA")


def flat_asset(client):
    campaign = _ready(client)
    with client.app.state.session_factory.begin() as db:
        asset = Asset(id="old-still", campaign_id=campaign, kind="image", origin="live",
                      storage_key="assets/flat.png", mime_type="image/png", width=40, height=30)
        db.add(asset)
    client.app.state.storage.save("assets/flat.png", png(Image.new("RGB", (40, 30), "white")))
    return "/v1/assets/old-still"


def test_demo_layers_preview_and_reeditable_versions(tmp_path):
    with build_client(tmp_path, muse_auto_generate=True) as client:
        campaign = _ready(client)
        _generate(client, campaign, "layer-sample")
        asset = client.get("/v1/assets").json()[0]
        path = f"/v1/assets/{asset['id']}"
        original = client.get(f"{path}/file").content
        doc = client.get(f"{path}/layers").json()
        assert [item["name"] for item in doc["layers"]] == ["Background", "Bottle", "Label"]
        assert not doc["can_decompose"]
        styles = doc["layers"]
        styles[1].update(color="#33aabb", texture="linen")
        body = {"styles": styles}
        solo = decoded(client.post(f"{path}/layer-preview?solo=1", json=body))
        assert solo.getpixel((0, 0))[3] == 0
        preview = decoded(client.post(f"{path}/layer-preview", json=body))
        response = client.post(f"{path}/variants", json=body)
        assert response.status_code == 200
        variant = f"/v1/assets/{response.json()['id']}"
        assert client.post(f"{path}/variants", json=body).json() == response.json()
        assert len(client.get("/v1/assets").json()) == 2
        assert client.get(f"{variant}/layers").json()["layers"] == styles
        assert client.get(f"{variant}/layers").json()["source_asset_id"] == asset["id"]
        saved = decoded(client.get(f"{variant}/file"))
        assert saved.tobytes() == preview.tobytes()
        before = Image.open(io.BytesIO(original))
        assert saved.getpixel((300, 345)) != before.getpixel((300, 345))
        assert saved.getpixel((90, 210)) == before.getpixel((90, 210))
        assert saved.getpixel((250, 420)) == before.getpixel((250, 420))
        assert client.get(f"{path}/file").content == original


def test_legacy_cutout_and_style_validation(client):
    path = flat_asset(client)
    assert client.get(f"{path}/layers").json()["layers"][0]["name"] == "Image"
    cut = client.post(f"{path}/cutout", json={"points": [[0, 0], [0.5, 0], [0.5, 1], [0, 1]]})
    assert cut.status_code == 200
    version = f"/v1/assets/{cut.json()['id']}"
    styles = client.get(f"{version}/layers").json()["layers"]
    styles[0]["visible"] = False
    styles[1]["color"] = "#336633"
    edited = decoded(client.post(f"{version}/layer-preview", json={"styles": styles}))
    assert edited.getpixel((31, 14))[3] == 0
    assert edited.getpixel((8, 14)) == (51, 102, 51, 255)
    assert client.post(f"{version}/variants", json={"styles": [{}]}).status_code == 422
    assert client.post(f"{path}/cutout", json={"points": [[0, 0]] * 3}).status_code == 422
    assert client.post(f"{path}/cutout", json={"points": [[1.5, 0]] * 3}).status_code == 422
    assert client.post(f"{path}/variants", json={"styles": [{"color": "red"}]}).status_code == 422
    assert client.post(f"{path}/decompose", headers={"Idempotency-Key": "demo"}).status_code == 409


def gemini_reply(url, *, opaque=False):
    images = []
    for mode, color in [("RGB", "white"), ("RGBA", (30, 60, 90, 0)), ("RGBA", (40, 20, 60, 0))]:
        image = Image.new(mode, (40, 30), "white" if opaque else color)
        image.putpixel((10, 10), (60, 70, 80, 255) if mode == "RGBA" else (60, 70, 80))
        images.append({"type": "image", "mime_type": "image/png", "data": base64.b64encode(png(image)).decode()})
    return httpx.Response(200, request=httpx.Request("POST", url), json={
        "id": "interaction-id", "steps": [{"type": "model_output", "content": [{"type": "text"}, *images]}]})


def test_live_split_registered_job_without_openrouter(tmp_path, monkeypatch):
    calls = []

    def post(url, headers, json, timeout):
        calls.append(json)
        assert headers["x-goog-api-key"] == "test"
        assert headers["Api-Revision"] == "2026-05-20"
        assert url.endswith("/v1beta/interactions") and timeout >= 300
        assert json["model"] == "gemini-nano-banana-3"
        assert json["response_format"]["aspect_ratio"] == "4:3"
        assert json["input"][0]["mime_type"] == "image/png"
        return gemini_reply(url)

    monkeypatch.setattr(gemini_layers.httpx, "post", post)
    with build_client(tmp_path, muse_mode="live", gemini_api_key="test", muse_auto_generate=True) as client:
        path = flat_asset(client)
        response = client.post(f"{path}/decompose", headers={"Idempotency-Key": "split"})
        assert response.status_code == 201
        job_id = response.json()["id"]
        assert client.post(f"{path}/decompose", headers={"Idempotency-Key": "split"}).json()["id"] == job_id
        job = client.get(f"/v1/jobs/{job_id}").json()
        assert job["status"] == "succeeded"
        assert job["model_id"] == gemini_layers.MODEL and len(calls) == 1
        asset = next(a for a in client.get("/v1/assets").json() if a["job_id"] == job_id)
        doc = client.get(f"/v1/assets/{asset['id']}/layers").json()
        assert doc["source_asset_id"] == "old-still"
        assert [item["name"] for item in doc["layers"]] == ["Background", "Product", "Details"]


def test_invalid_provider_layers_refused(monkeypatch):
    monkeypatch.setattr(gemini_layers.httpx, "post", lambda url, **kwargs: gemini_reply(url, opaque=True))
    with pytest.raises(GenerationError, match="transparent foregrounds"):
        gemini_layers.decompose(png(Image.new("RGB", (40, 30))), "image/png", "test")

def test_phone_image_orientation_matches_the_preview_and_saved_version(tmp_path):
    storage = LocalStorage(tmp_path)
    photo = Image.new("RGB", (1200, 600), "white")
    exif = photo.getexif()
    exif[274] = 6
    photo.save(storage.path_for("phone.jpg"), exif=exif)
    items = [{"key": "phone.jpg"}]
    style = [LayerStyle(color="#773355")]
    assert render(storage, items, style, preview=True).size == (450, 900)
    assert render(storage, items, style).size == (600, 1200)


@pytest.mark.parametrize("opaque", [False, True])
def test_openrouter_split_bills_once_and_preserves_model_and_source(tmp_path, monkeypatch, opaque):
    calls = []

    def post(url, headers, json, timeout):
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert headers["Authorization"] == "Bearer layer-key"
        assert json["model"] == "google/gemini-nano-banana-3"
        content = json["messages"][0]["content"]
        assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")
        assert content[1]["text"] == gemini_layers.PROMPT
        assert json["image_config"] == {"aspect_ratio": "4:3", "image_size": "2K"}
        calls.append(url)
        blocks = gemini_reply(url, opaque=opaque).json()["steps"][0]["content"]
        images = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + b["data"]}}
                  for b in blocks if b["type"] == "image"]
        return httpx.Response(200, request=httpx.Request("POST", url), json={
            "id": "or-request", "choices": [{"message": {"images": images}}], "usage": {"cost": 0.16},
        })

    monkeypatch.setattr(gemini_layers.httpx, "post", post)
    with build_client(tmp_path, muse_mode="live", openrouter_layer_api_key="layer-key",
                      openrouter_api_key="still-key", muse_auto_generate=True) as client:
        path = flat_asset(client)
        assert client.get(f"{path}/layers").json()["can_decompose"]
        response = client.post(f"{path}/decompose", headers={"Idempotency-Key": "or-test"})
        assert response.status_code == 201
        job_id = response.json()["id"]
        assert client.post(f"{path}/decompose", headers={"Idempotency-Key": "or-test"}).json()["id"] == job_id
        job = client.get(f"/v1/jobs/{job_id}").json()
        assert len(calls) == 1 and job["attempt"] == 1
        assert job["provider"] == "OpenRouter" and job["model_id"] == gemini_layers.OPENROUTER_MODEL
        assert job["actual_cost_usd"] == 0.16 and job["provider_request_id"] == "or-request"
        assets = [asset for asset in client.get("/v1/assets").json() if asset["job_id"] == job_id]
        if opaque:
            assert job["status"] == "failed" and not assets
        else:
            assert job["status"] == "succeeded"
            doc = client.get(f"/v1/assets/{assets[0]['id']}/layers").json()
            assert doc["source_asset_id"] == "old-still"
            assert [item["name"] for item in doc["layers"]] == ["Background", "Product", "Details"]
