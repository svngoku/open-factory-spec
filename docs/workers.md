# Workers (`workers/<name>/worker.md`)

**Workers** define the coding agents that perform work inside a Software Factory—their role, system instructions, model or harness configuration, execution sandbox, and tool permissions.

Every Factory defines at least one worker: a single **`foreman`** that serves as the primary orchestrator and entry point, plus any number of specialist workers for triage, specification, implementation, code review, verification, or custom tasks.

- **Path:** `workers/<name>/worker.md` (canonical identity is `<name>`)
- **Schema:** [`schemas/worker.schema.json`](../schemas/worker.schema.json)
- **Normative rules:** [`SPEC.md` §3, §4, & §5.2](../SPEC.md#52-workers-workersnameworkermd)

---

## File Format

A `worker.md` file uses YAML frontmatter fenced by `---` lines for structured execution settings, followed by a raw Markdown body that serves as the worker's system prompt:

```markdown
---
description: Writes, tests, and opens pull requests for scoped changes.
workerRole: implement
harness:
  type: claude-code
  model: claude-opus-4-6
  reasoningLevel: high
  auth:
    source: environment
runner: linux-standard
---
You are the Implementation worker for `acme-engineering`.

Write minimal, well-tested diffs that follow repository conventions. Run tests,
typechecks, and linters locally and include verification output in the PR body.
```

---

## Key Concepts

### Roles (`workerRole`)
- **`foreman`** — Required on **exactly one** worker in the Factory. Routes incoming requests, drives the root [`blueprint`](./blueprints.md) scope, and coordinates specialist workers.
- **Specialist roles** — `triage`, `spec`, `implement`, `review`, `verify`, or `custom` (omitting `workerRole` or setting `null` resolves to `custom`).

### `model` vs. `harness`
Workers inherit their model or harness from `factory.yaml` → `workerDefaults` unless overridden:
- **`model: <id>`** selects a model on the runtime's default agent harness.
- **`harness`** selects an explicit agent harness (`type`, `model`, optional `reasoningLevel`, and `auth` sourced from either a named `secret` or ambient `environment`).
- `model` and `harness` are mutually exclusive on the same object.

### Inheritance, Replacement, and Isolation
Workers inherit `model`/`harness`, `runner`, `secrets`, and `mcpServers` from `workerDefaults`:
- **Omitting** a field (or setting `null` on `model`, `runner`, or `networkPolicy`) inherits from `workerDefaults`.
- **Lists and maps replace rather than merge:** Declaring `secrets` or `mcpServers` on a worker replaces the inherited collection completely. Setting `secrets: []`, `mcpServers: {}`, and `networkPolicy: {}` creates a locked-down worker (useful for untrusted triage or independent code review).
- **`requiredRepos`** ensures deferred repositories declared in `factory.yaml` are checked out before the worker starts.

### Delegation Without a Blueprint (`spawnableBy`)
When a Factory does **not** define a `blueprint`, `spawnableBy` controls which sibling workers can spawn this worker as a child run (omitted defaults to `[<foreman>]`; `[]` allows none). When a `blueprint` is present in `factory.yaml`, `spawnableBy` must be omitted because the Blueprint graph governs delegation.
