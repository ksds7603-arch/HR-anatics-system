import React, { useEffect, useState } from "react";
import { apiRequest, getActiveCompanyId, setActiveCompanyId } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function CompaniesPage() {
  const { user } = useAuth();
  const [companies, setCompanies] = useState<any[]>([]);
  const [current, setCurrent] = useState<any>(null);
  const [sub, setSub] = useState<any>(null);
  const [branches, setBranches] = useState<any[]>([]);
  const [branchForm, setBranchForm] = useState({ name: "", location: "", timezone: "UTC" });
  const [msg, setMsg] = useState("");

  const load = async () => {
    const list = await apiRequest<any[]>("/api/companies");
    setCompanies(list);
    if (!getActiveCompanyId() && list.length) setActiveCompanyId(list[0].id);
    if (getActiveCompanyId() || user?.company_id) {
      const [c, s, b] = await Promise.all([
        apiRequest("/api/companies/current"),
        apiRequest("/api/companies/subscription"),
        apiRequest("/api/companies/branches"),
      ]);
      setCurrent(c);
      setSub(s);
      setBranches(b);
    }
  };

  useEffect(() => {
    load().catch((e) => setMsg(e.message));
  }, []);

  const addBranch = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/companies/branches", { method: "POST", body: JSON.stringify(branchForm) });
    setBranchForm({ name: "", location: "", timezone: "UTC" });
    load();
  };

  const switchTenant = (id: number) => {
    setActiveCompanyId(id);
    load();
    setMsg(`Switched active tenant workspace to company #${id}`);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Companies & Branches</h2>
      {msg && <div className="alert alert-info">{msg}</div>}

      <div className="grid grid-2">
        {current && (
          <div className="card">
            <div className="card-title">Active Company Profile</div>
            <p><strong>Name:</strong> {current.name} ({current.slug})</p>
            <p><strong>Industry:</strong> {current.industry}</p>
            {sub && (
              <p><strong>Subscription:</strong> <span className="badge badge-success">{sub.plan_name}</span> · Max {sub.max_employees} employees · {sub.max_cameras} cameras</p>
            )}
          </div>
        )}

        <div className="card">
          <div className="card-title">Add Branch</div>
          <form onSubmit={addBranch} className="form-grid">
            <div className="field"><label>Branch Name</label><input className="input" required value={branchForm.name} onChange={(e) => setBranchForm({ ...branchForm, name: e.target.value })} /></div>
            <div className="field"><label>Location</label><input className="input" value={branchForm.location} onChange={(e) => setBranchForm({ ...branchForm, location: e.target.value })} /></div>
            <div className="field"><label>Timezone</label><input className="input" value={branchForm.timezone} onChange={(e) => setBranchForm({ ...branchForm, timezone: e.target.value })} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Create Branch</button></div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Branches ({branches.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Name</th><th>Location</th><th>Timezone</th></tr></thead>
            <tbody>
              {branches.map((b) => <tr key={b.id}><td>{b.id}</td><td>{b.name}</td><td>{b.location}</td><td>{b.timezone}</td></tr>)}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Registered Companies ({companies.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Company</th><th>Industry</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {companies.map((c) => (
                <tr key={c.id}>
                  <td>{c.id}</td><td>{c.name}</td><td>{c.industry}</td>
                  <td><span className="badge badge-success">{c.is_active ? "Active" : "Inactive"}</span></td>
                  <td>{user?.role === "super_admin" && <button className="btn btn-sm btn-secondary" onClick={() => switchTenant(c.id)}>Select Tenant</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
