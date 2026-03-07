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

  if (loading && !analytics) return <p className="loading">Loading analytics...</p>;
  if (error) return <p className="error-text">Error: {error}</p>;

  return (
    <div>
      <div className="page-header">
        <h1>Analytics</h1>
        <p className="desc">Overview of tenants, customers, usage, and invoices.</p>
      </div>

      <div className="stat-grid">
        <StatCard label="Tenants" value={analytics?.tenants ?? 0} />
        <StatCard label="Customers" value={analytics?.customers ?? 0} />
        <StatCard label="Usage events (24h)" value={analytics?.usage_events_24h ?? 0} />
        <StatCard label="Invoices total" value={analytics?.invoices_total ?? 0} />
        <StatCard label="Invoices synced" value={analytics?.invoices_synced ?? 0} />
        <StatCard label="Invoices failed" value={analytics?.invoices_failed ?? 0} color="red" />
      </div>

      <div className="card" style={{ maxWidth: 400 }}>
        <h3>Config</h3>
        <p className="desc">
          Reload plans and meters from YAML without restarting the API.
        </p>
        <button onClick={handleReloadConfig} disabled={reloading}>
          {reloading ? "Reloading..." : "Reload Config"}
        </button>
        {reloadMessage && (
          <p style={{ marginTop: 8, fontSize: 14, color: reloadMessage.startsWith("Error") ? "var(--red)" : "var(--green)" }}>
            {reloadMessage}
          </p>
        )}
      </div>
    </div>
  );
}

function StatCard({ label, value, color }: { label: string; value: number; color?: string }) {
  return (
    <div className="stat-card">
      <div className="stat-value" style={color === "red" ? { color: "var(--red)" } : undefined}>
        {value}
      </div>
      <div className="stat-label">{label}</div>
    </div>
  );
}
