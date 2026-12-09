# Skills (`skills/` & `workers/<name>/skills/`)

**Skills** package repeatable domain knowledge, playbooks, scripts, and checklists that workers load on demand when a task matches a skill's description.

`factory.yaml` adopts the open [Agent Skills (`SKILL.md`)](https://github.com/agentskills/agentskills) directory convention and adds two scoping levels so teams can share common procedures across an entire Factory while keeping specialized workflows scoped to individual workers.

- **Factory-wide path:** `skills/<skill-name>/SKILL.md` (visible to every worker)
- **Worker-scoped path:** `workers/<worker-name>/skills/<skill-name>/SKILL.md` (visible only to `<worker-name>`)
- **Normative rules:** [`SPEC.md` §2 & §4 (Skills Precedence)](../SPEC.md#skills-precedence)

---

## Example

```markdown
---
name: crash-investigation
description: Investigate production crash alerts and stack traces to identify the owning code path and root cause before proposing a fix.
---

# Crash Investigation

Establish what is true from evidence before recommending a code change:

1. Inspect the alert payload, stack trace, and recent commits touching the failing frames.
2. Locate the exact repository and module responsible for the crash.
3. Distinguish confirmed root causes from hypotheses.
4. Report the root cause, blast radius, confidence level, and recommended next stage.
```

---

## Scoping & Precedence

1. **Worker-scoped skills (`workers/<name>/skills/**`)** — Loaded only by that worker. Keeps role-specific instructions (for example, a strict PR `review-checklist` or a migration runbook) out of unrelated workers' context windows.
2. **Factory-wide skills (`skills/**`)** — Shared across every worker in the Factory (for example, repository conventions, incident triage, or internal CLI usage).

If a worker-scoped skill and a Factory-wide skill declare the same name, the **worker-scoped skill takes precedence** for that worker.
