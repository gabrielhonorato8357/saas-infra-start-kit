import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { addCredits, getBalance } from "../api/client";

export default function CustomerCredits() {
  const { apiKey, baseUrl } = useAuth();
  const [searchParams] = useSearchParams();
  const tenantId = searchParams.get("tenant") ?? "";
  const customerId = searchParams.get("customer") ?? "";
  const [creditBalance, setCreditBalance] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [addAmount, setAddAmount] = useState("");
  const [adding, setAdding] = useState(false);
  const [addError, setAddError] = useState<string | null>(null);

  const refreshBalance = useCallback(() => {
    if (!apiKey || !tenantId || !customerId) return;
    setLoading(true);
    setError(null);
    getBalance(baseUrl, apiKey, tenantId, customerId)
      .then((b) => setCreditBalance(b.credit_balance))
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl, tenantId, customerId]);

  useEffect(() => {
    if (!apiKey || !tenantId || !customerId) {
      setCreditBalance(null);
      setLoading(false);
      return;
    }
    refreshBalance();
  }, [refreshBalance, apiKey, tenantId, customerId]);

  const handleAddCredits = async () => {
    const amount = parseFloat(addAmount);
    if (!apiKey || !tenantId || !customerId || isNaN(amount) || amount <= 0) {
      setAddError("Enter a valid positive amount.");
      return;
    }
    setAdding(true);
    setAddError(null);
    try {
      const res = await addCredits(baseUrl, apiKey, tenantId, customerId, amount);
      setCreditBalance(res.credit_balance);
      setAddAmount("");
    } catch (e) {
      setAddError(String(e));
    } finally {
      setAdding(false);
    }
  };

  if (!tenantId || !customerId) {
    return <div className="empty-state">Enter tenant and customer ID in the sidebar.</div>;
  }
  if (loading) return <p className="loading">Loading...</p>;
  if (error) return <p className="error-text">Error: {error}</p>;

  return (
    <div>
      <div className="page-header">
        <h1>Credits</h1>
        <p className="desc">Prepaid credits are applied before charging your payment method.</p>
      </div>

      <div className="stat-card" style={{ display: "inline-block", marginBottom: 24 }}>
        <div className="stat-value" style={{ fontSize: 36, color: "var(--green)" }}>
          ${creditBalance != null ? creditBalance.toFixed(2) : "0.00"}
        </div>
        <div className="stat-label">Credit Balance</div>
      </div>

      <div className="card" style={{ maxWidth: 400 }}>
        <h3>Add Credits (operator)</h3>
        <p className="desc">
          Add prepaid credits to this customer&apos;s wallet. Operator API key required.
        </p>
        <div className="flex items-center gap-2" style={{ flexWrap: "wrap" }}>
          <input
            type="number"
            step="0.01"
            min="0.01"
            placeholder="Amount"
            value={addAmount}
            onChange={(e) => setAddAmount(e.target.value)}
            style={{ width: 140 }}
          />
          <button onClick={handleAddCredits} disabled={adding}>
            {adding ? "Adding..." : "Add Credits"}
          </button>
        </div>
        {addError && <p className="error-text mt-2" style={{ fontSize: 14 }}>{addError}</p>}
      </div>
    </div>
  );
}
