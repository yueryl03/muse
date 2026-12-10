# Muse

Muse is a product-image studio for brand and advertising teams. Take a campaign brief through creative direction, still-image generation, and review. To make a colorway, open a saved image, change the product layer, and save a new version with the label and background intact.

## Run the demo

From the repository root, start the stack with Docker Compose. Demo mode works without provider keys.

```sh
cp -n .env.example .env
docker compose up --build
```

Leave `MUSE_MODE=demo` in the root `.env` for this walkthrough. Compose runs the database migrations and seeds sample campaigns on the first start with an empty database. PostgreSQL keeps campaign and version metadata. The `api_storage` volume holds uploaded references, generated images, and layer files.

1. Open the generation page and choose **Hale stoneware**, a sample campaign with an approved plan. [Open Generation](http://localhost:3000/studio/generation)
2. Click **Generate image**. When the sample appears, click **Edit layers**.
3. Select **Bottle**, choose a color, and change **Surface texture** to **Linen** or **Brushed**. Use **Selected layer** to inspect the bottle by itself and **Composite** to see it with the label and background.
4. Open **3D layers** to inspect the stack in perspective. Drag to rotate, adjust **Layer spacing** to spread the planes apart, or click a plane to select it for editing.
5. Click **Save as new version**. The new version opens with its layer settings. **Open source version** takes you back to the image you started from. **Download saved image** exports the saved composite.

You can reopen versions from the asset library by searching for the campaign name. [Open the library](http://localhost:3000/studio/library)

## Work with a flat product image

Open **Edit layers** on a saved flat still. With **Trace product**, place points around the product edge and choose **Save cutout version**. Muse saves two complementary layers. Hiding the product reveals a transparent cutout in the background. Manual separation, color changes, texture previews, and variant saves run on the Muse API.

**Separate with Nano Banana 3** is available for flat stills when the API is in live mode and has an OpenRouter or Gemini key. For an approved campaign, this action sends the saved image to Nano Banana 3 and starts a paid job. Muse requests three aligned 2K PNGs for the filled-in background, the product, and its details. It opens the result as a new editable version when the job finishes. The job URL lets you resume watching its progress after a refresh. [Google’s layer decomposition guide](https://aistudio.google.com/docs/image-generation#layer-decomposition)

## Configure live providers

Set `MUSE_MODE=live` in the root `.env` and configure the server-side credentials for the features you use. With Compose, apply changes with `docker compose up -d api`. For a host-side API, restart Uvicorn. The complete set of defaults is in the [environment example](.env.example).

- **Creative direction** uses an OpenAI-compatible chat endpoint. Set `LLM_BASE_URL`, `LLM_API_KEY`, and `LLM_MODEL`. The planner can use uploaded JPEG, PNG, and WebP references to draft the direction.
- **Still generation** uses Seedream through OpenRouter. Set `OPENROUTER_API_KEY`. The default `OPENROUTER_IMAGE_MODEL` is `bytedance-seed/seedream-5-5`. The adapter sends the approved campaign’s generation prompt. Start each job from **Generation**.
- **Automatic layer separation** uses OpenRouter’s `google/gemini-nano-banana-3` when `OPENROUTER_LAYER_API_KEY` is set. With that field empty, Muse uses `GEMINI_API_KEY` for direct Google access if set, then `OPENROUTER_API_KEY` otherwise. Keep keys in the backend environment. [OpenRouter model](https://openrouter.ai/google/gemini-nano-banana-3)
- **Image evaluation** uses `LLM_VISION_MODEL` with the chat endpoint and key. The studio shows heuristic scores alongside human reviews. A mean below 0.70 can trigger prompt refinement. A producer decides when to start another generation.

**Monitoring** shows recorded job status, latency, and available cost data. Live jobs check `MUSE_RATE_LIMIT_PER_MINUTE` and `MUSE_SPEND_LIMIT_USD`. The spend check uses recorded reported or estimated costs. The total includes OpenRouter separation costs when the response reports them, including charges for unusable output. Jobs with unknown cost are excluded.

## Develop locally

The web app uses Next.js, TypeScript, and Tailwind CSS. The API uses FastAPI, SQLAlchemy, Alembic, and Pillow. Install Node.js 22, npm, and Python 3.12. The commands below use Compose for PostgreSQL and run both application servers on the host.

From the repository root, start the database and API in one terminal.

```sh
cp -n .env.example .env
docker compose up -d --wait postgres
cd apps/api
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In a second terminal, start the web app from the repository root.

```sh
cd apps/web
npm ci
npm run dev
```

Open the studio on port 3000. The browser uses `NEXT_PUBLIC_API_URL`, defaulting to `http://localhost:8000`. The host-side API reads `DATABASE_URL` from the root `.env` and writes media under `STORAGE_DIR`, defaulting to `apps/api/storage` when started as shown. [Studio](http://localhost:3000/studio) · [API health](http://localhost:8000/health) · [Runtime mode](http://localhost:8000/v1/mode)

### Tests

From `apps/api` with the virtual environment active, run `python -m pytest -q`. The suite covers layer isolation, color and texture rendering, version persistence, manual cutouts, and Gemini response handling with a simulated provider. To run three fixed briefs against an isolated demo database, use `python -m app.benchmark --out /tmp/muse-benchmark`.

From `apps/web` after installing dependencies, run `npm run lint` and `npm run build`. The production build includes TypeScript validation.

## API

The running API publishes request schemas and interactive examples in its [OpenAPI documentation](http://localhost:8000/docs).

- Start a generation with `POST /v1/generations` or request automatic separation with `POST /v1/assets/{id}/decompose`. Both require an approved campaign plan and an `Idempotency-Key` header. Poll `GET /v1/jobs/{id}` for the result.
- Read layer names, visibility, color, and texture with `GET /v1/assets/{id}/layers`. Send styles in stack order to `POST /v1/assets/{id}/layer-preview`. The optional zero-based `solo` query parameter previews one layer.
- Save styles with `POST /v1/assets/{id}/variants`. For a manual split, send normalized outline points to `POST /v1/assets/{id}/cutout`. Both return a new version on the first save and reuse it when the same edit is repeated on the same source.
- List campaign images with `GET /v1/assets?campaign_id={id}` and download a saved image with `GET /v1/assets/{id}/file?download=true`.

## Project status

Muse currently runs as a single workspace. The API executes generation jobs using FastAPI background tasks. Compose also starts Redis for planned worker support. Video generation with Seedance and additional image providers are on the roadmap. [Architecture](docs/architecture.md) · [Design decisions](docs/adr) · [Roadmap](PLAN.md)
