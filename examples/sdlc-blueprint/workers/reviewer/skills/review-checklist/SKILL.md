---
name: review-checklist
description: Checklist for reviewing Acme storefront and payments-api pull requests.
---

# Pull Request Review Checklist

1. **Correctness & idempotency:** Payment and webhook handlers must be safe across duplicate deliveries.
2. **Contract compatibility:** Public API request/response fields and database migrations must remain backward-compatible unless accompanied by an approved spec.
3. **Verification:** Modified logic must include automated test coverage and clean lint/typecheck output.
