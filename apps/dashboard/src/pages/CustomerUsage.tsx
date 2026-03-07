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
    return <p>Enter tenant and customer ID in the sidebar.</p>;
  }
  if (loading) return <p>Loading…</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;
  if (!balance) return null;

  // Flatten usage: { meter: number } or { meter: { default: number } }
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
      <h1>Usage</h1>
      <p>
        Billing cycle: {balance.billing_cycle.start} — {balance.billing_cycle.end}
      </p>
      {usageEntries.length === 0 ? (
        <p>No usage recorded this cycle.</p>
      ) : (
        <>
          <UsageChart data={balance.usage} />
          <ul style={{ marginTop: 16, listStyle: "none", padding: 0 }}>
            {usageEntries.map(([meter, qty]) => (
              <li
                key={meter}
                style={{
                  padding: 8,
                  border: "1px solid #eee",
                  marginBottom: 4,
                  borderRadius: 4,
                }}
              >
                <strong>{meter}</strong>: {qty}
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}
