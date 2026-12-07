# Muse

Muse is a generative studio for advertising and brand teams. A producer files a product brief. The studio turns that brief into a creative direction and, in later milestones, into campaign images and short video.

This repository is a standalone product. It has its own application, database, and documentation.

## The problem

Campaign production still splits the brief, the art direction, the prompt, and the generated files across chats, drives, and model playgrounds. Teams lose the link between a business objective and the asset that shipped, and they cannot compare models on the same brief with latency, cost, and a review in one place.

## Who it is for

- Agencies producing variant creative for a client
- E-commerce teams that need on-brand stills from a product photograph
- In-house brand studios running a repeatable campaign workflow

## What you can do today

Milestone 2 keeps the studio in **demo mode** and stores the work:

- A marketing page and an Open Studio entry
- A project dashboard whose campaigns are read from the API
- A campaign brief with style presets, ratio, format, budget, and checked reference uploads
- A creative-direction workspace that can be edited and approved, and saved with the brief
- Preview routes for generation, model comparison, video, the asset library, and monitoring

Approving a plan does not call a model and does not start a provider job. Sample pictures are compositions built for the demo, and each one is marked Sample. Spend and latency on the dashboard stay simulated.

## Architecture

```mermaid
flowchart LR
  web[NextjsStudio]
  api[FastAPI]
  db[(PostgreSQL)]
  redis[(Redis)]
  providers[ProviderAdapters]

  web --> api
  api --> db
  api --> redis
  api --> providers
```

The workflow is an explicit state machine: brief, plan, prompts, model choice, human approval, generation, heuristic evaluation, bounded revision, human review, and delivery. See [docs/architecture.md](docs/architecture.md) and the records in [docs/adr](docs/adr).

```mermaid
stateDiagram-v2
  [*] --> BriefAnalysis
  BriefAnalysis --> CreativePlanning
  CreativePlanning --> PromptConstruction
  PromptConstruction --> ModelSelection
  ModelSelection --> AwaitingPlanApproval
  AwaitingPlanApproval --> MediaGeneration
  MediaGeneration --> MultimodalEvaluation
  MultimodalEvaluation --> AwaitingHumanReview
  AwaitingHumanReview --> Delivered
```

## Stack

- Next.js, TypeScript, Tailwind CSS, shadcn/ui, Framer Motion, Lucide, Recharts
- FastAPI, Pydantic, SQLAlchemy, Alembic
- PostgreSQL and Redis
- Docker Compose

Image adapters planned for Seedream and FLUX.2 pro. Video adapter planned for Seedance. Planning and evaluation use an OpenAI-compatible chat API. Keys remain on the server.

## Local installation

Requirements: Node.js 22, Python 3.12, and npm.

```bash
cp .env.example .env

cd apps/api
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000

cd ../web
npm install
npm run dev
```

