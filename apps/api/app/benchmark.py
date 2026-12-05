"""Run a fixed set of briefs in demo mode and export heuristic scores.

The script builds its own SQLite database and never calls a paid provider.
"""

import argparse
import csv
import io
import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import Settings
from app.evaluator import SCORE_KEYS
from app.main import create_app
from app.models import Base

BRIEFS = [
    {
        "name": "Linen shirt",
        "product_description": "A sand linen shirt with a horn button.",
        "brand_identity": "Quiet utility.",
        "target_audience": "Independent shops.",
        "marketing_objective": "Announce the spring shirt.",
        "creative_style": "minimalist",
        "aspect_ratio": "1:1",
        "output_format": "still",
        "budget_limit_usd": 12,
    },
    {
        "name": "Ceramic cup",
        "product_description": "A matte stoneware cup in warm white.",
        "brand_identity": "Tableware with a short glaze line.",
        "target_audience": "Home cooks.",
        "marketing_objective": "Show the cup on a breakfast table.",
        "creative_style": "lifestyle",
        "aspect_ratio": "4:5",
        "output_format": "still",
        "budget_limit_usd": 18,
    },
    {
        "name": "Wool coat",
        "product_description": "A charcoal wool coat with a hidden placket.",
        "brand_identity": "Tailoring without a logo.",
        "target_audience": "City commuters.",
        "marketing_objective": "Introduce the winter coat.",
        "creative_style": "luxury-editorial",
        "aspect_ratio": "3:4",
        "output_format": "still",
        "budget_limit_usd": 24,
    },
]

COLUMNS = [
    "campaign",
    "model_id",
    "origin",
    "latency_ms",
    "cost_usd",
    "cost_source",
    "heuristic",
    "evaluator_model",
    "mean",
    *SCORE_KEYS,
    "rationale",
]


def run_benchmark(client: TestClient) -> list[dict]:
    rows: list[dict] = []
    for index, body in enumerate(BRIEFS):
        created = client.post("/v1/campaigns", json=body)
        created.raise_for_status()
        campaign = created.json()
        drafted = client.post(f"/v1/campaigns/{campaign['id']}/plan/draft")
        drafted.raise_for_status()
        plan = drafted.json()["plan"]
        approved = client.post(f"/v1/plans/{plan['id']}/approve")
        approved.raise_for_status()
        prompt = plan["prompts"][0]
        job = client.post(
            "/v1/generations",
            json={
                "campaign_id": campaign["id"],
                "provider": prompt["provider"],
                "model_id": prompt["model_id"],
                "modality": "image",
                "prompt_snapshot": prompt["positive_prompt"],
            },
            headers={"Idempotency-Key": f"benchmark-{index}"},
        )
        job.raise_for_status()
        finished = client.get(f"/v1/jobs/{job.json()['id']}")
        finished.raise_for_status()
        assets = client.get("/v1/assets", params={"campaign_id": campaign["id"]})
        assets.raise_for_status()
        asset_id = assets.json()[0]["id"]
        evaluation = client.get(f"/v1/assets/{asset_id}/evaluation")
        evaluation.raise_for_status()
        score = evaluation.json()
        recorded = finished.json()
        rows.append(
            {
                "campaign": body["name"],
                "model_id": recorded["model_id"],
                "origin": assets.json()[0]["origin"],
                "latency_ms": recorded["latency_ms"],
                "cost_usd": recorded["actual_cost_usd"],
                "cost_source": recorded["cost_source"],
                "heuristic": score["heuristic"],
                "evaluator_model": score["evaluator_model"],
                "mean": score["mean"],
                **score["scores"],
                "rationale": score["rationale"],
            }
        )
    return rows


def to_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def to_json(rows: list[dict]) -> str:
    return json.dumps({"heuristic": True, "rows": rows}, indent=2)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Export a demo benchmark as CSV and JSON.")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    settings = Settings(
        muse_mode="demo",
        database_url=f"sqlite:///{out / 'benchmark.db'}",
        storage_dir=str(out / "storage"),
        muse_seed_samples=False,
        muse_auto_generate=True,
        llm_api_key="",
        openrouter_api_key="",
    )
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as client:
        rows = run_benchmark(client)
    (out / "benchmark.csv").write_text(to_csv(rows), encoding="utf-8")
    (out / "benchmark.json").write_text(to_json(rows), encoding="utf-8")


if __name__ == "__main__":
    main()
