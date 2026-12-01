from app.models import Asset, GenerationJob, utcnow
from tests.conftest import brief, build_client, image_bytes, plan_body


def approve(client, campaign_id: str) -> None:
    created = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body())
    assert created.status_code == 201
    approved = client.post(f"/v1/plans/{created.json()['plan']['id']}/approve")
    assert approved.status_code == 200


def test_campaign_round_trip(client) -> None:
    created = client.post("/v1/campaigns", json=brief())
    assert created.status_code == 201
    body = created.json()
    assert body["status"] == "draft"
    assert body["workspace_id"] == "ws-muse"
    assert body["plan"] is None
    assert body["budget_limit_usd"] == 12

    listed = client.get("/v1/campaigns")
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [body["id"]]

    fetched = client.get(f"/v1/campaigns/{body['id']}")
    assert fetched.json()["name"] == "Field test"

    patched = client.patch(
        f"/v1/campaigns/{body['id']}",
        json={"name": "Field test revised", "budget_limit_usd": 18.5},
    )
    assert patched.status_code == 200
    assert patched.json()["name"] == "Field test revised"
    assert patched.json()["budget_limit_usd"] == 18.5
    assert client.get("/v1/campaigns/missing").status_code == 404


def test_rejects_invalid_brief(client) -> None:
    response = client.post("/v1/campaigns", json=brief(name="  ", budget_limit_usd=-1))
    assert response.status_code == 422


def test_reference_upload_and_download(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    payload = image_bytes("PNG")
    uploaded = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("bottle.png", payload, "image/png")},
    )
    assert uploaded.status_code == 201
    reference = uploaded.json()
    assert reference["filename"] == "bottle.png"
    assert reference["content_type"] == "image/png"
    assert reference["width"] == 8
    assert reference["height"] == 6
    assert reference["byte_size"] == len(payload)

    downloaded = client.get(f"/v1/references/{reference['id']}/file")
    assert downloaded.status_code == 200
    assert downloaded.content == payload
    assert downloaded.headers["content-type"].startswith("image/png")

    campaign = client.get(f"/v1/campaigns/{campaign_id}").json()
    assert campaign["references"][0]["id"] == reference["id"]


def test_rejects_mismatched_and_unknown_uploads(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    png = image_bytes("PNG")
    spoofed = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("bottle.jpg", png, "image/jpeg")},
    )
    assert spoofed.status_code == 415

    text = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("notes.png", b"not an image", "image/png")},
    )
    assert text.status_code == 415

    empty = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("empty.png", b"", "image/png")},
    )
    assert empty.status_code == 415


def test_rejects_oversize_upload(tmp_path) -> None:
    with build_client(tmp_path, muse_max_upload_bytes=32) as client:
        campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
        response = client.post(
            f"/v1/campaigns/{campaign_id}/references",
            files={"file": ("bottle.png", image_bytes("PNG"), "image/png")},
        )
        assert response.status_code == 413


def test_accepts_jpeg_and_webp(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    jpeg = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("bottle.jpg", image_bytes("JPEG"), "image/jpeg")},
    )
    webp = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("bottle.webp", image_bytes("WEBP"), "image/webp")},
    )
    assert jpeg.status_code == 201
    assert webp.status_code == 201
    assert jpeg.json()["content_type"] == "image/jpeg"
    assert webp.json()["content_type"] == "image/webp"


def test_plan_is_stored_edited_and_approved_without_a_job(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    created = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body())
    assert created.status_code == 201
    campaign = created.json()
    assert campaign["status"] == "awaiting_approval"
    assert campaign["plan"]["origin"] == "sample"
    assert campaign["plan"]["status"] == "pending_approval"
    assert campaign["plan"]["prompts"][0]["positive_prompt"].startswith("Minimalist")

    plan_id = campaign["plan"]["id"]
    edited = client.patch(
        f"/v1/plans/{plan_id}",
        json=plan_body(concept="A quieter shirt, still on the open ground."),
    )
    assert edited.status_code == 200
    assert edited.json()["plan"]["concept"].startswith("A quieter shirt")
    assert edited.json()["plan"]["version"] == 1

    approved = client.post(f"/v1/plans/{plan_id}/approve")
    assert approved.status_code == 200
    assert approved.json()["status"] == "ready"
    assert approved.json()["plan"]["status"] == "approved"
    assert client.get("/v1/assets").json() == []


