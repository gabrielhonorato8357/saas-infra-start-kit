/**
 * MeterStack Playground Server
 *
 * A lightweight Express proxy that serves the playground UI and forwards
 * API calls to the MeterStack API, keeping the operator key server-side only.
 *
 * Usage:
 *   METERSTACK_URL=http://localhost:8000 OPERATOR_API_KEY=your-key node server.js
 */

const express = require("express");
const path = require("path");
const http = require("http");
const https = require("https");
const { URL } = require("url");

const app = express();
const PORT = process.env.PORT || 3333;
const METERSTACK_URL = (
  process.env.METERSTACK_URL || "http://localhost:8000"
).replace(/\/$/, "");
const OPERATOR_API_KEY = process.env.OPERATOR_API_KEY || "";

app.use(express.json());
app.use(express.static(path.join(__dirname, "public")));

// ── Proxy all /api/* requests to MeterStack ──────────────────────────────────

app.all("/api/*", async (req, res) => {
  const targetPath = req.originalUrl.replace(/^\/api/, "");
  const targetUrl = `${METERSTACK_URL}${targetPath}`;

  // Use whichever auth the client provides; fall back to operator key
  const authHeader =
    req.headers["authorization"] ||
    (OPERATOR_API_KEY ? `Bearer ${OPERATOR_API_KEY}` : "");

  const parsed = new URL(targetUrl);
  const isHttps = parsed.protocol === "https:";
  const transport = isHttps ? https : http;

  const options = {
    hostname: parsed.hostname,
    port: parsed.port || (isHttps ? 443 : 80),
    path: parsed.pathname + parsed.search,
    method: req.method,
    headers: {
      "Content-Type": "application/json",
      ...(authHeader ? { Authorization: authHeader } : {}),
    },
  };

  const proxyReq = transport.request(options, (proxyRes) => {
    res.status(proxyRes.statusCode);
    // Forward relevant headers
    if (proxyRes.headers["content-type"]) {
      res.setHeader("content-type", proxyRes.headers["content-type"]);
    }
    proxyRes.pipe(res);
  });

  proxyReq.on("error", (err) => {
    console.error("Proxy error:", err.message);
    res.status(502).json({ error: { message: "Cannot reach MeterStack API" } });
  });

  if (req.body && Object.keys(req.body).length > 0) {
    proxyReq.write(JSON.stringify(req.body));
  }

  proxyReq.end();
});

// ── Serve playground HTML for all other routes ──────────────────────────────

app.get("*", (_req, res) => {
  res.sendFile(path.join(__dirname, "public", "index.html"));
});

app.listen(PORT, () => {
  console.log(`\n  MeterStack Playground running at http://localhost:${PORT}`);
  console.log(`  ↳ Proxying to MeterStack API at ${METERSTACK_URL}`);
  if (OPERATOR_API_KEY) {
    console.log(`  ↳ Operator key configured (server-side)\n`);
  } else {
    console.log(`  ⚠  No OPERATOR_API_KEY set — operator actions will fail\n`);
  }
});
