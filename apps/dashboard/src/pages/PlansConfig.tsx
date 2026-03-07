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
        setMetersJson(JSON.stringify(p.meters ?? {}, null, 2));
        setEntitlementsJson(JSON.stringify(p.entitlements ?? {}, null, 2));
        setFreeTierJson(p.free_tier ? JSON.stringify(p.free_tier, null, 2) : "");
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

  if (loading) return <p className="loading">Loading plans...</p>;

  return (
    <div>
      <div className="page-header">
        <h1>Plans Config</h1>
        <p className="desc">Edit YAML plan definitions. Changes are persisted to config and synced to all tenants.</p>
      </div>

      {error && <p className="error-text mb-4">Error: {error}</p>}

      <div className="config-layout">
        <div className="config-sidebar">
          <button onClick={handleCreate} style={{ width: "100%", marginBottom: 12 }}>
            + New Plan
          </button>
          {plans.map((p) => (
            <div
              key={p.id}
              className={`plan-list-item ${selectedId === p.id ? "selected" : ""}`}
              onClick={() => setSelectedId(p.id)}
            >
              <strong>{p.name}</strong>
              <div className="plan-file">{p.id}.yaml</div>
            </div>
          ))}
        </div>

        <div className="config-main">
          {selectedId ? (
            <div className="card fade-in">
              <h2>Edit {selectedId}</h2>
              <div className="flex flex-col gap-3" style={{ marginTop: 16 }}>
                <div>
                  <label>Name</label>
                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Plan display name"
                  />
                </div>
                <div>
                  <label>Pricing model</label>
                  <select
                    value={pricingModel}
                    onChange={(e) => setPricingModel(e.target.value)}
                  >
                    {PRICING_MODELS.map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label>Provider (optional)</label>
                  <input
                    value={provider}
                    onChange={(e) => setProvider(e.target.value)}
                    placeholder="e.g. openai"
                  />
                </div>
                <div>
                  <label>Meters (JSON)</label>
                  <textarea
                    value={metersJson}
                    onChange={(e) => setMetersJson(e.target.value)}
                    rows={8}
                    placeholder='{"token_count": {"rate": 0.0001, "unit": "tokens"}}'
                  />
                </div>
                <div>
                  <label>Entitlements (JSON)</label>
                  <textarea
                    value={entitlementsJson}
                    onChange={(e) => setEntitlementsJson(e.target.value)}
                    rows={6}
                    placeholder='{"token_count": {"hard_limit": 1000000, "soft_limit": 800000}}'
                  />
                </div>
                <div>
                  <label>Free tier (JSON, optional)</label>
                  <textarea
                    value={freeTierJson}
                    onChange={(e) => setFreeTierJson(e.target.value)}
                    rows={4}
                    placeholder='{"token_count": 10000}'
                  />
                </div>
                <div className="flex gap-2 mt-2">
                  <button onClick={handleSave} disabled={saving}>
                    {saving ? "Saving..." : "Save"}
                  </button>
                  <button
                    className="btn-danger"
                    onClick={handleDelete}
                    disabled={saving}
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="empty-state">Select a plan or create a new one.</div>
          )}
        </div>
      </div>
    </div>
  );
}