def test_a_new_plan_supersedes_the_previous_one(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    first = client.post(f"/v1/campaigns/{campaign_id}/plan", json=plan_body()).json()
    second = client.post(
        f"/v1/campaigns/{campaign_id}/plan",
        json=plan_body(concept="Second direction."),
    ).json()
    assert second["plan"]["version"] == 2
    assert second["plan"]["id"] != first["plan"]["id"]
    replaced = client.patch(f"/v1/plans/{first['plan']['id']}", json=plan_body())
    assert replaced.status_code == 409


def test_generation_job_is_durable_and_idempotent(client) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    approve(client, campaign_id)
    reference_id = client.post(
        f"/v1/campaigns/{campaign_id}/references",
        files={"file": ("bottle.png", image_bytes("PNG"), "image/png")},
    ).json()["id"]
    payload = {
        "campaign_id": campaign_id,
        "provider": "Ark",
        "model_id": "dola-seedream-5-5-261028",
        "modality": "image",
        "prompt_snapshot": "A linen shirt on a warm ground.",
        "parameters": {"size": "1024x1024"},
        "reference_asset_ids": [reference_id],
    }
    created = client.post("/v1/generations", json=payload, headers={"Idempotency-Key": "job-1"})
    assert created.status_code == 201
    job = created.json()
    assert job["status"] == "queued"
    assert job["actual_cost_usd"] is None
    assert job["cost_source"] is None
    assert job["reference_asset_ids"] == [reference_id]
    assert job["workflow_id"]

    replay = client.post("/v1/generations", json=payload, headers={"Idempotency-Key": "job-1"})
    assert replay.status_code == 200
    assert replay.json()["id"] == job["id"]

    missing = client.post("/v1/generations", json=payload)
    assert missing.status_code == 422

    foreign = client.post(
        "/v1/generations",
        json={**payload, "reference_asset_ids": ["not-this-campaign"]},
        headers={"Idempotency-Key": "job-2"},
    )
    assert foreign.status_code == 422

    fetched = client.get(f"/v1/jobs/{job['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["prompt_snapshot"] == payload["prompt_snapshot"]

    cancelled = client.post(f"/v1/jobs/{job['id']}/cancel")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled.json()["finished_at"]
    again = client.post(f"/v1/jobs/{job['id']}/cancel")
    assert again.status_code == 200
    assert again.json()["status"] == "cancelled"


def test_finished_job_cannot_be_cancelled(client, session) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    approve(client, campaign_id)
    job_id = client.post(
        "/v1/generations",
        json={
            "campaign_id": campaign_id,
            "provider": "Black Forest Labs",
            "model_id": "flux-2-pro",
            "modality": "image",
            "prompt_snapshot": "A linen shirt.",
        },
        headers={"Idempotency-Key": "done"},
    ).json()["id"]
    job = session.get(GenerationJob, job_id)
    assert job is not None
    job.status = "succeeded"
    job.finished_at = utcnow()
    session.commit()

    response = client.post(f"/v1/jobs/{job_id}/cancel")
    assert response.status_code == 409


def test_asset_list_reads_stored_rows(client, session) -> None:
    campaign_id = client.post("/v1/campaigns", json=brief()).json()["id"]
    approve(client, campaign_id)
    job_id = client.post(
        "/v1/generations",
        json={
            "campaign_id": campaign_id,
            "provider": "Ark",
            "model_id": "dola-seedream-5-5-261028",
            "modality": "image",
            "prompt_snapshot": "A linen shirt.",
        },
        headers={"Idempotency-Key": "asset-job"},
    ).json()["id"]
    session.add(
        Asset(
            id="asset-1",
            campaign_id=campaign_id,
            job_id=job_id,
            kind="image",
            origin="sample",
            storage_key="assets/asset-1.png",
            mime_type="image/png",
            width=8,
            height=6,
            favourite=False,
        )
    )
    session.commit()

    listed = client.get("/v1/assets", params={"campaign_id": campaign_id})
    assert listed.status_code == 200
    body = listed.json()
    assert body[0]["id"] == "asset-1"
    assert body[0]["origin"] == "sample"
    assert "storage_key" not in body[0]
    assert client.get("/v1/assets", params={"campaign_id": "someone-else"}).json() == []


def test_demo_seed_loads_sample_campaigns(tmp_path) -> None:
    with build_client(tmp_path, muse_seed_samples=True) as client:
        listed = client.get("/v1/campaigns")
        assert listed.status_code == 200
        names = {item["name"] for item in listed.json()}
        assert names == {"Atelier No. 12", "Hale stoneware", "Northline Field", "Lumen serum"}
        atelier = next(item for item in listed.json() if item["id"] == "atelier-no-12")
        assert atelier["plan"]["origin"] == "sample"
        assert atelier["plan"]["status"] == "pending_approval"
        assert atelier["status"] == "awaiting_approval"
