import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("/api");
  const { setApiKey: saveKey, setBaseUrl: saveBaseUrl } = useAuth();
  const navigate = useNavigate();

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!apiKey.trim()) return;
    saveKey(apiKey.trim());
    saveBaseUrl(baseUrl.trim() || "/api");
    navigate("/operator");
  }

  return (
    <div style={{ maxWidth: 400, margin: "4rem auto", padding: 24 }}>
      <h1>TokenToll</h1>
      <p style={{ color: "#666", marginBottom: 24 }}>
        Enter your API key to access the dashboard.
      </p>
      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: 16 }}>
          <label htmlFor="baseUrl" style={{ display: "block", marginBottom: 4 }}>
            API Base URL
          </label>
          <input
            id="baseUrl"
            type="text"
            value={baseUrl}
            onChange={(e) => setBaseUrl(e.target.value)}
            placeholder="/api"
            style={{ width: "100%", padding: 8 }}
          />
        </div>
        <div style={{ marginBottom: 16 }}>
          <label htmlFor="apiKey" style={{ display: "block", marginBottom: 4 }}>
            API Key
          </label>
          <input
            id="apiKey"
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder="Your API key"
            style={{ width: "100%", padding: 8 }}
          />
        </div>
        <button type="submit" style={{ padding: "8px 16px" }}>
          Sign In
        </button>
      </form>
    </div>
  );
}
