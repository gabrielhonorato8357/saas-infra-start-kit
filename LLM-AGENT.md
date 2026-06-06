# MeterStack Agent Instructions

You are a coding agent. When the user asks you to add MeterStack integration to their codebase, follow these instructions. Add integrations entirely in user/application code using HTTP requests (curl patterns below). Do not modify MeterStack itself.

---

## Your Task

Add MeterStack usage-based billing to the user's app. MeterStack meters token/usage events, enforces quotas, and generates invoices. Your app reports usage to the MeterStack API; costs and limits are handled server-side. Use curl-equivalent HTTP calls in the user's language (fetch, requests, etc.).

---

## Environment Variables

- `METERSTACK_API_KEY` — required
- `METERSTACK_BASE_URL` — default http://localhost:8000
- `METERSTACK_TENANT_ID` — required for balance, entitlement, customers

---

## What You Will Do

1. **Emit usage events** after each LLM/AI call.
2. **Check entitlements** before serving requests when quotas should be enforced.
3. **Create customers** on signup if the app has user registration.
4. **Pass** `provider` and `model` in events so MeterStack computes costs from built-in pricing.

---

## Emit Usage (After LLM Call)

```bash
curl -s -X POST "$METERSTACK_BASE_URL/v1/events" \
  -H "Authorization: Bearer $METERSTACK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "event_id": "evt_unique_per_request",
    "customer_id": "user_123",
    "meter_name": "token_count",
    "quantity": 1500,
    "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
    "provider": "openai",
    "model": "gpt-4o"
  }'
```

Response: `202` — `{ "accepted": 1, "rejected": 0, "errors": [] }`. `event_id` must be unique; same id is never double-counted.

---

## Check Entitlement (Before Serving)

```bash
curl -s -X POST "$METERSTACK_BASE_URL/v1/tenants/$METERSTACK_TENANT_ID/customers/user_123/check-entitlement" \
  -H "Authorization: Bearer $METERSTACK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"meter_name": "token_count", "quantity": 5000}'
```

Response: `{ "allowed": true, "remaining": 995000 }` or `{ "allowed": false, "reason": "hard_limit_exceeded" }`

---

## Get Balance

```bash
curl -s "$METERSTACK_BASE_URL/v1/tenants/$METERSTACK_TENANT_ID/customers/user_123/balance" \
  -H "Authorization: Bearer $METERSTACK_API_KEY"
```

Response: `{ "customer_id", "credit_balance", "usage": {...}, "billing_cycle": {...}, "estimated_cost" }`

---

## Create Customer (On Signup)

```bash
curl -s -X POST "$METERSTACK_BASE_URL/v1/tenants/$METERSTACK_TENANT_ID/customers" \
  -H "Authorization: Bearer $METERSTACK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "external_id": "user_123",
    "plan_id": "free-tier",
    "name": "Alice",
    "email": "alice@example.com"
  }'
```

Use `external_id` as `customer_id` in emit, balance, and entitlement calls.

---

## Batch Events

```bash
curl -s -X POST "$METERSTACK_BASE_URL/v1/events" \
  -H "Authorization: Bearer $METERSTACK_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "events": [
      {
        "event_id": "evt_1",
        "customer_id": "user_123",
        "meter_name": "token_count",
        "quantity": 1000,
        "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
        "provider": "openai",
        "model": "gpt-4o"
      },
      {
        "event_id": "evt_2",
        "customer_id": "user_123",
        "meter_name": "token_count",
        "quantity": 500,
        "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
        "provider": "anthropic",
        "model": "claude-3-5-sonnet"
      }
    ]
  }'
```

---

## Per-Request Flow (LLM Apps)

1. Identify `customer_id` (logged-in user).
2. Check entitlement with the curl above.
3. If not allowed → return error or upgrade prompt.
4. Call AI provider.
5. Emit usage with the curl above (input_tokens + output_tokens).

---

## AI Provider Pricing

Always pass `provider` and `model` in events.

Providers: `openai`, `anthropic`, `google`, `mistral`, `cohere`, `deepseek`, `groq`, `meta`, `perplexity`, `together`, `xai`, `azure_openai`

Common models: `gpt-4o`, `gpt-4o-mini`, `claude-3-5-sonnet`, `claude-3-haiku`, `gemini-2.5-pro`, `gemini-2.0-flash`

---

## Errors

- 403: Invalid API key or wrong tenant.
- unknown_customer: Create customer via POST /customers first.
- 429: Rate limited.
- `rejected > 0` in event response: Check `errors` array.