The studio is at [http://localhost:3000](http://localhost:3000). The API is at [http://localhost:8000/health](http://localhost:8000/health) and [http://localhost:8000/v1/mode](http://localhost:8000/v1/mode).

`alembic upgrade head` needs PostgreSQL. The URL in `.env.example` points at `localhost`, which matches Compose's published port. Leave `MUSE_MODE=demo`. Demo mode does not call paid APIs. On an empty database it inserts the sample campaigns.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Compose starts the web app, the API, PostgreSQL, and Redis. Published ports bind to localhost. The API and web containers run as non-root, and the web app waits until the API health check passes. The API container runs `alembic upgrade head` before it serves traffic. Uploaded references are stored in the `api_storage` volume. Redis is still unused until a worker starts calling providers.

## Environment

| Variable | Purpose |
| --- | --- |
| `MUSE_MODE` | `demo` or `live`. Demo ignores vendor keys. |
| `MUSE_SPEND_LIMIT_USD` | Workspace ceiling checked before live jobs. Demo jobs do not count. |
| `MUSE_RATE_LIMIT_PER_MINUTE` | Live generation requests stored in the last minute. |
| `NEXT_PUBLIC_API_URL` | Browser base URL for the mode endpoint. |
| `ARK_BASE_URL` | BytePlus or Volcengine Ark host. |
| `ARK_API_KEY` | Ark bearer token. Empty in demo. |
| `SEEDREAM_MODEL_ID` | Image model id for the selected Ark region. |
| `SEEDANCE_MODEL_ID` | Video model id for the selected Ark region. |
| `BFL_API_KEY` | Black Forest Labs key for FLUX. |
| `FLUX_MODEL_PATH` | Path on `api.bfl.ai`, default `/v1/flux-2-pro`. |
| `LLM_BASE_URL` | OpenAI-compatible host for planning and evaluation. |
| `LLM_API_KEY` | Key for that host. |
| `LLM_MODEL` | Planner model id. |
| `LLM_VISION_MODEL` | Multimodal evaluator model id. |
| `DATABASE_URL` | PostgreSQL URL. Required for campaign, upload, and job routes. |
| `REDIS_URL` | Redis URL, used when the worker starts. |
| `MUSE_MAX_UPLOAD_BYTES` | Maximum reference upload size. Default 8000000. |
| `STORAGE_DIR` | Directory for reference files. Default `storage`. |
| `MUSE_SEED_SAMPLES` | In demo mode, insert the sample campaigns when the database is empty. |

Model ids in `.env.example` match the public documentation at the time of writing and should be re-checked in the vendor console before a live call. See [docs/architecture.md](docs/architecture.md) for hosts, authentication, and the cost rules.

## API

| Method | Path | Milestone |
| --- | --- | --- |
| `GET` | `/health` | 1 |
| `GET` | `/v1/mode` | 1 |
| `GET`, `POST` | `/v1/campaigns` | 2 |
| `GET`, `PATCH` | `/v1/campaigns/{id}` | 2 |
| `POST` | `/v1/campaigns/{id}/references` | 2 |
| `GET` | `/v1/references/{id}/file` | 2 |
| `POST` | `/v1/campaigns/{id}/plan` | 2 |
| `PATCH` | `/v1/plans/{id}` | 2 |
| `POST` | `/v1/plans/{id}/approve` | 2 |
| `POST` | `/v1/generations` | 3 |
| `GET` | `/v1/jobs` | 3 |
| `GET` | `/v1/jobs/{id}` | 2 |
| `POST` | `/v1/jobs/{id}/cancel` | 2 |
| `GET` | `/v1/assets` | 2 |
| `GET` | `/v1/assets/{id}/file` | 3 |
| `GET` | `/v1/metrics` | 6 |
| `GET` | `/v1/assets/{id}/evaluation` | 5 |
| `POST` | `/v1/assets/{id}/feedback` | 5 |
| `POST` | `/v1/comparisons` | 5 |

`GET /v1/mode` returns `{ "mode": "demo", "generation": "sample" }` or `{ "mode": "live", "generation": "live" }`.

`POST /v1/generations` requires an `Idempotency-Key` header and an approved plan. A repeat of the same key returns the existing job. Demo mode saves a labelled sample. Live mode calls OpenRouter model `bytedance-seed/seedream-5-5` and refuses the request when `OPENROUTER_API_KEY` is missing. FLUX.2 pro is not called. Approving a plan does not start generation.

## Evaluation and cost

After a still is saved, Muse records heuristic scores for prompt adherence, product fidelity, brand consistency, composition, aesthetic quality, and channel suitability. They are model judgements, not ground truth, and they sit beside human ratings. The mean passes at 0.70. A weaker mean moves the workflow to prompt refinement when a revision remains, and it does not start another image. Demo mode writes sample scores. Live mode calls `LLM_VISION_MODEL` and records no score when that model is not configured.

`python -m app.benchmark --out <dir>` runs three fixed briefs in an isolated demo database and writes `benchmark.csv` and `benchmark.json`. It does not call a paid API.

Latency is measured around the provider call. Cost is recorded when the provider reports it, estimated only from a checked price table, and otherwise left unknown. Demo figures are simulated and labelled.

## Decisions and limits

- The workflow engine is a persisted state machine so approval and retry stay explicit. See [docs/adr/001-workflow-engine.md](docs/adr/001-workflow-engine.md).
- Demo and live factories are separate so sample media cannot replace a failed live call. See [docs/adr/002-demo-live-modes.md](docs/adr/002-demo-live-modes.md).
- Vendor details stay in adapters and environment variables. See [docs/adr/003-provider-boundaries.md](docs/adr/003-provider-boundaries.md).

Known limits: no accounts, and no FLUX or Seedance calls. Reference images are stored after the type and signature checks, and they are not sent to OpenRouter. The monitoring page draws only jobs stored in the database. Video is still a later milestone.

## Next

Seedance video follows the order in [PLAN.md](PLAN.md). Milestone 7 is image-to-video and optional speech.
