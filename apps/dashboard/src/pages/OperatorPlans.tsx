import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { listTenants, listPlans } from "../api/client";

type Plan = { id: string; name: string; pricing_model: string; provider?: string };
type Tenant = { id: string; name: string; slug: string };

export default function OperatorPlans() {
  const { apiKey, baseUrl } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const tenantId = searchParams.get("tenant") ?? "";
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey) return;
    listTenants(baseUrl, apiKey)
      .then(setTenants)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl]);

  useEffect(() => {
    if (!apiKey || !tenantId) {
      setPlans([]);
      return;
    }
    setLoading(true);
    listPlans(baseUrl, apiKey, tenantId)
      .then(setPlans)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl, tenantId]);

  return (
    <div>
      <h1>Plans</h1>
      <div style={{ marginBottom: 16 }}>
        <label>
          Tenant:{" "}
          <select
            value={tenantId}
            onChange={(e) => setSearchParams({ tenant: e.target.value })}
            style={{ padding: 8, minWidth: 200 }}
          >
            <option value="">Select tenant</option>
            {tenants.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name} ({t.slug})
              </option>
            ))}
          </select>
        </label>
      </div>
      {loading ? (
        <p>Loading…</p>
      ) : error ? (
        <p style={{ color: "red" }}>Error: {error}</p>
      ) : !tenantId ? (
        <p>Select a tenant to view plans.</p>
      ) : plans.length === 0 ? (
        <p>No plans for this tenant.</p>
      ) : (
        <ul style={{ listStyle: "none", padding: 0 }}>
          {plans.map((p) => (
            <li
              key={p.id}
              style={{
                padding: 12,
                border: "1px solid #eee",
                marginBottom: 8,
                borderRadius: 4,
              }}
            >
              <strong>{p.name}</strong> — {p.pricing_model}
              {p.provider && ` (${p.provider})`} — <code>{p.id}</code>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
