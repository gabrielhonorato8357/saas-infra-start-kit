import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { getAnalytics, reloadConfig } from "../api/client";

type Analytics = {
  tenants: number;
  customers: number;
  invoices_total: number;
  invoices_synced: number;
  invoices_failed: number;
  usage_events_24h: number;
};

export default function OperatorAnalytics() {
  const { apiKey, baseUrl } = useAuth();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloading, setReloading] = useState(false);
  const [reloadMessage, setReloadMessage] = useState<string | null>(null);

  const fetchAnalytics = useCallback(() => {
    if (!apiKey) return;
    setLoading(true);
    setError(null);
    getAnalytics(baseUrl, apiKey)
      .then(setAnalytics)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl]);

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  const handleReloadConfig = async () => {
    if (!apiKey) return;
    setReloading(true);
    setReloadMessage(null);
    try {
      const res = await reloadConfig(baseUrl, apiKey);
      setReloadMessage(
        `Config reloaded: ${res.plans_synced} plans, ${res.meters_synced} meters synced.`
      );
      fetchAnalytics();
    } catch (e) {
      setReloadMessage(`Error: ${e}`);
    } finally {
      setReloading(false);
    }
  };

  if (loading && !analytics) return <p>Loading analytics…</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;

  return (
    <div>
      <h1>Analytics</h1>
      <p style={{ color: "#666", marginBottom: 24 }}>
        Overview of tenants, customers, usage, and invoices.
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
          gap: 16,
          marginBottom: 32,
        }}
      >
        <StatCard label="Tenants" value={analytics?.tenants ?? 0} />
        <StatCard label="Customers" value={analytics?.customers ?? 0} />
        <StatCard label="Usage events (24h)" value={analytics?.usage_events_24h ?? 0} />
        <StatCard label="Invoices total" value={analytics?.invoices_total ?? 0} />
        <StatCard label="Invoices synced" value={analytics?.invoices_synced ?? 0} />
        <StatCard label="Invoices failed" value={analytics?.invoices_failed ?? 0} />
      </div>

      <div style={{ padding: 16, border: "1px solid #ddd", borderRadius: 8, maxWidth: 400 }}>
        <h3 style={{ marginTop: 0 }}>Config</h3>
        <p style={{ fontSize: 14, color: "#666", marginBottom: 12 }}>
          Reload plans and meters from YAML without restarting the API.
        </p>
        <button onClick={handleReloadConfig} disabled={reloading}>
          {reloading ? "Reloading…" : "Reload Config"}
        </button>
        {reloadMessage && (
          <p style={{ marginTop: 8, fontSize: 14 }}>{reloadMessage}</p>
        )}
      </div>
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div
      style={{
        padding: 20,
        border: "1px solid #eee",
        borderRadius: 8,
        backgroundColor: "#fafafa",
      }}
    >
      <div style={{ fontSize: 28, fontWeight: "bold" }}>{value}</div>
      <div style={{ fontSize: 14, color: "#666" }}>{label}</div>
    </div>
  );
}
