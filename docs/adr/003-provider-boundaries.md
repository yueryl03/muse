# ADR 003: Provider boundaries

## Status

Accepted

## Context

Muse integrates Seedream and Seedance through Ark, FLUX through Black Forest Labs, and planning plus evaluation through a language model. Regions, model ids, and request fields change. The China Ark deployment and the international BytePlus deployment use different hosts and different model id prefixes.

## Decision

Vendor code lives in adapters behind small protocols: planner, image, video, evaluator, and optional speech. Campaign services depend on those protocols.

- Ark base URL, Seedream model id, and Seedance model id are environment settings. The default host is BytePlus (`https://ark.ap-southeast.bytepluses.com/api/v3`). Volcengine (`https://ark.cn-beijing.volces.com/api/v3`) is selected by configuration.
- Authentication for Ark is a bearer token. FLUX uses the `x-key` header against `https://api.bfl.ai`.
- Image generation hides synchronous and polled vendors behind one worker-facing result. Video stays submit-and-poll because Seedance documents an asynchronous task API.
- The adapter sends a negative prompt only when that model's capability flag says the field exists.
- Language and vision use one OpenAI-compatible chat client so the host can be OpenAI, Ark, or another compatible gateway.
- Adapter authors re-read the current official schema before coding a live call. Documented examples in the architecture guide are not a substitute for that check. Unknown endpoints, ids, and parameters are not invented.
- Keys are read on the API. They are absent from the Next.js bundle and from git.

## Consequences

Swapping a model is a configuration change when the protocol already covers it. A new vendor is a new adapter plus a capability record. The first live image milestone implements Seedream and FLUX.2 pro. Seedance waits for the video milestone. Until a live adapter exists, the interface and the mock adapter document the settings required to enable it.
