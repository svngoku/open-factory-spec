# Triage

Assess the incoming task before any code is modified:

1. Identify which repositories (`storefront`, `payments-api`) own the affected code path.
2. If the task was triggered by a crash alert, follow the `crash-investigation` skill to gather stack-trace evidence before forming a hypothesis.
3. Classify the next step:
   - Needs a spec if it touches multiple services, alters a public API, or modifies a database schema.
   - Ready for direct implementation if the root cause and fix are localized and unambiguous.
   - Answer-only if the requester asked a question or the alert is a known non-issue.
