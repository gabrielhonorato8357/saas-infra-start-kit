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
    return <p>Enter tenant and customer ID in the sidebar.</p>;
  }
  if (loading) return <p>Loading…</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;

  return (
    <div>
      <h1>Credits</h1>
      <div
        style={{
          fontSize: 32,
          fontWeight: "bold",
          padding: 24,
          border: "2px solid #333",
          borderRadius: 8,
          display: "inline-block",
        }}
      >
        ${creditBalance != null ? creditBalance.toFixed(2) : "0.00"}
      </div>
      <p style={{ marginTop: 8, color: "#666" }}>
        Prepaid credits are applied before charging your payment method.
      </p>

      <div style={{ marginTop: 24, padding: 16, border: "1px solid #ddd", borderRadius: 8, maxWidth: 400 }}>
        <h3 style={{ marginTop: 0 }}>Add Credits (operator)</h3>
        <p style={{ fontSize: 14, color: "#666", marginBottom: 12 }}>
          Add prepaid credits to this customer&apos;s wallet. Operator API key required.
        </p>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <input
            type="number"
            step="0.01"
            min="0.01"
            placeholder="Amount"
            value={addAmount}
            onChange={(e) => setAddAmount(e.target.value)}
            style={{ padding: 8, width: 120 }}
          />
          <button onClick={handleAddCredits} disabled={adding}>
            {adding ? "Adding…" : "Add Credits"}
          </button>
        </div>
        {addError && <p style={{ color: "red", fontSize: 14, marginTop: 8 }}>{addError}</p>}
      </div>
    </div>
  );
}
