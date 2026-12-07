# Architecture

Muse is a creative studio for agencies and brand teams. A user files a campaign brief, reviews a structured creative direction, and later generates, compares, and files marketing assets. This document defines the system. Milestone 1 shipped the interface and the mode flag. Milestone 2 adds the schema, campaign and reference APIs, stored plans, and durable job rows. Provider calls stay in later milestones.

## System context

```mermaid
flowchart LR
  web[NextjsStudio]
  api[FastAPI]
  db[(PostgreSQL)]
  redis[(Redis)]
  worker[JobWorker]
  providers[ProviderAdapters]
  storage[AssetStorage]

  web -->|mode and later REST| api
  api --> db
  api --> redis
  worker --> redis
  worker --> db
  worker --> providers
  worker --> storage
  api --> storage
```

The browser never holds provider credentials and never calls a model vendor. Next.js reads the public mode from `GET /v1/mode` and, from Milestone 2, the campaign API.

PostgreSQL is the source of truth for campaigns, plans, workflow state, jobs, assets, evaluations, feedback, and usage. Redis carries queue items, progress, rate-limit counters, and short-lived idempotency locks. If Redis is flushed, Postgres still describes every job.

Demo files live under local storage (`apps/api/storage`). An object-storage adapter can replace that path without changing job code.

Image providers may run to completion inside the worker. Video providers submit a task and the worker polls. Seedance generation is always asynchronous.

## Application layout

```
apps/web     Next.js App Router studio
apps/api     FastAPI application
docs         Architecture, ADRs, design system
```

Business rules sit behind provider interfaces. A campaign service will call a planner, a router, and a job service. Those services depend on protocols, not on vendor SDKs.

## Operating mode

`MUSE_MODE` is `demo` or `live`.

- Demo selects mock adapters even when keys are present. Assets are marked `sample`. Metrics shown in the Milestone 1 studio are marked simulated.
- Live selects real adapters. A missing key fails the request. The factory does not substitute sample media.

The studio banner reads the mode endpoint. When the API is unreachable, the interface stays on demo and says so.

## Workflow

```mermaid
stateDiagram-v2
  [*] --> BriefAnalysis
  BriefAnalysis --> CreativePlanning
  CreativePlanning --> PromptConstruction
  PromptConstruction --> ModelSelection
  ModelSelection --> AwaitingPlanApproval
  AwaitingPlanApproval --> MediaGeneration: approved
  AwaitingPlanApproval --> CreativePlanning: edited
  MediaGeneration --> MultimodalEvaluation
  MultimodalEvaluation --> PromptRefinement: belowThreshold
  PromptRefinement --> MediaGeneration: iterationUnderLimit
  MultimodalEvaluation --> AwaitingHumanReview: passOrLimitReached
  AwaitingHumanReview --> Delivered: accepted
  AwaitingHumanReview --> PromptRefinement: changesRequested
  BriefAnalysis --> Failed
  MediaGeneration --> Failed
  AwaitingPlanApproval --> Cancelled
  MediaGeneration --> Cancelled
```

States are stored on `workflows`. Every transition appends a `workflow_events` row with the actor (`system`, `agent`, or `user`). Prompt refinement may run at most twice. Further weak scores stop at human review.

Deterministic code validates briefs, enforces the workspace spend limit, chooses a model from declared capabilities, writes idempotency keys, and schedules retries. Agents propose creative directions, prompts, and heuristic scores.

### Agents and tools

| Component | Responsibility |
| --- | --- |
| Creative Director | Reads the brief and proposes concept, rationale, visual direction, composition, lighting, palette, prompts, and model recommendations |
| Prompt agent | Writes a prompt for the chosen model and revises it from evaluation notes |
| Model router | Scores configured models by capability, aspect ratio, remaining budget, and expected latency. Equal scores prefer the cheaper model. The reason is stored on the job |
| Generation tools | Image and video calls behind one request and result shape |
| Quality evaluator | Scores prompt adherence, product fidelity, brand consistency, composition, aesthetic quality, and channel fit, with a written rationale |
| Workflow controller | Owns state, order, retries, cancellation, approval, and failure |

Evaluator scores are heuristic model assessments. They are stored separately from human ratings and from the selection of a winning asset.

## Data model

