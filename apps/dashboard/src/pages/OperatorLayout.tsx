import { Outlet, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function OperatorLayout() {
  const { clearAuth } = useAuth();

  return (
    <div className="dashboard-layout">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="logo">&#128062;</span>
          <h2>TokenToll</h2>
        </div>
        <div className="sidebar-section">Operator</div>
        <nav>
          <NavLink to="/operator" end>
            <span className="nav-icon">&#127969;</span> Tenants
          </NavLink>
          <NavLink to="/operator/analytics">
            <span className="nav-icon">&#128200;</span> Analytics
          </NavLink>
          <NavLink to="/operator/plans">
            <span className="nav-icon">&#128179;</span> Plans
          </NavLink>
          <NavLink to="/operator/plans-config">
            <span className="nav-icon">&#9881;&#65039;</span> Plans Config
          </NavLink>
          <NavLink to="/operator/customers">
            <span className="nav-icon">&#128101;</span> Customers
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
