import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { listInvoices } from "../api/client";

type Invoice = {
  id: string;
  status: string;
  subtotal: number;
  period_start: string;
  period_end: string;
};

export default function CustomerInvoices() {
  const { apiKey, baseUrl } = useAuth();
  const [searchParams] = useSearchParams();
  const tenantId = searchParams.get("tenant") ?? "";
  const customerId = searchParams.get("customer") ?? "";
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey || !tenantId || !customerId) {
      setInvoices([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    listInvoices(baseUrl, apiKey, tenantId, customerId)
      .then(setInvoices)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl, tenantId, customerId]);

  if (!tenantId || !customerId) {
    return <p>Enter tenant and customer ID in the sidebar.</p>;
  }
  if (loading) return <p>Loading…</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;

  return (
    <div>
      <h1>Invoices</h1>
      {invoices.length === 0 ? (
        <p>No invoices.</p>
      ) : (
        <ul style={{ listStyle: "none", padding: 0 }}>
          {invoices.map((inv) => (
            <li
              key={inv.id}
              style={{
                padding: 16,
                border: "1px solid #eee",
                marginBottom: 8,
                borderRadius: 4,
              }}
            >
              <strong>{inv.status}</strong> — {inv.period_start} to {inv.period_end}{" "}
              — ${inv.subtotal.toFixed(2)}
              <br />
              <code>{inv.id}</code>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
