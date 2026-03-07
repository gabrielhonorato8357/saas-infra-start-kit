import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { getBalance } from "../api/client";
import UsageChart from "../components/UsageChart";

export default function CustomerUsage() {
  const { apiKey, baseUrl } = useAuth();
  const [searchParams] = useSearchParams();
  const tenantId = searchParams.get("tenant") ?? "";
  const customerId = searchParams.get("customer") ?? "";
  const [balance, setBalance] = useState<{
    usage: Record<string, number>;
    billing_cycle: { start: string; end: string };
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey || !tenantId || !customerId) {
      setBalance(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    getBalance(baseUrl, apiKey, tenantId, customerId).then((b) =>
      setBalance({ usage: b.usage, billing_cycle: b.billing_cycle })
    )
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl, tenantId, customerId]);

  if (!tenantId || !customerId) {
    return <div className="empty-state">Enter tenant and customer ID in the sidebar.</div>;
  }
  if (loading) return <p className="loading">Loading...</p>;
  if (error) return <p className="error-text">Error: {error}</p>;
  if (!balance) return null;

  const flattenUsage = (u: Record<string, number | Record<string, number>>): Record<string, number> => {
    const out: Record<string, number> = {};
    for (const [k, v] of Object.entries(u)) {
      out[k] = typeof v === "object" && v !== null && "default" in v
        ? Number((v as Record<string, number>).default) || 0
        : Number(v) || 0;
    }
    return out;
  };
  const usageEntries = Object.entries(flattenUsage(balance.usage));

  return (
    <div>
      <div className="page-header">
        <h1>Usage</h1>
        <p className="desc">
          Billing cycle: {balance.billing_cycle.start} &mdash; {balance.billing_cycle.end}
        </p>
      </div>
      {usageEntries.length === 0 ? (
        <div className="empty-state">No usage recorded this cycle.</div>
      ) : (
        <>
          <UsageChart data={balance.usage} />
          <div className="mt-4">
            {usageEntries.map(([meter, qty]) => (
              <div key={meter} className="list-item">
                <div className="flex items-center gap-2">
                  <strong>{meter}</strong>
                  <span className="badge badge-blue">{qty.toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
