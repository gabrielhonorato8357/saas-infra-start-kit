import { useState } from "react";
import { Outlet, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function CustomerPortal() {
  const { clearAuth } = useAuth();
  const [tenantId, setTenantId] = useState("");
  const [customerId, setCustomerId] = useState("");

  return (
    <div className="dashboard-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="logo">&#128062;</span>
          <h2>TokenToll</h2>
        </div>
        <div className="sidebar-section">Customer Portal</div>
        <div style={{ padding: "0 12px", marginBottom: 12 }}>
          <div style={{ marginBottom: 8 }}>
            <label>Tenant ID</label>
            <input
              placeholder="Enter tenant ID"
              value={tenantId}
              onChange={(e) => setTenantId(e.target.value)}
            />
          </div>
          <div>
            <label>Customer ID</label>
            <input
              placeholder="Enter customer ID"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
            />
          </div>
        </div>
        <nav>
          <NavLink to={`/customer/usage?tenant=${tenantId}&customer=${customerId}`}>
            <span className="nav-icon">&#128200;</span> Usage
          </NavLink>
          <NavLink to={`/customer/invoices?tenant=${tenantId}&customer=${customerId}`}>
            <span className="nav-icon">&#128196;</span> Invoices
          </NavLink>
          <NavLink to={`/customer/credits?tenant=${tenantId}&customer=${customerId}`}>
            <span className="nav-icon">&#128176;</span> Credits
          </NavLink>
        </nav>
        <div className="sidebar-footer">
          <button className="btn-secondary" onClick={clearAuth} style={{ width: "100%" }}>
            Sign Out
          </button>
        </div>
      </aside>
      <main className="main-content fade-in">
        <Outlet />
      </main>
    </div>
  );
}
