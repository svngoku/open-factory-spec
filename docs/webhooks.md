# Webhooks (`webhooks/<name>.yaml`)

**Webhooks** declare custom inbound HTTP event sources—such as Sentry, PagerDuty, Stripe, or internal CI pipelines—so [`automations`](./automations.md) can react to authenticated third-party deliveries.

- **Path:** `webhooks/<name>.yaml` (canonical identity is `<name>`)
- **Schema:** [`schemas/webhook.schema.json`](../schemas/webhook.schema.json)
- **Normative rules:** [`SPEC.md` §5.6](../SPEC.md#56-webhooks-webhooksnameyaml)

---

## Examples

### Cryptographically signed webhook

```yaml
authMode: signature
signatureScheme: sentry
secretName: SENTRY_WEBHOOK_SECRET
deliveryIdHeader: Sentry-Hook-Resource
enabled: true
```

### Bearer token webhook

```yaml
authMode: token
secretName: INTERNAL_CI_WEBHOOK_TOKEN
deliveryIdHeader: X-CI-Delivery-ID
```

---

## Key Concepts

- **Zero embedded secrets:** `secretName` is always required and names a runtime-managed secret holding the signing key or token. Raw secret material never appears in `webhooks/<name>.yaml`.
- **Authentication modes (`authMode`):**
  - `token` (default) — Verifies a bearer token header.
  - `url-token` — Verifies a token supplied in the request URL.
  - `signature` — Verifies a cryptographic request signature using `signatureScheme` (for example, `standard-webhooks`, `github`, `sentry`, `stripe`, `pagerduty`, or `vercel`). `signatureScheme` is required when `authMode: signature` and disallowed otherwise.
- **Idempotency (`deliveryIdHeader`):** Optional HTTP header carrying the sender's unique delivery ID so duplicate retries can be deduplicated. Must be a valid HTTP header name and must not reference credential headers such as `Authorization` or `Cookie`.
