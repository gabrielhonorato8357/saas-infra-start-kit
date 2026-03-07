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
      <h1>Customers</h1>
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
        <p>Select a tenant to view customers.</p>
      ) : customers.length === 0 ? (
        <p>No customers for this tenant.</p>
      ) : (
        <ul style={{ listStyle: "none", padding: 0 }}>
          {customers.map((c) => (
            <li
              key={c.id}
              style={{
                padding: 12,
                border: "1px solid #eee",
                marginBottom: 8,
                borderRadius: 4,
              }}
            >
              <strong>{c.name ?? c.external_id}</strong> — ext: {c.external_id} —
              plan: <code>{c.plan_id}</code>
              <div style={{ marginTop: 8, display: "flex", gap: 8, flexWrap: "wrap", alignItems: "center" }}>
                <Link
                  to={`/customer/usage?tenant=${tenantId}&customer=${c.id}`}
                  style={{ fontSize: 14 }}
                >
                  Usage
                </Link>
                <Link
                  to={`/customer/invoices?tenant=${tenantId}&customer=${c.id}`}
                  style={{ fontSize: 14 }}
                >
                  Invoices
                </Link>
                <Link
                  to={`/customer/credits?tenant=${tenantId}&customer=${c.id}`}
                  style={{ fontSize: 14 }}
                >
                  Credits
                </Link>
                {addCreditsCustomer === c.id ? (
                  <span style={{ display: "flex", gap: 4, alignItems: "center" }}>
                    <input
                      type="number"
                      step="0.01"
                      min="0.01"
                      placeholder="Amount"
                      value={addAmount}
                      onChange={(e) => setAddAmount(e.target.value)}
                      style={{ width: 80, padding: 4 }}
                    />
                    <button
                      onClick={() => handleAddCredits(c.id)}
                      disabled={adding}
                      style={{ fontSize: 12, padding: "4px 8px" }}
                    >
                      {adding ? "…" : "Add"}
                    </button>
                    <button
                      onClick={() => {
                        setAddCreditsCustomer(null);
                        setAddAmount("");
                        setAddError(null);
                      }}
                      style={{ fontSize: 12, padding: "4px 8px" }}
                    >
                      Cancel
                    </button>
                  </span>
                ) : (
                  <button
                    onClick={() => setAddCreditsCustomer(c.id)}
                    style={{ fontSize: 12, padding: "4px 8px" }}
                  >
                    Add credits
                  </button>
                )}
              </div>
              {addCreditsCustomer === c.id && addError && (
                <p style={{ color: "red", fontSize: 12, marginTop: 4 }}>{addError}</p>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
