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

Milestone 1 is the studio interface in **demo mode**:

- A marketing page and an Open Studio entry
- A project dashboard with sample campaigns, assets, activity, and costs marked simulated
- A campaign brief with style presets, ratio, format, and budget
- A creative-direction workspace that can be edited and approved locally
- Preview routes for generation, model comparison, video, the asset library, and monitoring

Approving a plan does not call a model. Sample pictures are compositions built for the demo, and each one is marked Sample.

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
- FastAPI, Pydantic, SQLAlchemy (from Milestone 2)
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
uvicorn app.main:app --reload --port 8000

cd ../web
npm install
npm run dev
```

The studio is at [http://localhost:3000](http://localhost:3000). The API is at [http://localhost:8000/health](http://localhost:8000/health) and [http://localhost:8000/v1/mode](http://localhost:8000/v1/mode).

Leave `MUSE_MODE=demo`. Demo mode does not call paid APIs.

## Docker

```bash
cp .env.example .env
docker compose up --build
```

Compose starts the web app, the API, PostgreSQL, and Redis. Milestone 1 does not migrate a schema or enqueue jobs. The database and cache are there so the next milestone can use them.

## Environment

| Variable | Purpose |
| --- | --- |
| `MUSE_MODE` | `demo` or `live`. Demo ignores vendor keys. |
| `MUSE_SPEND_LIMIT_USD` | Workspace ceiling checked before live jobs. |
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
| `DATABASE_URL` | PostgreSQL URL, used from Milestone 2. |
| `REDIS_URL` | Redis URL, used when the worker starts. |

Model ids in `.env.example` match the public documentation at the time of writing and should be re-checked in the vendor console before a live call. See [docs/architecture.md](docs/architecture.md) for hosts, authentication, and the cost rules.

## API

| Method | Path | Milestone |
| --- | --- | --- |
| `GET` | `/health` | 1 |
| `GET` | `/v1/mode` | 1 |
| Campaign, plan, job, asset, and metrics routes | | 2+ |

`GET /v1/mode` returns `{ "mode": "demo", "generation": "sample" }` or `{ "mode": "live", "generation": "live" }`.

## Evaluation and cost

Heuristic scores for prompt adherence, product fidelity, brand consistency, composition, aesthetic quality, and channel suitability arrive with the evaluation milestone. They are model judgements, not ground truth, and they sit beside human ratings. The benchmark script will export CSV and JSON from a fixed set of briefs.

Latency is measured around the provider call. Cost is recorded when the provider reports it, estimated only from a checked price table, and otherwise left unknown. Demo figures are simulated and labelled.

## Decisions and limits

- The workflow engine is a persisted state machine so approval and retry stay explicit. See [docs/adr/001-workflow-engine.md](docs/adr/001-workflow-engine.md).
- Demo and live factories are separate so sample media cannot replace a failed live call. See [docs/adr/002-demo-live-modes.md](docs/adr/002-demo-live-modes.md).
- Vendor details stay in adapters and environment variables. See [docs/adr/003-provider-boundaries.md](docs/adr/003-provider-boundaries.md).

Known limits of this milestone: no accounts, no database writes, no live generation, and no persisted upload. Reference images preview in the browser only. The monitoring page waits for recorded jobs rather than drawing a sample traffic chart.

## Next

Image generation, agent planning, evaluation, production controls, and Seedance video follow the order in [PLAN.md](PLAN.md).
