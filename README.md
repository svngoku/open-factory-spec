# factory.yaml

An open specification for defining software factories as code.

## What is `factory.yaml`?

`factory.yaml` is a declarative, version-controlled specification for describing the architecture and behavior of a **software factory**, independent of the infrastructure that runs it.

A software factory is more than a single coding agent or prompt. It is a coordinated system of agents, workflows, triggers, execution environments, governance controls, and evaluation loops built to ship high-quality software at scale.

The specification defines a repository-native directory tree of plain YAML and Markdown files rooted at `factory.yaml`:

```text
my-factory/
├── factory.yaml                                # Required: repositories, defaults, governance, and optional blueprint
├── workers/
│   ├── foreman/
│   │   └── worker.md                           # Required: primary orchestrator (workerRole: foreman)
│   └── <name>/
│       ├── worker.md                           # Optional: specialist workers (triage, spec, implement, review, ...)
│       └── skills/                             # Optional: skills scoped to a single worker
├── skills/                                     # Optional: Agent Skills (SKILL.md) shared across all workers
├── automations/<name>/automation.md            # Optional: event-, webhook-, or cron-triggered runs
├── runners/<name>.yaml                         # Optional: reproducible Linux, macOS, or Windows sandboxes
├── webhooks/<name>.yaml                        # Optional: authenticated third-party webhook sources
├── scorers/<slug>/scorer.md                    # Optional: rubric-based quality evaluators for runs, stages, or tasks
└── benchmarks/<suite-slug>/
    ├── suite.yaml                              # Optional: model/harness comparison matrix
    └── tasks/<task-slug>.yaml                  # Optional: reproducible tasks pinned to exact Git commit SHAs
```

Together, these files encode how an engineering organization builds software:

- **Workers & Skills:** Agent responsibilities, instructions, reusable playbooks, and model or harness configurations.
- **Workflows (Blueprints):** How work moves between agents, humans, and systems.
- **Automations & Webhooks:** Events, schedules, and integrations that initiate work automatically.
- **Governance & Runners:** Repositories, execution sandboxes, network policies, cloud identity federation, and secret references.
- **Evaluation:** How factory performance is scored in production and benchmarked across changes.

## Why software factories as code?

The systems that build software should be engineered with the same rigor as the software they produce.

As teams move from individual coding agents to multi-agent software factories, two challenges surface quickly:

1. **Prompts and skills alone are hard to coordinate and measure.** Guiding a single agent with prompts and `SKILL.md` files works well in isolation. Once multiple specialist agents, repositories, triggers, and review loops interact, scattering orchestration logic across prose blocks makes it difficult to see how parts fit together, risky to adjust one step without breaking another, and impossible to tell whether a model or prompt change improved throughput or caused a quality regression.
2. **Every team shouldn't have to invent its own ad-hoc config format.** Grounding software factories in an explicit specification gives engineering teams a shared architecture to discuss, version, template, and build tooling around.

Just as infrastructure as code changed how teams provision and manage cloud infrastructure, defining a software factory declaratively in code lets teams apply standard software engineering discipline to the factory itself:

- **Version it:** Track how the factory evolves in Git, review changes through pull requests, and roll back regressions cleanly.
- **Reproduce it:** Share proven factory architectures, workflows, and runner setups across teams and repositories.
- **Extend it:** Compose factories from modular workers, `SKILL.md` playbooks, runners, and evaluation rubrics, while layering runtime-specific extensions under `x-*` keys.
- **Improve it:** Pair versioned configuration changes with live scorers and commit-pinned benchmarks to measure which models, harnesses, and workflows actually produce better software at lower cost.

## How do software factories work?

A `factory.yaml` tree connects three layers: **who executes work and in what environment**, **how work flows across stages**, and **how output quality is measured**.

### 1. Orchestration, workers, and environments

Every Factory declares at least one worker with `workerRole: foreman` (`workers/foreman/worker.md`), which acts as the entry point for incoming tasks—whether initiated interactively from Slack or an issue tracker, or dispatched automatically by an [`automation`](./docs/automations.md).

`factory.yaml` establishes the shared environment and defaults (`workerDefaults`) that cascade down to individual [`workers`](./docs/workers.md) and [`automations`](./docs/automations.md):

