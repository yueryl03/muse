# Muse implementation plan

Muse is a standalone creative studio that turns a product brief into campaign assets. This repository is independent of any chat application. Milestone 1 is the architecture, the design system, and a demo-mode interface. Later milestones add persistence, live models, evaluation, and video.

## Status

| Milestone | Scope | State |
| --- | --- | --- |
| 1 | Architecture, design system, landing, dashboard, creative workspace, preview routes | Complete |
| 2 | Campaign, asset, and job APIs with PostgreSQL | Not started |
| 3 | Seedream and FLUX.2 pro image generation | Not started |
| 4 | Creative planning, prompt construction, routing, approval | Not started |
| 5 | Heuristic evaluation, comparison, benchmark export | Not started |
| 6 | Retries, spend limits, logging, Docker hardening, recorded monitoring | Not started |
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
- Generation, comparison, video, library, and monitoring routes explain the next milestone. Monitoring does not invent production charts.
- PostgreSQL and Redis are defined in Compose. The API does not query them yet.
- Seedream, FLUX, Seedance, and LLM adapters are documented, not implemented.

## Suggested commit

```
Add the Muse architecture and the Milestone 1 studio.

Document the workflow, provider boundaries, and demo mode, and ship the landing page, dashboard, and creative workspace with labelled sample data.
```

## Next

Milestone 2: SQLAlchemy models, migrations, campaign and asset APIs, validated uploads, and durable job records.
