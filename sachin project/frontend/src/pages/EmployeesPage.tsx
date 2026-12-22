import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { Modal } from "../components/UiPrimitives";
import { useAuth } from "../context/AuthContext";

export function EmployeesPage() {
  const { user } = useAuth();
  const [employees, setEmployees] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [profile, setProfile] = useState<any>(null);
  const [error, setError] = useState("");
  const [form, setForm] = useState({
    employee_code: "",
    full_name: "",
    email: "",
    department_id: "",
    designation: "Associate",
    employment_type: "Full-Time",
    location: "",
    experience_years: "0",
    gender: "",
    age_group: "",
  });

  const canManage = user && ["super_admin", "company_admin", "hr_manager"].includes(user.role);

  const load = async () => {
    const qs = new URLSearchParams();
    if (search) qs.set("search", search);
    if (deptFilter) qs.set("department_id", deptFilter);
    const [empRes, deptRes] = await Promise.all([
      apiRequest(`/api/employees?${qs.toString()}`),
      apiRequest("/api/departments"),
    ]);
    setEmployees(empRes.items);
    setDepartments(deptRes);
  };

  useEffect(() => {
    load().catch((e) => setError(e.message));
  }, [search, deptFilter]);

  const createEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await apiRequest("/api/employees", {
        method: "POST",
        body: JSON.stringify({
          ...form,
          department_id: form.department_id ? Number(form.department_id) : null,
          experience_years: Number(form.experience_years) || 0,
          gender: form.gender || null,
          age_group: form.age_group || null,
        }),
      });
      setForm({ employee_code: "", full_name: "", email: "", department_id: "", designation: "Associate", employment_type: "Full-Time", location: "", experience_years: "0", gender: "", age_group: "" });
      load();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const openProfile = async (id: number) => {
    const data = await apiRequest(`/api/employees/${id}/profile`);
    setProfile(data);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Employee Directory & Profiles</h2>
      {error && <div className="alert alert-error">{error}</div>}

      {canManage && (
        <div className="card">
          <div className="card-title">Add Employee</div>
          <form onSubmit={createEmployee} className="form-grid">
            <div className="field"><label>Employee ID *</label><input className="input" required value={form.employee_code} onChange={(e) => setForm({ ...form, employee_code: e.target.value })} placeholder="EMP001" /></div>
            <div className="field"><label>Full Name *</label><input className="input" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></div>
            <div className="field"><label>Email</label><input className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
            <div className="field">
              <label>Department</label>
              <select className="select" value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
                <option value="">Unassigned</option>
                {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </div>
            <div className="field"><label>Designation</label><input className="input" value={form.designation} onChange={(e) => setForm({ ...form, designation: e.target.value })} /></div>
            <div className="field"><label>Experience (Yrs)</label><input className="input" type="number" step="0.5" value={form.experience_years} onChange={(e) => setForm({ ...form, experience_years: e.target.value })} /></div>
            <div className="field"><label>Location</label><input className="input" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} /></div>
            <div className="field"><label>Gender (Optional)</label><input className="input" value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })} placeholder="Optional" /></div>
            <div className="field"><label>Age Group (Optional)</label><input className="input" value={form.age_group} onChange={(e) => setForm({ ...form, age_group: e.target.value })} placeholder="e.g. 25-34" /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Add Employee</button></div>
          </form>
        </div>
      )}

      <div className="card">
        <div className="card-title">
          <span>Employees ({employees.length})</span>
          <div className="flex-row">
            <input className="input" style={{ width: 220 }} placeholder="Search name, code, role..." value={search} onChange={(e) => setSearch(e.target.value)} />
            <select className="select" style={{ width: 180 }} value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)}>
              <option value="">All Departments</option>
              {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
            </select>
          </div>
        </div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Code</th><th>Name</th><th>Designation</th><th>Type</th><th>Exp</th><th>Status</th><th>Profile</th></tr></thead>
            <tbody>
              {employees.map((emp) => (
                <tr key={emp.id}>
                  <td><strong>{emp.employee_code}</strong></td>
                  <td>{emp.full_name}</td>
                  <td>{emp.designation}</td>
                  <td>{emp.employment_type}</td>
                  <td>{emp.experience_years}y</td>
                  <td><span className={`badge ${emp.is_active ? "badge-success" : "badge-danger"}`}>{emp.is_active ? "Active" : "Inactive"}</span></td>
                  <td><button className="btn btn-secondary btn-sm" onClick={() => openProfile(emp.id)}>View Profile</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {profile && (
        <Modal title={`Employee Profile — ${profile.employee.full_name} (${profile.employee.employee_code})`} onClose={() => setProfile(null)}>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div className="flex-row">
              <span className="badge badge-info">{profile.employee.designation}</span>
              <span className="badge">7d: {profile.evaluations["7d"].assessment_label}</span>
              <span className="badge">30d: {profile.evaluations["30d"].assessment_label}</span>
              <span className="badge badge-success">Skills Compatibility: {profile.skills_compatibility.compatibility_score}%</span>
            </div>
            <div><strong>Skills:</strong> {profile.skills.map((s: any) => s.skill_name).join(", ") || "None extracted yet"}</div>
            <div><strong>Missing Task Skills:</strong> {profile.skills_compatibility.missing_skills.join(", ") || "None"}</div>
            <div><strong>Recent Daily Metrics:</strong> {profile.daily_metrics.length} days recorded</div>
            <div><strong>Recent Tasks ({profile.recent_tasks.length}):</strong></div>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Date</th><th>Task</th><th>Assigned</th><th>Completed</th><th>Complexity</th></tr></thead>
                <tbody>
                  {profile.recent_tasks.slice(0, 8).map((t: any) => (
                    <tr key={t.id}><td>{t.record_date}</td><td>{t.task_name}</td><td>{t.assigned_quantity}</td><td>{t.completed_quantity}</td><td>{t.task_complexity}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div><strong>Training Records:</strong> {profile.training_history.length} · <strong>HR Reviews:</strong> {profile.hr_reviews.length}</div>
          </div>
        </Modal>
      )}
    </div>
  );
}
