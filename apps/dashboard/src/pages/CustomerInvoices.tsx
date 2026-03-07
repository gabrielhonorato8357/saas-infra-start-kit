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
    return <div className="empty-state">Enter tenant and customer ID in the sidebar.</div>;
  }
  if (loading) return <p className="loading">Loading...</p>;
  if (error) return <p className="error-text">Error: {error}</p>;

  const statusBadge: Record<string, string> = {
    draft: "badge-yellow",
    open: "badge-blue",
    paid: "badge-green",
    void: "badge-red",
    uncollectible: "badge-red",
  };

  return (
    <div>
      <div className="page-header">
        <h1>Invoices</h1>
        <p className="desc">View billing invoices for this customer.</p>
      </div>
      {invoices.length === 0 ? (
        <div className="empty-state">No invoices.</div>
      ) : (
        <div>
          {invoices.map((inv) => (
            <div key={inv.id} className="list-item">
              <div className="flex items-center gap-2">
                <span className={`badge ${statusBadge[inv.status] || "badge-blue"}`}>
                  {inv.status}
                </span>
                <strong>${inv.subtotal.toFixed(2)}</strong>
                <span style={{ color: "var(--text2)", fontSize: 13 }}>
                  {inv.period_start} &rarr; {inv.period_end}
                </span>
              </div>
              <div style={{ marginTop: 6 }}>
                <code>{inv.id}</code>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
