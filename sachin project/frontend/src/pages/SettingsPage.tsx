import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function SettingsPage() {
  const { user } = useAuth();
  const [users, setUsers] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [minDays, setMinDays] = useState("5");
  const [minGroup, setMinGroup] = useState("5");
  const [userForm, setUserForm] = useState({ full_name: "", email: "", password: "", role: "employee" });
  const [pwForm, setPwForm] = useState({ current: "", next: "" });
  const [msg, setMsg] = useState("");

  const isAdmin = user && ["super_admin", "company_admin"].includes(user.role);

  const load = async () => {
    const [comp, u] = await Promise.all([apiRequest("/api/companies/current"), apiRequest("/api/auth/users")]);
    setUsers(u);
    if (comp.settings_json?.min_evaluation_days) setMinDays(String(comp.settings_json.min_evaluation_days));
    if (comp.settings_json?.diversity_min_group_size) setMinGroup(String(comp.settings_json.diversity_min_group_size));
    if (isAdmin) setLogs(await apiRequest("/api/auth/audit-logs"));
  };

  useEffect(() => { load(); }, []);

  const saveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/companies/current", {
      method: "PATCH",
      body: JSON.stringify({
        settings_json: {
          min_evaluation_days: Number(minDays) || 5,
          diversity_min_group_size: Number(minGroup) || 5,
        },
      }),
    });
    setMsg("Governance & privacy thresholds saved.");
  };

  const addUser = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/auth/users", { method: "POST", body: JSON.stringify(userForm) });
    setUserForm({ full_name: "", email: "", password: "", role: "employee" });
    setMsg("User created with role-based access control.");
    load();
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest(
        `/api/auth/change-password?current_password=${encodeURIComponent(pwForm.current)}&new_password=${encodeURIComponent(pwForm.next)}`,
        { method: "POST" },
      );
      setPwForm({ current: "", next: "" });
      setMsg("Password updated and saved in local database.");
    } catch (err: any) {
      setMsg(err.message);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Platform Settings, RBAC & Audit Logs</h2>
      {msg && <div className="alert alert-info">{msg}</div>}

      <div className="grid grid-2">
        {isAdmin && (
          <div className="card">
            <div className="card-title">Analytics & Privacy Thresholds</div>
            <form onSubmit={saveThresholds} className="form-grid">
              <div className="field"><label>Minimum Evaluation Days</label><input className="input" type="number" min={3} value={minDays} onChange={(e) => setMinDays(e.target.value)} /></div>
              <div className="field"><label>Diversity Privacy Min Group Size</label><input className="input" type="number" min={3} value={minGroup} onChange={(e) => setMinGroup(e.target.value)} /></div>
              <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Save Settings</button></div>
            </form>
          </div>
        )}

        <div className="card">
          <div className="card-title">Create Team User (RBAC)</div>
          <form onSubmit={addUser} className="form-grid">
            <div className="field"><label>Full Name</label><input className="input" required value={userForm.full_name} onChange={(e) => setUserForm({ ...userForm, full_name: e.target.value })} /></div>
            <div className="field"><label>Email</label><input className="input" type="email" required value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} /></div>
            <div className="field"><label>Password (min 8)</label><input className="input" type="password" minLength={8} required value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} /></div>
            <div className="field">
              <label>Role</label>
              <select className="select" value={userForm.role} onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}>
                <option value="employee">Employee</option>
                <option value="project_manager">Project Manager</option>
                <option value="hr_manager">HR Manager</option>
                <option value="company_admin">Company Admin</option>
              </select>
            </div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Create User</button></div>
          </form>
        </div>
        <div className="card">
          <div className="card-title">Update Your Password</div>
          <form onSubmit={changePassword} className="form-grid">
            <div className="field"><label>Current Password</label><input className="input" type="password" required value={pwForm.current} onChange={(e) => setPwForm({ ...pwForm, current: e.target.value })} /></div>
            <div className="field"><label>New Password (min 8)</label><input className="input" type="password" minLength={8} required value={pwForm.next} onChange={(e) => setPwForm({ ...pwForm, next: e.target.value })} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Update Password</button></div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Company Users ({users.length})</div>
        <table>
          <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Status</th></tr></thead>
          <tbody>
            {users.map((u) => <tr key={u.id}><td>{u.id}</td><td>{u.full_name}</td><td>{u.email}</td><td><span className="badge badge-info">{u.role}</span></td><td>{u.is_active ? "Active" : "Disabled"}</td></tr>)}
          </tbody>
        </table>
      </div>

      {isAdmin && (
        <div className="card">
          <div className="card-title">Recent Security Audit Logs ({logs.length})</div>
          <table>
            <thead><tr><th>Timestamp</th><th>User ID</th><th>Action</th><th>Resource</th><th>Details</th></tr></thead>
            <tbody>
              {logs.slice(0, 25).map((l) => (
                <tr key={l.id}><td>{l.created_at}</td><td>{l.user_id}</td><td>{l.action}</td><td>{l.resource_type}#{l.resource_id}</td><td>{JSON.stringify(l.details)}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
