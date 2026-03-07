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
    <div className="login-page">
      <div className="login-card">
        <div className="brand">
          <div className="logo">&#128062;</div>
          <h1>TokenToll</h1>
          <p>Enter your API key to access the dashboard.</p>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="baseUrl">API Base URL</label>
            <input
              id="baseUrl"
              type="text"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              placeholder="/api"
            />
          </div>
          <div className="form-group">
            <label htmlFor="apiKey">API Key</label>
            <input
              id="apiKey"
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="tt_your_api_key"
            />
          </div>
          <button type="submit" style={{ width: "100%", marginTop: 8 }}>
            Sign In
          </button>
        </form>
      </div>
    </div>
  );
}
