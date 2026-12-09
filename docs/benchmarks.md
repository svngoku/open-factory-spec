# Benchmarks (`benchmarks/<suite-slug>/`)

**Benchmarks** let teams systematically test and compare models, harnesses, prompts, and workflow changes against reproducible engineering tasks from their own repositories.

Each benchmark suite pairs a `suite.yaml` manifest—defining what part of the Factory is under test and which worker configurations to compare—with one or more task files under `tasks/<task-slug>.yaml` pinned to exact Git commit SHAs.

- **Suite path:** `benchmarks/<suite-slug>/suite.yaml` (`name` is the unique suite identity)
- **Task path:** `benchmarks/<suite-slug>/tasks/<task-slug>.yaml` (`<task-slug>` is referenced in `suite.yaml`)
- **Schemas:** [`schemas/benchmark-suite.schema.json`](../schemas/benchmark-suite.schema.json), [`schemas/benchmark-task.schema.json`](../schemas/benchmark-task.schema.json)
- **Normative rules:** [`SPEC.md` §5.8](../SPEC.md#58-benchmarks-benchmarkssuite-slugsuiteyaml--taskstask-slugyaml)

---

## Example

### `benchmarks/implementation-bench/suite.yaml`

```yaml
name: Implementation Bench
description: Compares worker model and harness configurations on backend and storefront tasks.
stage: implement
correctnessScorer:
  model: claude-sonnet-4-6
  runner: linux-standard
configurations:
  - name: opus-high-reasoning
    workers:
      - worker: implementer
        harness:
          type: claude-code
          model: claude-opus-4-6
          auth:
            source: environment
  - name: sonnet-default-harness
    workers:
      - worker: implementer
        model: claude-sonnet-4-6
tasks:
  - fix-webhook-idempotency
```

### `benchmarks/implementation-bench/tasks/fix-webhook-idempotency.yaml`

```yaml
title: Fix duplicate charge on retried payment webhook
prompt: >-
  Retried `payment_intent.succeeded` deliveries in `payments-api` can record duplicate
  ledger entries when two workers process the same event concurrently. Make webhook
  ingestion idempotent and add regression tests.
successCriteria: >-
  Deduplicates concurrent webhook deliveries by event ID at the database boundary,
  preserves existing response status codes, and adds an automated concurrency test
  that passes cleanly.
tags:
  - payments
  - bugfix
startingRepoRefs:
  - github.com:acme-eng/payments-api@4b825dc642cb6eb9a060e54bf8d69288fbee4904
```

---

## Key Concepts

- **Suite target:** Like scorers, a suite targets **exactly one** of `worker` (a single worker), `stage` (a single [`blueprint`](./blueprints.md) stage), or `scopeMode: task` (the full end-to-end Factory flow).
- **Controlled comparisons (`configurations`):** Each named configuration overrides `model` or `harness` on specific workers while holding every other worker, prompt, skill, and runner constant—isolating the exact impact on pass rate, latency, and cost.
- **1:1 task manifest:** Every slug listed in `suite.yaml` → `tasks` must match a `tasks/<task-slug>.yaml` file, and every file in `tasks/` must appear in `tasks` once.
- **Reproducible starting commits (`startingRepoRefs`):** Tasks pin starting repository state to full 40-character hexadecimal commit SHAs (using either `<host>:<owner>/<repo>@<sha>` shorthand or a `{ codeForge, owner, repo, ref }` object) so trials remain deterministic even as `main` moves forward.
