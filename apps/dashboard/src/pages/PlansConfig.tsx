import { useCallback, useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import {
  listConfigPlans,
  getConfigPlan,
  saveConfigPlan,
  deleteConfigPlan,
  type PlanConfigBody,
} from "../api/client";

const PRICING_MODELS = [
  "per_unit",
  "tiered",
  "volume",
  "flat",
  "prepaid",
] as const;

function tryParseJson<T>(str: string, fallback: T): T {
  if (!str.trim()) return fallback;
  try {
    return JSON.parse(str) as T;
  } catch {
    return fallback;
  }
}

export default function PlansConfig() {
  const { apiKey, baseUrl } = useAuth();
  const [plans, setPlans] = useState<{ id: string; name: string }[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [name, setName] = useState("");
  const [pricingModel, setPricingModel] = useState<string>("per_unit");
  const [provider, setProvider] = useState("");
  const [metersJson, setMetersJson] = useState("{}");
  const [entitlementsJson, setEntitlementsJson] = useState("{}");
  const [freeTierJson, setFreeTierJson] = useState("");

  const loadPlans = useCallback(() => {
    if (!apiKey) return;
    listConfigPlans(baseUrl, apiKey)
      .then(setPlans)
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, [apiKey, baseUrl]);

  useEffect(() => {
    loadPlans();
  }, [loadPlans]);

  useEffect(() => {
    if (!apiKey || !selectedId) {
      setName("");
      setPricingModel("per_unit");
      setProvider("");
      setMetersJson("{}");
      setEntitlementsJson("{}");
      setFreeTierJson("");
      return;
    }
    getConfigPlan(baseUrl, apiKey, selectedId)
      .then((p) => {
        setName(p.name);
        setPricingModel(p.pricing_model);
        setProvider(p.provider ?? "");
        setMetersJson(
          JSON.stringify(p.meters ?? {}, null, 2)
        );
        setEntitlementsJson(
          JSON.stringify(p.entitlements ?? {}, null, 2)
        );
        setFreeTierJson(
          p.free_tier ? JSON.stringify(p.free_tier, null, 2) : ""
        );
      })
      .catch((e) => setError(String(e)));
  }, [apiKey, baseUrl, selectedId]);

  const handleSave = async () => {
    if (!apiKey || !selectedId) return;
    setSaving(true);
    setError(null);
    const body: PlanConfigBody = {
      name: name || selectedId,
      pricing_model: pricingModel,
      meters: tryParseJson(metersJson, {}),
      entitlements: tryParseJson(entitlementsJson, {}),
    };
    if (provider.trim()) body.provider = provider.trim();
    if (freeTierJson.trim()) {
      body.free_tier = tryParseJson<Record<string, number>>(freeTierJson, {});
    }
    try {
      await saveConfigPlan(baseUrl, apiKey, selectedId, body);
      loadPlans();
    } catch (e) {
      setError(String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async () => {
    if (!apiKey || !selectedId || !confirm(`Delete plan "${selectedId}"?`)) return;
    setSaving(true);
    setError(null);
    try {
      await deleteConfigPlan(baseUrl, apiKey, selectedId);
      setSelectedId(null);
      loadPlans();
    } catch (e) {
      setError(String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleCreate = () => {
    const id = window.prompt("Plan ID (filename, e.g. my-plan):");
    if (id && /^[a-z0-9_-]+$/.test(id)) {
      setSelectedId(id);
      setName(id);
      setPricingModel("per_unit");
      setProvider("");
      setMetersJson('{\n  "token_count": {\n    "rate": 0.0001,\n    "unit": "tokens"\n  }\n}');
      setEntitlementsJson('{\n  "token_count": {\n    "hard_limit": 1000000,\n    "soft_limit": 800000\n  }\n}');
      setFreeTierJson("");
    } else if (id) {
      setError("Plan ID must be lowercase alphanumeric, underscore, or hyphen only.");
    }
  };

  if (loading) return <p>Loading plans…</p>;

  return (
    <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
      <aside style={{ minWidth: 180 }}>
        <h2>Plan Configs</h2>
        <p style={{ fontSize: 14, color: "#888" }}>
          Edit YAML plan definitions. Changes are persisted to config and synced to all tenants.
        </p>
        <button
          onClick={handleCreate}
          style={{ marginBottom: 12, width: "100%" }}
        >
          + New Plan
        </button>
        <ul style={{ listStyle: "none", padding: 0 }}>
          {plans.map((p) => (
            <li
              key={p.id}
              style={{
                padding: 8,
                cursor: "pointer",
                background: selectedId === p.id ? "#333" : "transparent",
                borderRadius: 4,
                marginBottom: 4,
              }}
              onClick={() => setSelectedId(p.id)}
            >
              <strong>{p.name}</strong>
              <br />
              <code style={{ fontSize: 12 }}>{p.id}.yaml</code>
            </li>
          ))}
        </ul>
      </aside>

      <main style={{ flex: 1, minWidth: 360 }}>
        {error && (
          <p style={{ color: "#f66", marginBottom: 16 }}>Error: {error}</p>
        )}
        {selectedId ? (
          <div>
            <h1>Edit {selectedId}</h1>
            <div style={{ display: "flex", flexDirection: "column", gap: 12, maxWidth: 560 }}>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Name</span>
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  style={{ width: "100%", padding: 8 }}
                  placeholder="Plan display name"
                />
              </label>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Pricing model</span>
                <select
                  value={pricingModel}
                  onChange={(e) => setPricingModel(e.target.value)}
                  style={{ width: "100%", padding: 8 }}
                >
                  {PRICING_MODELS.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Provider (optional)</span>
                <input
                  value={provider}
                  onChange={(e) => setProvider(e.target.value)}
                  style={{ width: "100%", padding: 8 }}
                  placeholder="e.g. openai"
                />
              </label>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Meters (JSON)</span>
                <textarea
                  value={metersJson}
                  onChange={(e) => setMetersJson(e.target.value)}
                  rows={8}
                  style={{ width: "100%", fontFamily: "monospace", fontSize: 13 }}
                  placeholder='{"token_count": {"rate": 0.0001, "unit": "tokens"}}'
                />
              </label>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Entitlements (JSON)</span>
                <textarea
                  value={entitlementsJson}
                  onChange={(e) => setEntitlementsJson(e.target.value)}
                  rows={6}
                  style={{ width: "100%", fontFamily: "monospace", fontSize: 13 }}
                  placeholder='{"token_count": {"hard_limit": 1000000, "soft_limit": 800000}}'
                />
              </label>
              <label>
                <span style={{ display: "block", marginBottom: 4 }}>Free tier (JSON, optional)</span>
                <textarea
                  value={freeTierJson}
                  onChange={(e) => setFreeTierJson(e.target.value)}
                  rows={4}
                  style={{ width: "100%", fontFamily: "monospace", fontSize: 13 }}
                  placeholder='{"token_count": 10000}'
                />
              </label>
              <div style={{ display: "flex", gap: 8, marginTop: 8 }}>
                <button onClick={handleSave} disabled={saving}>
                  {saving ? "Saving…" : "Save"}
                </button>
                <button
                  onClick={handleDelete}
                  disabled={saving}
                  style={{ background: "#622", color: "#fcc" }}
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        ) : (
          <p>Select a plan or create a new one.</p>
        )}
      </main>
    </div>
  );
}