Milestone 2 creates these tables. Names and columns are fixed now so the interface types match the API.

### workspaces

`id`, `name`, `created_at`

### campaigns

`id`, `workspace_id`, `name`, `status`, `product_description`, `brand_identity`, `target_audience`, `marketing_objective`, `creative_style`, `aspect_ratio`, `output_format`, `budget_limit_usd`, `created_at`, `updated_at`

Status values: `draft`, `planning`, `awaiting_approval`, `ready`, `generating`, `review`, `delivered`, `failed`, `cancelled`.

### reference_assets

`id`, `campaign_id`, `storage_key`, `filename`, `content_type`, `width`, `height`, `byte_size`, `created_at`

### creative_plans

`id`, `campaign_id`, `version`, `status` (`draft`, `pending_approval`, `approved`, `superseded`), `concept`, `rationale`, `visual_direction`, `composition`, `lighting`, `palette` jsonb, `recommended_models` jsonb, `origin` (`sample`, `live`), `created_at`

### generation_prompts

`id`, `creative_plan_id`, `provider`, `model_id`, `positive_prompt`, `negative_prompt` nullable, `parameters` jsonb

`negative_prompt` is null when the target model has no negative-prompt field.

### workflows and workflow_events

Workflow: `id`, `campaign_id`, `state`, `iteration`, `max_iterations`, `error`, `created_at`, `updated_at`

Event: `id`, `workflow_id`, `from_state`, `to_state`, `actor`, `payload` jsonb, `created_at`

### generation_jobs

`id`, `campaign_id`, `workflow_id`, `idempotency_key` unique, `provider`, `model_id`, `modality` (`image`, `video`), `status` (`queued`, `running`, `succeeded`, `failed`, `cancelled`, `timed_out`), `prompt_snapshot`, `parameters` jsonb, `reference_asset_ids` jsonb, `estimated_cost_usd`, `actual_cost_usd`, `cost_source` (`reported`, `estimated`, `simulated`, `unknown`), `latency_ms`, `provider_request_id`, `error_code`, `error_message`, `attempt`, `max_attempts`, `started_at`, `finished_at`, `created_at`

### assets

`id`, `campaign_id`, `job_id`, `kind` (`image`, `video`, `audio`), `origin` (`sample`, `live`), `storage_key`, `mime_type`, `width`, `height`, `duration_ms`, `favourite`, `created_at`

### evaluations

`id`, `asset_id`, `evaluator_model`, `heuristic` boolean, `scores` jsonb, `rationale`, `created_at`

### human_feedback

`id`, `asset_id`, `rating`, `selected` boolean, `comment`, `created_at`

### api_usage

`id`, `job_id`, `provider`, `model_id`, `metric`, `quantity`, `cost_usd`, `simulated` boolean, `recorded_at`

A simulated row exists only for demo fixtures and is labelled in the product. Live mode writes a row from the provider response. Reported cost is stored when the vendor returns it. An estimate is stored only from a price table checked against current documentation, with `cost_source = estimated`. Otherwise cost is null and `cost_source = unknown`.

## API

Milestone 1:

- `GET /health` → `{ "status": "ok" }`
- `GET /v1/mode` → `{ "mode": "demo" | "live", "generation": "sample" | "live" }`

Planned from Milestone 2 onward:

- `GET /v1/campaigns`, `POST /v1/campaigns`, `GET /v1/campaigns/{id}`, `PATCH /v1/campaigns/{id}`
- `POST /v1/campaigns/{id}/references` with type and size checks
- `POST /v1/campaigns/{id}/plan`, `PATCH /v1/plans/{id}`, `POST /v1/plans/{id}/approve`
- `POST /v1/generations` with an `Idempotency-Key` header
- `GET /v1/jobs/{id}`, `POST /v1/jobs/{id}/cancel`
- `GET /v1/assets`, `POST /v1/assets/{id}/feedback`
- `POST /v1/comparisons`
- `POST /v1/videos`
- `GET /v1/metrics` returning recorded aggregates only

## Providers

Interfaces, implemented in later milestones:

