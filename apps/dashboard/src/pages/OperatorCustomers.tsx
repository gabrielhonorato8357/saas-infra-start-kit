import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { addCredits, listTenants, listCustomers } from "../api/client";

type Customer = {
  id: string;
  tenant_id: string;
  plan_id: string;
  external_id: string;
  name?: string;
};
type Tenant = { id: string; name: string; slug: string };

export default function OperatorCustomers() {
  const { apiKey, baseUrl } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const tenantId = searchParams.get("tenant") ?? "";
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [addCreditsCustomer, setAddCreditsCustomer] = useState<string | null>(null);
  const [addAmount, setAddAmount] = useState("");
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey) return;
    listTenants(baseUrl, apiKey)
      .then(setTenants)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl]);

  useEffect(() => {
    if (!apiKey || !tenantId) {
      setCustomers([]);
      return;
    }
    setLoading(true);
    listCustomers(baseUrl, apiKey, tenantId)
      .then(setCustomers)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl, tenantId]);

  const handleAddCredits = async (customerId: string) => {
    const amount = parseFloat(addAmount);
    if (!apiKey || !tenantId || isNaN(amount) || amount <= 0) {
      setAddError("Enter a valid positive amount.");
      return;
    }
    setAdding(true);
    setAddError(null);
    try {
      await addCredits(baseUrl, apiKey, tenantId, customerId, amount);
      setAddCreditsCustomer(null);
      setAddAmount("");
    } catch (e) {
      setAddError(String(e));
    } finally {
      setAdding(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <h1>Customers</h1>
        <p className="desc">View and manage customers per tenant.</p>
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
        <div className="empty-state">Select a tenant to view customers.</div>
      ) : customers.length === 0 ? (
        <div className="empty-state">No customers for this tenant.</div>
      ) : (
        <div>
          {customers.map((c) => (
            <div key={c.id} className="list-item">
              <div className="flex items-center gap-2">
                <strong>{c.name ?? c.external_id}</strong>
                <span className="badge badge-blue">ext: {c.external_id}</span>
              </div>
              <div style={{ marginTop: 4 }}>
                plan: <code>{c.plan_id}</code>
              </div>
              <div className="flex items-center gap-2 mt-2" style={{ flexWrap: "wrap" }}>
                <Link
                  to={`/customer/usage?tenant=${tenantId}&customer=${c.id}`}
                  className="btn btn-secondary btn-sm"
                >
                  Usage
                </Link>
                <Link
                  to={`/customer/invoices?tenant=${tenantId}&customer=${c.id}`}
                  className="btn btn-secondary btn-sm"
                >
                  Invoices
                </Link>
                <Link
                  to={`/customer/credits?tenant=${tenantId}&customer=${c.id}`}
                  className="btn btn-secondary btn-sm"
                >
                  Credits
                </Link>
                {addCreditsCustomer === c.id ? (
                  <span className="flex items-center gap-2">
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      placeholder="Amount"
                      value={addAmount}
                      onChange={(e) => setAddAmount(e.target.value)}
                      style={{ width: 100 }}
                    />
                    <button
                      className="btn-sm"
                      onClick={() => handleAddCredits(c.id)}
                      disabled={adding}
                    >
                      {adding ? "..." : "Add"}
                    </button>
                    <button
                      className="btn-secondary btn-sm"
                      onClick={() => {
                        setAddCreditsCustomer(null);
                        setAddAmount("");
                        setAddError(null);
                      }}
                    >
                      Cancel
                    </button>
                  </span>
                ) : (
                  <button
                    className="btn-sm"
                    onClick={() => setAddCreditsCustomer(c.id)}
                  >
                    Add credits
                  </button>
                )}
              </div>
              {addCreditsCustomer === c.id && addError && (
                <p className="error-text" style={{ fontSize: 12, marginTop: 4 }}>{addError}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
