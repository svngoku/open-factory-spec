# Scorers (`scorers/<slug>/scorer.md`)

**Scorers** evaluate the quality of completed Factory work against a written rubric. They give engineering teams continuous visibility into whether workers and Blueprint stages are meeting quality bars—and whether prompt, skill, or model changes improve or degrade output over time.

- **Path:** `scorers/<slug>/scorer.md` (`<slug>` is a stable path; `name` is the unique display identity)
- **Schema:** [`schemas/scorer.schema.json`](../schemas/scorer.schema.json)
- **Normative rules:** [`SPEC.md` §3, §4, & §5.7](../SPEC.md#57-scorers-scorersslugscorermd)

---

## Example

```markdown
---
name: Implementation Code Quality
description: Evaluates whether implementation runs produce merge-ready diffs with test evidence.
stages:
  - implement
output: classification
labels:
  - value: approve
    score: 1.0
    description: Diff is focused, follows repository conventions, and includes passing test output.
  - value: insufficient_evidence
    score: 0.5
    description: Code change looks plausible, but verification output or edge-case tests are incomplete.
  - value: block
    score: 0.0
    description: Introduces a correctness bug, skips required checks, or modifies out-of-scope files.
passingScore: 0.8
samplingRate: 100
---
# Rubric

Evaluate the completed `implement` stage run as a strict maintainer:

1. Verify that the diff addresses the stated acceptance criteria without unrelated churn.
2. Confirm that unit tests, typechecks, and linters were executed and passed in the transcript.
3. Return `approve` only when the pull request could be merged without follow-up fixes; return `insufficient_evidence` when verification is incomplete; return `block` on correctness or scope issues.
```

---

## Key Concepts

### Evaluation Scope
Every scorer targets **exactly one** scope (mutually exclusive):
- **`workers`** — Scores runs completed by the listed worker names.
- **`stages`** — Scores runs completed at the listed [`blueprint`](./blueprints.md) stage names (requires a Blueprint in `factory.yaml`).
- **`scopeMode: task`** — Scores the end-to-end logical task tree across all workers and stages involved.

### Classification Labels & Passing Threshold
- `labels` defines at least two unique classification outcomes, each mapped to a numeric `score` in `[0, 1]`.
- `passingScore` sets the threshold in `[0, 1]` considered passing. To ensure the rubric can both pass and fail work, at least one label must score `>= passingScore` and at least one must score `< passingScore`.
- `samplingRate` controls the percentage (`0`–`100`, default `100`) of eligible runs evaluated automatically.
- The Markdown body after the frontmatter fence is the **required** evaluation rubric.

### Separate Inheritance Chain
Scorers inherit `model`, `runner`, `secrets`, and `mcpServers` from `factory.yaml` → `scorerDefaults`—**never** from `workerDefaults`—so teams can use a fast, dedicated judge model or isolated environment without coupling evaluation settings to production coding workers.
