# Blueprints (`factory.yaml` → `blueprint`)

A **Blueprint** is an explicit, multi-stage workflow graph declared under `blueprint` in [`factory.yaml`](./factory.md). It codifies how work moves through a Software Factory—from triage and specification to implementation, review, and handoff—without sacrificing the judgment of coding agents.

- **Location:** `blueprint` key in `factory.yaml`
- **Schema:** [`schemas/factory.schema.json#/$defs/blueprint`](../schemas/factory.schema.json)
- **Normative rules:** [`SPEC.md` §5.3](../SPEC.md#53-blueprint-factoryyaml--blueprint)
- **Full example:** [`examples/sdlc-blueprint/factory.yaml`](../examples/sdlc-blueprint/factory.yaml)

---

## Why Blueprints?

Encoding a complex workflow purely in prompts and skill files makes it hard to see how stages interact, risky to edit scattered prose without breaking handoffs, and difficult to measure where work stalls. Conversely, rigid "if-this-then-that" pipelines strip agents of the judgment needed to handle real-world engineering nuances.

Blueprints sit intentionally between the two:
- **Deterministic stations, semantic routing:** You declare formal stages and human approval points in YAML, while transition rules (`when`) are natural-language conditions evaluated by an orchestrating worker.
- **Decoupled from compute and context windows:** Stages are not tied 1:1 to subagents. Multiple stages staffed by the same worker run inline in one context window; stages staffed by different workers run as isolated child runs with their own models, harnesses, and runners.
- **Agentic escape hatch:** The [`foreman`](./workers.md) worker guides work along the Blueprint by default, while retaining the agency to adapt when a requester explicitly asks to skip a phase or take a custom path. Omitting `blueprint` altogether turns the Factory into a purely dynamic orchestrator driven by the foreman.

---

## Core Primitives

A Blueprint is built from three primitives:

1. **Stages** — Stations where work happens. A stage is either:
   - a **leaf stage** with a `prompt` (inline text or `{ file: prompts/<name>.md }`), or
   - a **nested scope** with its own `start` and `stages` (useful for encapsulating inner loops such as `implement` ↔ `review`).
   Stages can declare prose `inputs` and `outputs` contracts describing what context enters the stage and what outcomes or statuses it produces for downstream routing.
2. **Transitions (`to`)** — Rules for moving to the next sibling stage or `end`. Transitions can be a single unconditional target (`to: handoff`) or an ordered list of `{ stage, when }` rules evaluated in order.
3. **Gates (`gates`)** — Explicit human-in-the-loop pause points attached to a stage. When a gate opens (always when `when` is omitted, or conditionally when `when` holds), execution pauses until a human response satisfies `outputs`. Outgoing `to` edges can branch on the human decision.

---

## Example

```yaml
blueprint:
  worker: foreman
  start:
    to: triage
  stages:
    triage:
      worker: triage
      outputs: Scope classification and affected repositories.
      prompt: Research and assess the scope of the incoming request.
      to:
        - stage: spec
          when: A spec is needed, or the change spans multiple services or schemas.
        - stage: implement
          when: Well-defined change in a single service, no spec needed.
        - stage: handoff
          when: Simple question or unclear ask that can be answered directly.

    spec:
      worker: planner
      outputs: Technical spec path and rollout plan.
      prompt:
        file: prompts/spec.md
      gates:
        infra_signoff:
          when: The spec modifies a database schema or public API contract.
          prompt: Review the proposed spec and confirm whether it is safe to build.
          outputs: "'approved' to proceed, or 'revise' with requested changes."
      to:
        - stage: spec
          when: The gate or requester returned 'revise' with feedback.
        - stage: implement
          when: The spec is approved and ready to build.

    implement:
      worker: implementer
      inputs: Triage findings and approved spec (if any).
      outputs: Pull request URL and test verification output.
      prompt: Implement the change, run tests and linters, and open a pull request.
      to: handoff

    handoff:
      worker: foreman
      prompt: Respond with the result and link any pull requests or artifacts.
      to: end
```

---

## Structural Rules

- **Root orchestrator:** `blueprint.worker` must name the Factory's `foreman` worker.
- **Inline vs. child execution:** When a stage's `worker` matches its enclosing scope's `worker` (for example, `handoff` above), it runs inline in that session. When `worker` differs, the scope's worker dispatches a child run.
- **Unique stage names:** Stage keys must be globally unique across the entire Blueprint (including nested scopes), must not contain `/`, and cannot use the reserved names `start`, `end`, or `foreman`.
- **Acyclic worker containment & reachability:** A worker cannot directly or indirectly contain a nested scope staffed by itself, the root `foreman` cannot be staffed inside a nested scope, and `end` must be reachable from `start` in every scope.
- **Graph-derived spawning:** When `factory.yaml` defines a `blueprint`, workers must omit `spawnableBy`—delegation edges come directly from the Blueprint graph.
