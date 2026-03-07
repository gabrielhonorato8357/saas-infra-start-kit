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

  if (loading) return <p>Loading tenants…</p>;
  if (error) return <p style={{ color: "red" }}>Error: {error}</p>;

  return (
    <div>
      <h1>Tenants</h1>
      {tenants.length === 0 ? (
        <p>No tenants. Create one via API first.</p>
      ) : (
        <ul style={{ listStyle: "none", padding: 0 }}>
          {tenants.map((t) => (
            <li
              key={t.id}
              style={{
                padding: 12,
                border: "1px solid #eee",
                marginBottom: 8,
                borderRadius: 4,
              }}
            >
              <strong>{t.name}</strong> ({t.slug}) — <code>{t.id}</code>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
