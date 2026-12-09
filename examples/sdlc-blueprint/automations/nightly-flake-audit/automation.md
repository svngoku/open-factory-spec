---
displayName: Nightly Flaky Test Audit
enabled: true
triggers:
  - provider: schedule
    event: cron_fired
    schedule:
      name: nightly-flake-sweep
      cron: "0 3 * * *"
---
Inspect recent CI test failures across `storefront` and `payments-api`. When a deterministic root cause is clear, open a focused fix pull request; otherwise report the top recurring flakes for triage.
