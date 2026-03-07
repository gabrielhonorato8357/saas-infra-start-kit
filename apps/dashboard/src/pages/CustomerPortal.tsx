import { useState } from "react";
import { Outlet, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function CustomerPortal() {
  const { clearAuth } = useAuth();
  const [tenantId, setTenantId] = useState("");
  const [customerId, setCustomerId] = useState("");

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside
        style={{
          width: 200,
          borderRight: "1px solid #ddd",
          padding: 16,
          display: "flex",
          flexDirection: "column",
          gap: 8,
        }}
      >
        <h2 style={{ margin: 0 }}>Customer Portal</h2>
        <div style={{ marginBottom: 8 }}>
          <input
            placeholder="Tenant ID"
            value={tenantId}
            onChange={(e) => setTenantId(e.target.value)}
            style={{ width: "100%", padding: 6, marginBottom: 4 }}
          />
          <input
            placeholder="Customer ID"
            value={customerId}
            onChange={(e) => setCustomerId(e.target.value)}
            style={{ width: "100%", padding: 6 }}
          />
        </div>
        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <Link to={`/customer/usage?tenant=${tenantId}&customer=${customerId}`}>
            Usage
          </Link>
          <Link to={`/customer/invoices?tenant=${tenantId}&customer=${customerId}`}>
            Invoices
          </Link>
          <Link to={`/customer/credits?tenant=${tenantId}&customer=${customerId}`}>
            Credits
          </Link>
        </nav>
        <button onClick={clearAuth} style={{ marginTop: "auto", padding: 8 }}>
          Sign Out
        </button>
      </aside>
      <main style={{ flex: 1, padding: 24 }}>
        <Outlet />
      </main>
    </div>
  );
}
