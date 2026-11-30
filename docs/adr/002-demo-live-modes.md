# ADR 002: Separate demo and live modes

## Status

Accepted

## Context

Muse must run for local development, interface tests, and demonstrations without paid API keys. It must also run real image and video generation when keys are configured. A silent fallback would let sample pictures appear as model output.

## Decision

`MUSE_MODE` selects the provider factory.

- `demo` returns mock adapters only, including when credentials are present in the environment. Sample assets use `origin = sample`. Fixture metrics use `cost_source = simulated` and are labelled in the interface.
- `live` returns real adapters. A missing key for the requested provider returns an error. The factory does not switch to mock results.
- Tests set `MUSE_MODE=demo` and do not call vendor hosts.
- The studio shows the active mode from `GET /v1/mode`. If that call fails, the studio stays in demo and keeps the demo banner.

## Consequences

A developer cannot accidentally spend money by booting the demo. Turning on live mode is an explicit configuration change, and a missing key is visible. Demo data and live data must stay distinguishable in the schema (`origin`, `simulated`) so a later shared database cannot blur them.
