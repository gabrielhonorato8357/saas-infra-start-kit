import { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { listTenants } from "../api/client";

type Tenant = { id: string; name: string; slug: string };

export default function OperatorTenants() {
  const { apiKey, baseUrl } = useAuth();
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!apiKey) return;
    listTenants(baseUrl, apiKey)
      .then(setTenants)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl]);

  if (loading) return <p className="loading">Loading tenants...</p>;
  if (error) return <p className="error-text">Error: {error}</p>;

  return (
    <div>
      <div className="page-header">
        <h1>Tenants</h1>
        <p className="desc">Manage your multi-tenant organizations.</p>
      </div>
      {tenants.length === 0 ? (
        <div className="empty-state">No tenants. Create one via API first.</div>
      ) : (
        <div>
          {tenants.map((t) => (
            <div key={t.id} className="list-item">
              <strong>{t.name}</strong>{" "}
              <span className="badge badge-blue">{t.slug}</span>
              <div style={{ marginTop: 6 }}>
                <code>{t.id}</code>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
