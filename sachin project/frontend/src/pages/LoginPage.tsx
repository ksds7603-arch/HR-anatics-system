import React, { useState } from "react";
import { APP_TITLE } from "../components/Layout";
import { useAuth } from "../context/AuthContext";

const SAVED_EMAIL_KEY = "hr_analytics_saved_email";

export function LoginPage() {
  const { login, registerCompany } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState(() => localStorage.getItem(SAVED_EMAIL_KEY) || "");
  const [password, setPassword] = useState("");
  const [rememberEmail, setRememberEmail] = useState(true);
  const [companyName, setCompanyName] = useState("");
  const [industry, setIndustry] = useState("Manufacturing");
  const [adminName, setAdminName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const cleanEmail = email.trim().toLowerCase();
      if (mode === "login") await login(cleanEmail, password);
      else await registerCompany({ company_name: companyName, industry, admin_name: adminName, admin_email: cleanEmail, password });
      if (rememberEmail) localStorage.setItem(SAVED_EMAIL_KEY, cleanEmail);
      else localStorage.removeItem(SAVED_EMAIL_KEY);
    } catch (err: any) {
      setError(err.message || "Authentication failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", padding: 20, background: "linear-gradient(135deg, #0f172a 0%, #1e293b 100%)" }}>
      <div className="card" style={{ maxWidth: 440, width: "100%", padding: 28 }}>
        <div style={{ marginBottom: 18 }}>
          <span className="badge badge-info">Enterprise Workforce AI Platform</span>
          <h2 style={{ margin: "8px 0 4px", fontSize: 19 }}>{APP_TITLE}</h2>
          <p className="stat-label" style={{ margin: 0 }}>100% local database & file storage · Multi-tenant performance, Excel/CSV analysis, camera CV & diversity insights.</p>
          <p className="stat-label" style={{ margin: "4px 0 0" }}>Registered accounts stay saved permanently in the local database for re-login.</p>
        </div>

        <div className="flex-row" style={{ marginBottom: 16 }}>
          <button type="button" className={`btn btn-sm ${mode === "login" ? "" : "btn-secondary"}`} onClick={() => setMode("login")}>Sign In</button>
          <button type="button" className={`btn btn-sm ${mode === "register" ? "" : "btn-secondary"}`} onClick={() => setMode("register")}>Register Company</button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={submit} method="post" autoComplete="on" style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {mode === "register" && (
            <>
              <div className="field">
                <label htmlFor="companyName">Company Name</label>
                <input id="companyName" name="organization" className="input" required value={companyName} onChange={(e) => setCompanyName(e.target.value)} placeholder="Acme Industries Ltd." />
              </div>
              <div className="field">
                <label htmlFor="industry">Industry</label>
                <input id="industry" name="industry" className="input" required value={industry} onChange={(e) => setIndustry(e.target.value)} />
              </div>
              <div className="field">
                <label htmlFor="adminName">Administrator Full Name</label>
                <input id="adminName" name="name" autoComplete="name" className="input" required value={adminName} onChange={(e) => setAdminName(e.target.value)} placeholder="Jane Doe" />
              </div>
            </>
          )}
          <div className="field">
            <label htmlFor="loginEmail">Work Email</label>
            <input
              id="loginEmail"
              name="email"
              className="input"
              type="email"
              autoComplete={mode === "login" ? "username" : "email"}
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@company.com"
            />
          </div>
          <div className="field">
            <label htmlFor="loginPassword">Password (min 8 characters)</label>
            <input
              id="loginPassword"
              name="password"
              className="input"
              type="password"
              autoComplete={mode === "login" ? "current-password" : "new-password"}
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <label className="flex-row" style={{ fontSize: 13 }}>
            <input type="checkbox" checked={rememberEmail} onChange={(e) => setRememberEmail(e.target.checked)} />
            Remember email on this browser (use browser Save Password for auto-fill)
          </label>
          <button className="btn" type="submit" disabled={busy}>
            {busy ? "Please wait..." : mode === "login" ? "Sign In" : "Create Company Workspace"}
          </button>
        </form>
      </div>
    </div>
  );
}
