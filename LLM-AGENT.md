# TokenToll — LLM Agent Integration Guide

**Purpose:** Ingest this file to add TokenToll usage-based billing integrations entirely in user code. No TokenToll server changes required.

---

## What Is TokenToll?

TokenToll is an open-source billing engine for AI & SaaS products. It meters token/usage events, enforces quotas and entitlements, supports free tiers and prepaid credits, and generates invoices (with optional Stripe sync). Integration is done by emitting usage events from your app and optionally checking entitlements before serving requests.

**Flow:** Your app → report usage to TokenToll API → TokenToll computes costs, enforces limits, and generates invoices.

---

## Integration Overview

| Capability      | Use case                                | Where to add in user code                  |
|----------------|-----------------------------------------|--------------------------------------------|
| Emit usage     | After each LLM/AI call                  | Right after provider response, with tokens |
| Check entitlement | Before expensive requests             | Before calling AI provider                  |
| Get balance    | Show usage/credits in UI                | Dashboard, account page                    |
| Create customer| On user signup                          | Auth/signup flow                           |
| Budget/credits | Optional limits and prepaid credits     | Admin or onboarding                        |

---

## Environment Variables

```
TOKENTOLL_API_KEY   # Tenant API key (required)
TOKENTOLL_BASE_URL  # Default: http://localhost:8000
TOKENTOLL_TENANT_ID # Optional if passed per-call
```

---

## 1. Python SDK Integration

### Install

```bash
pip install -e /path/to/tokentoll/packages/sdk-python
# or: uv pip install -e /path/to/tokentoll/packages/sdk-python
```

### Initialize & Emit Usage

```python
import os
from tokentoll import TokenToll

client = TokenToll(
    api_key=os.environ["TOKENTOLL_API_KEY"],
    base_url=os.environ.get("TOKENTOLL_BASE_URL", "http://localhost:8000"),
    tenant_id=os.environ.get("TOKENTOLL_TENANT_ID"),
)

# After an LLM call — emit usage (customer_id = your user id, e.g. external_id)
client.emit("user_123", "token_count", 1500)

# For AI provider pricing — pass provider/model in metadata (cost computed server-side)
client.emit(
    "user_123",
    "token_count",
    input_tokens + output_tokens,
    metadata={"provider": "openai", "model": "gpt-4o"},
)
```

### Check Entitlement (Before Serving)

```python
result = client.check_entitlement("user_123", "token_count", 1000)
if result["allowed"]:
    # Proceed with LLM call
    response = call_llm(...)
    client.emit("user_123", "token_count", actual_tokens, metadata={"provider": "openai", "model": "gpt-4o"})
else:
    # Reject or upgrade prompt
    raise QuotaExceededError(result.get("reason", "hard_limit_exceeded"))
```

### Get Balance

```python
balance = client.get_balance("user_123")
# balance: { customer_id, credit_balance, usage: {...}, billing_cycle: {...}, estimated_cost? }
```

---

## 2. Node.js SDK Integration

### Install

```bash
# Build first: cd packages/sdk-node && npm run build
npm install /path/to/tokentoll/packages/sdk-node
```

### Initialize & Emit Usage

```typescript
import { TokenToll } from "@tokentoll/sdk-node";

const client = new TokenToll({
  apiKey: process.env.TOKENTOLL_API_KEY!,
  baseUrl: process.env.TOKENTOLL_BASE_URL ?? "http://localhost:8000",
  tenantId: process.env.TOKENTOLL_TENANT_ID,
});

// After an LLM call
await client.emit("user_123", "token_count", 1500);

// With provider/model for AI pricing
await client.emit("user_123", "token_count", inputTokens + outputTokens, {
  provider: "openai",
  model: "gpt-4o",
});
```

### Check Entitlement (Before Serving)

```typescript
const { allowed, remaining, reason } = await client.checkEntitlement("user_123", "token_count", 1000);
if (allowed) {
  const response = await callLLM(...);
  await client.emit("user_123", "token_count", actualTokens, { provider: "openai", model: "gpt-4o" });
} else {
  throw new QuotaExceededError(reason ?? "hard_limit_exceeded");
}
```

### Get Balance

```typescript
const balance = await client.getBalance("user_123");
// balance: { customer_id, credit_balance, usage, billing_cycle, estimated_cost? }
```

---

## 3. Raw HTTP Integration (Any Language)

Use when SDKs are unavailable or you need full control.

### Emit Usage (POST /v1/events)

```http
POST /v1/events
Authorization: Bearer {TOKENTOLL_API_KEY}
Content-Type: application/json

{
  "event_id": "evt_unique_123",
  "customer_id": "user_123",
  "meter_name": "token_count",
  "quantity": 1500,
  "timestamp": "2026-03-09T12:00:00Z",
  "provider": "openai",
  "model": "gpt-4o",
  "metadata": { "session_id": "sess_abc", "feature": "chat" }
}
```

**Response:** `202 Accepted` — `{ "accepted": 1, "rejected": 0, "errors": [] }`

**Idempotency:** Same `event_id` is never double-counted. Use deterministic IDs (e.g. `req_123_tokens`) or unique per request.