- `Planner.plan(brief) -> CreativePlanDraft`
- `ImageProvider.generate(request) -> ImageResult` with `capabilities` for reference images, negative prompts, and sizes
- `VideoProvider.submit(request) -> ProviderJob` and `poll(id) -> ProviderJob`
- `Evaluator.evaluate(request) -> Evaluation`
- `SpeechProvider`, optional, mock until configured

### OpenRouter stills

Seedream stills in this milestone go through OpenRouter, not the Ark image endpoint. The adapter sends `POST {OPENROUTER_BASE_URL}/images` with `model`, `prompt`, and `response_format: url`. The default model is `bytedance-seed/seedream-5-5`. A `url` is downloaded and a `b64_json` value is decoded. Negative prompts and reference images stay on the plan and are not sent, because this call does not document those fields. Cost is stored only when the response includes `usage.cost` or `cost`. FLUX.2 pro is not configured: a live job whose model id contains `flux` is refused rather than rewritten to Seedream.

### Ark image and video

Region is the base URL.

- BytePlus: `https://ark.ap-southeast.bytepluses.com/api/v3`
- Volcengine: `https://ark.cn-beijing.volces.com/api/v3`
- Authentication: `Authorization: Bearer`

Image generation is `POST /images/generations`. Example model ids published for Seedream 5.5 are `dola-seedream-5-5-261028` on BytePlus and `doubao-seedream-5-5-261028` on Volcengine. The call accepts a prompt and reference images. A URL response is supported. Confirm the model id in the account console before a live call. These ids are date-versioned.

Video generation is `POST /contents/generations/tasks`, then a task poll. An image-to-video body carries a text content item and an image content item, plus duration and ratio. Example Volcengine model id: `doubao-seedance-2-5-260628`. Confirm the id for the selected region at implementation time.

Documentation used while designing this boundary:

- [BytePlus image generation API](https://docs.byteplus.com/docs/en/modelark/image-generation-api.md)
- [Volcengine image generation API](https://docs.volcengine.com/docs/ark/image-generation-api)
- [Volcengine video task API](https://docs.volcengine.com/docs/ark/create-video-generation-task-api)

### FLUX

Black Forest Labs, `POST https://api.bfl.ai/v1/flux-2-pro`, header `x-key`. The call is asynchronous and returns a polling URL. FLUX.2 pro supports text-to-image and reference editing. The Milestone 3 adapter will be written from the published `Flux2Inputs` schema: [FLUX.2 pro](https://docs.bfl.ai/api-reference/models/generate-or-edit-an-image-with-flux2-%5Bpro%5D).

### Language and vision

One OpenAI-compatible chat adapter covers planning and multimodal evaluation (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_VISION_MODEL`). The vision model returns JSON scores. The product copy calls those scores heuristic.

## Jobs

Generation requests require an idempotency key. A repeat of the same key returns the existing job. Retries use exponential backoff and a fixed attempt cap. Timeouts mark the job `timed_out`. Rate-limit responses schedule another attempt inside the cap. Cancellation is offered when the provider documents a cancel operation. Otherwise the worker stops polling and records `cancelled` locally.

Spend is checked before a live job is queued. The workspace limit is `MUSE_SPEND_LIMIT_USD`. Demo jobs do not increment live spend.

## Safety and uploads

Reference uploads allow JPEG, PNG, and WebP under a configured byte limit. The API checks the declared type and the file signature. Prompts pass a small server-side blocklist before a live call. Provider moderation results are stored on the job when the vendor returns them.

## Logging and health

The API writes JSON logs to stdout: time, level, request id, path, status, and duration. `GET /health` stays free of vendor calls so orchestration probes do not spend money.

## Milestone map

1. Design system and demo studio. This document and the mode endpoint.
2. Schema, campaign and asset APIs, job rows.
3. Seedream stills through OpenRouter, image gallery, progress. FLUX.2 pro remains unconfigured.
4. Planner, prompt agent, router, approval gate, workflow events.
5. Evaluator, comparison, human feedback, benchmark script writing CSV and JSON. A weak score revises the prompt and waits. It does not start another image.
6. Retry, timeout, idempotency, rate limits, spend caps, content checks, usage rows, monitoring from recorded data, Compose hardening. The rate limit is counted from stored jobs. Redis remains unused until a worker calls providers.
7. Seedance image-to-video worker. Optional speech interface.
8. Broader tests, Playwright, and the finished README.
