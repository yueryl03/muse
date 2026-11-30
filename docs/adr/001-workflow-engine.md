# ADR 001: Custom workflow controller

## Status

Accepted

## Context

Campaign generation needs ordered stages, human approval, cancellation, and a hard limit on prompt revision. The stages are known in advance. LangGraph can model agent graphs, and it also adds a runtime the rest of the product would have to learn, test, and upgrade.

## Decision

Muse uses an explicit state machine persisted in PostgreSQL.

- States match the product stages: brief analysis, creative planning, prompt construction, model selection, plan approval, media generation, multimodal evaluation, prompt refinement, human review, and delivery, plus failed and cancelled.
- Each transition writes a `workflow_events` row.
- Prompt refinement runs at most twice (`max_iterations = 2`).
- Approval and review wait for a person. The controller does not skip those states.
- Validation, budgets, routing rules, idempotency, and retries are ordinary application code.
- Planner, prompt, and evaluator calls are single requests that return structured data. They do not choose the next state.

## Consequences

Workflow behaviour is readable in one module and is straightforward to test without a model. Adding a stage means a new state and its edges, which is deliberate friction. Teams that later want open-ended tool loops would introduce them beside this controller, not inside it.