### Batch Events

```json
{
  "events": [
    { "event_id": "evt_1", "customer_id": "user_123", "meter_name": "token_count", "quantity": 1000, "timestamp": "...", "provider": "openai", "model": "gpt-4o" },
    { "event_id": "evt_2", "customer_id": "user_123", "meter_name": "token_count", "quantity": 500, "timestamp": "...", "provider": "anthropic", "model": "claude-3-5-sonnet" }
  ]
}
```

### Check Entitlement

```http
POST /v1/tenants/{tenant_id}/customers/{customer_id}/check-entitlement
Authorization: Bearer {TOKENTOLL_API_KEY}
Content-Type: application/json

{ "meter_name": "token_count", "quantity": 5000 }
```

**Response:** `{ "allowed": true, "remaining": 995000 }` or `{ "allowed": false, "reason": "hard_limit_exceeded" }`

### Get Balance

```http
GET /v1/tenants/{tenant_id}/customers/{customer_id}/balance
Authorization: Bearer {TOKENTOLL_API_KEY}
```

**Response:** `{ customer_id, credit_balance, usage: { token_count: 1500 }, billing_cycle: { start, end }, estimated_cost? }`

---

## 4. Customer Lifecycle (User Code)

### Create Customer (On Signup)

```http
POST /v1/tenants/{tenant_id}/customers
Authorization: Bearer {TOKENTOLL_API_KEY}
Content-Type: application/json

{
  "external_id": "user_123",
  "plan_id": "free-tier",
  "name": "Alice",
  "email": "alice@example.com"
}
```

Use `external_id` as `customer_id` in emit/balance/entitlement calls.

### Upgrade Plan

```http
PATCH /v1/tenants/{tenant_id}/customers/{customer_id}
Authorization: Bearer {TOKENTOLL_API_KEY}
Content-Type: application/json

{ "plan_id": "pro" }
```

### Add Prepaid Credits (Operator)

```http
POST /v1/tenants/{tenant_id}/customers/{customer_id}/credits
Authorization: Bearer {OPERATOR_API_KEY}
Content-Type: application/json

{ "amount": 100.00 }
```

### Set Budget Cap

```http
PUT /v1/tenants/{tenant_id}/customers/{customer_id}/budget
Authorization: Bearer {TOKENTOLL_API_KEY}
Content-Type: application/json

{ "cap": 50.00, "alert_thresholds": [0.5, 0.8, 1.0] }
```

---

## 5. AI Provider Pricing

TokenToll has built-in pricing for 12 providers (OpenAI, Anthropic, Google, Mistral, DeepSeek, Meta, Cohere, Groq, xAI, Perplexity, Together, Azure OpenAI). Pass `provider` and `model` with events; costs are calculated automatically.

**Providers:** `openai`, `anthropic`, `google`, `mistral`, `cohere`, `deepseek`, `groq`, `meta`, `perplexity`, `together`, `xai`, `azure_openai`

**Examples:**
- OpenAI: `gpt-4o`, `gpt-4o-mini`, `o1`, `o3`
- Anthropic: `claude-3-5-sonnet`, `claude-3-haiku`, `claude-4-opus`
- Google: `gemini-2.5-pro`, `gemini-2.0-flash`

---

## 6. Per-Request Integration Pattern

Recommended flow for LLM/AI apps:

```
1. Identify customer_id (logged-in user)
2. check_entitlement(customer_id, "token_count", estimated_tokens)
3. If not allowed → return error or upgrade prompt
4. Call AI provider
5. emit(customer_id, "token_count", input_tokens + output_tokens, { provider, model })
```

---

## 7. Meter Names & Plans

- **Meter:** `token_count` is the common meter for LLM usage.
- **Plans:** Defined by operator (e.g. `free-tier`, `pro`, `prepaid`). Customers are assigned a plan; entitlements and pricing come from the plan.
- **Free tier:** Plans can include `free_tier: { token_count: 100000 }` — first N units free per cycle.

---

## 8. Error Handling

- **403:** Invalid or expired API key; wrong tenant.
- **404 / unknown_customer:** Customer not found — create via `POST /customers` first.
- **429:** Rate limited.
- **202 + rejected > 0:** Some events failed; check `errors` array for `event_id` and `reason`.

---

## 9. Quick Reference — Minimal Integration

**Python (3 lines):**

```python
from tokentoll import TokenToll
client = TokenToll()
client.emit("user_123", "token_count", 1500)
```

**Node (3 lines):**

```typescript
import { TokenToll } from "@tokentoll/sdk-node";
const client = new TokenToll({ apiKey: process.env.TOKENTOLL_API_KEY! });
await client.emit("user_123", "token_count", 1500);
```

**cURL:**

```bash
curl -X POST "$TOKENTOLL_BASE_URL/v1/events" \
  -H "Authorization: Bearer $TOKENTOLL_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"event_id":"evt_'"$(date +%s)"'","customer_id":"user_123","meter_name":"token_count","quantity":1500,"timestamp":"'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}'
```

---

*TokenToll: Meter tokens. Enforce quotas. Invoice automatically.*
