import React from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import { ProtectedRoute } from "./auth/ProtectedRoute";
import LoginPage from "./pages/auth/LoginPage";
import AccessDenied from "./pages/auth/AccessDenied";

function RoleHome({ role }) {
  const { logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  return (
    <main className="role-page">
      <section className="role-card">
        <p className="eyebrow dark">{role} workspace</p>
        <h1>{role === "Administrator" ? "Administration" : "Procurement Management"}</h1>
        <p>Your secure session is active.</p>
        <button className="sign-in logout-button" onClick={handleLogout}>Log out</button>
      </section>
    </main>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/access-denied" element={<AccessDenied />} />
      <Route element={<ProtectedRoute roles={["Administrator"]} />}>
        <Route path="/admin" element={<RoleHome role="Administrator" />} />
      </Route>
      <Route element={<ProtectedRoute roles={["Procurement Manager"]} />}>
        <Route path="/manager" element={<RoleHome role="Procurement Manager" />} />
      </Route>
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
