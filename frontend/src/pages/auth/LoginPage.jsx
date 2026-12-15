import React, { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Enter both your email and password.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login(email.trim(), password);
      const intended = location.state?.from;
      if (intended) navigate(intended, { replace: true });
      else navigate(user.role === "Administrator" ? "/admin" : "/manager", { replace: true });
    } catch (loginError) {
      setError(loginError.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="login-shell">
      <section className="login-visual" aria-label="Application introduction">
        <div className="brand-mark">SR</div>
        <div>
          <p className="eyebrow">Automotive Supply Chain</p>
          <h1>Supplier Risk Assessment<br />and Management System</h1>
          <p className="visual-copy">One secure place to assess compliance, monitor risk, and accelerate procurement decisions.</p>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <div className="mobile-brand"><div className="brand-mark small">SR</div></div>
          <p className="eyebrow dark">Secure sign in</p>
          <h2>Welcome Back</h2>
          <p className="subtitle">Sign in to manage supplier risk and compliance.</p>

          <form onSubmit={handleSubmit} noValidate>
            {error && <div className="error-banner" role="alert">{error}</div>}
            <label htmlFor="email">Email address</label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="name@company.com"
              autoComplete="email"
            />

            <label htmlFor="password">Password</label>
            <div className="password-field">
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="Enter your password"
                autoComplete="current-password"
              />
              <button type="button" onClick={() => setShowPassword((visible) => !visible)}>
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>

            <button className="sign-in" type="submit" disabled={submitting}>
              {submitting ? <><span className="spinner" /> Signing in...</> : "Sign In"}
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
