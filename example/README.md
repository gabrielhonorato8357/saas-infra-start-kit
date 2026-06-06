# MeterStack Playground

An interactive web-based testing playground for MeterStack. Test every billing feature from your browser.

## Quick Start

```bash
# 1. Make sure MeterStack is running
docker compose -f ../docker/docker-compose.yml up -d

# 2. Install & start the playground
cd example
npm install
OPERATOR_API_KEY=your-key node server.js
```

Open **http://localhost:3333** in your browser.

## What's Inside

- **Express proxy server** (`server.js`) — forwards API calls to MeterStack, keeps the operator key server-side
- **Single-page playground** (`public/index.html`) — no build step, no framework, just HTML/CSS/JS

## Features You Can Test

| Panel | What It Does |
|:------|:-------------|
| Quick Setup | Create tenant + API key + customer in one click |
| Tenants | Create, list tenants |
| API Keys | Generate and manage keys |
| Customers | Create customers, assign plans |
| Plans | View available pricing plans |
| Budgets | Set per-customer spending caps with alert thresholds |
| Credits | Add prepaid credits (operator only) |
| Check Quota | Test entitlement checks — allowed vs blocked |
| Send Events | Report usage with provider/model |
| Batch Events | Send multiple events at once |
| Balance | View usage, credits, estimated cost |
| Invoices | View generated invoices |
| Full Scenario | Run an 11-step end-to-end demo automatically |
| Request Log | See every API call made during the session |

## Environment Variables

| Variable | Default | Description |
|:---------|:--------|:------------|
| `PORT` | `3333` | Playground server port |
| `METERSTACK_URL` | `http://localhost:8000` | MeterStack API URL |
| `OPERATOR_API_KEY` | *(none)* | Operator key for admin actions |

## Architecture

```
Browser  ──►  Express (port 3333)  ──►  MeterStack API (port 8000)
                  │
                  ├── GET /          → serves index.html
                  └── ALL /api/*     → proxies to MeterStack (strips /api prefix)
```

The proxy ensures your operator key stays server-side and never reaches the browser.
