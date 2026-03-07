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

  const modelBadge: Record<string, string> = {
    per_unit: "badge-blue",
    tiered: "badge-purple",
    volume: "badge-yellow",
    flat: "badge-green",
    prepaid: "badge-green",
  };

  return (
    <div>
      <div className="page-header">
        <h1>Plans</h1>
        <p className="desc">View pricing plans per tenant.</p>
      </div>
      <div className="tenant-selector">
        <label>Tenant</label>
        <select
          value={tenantId}
          onChange={(e) => setSearchParams({ tenant: e.target.value })}
        >
          <option value="">Select tenant</option>
          {tenants.map((t) => (
            <option key={t.id} value={t.id}>
              {t.name} ({t.slug})
            </option>
          ))}
        </select>
      </div>
      {loading ? (
        <p className="loading">Loading...</p>
      ) : error ? (
        <p className="error-text">Error: {error}</p>
      ) : !tenantId ? (
        <div className="empty-state">Select a tenant to view plans.</div>
      ) : plans.length === 0 ? (
        <div className="empty-state">No plans for this tenant.</div>
      ) : (
        <div>
          {plans.map((p) => (
            <div key={p.id} className="list-item">
              <div className="flex items-center gap-2">
                <strong>{p.name}</strong>
                <span className={`badge ${modelBadge[p.pricing_model] || "badge-blue"}`}>
                  {p.pricing_model}
                </span>
                {p.provider && (
                  <span className="badge badge-purple">{p.provider}</span>
                )}
              </div>
              <div style={{ marginTop: 6 }}>
                <code>{p.id}</code>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
