# Muse implementation plan

Muse is a standalone creative studio that turns a product brief into campaign assets. This repository is independent of any chat application. Milestone 1 is the architecture, the design system, and a demo-mode interface. Later milestones add persistence, live models, evaluation, and video.

## Status

| Milestone | Scope | State |
| --- | --- | --- |
| 1 | Architecture, design system, landing, dashboard, creative workspace, preview routes | Complete |
| 2 | Campaign, asset, and job APIs with PostgreSQL | Complete |
| 3 | Seedream stills through OpenRouter, gallery, and job progress. FLUX.2 pro stays unconfigured | Complete |
| 4 | Creative planning, prompt construction, routing, approval | Complete |
| 5 | Heuristic evaluation, comparison, benchmark export | Complete |
| 6 | Retries, spend limits, logging, Docker hardening, recorded monitoring | Complete |
| 7 | Seedance image-to-video and optional speech | Not started |
| 8 | Pytest coverage, Playwright, visual pass, finished README | Not started |

## Decisions

- A custom workflow controller stores explicit states in PostgreSQL. LangGraph is not used. Refinement is capped at two loops. Human approval sits in front of generation.
- `MUSE_MODE=demo` always uses mock providers. `MUSE_MODE=live` calls configured APIs and refuses to run when a required key is missing. Sample output is never presented as a live generation.
- Milestone 1 has one seeded workspace and no accounts. Campaign rows will carry `workspace_id`.
- Provider keys stay on the API. The browser receives the public mode flag only.
- Model identifiers, base URLs, and prices are configuration. Adapters send only parameters documented for that model.

Details live in [docs/architecture.md](docs/architecture.md) and [docs/adr](docs/adr).

## Milestone 1 deliverables

- [PLAN.md](PLAN.md), architecture, three ADRs, design system, README, `.env.example`
- Next.js studio and FastAPI `GET /health` and `GET /v1/mode`
- Docker Compose for web, API, PostgreSQL, and Redis
- Landing page, studio dashboard, campaign form, creative-director workspace
- Preview routes for generation, comparison, video, library, and monitoring
- Persistent demo-mode banner and simulated labels on sample metrics

## Working in Milestone 1

- Marketing page and studio navigation, including desktop and narrow layouts
- Campaign brief form with local image previews
- Sample creative directions that can be edited and approved in the browser
- Dashboard activity, model mix, and costs, each marked simulated
- API health and mode endpoints

## Mocked or deferred

- Creative plans are local sample directions. No planner model is called.
- Approving a plan does not start generation.
- The monitoring page reads stored jobs and does not draw a chart when none are recorded.
- PostgreSQL stores campaigns, plans, uploads, workflows, and job rows. Redis is defined in Compose and still unused.
- Seedance is documented, not implemented. The evaluator stores heuristic scores after a still is saved and does not start another image.
- FLUX.2 pro is not called. A live request for a FLUX model is refused.
- `POST /v1/generations` stores a job and, after the response is committed, runs the image provider. Demo mode draws a labelled sample. Live mode calls OpenRouter Seedream and fails closed without `OPENROUTER_API_KEY`. Approval still does not start a job.

## Suggested commit

```
Add the Muse architecture and the Milestone 1 studio.

Document the workflow, provider boundaries, and demo mode, and ship the landing page, dashboard, and creative workspace with labelled sample data.
```

## Milestone 2 deliverables

- SQLAlchemy models and the Alembic migration for workspaces, campaigns, references, plans, prompts, workflows, jobs, assets, evaluations, feedback, and usage
- Campaign create, read, and update, with one seeded workspace
- Reference uploads checked for JPEG, PNG, or WebP type, signature, and size
- Creative plans stored and approved without calling a planner
- Generation requests stored as queued jobs, keyed by `Idempotency-Key`, with cancel
- Asset list over stored rows
- The studio reads and saves campaigns through the API when it is reachable

## Milestone 3 deliverables

- Demo image provider that writes a PNG labelled Sample, with `origin = sample` and `cost_source = simulated`
- Live stills through OpenRouter `POST /images` for `bytedance-seed/seedream-5-5`, using the URL or `b64_json` from the response
- Approved plans only. A missing key, a FLUX model, video, or the spend ceiling refuses the request before a job row is created
- One background run per new job. The campaign moves from ready to generating, then to review, or to failed when the live call fails
- `GET /v1/assets/{id}/file` and a generation page that polls job status and shows Live or Sample on the file

## Milestone 4 deliverables

- Demo drafts a labelled sample direction and does not call the planner
- Live drafts call the configured OpenAI-compatible chat model and fail closed without `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`
- The router selects Seedream through OpenRouter. The planner does not choose FLUX, and the OpenRouter still call still omits a negative prompt
- A person approves the plan. Approval writes a workflow event and does not start generation
- The planner may revise a direction at most twice

## Milestone 5 deliverables

- Demo scores are labelled sample and do not call a vision model. Live scores call `LLM_VISION_MODEL` and fail closed without `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_VISION_MODEL`. A missing key does not invent scores and does not replace the saved image
- Scores cover prompt adherence, product fidelity, brand consistency, composition, aesthetic quality, and channel suitability. The mean passes at 0.70. Scores stay heuristic
- A mean below 0.70 moves the workflow to prompt refinement when a revision remains, appends the rationale to the approved prompt, and does not start another generation
- `POST /v1/assets/{id}/feedback` records a rating. Selecting an image delivers the campaign. Requesting changes uses a remaining revision and stays in review
- `POST /v1/comparisons` places two to four recorded stills from one campaign side by side with latency, cost, and scores
- `python -m app.benchmark --out <dir>` runs three fixed briefs in an isolated demo database and writes `benchmark.csv` and `benchmark.json`

## Milestone 6 deliverables

- A live prompt that matches the server blocklist is refused before a job row is created. Demo mode does not send the prompt to a provider
- Live requests stop at `MUSE_SPEND_LIMIT_USD` using reported or estimated cost, and at `MUSE_RATE_LIMIT_PER_MINUTE` counted from jobs stored in the last minute. Demo jobs do not add to live spend
- Timeouts and rate-limit responses retry with exponential backoff until `max_attempts`. The last timeout is `timed_out`. A rejected key fails on the first attempt
- A saved still writes an `api_usage` row. Demo rows are simulated and carry no dollar cost
- `GET /v1/metrics` aggregates stored jobs only. The monitoring page renders those figures and stays empty when there are none
- Compose publishes ports on localhost, runs the API and web containers as non-root, and health-checks the API before starting the web app

## Next

Milestone 7: Seedance image-to-video and optional speech.
