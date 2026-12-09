# Factory Manifest (`factory.yaml`)

`factory.yaml` is the root manifest of a Software Factory. Every Factory directory tree contains exactly one `factory.yaml` at its root, and all other resource paths resolve relative to it.

It establishes the shared foundation for the Factory: which repositories are in scope, which external tools and credentials are available, what default model and sandbox settings cascade down to workers and scorers, and—optionally—the [`blueprint`](./blueprints.md) workflow that routes work across stages.

- **Path:** `factory.yaml`
- **Schema:** [`schemas/factory.schema.json`](../schemas/factory.schema.json)
- **Normative rules:** [`SPEC.md` §4 & §5.1](../SPEC.md#51-factory-factoryyaml)

---

## Example

```yaml
schemaVersion: "0.1"
name: acme-engineering
description: Ships bug fixes, features, and crash investigations across Acme services.

codeForges:
  - github

repositories:
  - owner: acme-eng
    name: storefront
  - owner: acme-eng
    name: payments-api
  - owner: acme-eng
    name: architecture-docs
    deferred: true

secrets:
  - NPM_READ_TOKEN
  - SENTRY_AUTH_TOKEN

mcpServers:
  linear:
    url: https://mcp.linear.app/sse

cloudProviders:
  aws:
    roleArn: arn:aws:iam::123456789012:role/acme-factory-worker

integrations:
  - type: slack
  - type: linear

workerDefaults:
  model: claude-sonnet-4-6
  runner: linux-standard
  secrets:
    - NPM_READ_TOKEN

scorerDefaults:
  model: claude-haiku-4-5
  runner: linux-standard
```

---

## Key Concepts

### Repositories and Code Forges
`repositories` defines the codebases Factory workers can inspect and modify.
- When `codeForges` lists a single hosting platform (for example, `[github]`), individual repository entries inherit it automatically. When multiple forges are enabled, each entry must declare `codeForge`.
- Setting `deferred: true` attaches a repository to the Factory without checking it out on every run unless a worker or automation explicitly requests it via `requiredRepos`.

### Execution Defaults & Inheritance
Settings cascade along two separate chains so operational models and evaluation models can be tuned independently:

1. **Workers & Automations:** `workerDefaults` → [`workers/<name>/worker.md`](./workers.md) → [`automations/<name>/automation.md`](./automations.md)
2. **Scorers:** `scorerDefaults` → [`scorers/<slug>/scorer.md`](./scorers.md)

`workerDefaults` must declare **either** `model` (shorthand for selecting a model on the runtime's default agent harness) **or** `harness` (explicit harness `type`, `model`, optional `reasoningLevel`, and `auth`).

### Governance, Credentials, and Integrations
- **`secrets`** lists logical secret **names** only—secret values are managed by the runtime and never committed to Factory files.
- **`mcpServers`** attaches Model Context Protocol servers over stdio (`command`, `args`, `env`) or HTTP/SSE (`url`, `headers`).
- **`networkPolicy`** controls outbound network egress. An empty mapping `{}` blocks all non-platform egress; omitting or setting `null` inherits (or allows egress when no policy is set).
- **`cloudProviders`** configures keyless identity federation (`aws.roleArn` or `gcp` Workload Identity Federation) so runs can access cloud infrastructure without static keys.
- **`integrations`** declares external collaboration and issue-tracking systems (such as `slack`, `linear`, or `jira`) connected to the Factory.

### Vendor Extensions (`x-*`)
Every structured object in `factory.yaml` rejects unknown unprefixed keys (`additionalProperties: false`) while allowing `x-*` extension fields (for example, `x-warp: { ... }`). Runtimes can attach platform-specific behavior without breaking portability across tools that validate against the core specification.
