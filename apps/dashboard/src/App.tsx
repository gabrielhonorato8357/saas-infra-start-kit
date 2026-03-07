import { Navigate, Route, Routes } from "react-router-dom";
import "./App.css";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Login from "./pages/Login";
import OperatorLayout from "./pages/OperatorLayout";
import OperatorTenants from "./pages/OperatorTenants";
import OperatorPlans from "./pages/OperatorPlans";
import PlansConfig from "./pages/PlansConfig";
import OperatorAnalytics from "./pages/OperatorAnalytics";
import OperatorCustomers from "./pages/OperatorCustomers";
import CustomerPortal from "./pages/CustomerPortal";
import CustomerUsage from "./pages/CustomerUsage";
import CustomerInvoices from "./pages/CustomerInvoices";
import CustomerCredits from "./pages/CustomerCredits";

function RequireAuth({ children }: { children: React.ReactNode }) {
  const { authenticated } = useAuth();
  if (!authenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/operator"
        element={
          <RequireAuth>
            <OperatorLayout />
          </RequireAuth>
        }
      >
        <Route index element={<OperatorTenants />} />
        <Route path="analytics" element={<OperatorAnalytics />} />
        <Route path="plans" element={<OperatorPlans />} />
        <Route path="plans-config" element={<PlansConfig />} />
        <Route path="customers" element={<OperatorCustomers />} />
      </Route>
      <Route
        path="/customer"
        element={
          <RequireAuth>
            <CustomerPortal />
          </RequireAuth>
        }
      >
        <Route path="usage" element={<CustomerUsage />} />
        <Route path="invoices" element={<CustomerInvoices />} />
        <Route path="credits" element={<CustomerCredits />} />
      </Route>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}