- **Models & harnesses:** Select a model on the runtime's default harness (`model`) or configure a specific agent harness (`harness.type`, `model`, `reasoningLevel`, `auth`).
- **Sandboxes (`runners/`):** Bind workers to reproducible Linux container, macOS, or Windows [`runners`](./docs/runners.md) with explicit CPU/memory sizing and setup commands.
- **Capabilities & boundaries:** Attach [`skills/`](./docs/skills.md), MCP servers (`mcpServers`), keyless cloud roles (`cloudProviders`), outbound egress rules (`networkPolicy`), and runtime-managed secret names (`secrets`—values are never stored in files).

### 2. Structuring the flow of work with Blueprints

When a Factory omits `blueprint`, the foreman orchestrates specialist workers dynamically using its own judgment. When a team wants an explicit, repeatable SDLC workflow—one that can be visualized, inspected for bottlenecks, and shared across teams—it declares a [`blueprint`](./docs/blueprints.md) in `factory.yaml`.

A Blueprint sits intentionally between a rigid "if-this-then-that" pipeline and unconstrained agent autonomy. It gives agents a deterministic map of **what** stations exist while deferring to agent judgment on **how** work transitions between them, using three primitives:

- **Stages:** Stations where work happens (inline prompt, `{ file: ... }` prompt, or a nested stage group), along with prose `inputs` and `outputs` contracts.
- **Transitions (`to`):** Unconditional targets or ordered, natural-language `when` conditions evaluated semantically by the orchestrating worker.
- **Gates (`gates`):** Explicit human-in-the-loop pause points that hold a stage until a person responds with an expected outcome (such as approving a database schema spec).

```yaml
blueprint:
  worker: foreman
  start:
    to: triage
  stages:
    triage:
      worker: triage
      outputs: Scope assessment, affected repositories, and whether a spec is needed.
      prompt: Research and assess the scope of the incoming task.
      to:
        - stage: spec
          when: A spec is needed, or the requester asked for one.
        - stage: implement
          when: Well-defined single-service change, no spec needed.
        - stage: handoff
          when: Simple question or unclear ask; respond directly.

    spec:
      worker: planner
      outputs: Technical spec document and verification plan.
      prompt: Work with the requester to draft a technical specification.
      gates:
        schema_signoff:
          when: The proposed change modifies a database schema or public API contract.
          prompt: Review the spec and confirm whether the schema or API change is approved.
          outputs: "'approved' to proceed to implementation, or 'revise' with feedback."
      to:
        - stage: implement
          when: The spec is approved and ready to build.
        - stage: spec
          when: The gate or requester returned 'revise' with feedback. Keep revising.

    implement:
      worker: implementer
      inputs: Triage context and approved spec document, if one was produced.
      outputs: Pull request URL and test verification summary.
      prompt: Implement the ask, run tests and linters, and open a pull request.
      to: handoff

    handoff:
      worker: foreman
      prompt: Respond with the result and link any pull requests or artifacts.
      to: end
```

Workflow structure is decoupled from compute and context windows: stages assigned to the same worker as their enclosing scope run **inline** in a single session, while stages assigned to a different worker run as isolated **child runs** with that worker's model, harness, skills, and runner. And because transitions are agentic rather than mechanistic, the foreman preserves flexibility when an incoming prompt explicitly calls for skipping a stage or taking a custom path.

### 3. Measuring and improving the factory

Because a Factory's prompts, models, skills, and workflows are versioned together in Git, evaluation resources close the feedback loop:

- **[`scorers/`](./docs/scorers.md)** run a separate judge model (`scorerDefaults`) against completed worker runs, Blueprint stages, or full tasks using a Markdown rubric and classification `labels` (`0`–`1`) to track live pass rates.
- **[`benchmarks/`](./docs/benchmarks.md)** replay real engineering tasks pinned to exact 40-character commit SHAs (`startingRepoRefs`) across named worker model/harness `configurations`, letting teams test changes before rolling them out.

### Glossary & Core Components

