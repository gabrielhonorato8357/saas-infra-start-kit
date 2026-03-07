import { Outlet, Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function OperatorLayout() {
  const { clearAuth } = useAuth();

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
        <h2 style={{ margin: 0 }}>Operator</h2>
        <nav style={{ display: "flex", flexDirection: "column", gap: 4 }}>
          <Link to="/operator">Tenants</Link>
          <Link to="/operator/analytics">Analytics</Link>
          <Link to="/operator/plans">Plans</Link>
          <Link to="/operator/plans-config">Plans Config</Link>
          <Link to="/operator/customers">Customers</Link>
        </nav>
        <button
          onClick={clearAuth}
          style={{ marginTop: "auto", padding: 8 }}
        >
          Sign Out
        </button>
      </aside>
      <main style={{ flex: 1, padding: 24 }}>
        <Outlet />
      </main>
    </div>
  );
}
