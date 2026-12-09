# Example Software Factories

Each subdirectory under `examples/` is a complete, schema-valid Software Factory definition targeting `schemaVersion: "0.1"`.

## [`minimal/`](./minimal/)

The smallest valid Software Factory: a `factory.yaml` manifest declaring one repository and a `workerDefaults` model, paired with a single `workers/foreman/worker.md` worker. Without an explicit `blueprint`, the foreman orchestrates incoming tasks dynamically.

```text
minimal/
├── factory.yaml
└── workers/
    └── foreman/
        └── worker.md
```

## [`sdlc-blueprint/`](./sdlc-blueprint/)

A full end-to-end Software Factory (`acme-engineering`) illustrating how every resource type in the specification fits together:

- **[`factory.yaml`](./sdlc-blueprint/factory.yaml)** — Declares repositories (including a `deferred: true` ADR repository), runtime secret names, MCP servers, AWS identity federation, Slack/Linear integrations, `workerDefaults`, `scorerDefaults`, and a multi-stage **`blueprint`**:
  - `triage` → classifies scope and routes to `spec`, `delivery`, or `handoff`
  - `spec` → drafts technical specs and opens a human approval **`gate`** (`schema_or_api_signoff`) when database schemas or public payment APIs change
  - `delivery` → nested scope driven by `delivery-lead` that loops between `implement` and `review` until ready
  - `handoff` → inline foreman stage summarizing artifacts back to the requester
- **[`prompts/`](./sdlc-blueprint/prompts/)** — External Markdown stage prompts referenced via `prompt: { file: ... }`.
- **[`workers/`](./sdlc-blueprint/workers/)** — Six specialized workers (`foreman`, `triage`, `planner`, `delivery-lead`, `implementer`, `reviewer`) demonstrating inheritance, explicit `harness` configuration, `requiredRepos`, and air-gapped review (`networkPolicy: {}`, `secrets: []`, `mcpServers: {}`).
- **[`skills/`](./sdlc-blueprint/skills/) & [`workers/reviewer/skills/`](./sdlc-blueprint/workers/reviewer/skills/)** — Factory-wide (`crash-investigation`) and worker-scoped (`review-checklist`) `SKILL.md` playbooks.
- **[`runners/linux-standard.yaml`](./sdlc-blueprint/runners/linux-standard.yaml)** — Reproducible Linux `x86_64` container sandbox with compute sizing and setup commands.
- **[`webhooks/sentry-fatal.yaml`](./sdlc-blueprint/webhooks/sentry-fatal.yaml)** — Signature-verified inbound Sentry webhook source.
- **[`automations/`](./sdlc-blueprint/automations/)** — Three trigger styles: GitHub `issue_labeled` (foreman-targeted), inbound Sentry `webhook` (stage-targeted at `triage`), and a nightly UTC `schedule` (`cron_fired`).
- **[`scorers/code-quality/scorer.md`](./sdlc-blueprint/scorers/code-quality/scorer.md)** — Classification rubric grading completed `implement` stage runs.
- **[`benchmarks/implementation-bench/`](./sdlc-blueprint/benchmarks/implementation-bench/)** — Reproducible benchmark suite comparing two worker model/harness configurations across commit-pinned tasks.

## Validating the examples

From the repository root, validate any Factory tree against `schemas/` and the cross-file invariants in [`SPEC.md`](../SPEC.md):

```bash
uv run scripts/validate.py
```