- **[Factory Manifest (`factory.yaml`)](./docs/factory.md)** ([schema](./schemas/factory.schema.json)) — Root configuration declaring repositories, integrations, security boundaries, `workerDefaults`, `scorerDefaults`, and optional `blueprint`.
- **[Blueprints (`blueprint`)](./docs/blueprints.md)** ([schema](./schemas/factory.schema.json)) — Multi-stage workflow graphs combining formal stages, semantic `when` transitions, nested scopes, and human `gates`.
- **[Workers (`workers/<name>/worker.md`)](./docs/workers.md)** ([schema](./schemas/worker.schema.json)) — Agent definitions pairing YAML frontmatter (`workerRole`, `model`/`harness`, `runner`, permissions) with a Markdown system prompt.
- **[Skills (`skills/` & `workers/<name>/skills/`)](./docs/skills.md)** — Reusable [`SKILL.md`](https://github.com/agentskills/agentskills) procedural folders scoped either Factory-wide or to a single worker.
- **[Automations (`automations/<name>/automation.md`)](./docs/automations.md)** ([schema](./schemas/automation.schema.json)) — Event, webhook, and UTC cron triggers paired with the Markdown run prompt they dispatch to a worker or Blueprint stage.
- **[Runners (`runners/<name>.yaml`)](./docs/runners.md)** ([schema](./schemas/runner.schema.json)) — Sandbox execution environments specifying OS (`linux`, `macos`, `windows`), container image, CPU/memory shape, setup commands, and GUI capabilities.
- **[Webhooks (`webhooks/<name>.yaml`)](./docs/webhooks.md)** ([schema](./schemas/webhook.schema.json)) — Inbound HTTP event sources authenticated via bearer token, URL token, or cryptographic request signatures.
- **[Scorers (`scorers/<slug>/scorer.md`)](./docs/scorers.md)** ([schema](./schemas/scorer.schema.json)) — Automated quality evaluators that classify completed runs, stages, or tasks against a Markdown rubric.
- **[Benchmarks (`benchmarks/<suite-slug>/`)](./docs/benchmarks.md)** ([suite schema](./schemas/benchmark-suite.schema.json), [task schema](./schemas/benchmark-task.schema.json)) — Reproducible evaluation suites and commit-pinned tasks for comparing worker model and harness configurations.

## Where can I use `factory.yaml`?

- **[Warp Factories](https://www.warp.dev/factories)** implements this specification natively for running, visualizing, scoring, and benchmarking software factories.
- **Custom runtimes & tooling:** Every core object in the specification is strictly typed via JSON Schema Draft 2020-12 (`additionalProperties: false`) while permitting namespaced `x-*` extension fields (`patternProperties: { "^x-": {} }`). Teams, tool authors, and infrastructure providers can validate definitions in CI, get inline autocomplete in editors via YAML Language Server, share portable Factory templates, or build their own conforming runtimes without vendor lock-in.

*Project status: This specification (`v0.1`) was developed by Warp through its experience building and operating software factories at scale. It is initially maintained by Warp, with the intention of opening its development to broader ecosystem participation over time.*

## Getting started

- **[Normative Specification (`SPEC.md`)](./SPEC.md)** — Complete `v0.1` rules for directory layout, frontmatter parsing, inheritance/override semantics, Blueprint execution, and cross-file invariants.
- **[Example Factories (`examples/`)](./examples/)** — Copy-ready definitions:
  - [`examples/minimal/`](./examples/minimal/) — Smallest valid Factory (`factory.yaml` + `workers/foreman/worker.md`).
  - [`examples/sdlc-blueprint/`](./examples/sdlc-blueprint/) — End-to-end Factory wiring together a multi-stage Blueprint, nested review loop, human gate, workers, skills, Linux runner, signed webhook, automations, scorer, and commit-pinned benchmark suite.
- **[Component Guides (`docs/`)](./docs/)** — Focused walkthroughs and snippets for every resource in the tree.
- **[JSON Schemas (`schemas/`)](./schemas/)** — Draft 2020-12 schemas for editor completion and automated validation. Add `# yaml-language-server: $schema=...` at the top of YAML files for inline validation in VS Code and compatible editors, or validate an entire Factory tree locally:

```bash
uv run scripts/validate.py examples/minimal examples/sdlc-blueprint
```

## License

Published under the [MIT License](./LICENSE).
