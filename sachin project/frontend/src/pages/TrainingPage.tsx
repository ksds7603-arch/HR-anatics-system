import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function TrainingPage() {
  const { user } = useAuth();
  const [records, setRecords] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [form, setForm] = useState({ employee_id: "", topic: "", target_skills: "", due_date: "" });
  const isHr = user && ["super_admin", "company_admin", "hr_manager"].includes(user.role);

  const load = async () => {
    const [tr, emps] = await Promise.all([apiRequest("/api/training"), apiRequest("/api/employees")]);
    setRecords(tr);
    setEmployees(emps.items);
    if (!form.employee_id && emps.items.length) setForm((f) => ({ ...f, employee_id: String(emps.items[0].id) }));
  };

  useEffect(() => { load(); }, []);

  const assign = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/training", {
      method: "POST",
      body: JSON.stringify({
        employee_id: Number(form.employee_id),
        topic: form.topic,
        target_skills_json: form.target_skills.split(",").map((s) => s.trim()).filter(Boolean),
        due_date: form.due_date || null,
      }),
    });
    setForm({ ...form, topic: "", target_skills: "", due_date: "" });
    load();
  };

  const markStatus = async (id: number, status: string) => {
    await apiRequest(`/api/training/${id}`, { method: "PATCH", body: JSON.stringify({ status }) });
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Training Management</h2>
      {isHr && (
        <div className="card">
          <div className="card-title">Assign Training</div>
          <form onSubmit={assign} className="form-grid">
            <div className="field">
              <label>Employee</label>
              <select className="select" value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })}>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}
              </select>
            </div>
            <div className="field"><label>Training Topic</label><input className="input" required value={form.topic} onChange={(e) => setForm({ ...form, topic: e.target.value })} /></div>
            <div className="field"><label>Target Skills</label><input className="input" value={form.target_skills} onChange={(e) => setForm({ ...form, target_skills: e.target.value })} placeholder="SQL, Tableau" /></div>
            <div className="field"><label>Due Date</label><input className="input" type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Assign</button></div>
          </form>
        </div>
      )}

      <div className="card">
        <div className="card-title">Training Records ({records.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Employee ID</th><th>Topic</th><th>Skills</th><th>Due Date</th><th>Status</th><th>Action</th></tr></thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>#{r.employee_id}</td><td>{r.topic}</td><td>{(r.target_skills_json || []).join(", ")}</td><td>{r.due_date || "-"}</td>
                  <td><span className={`badge ${r.status === "completed" ? "badge-success" : "badge-info"}`}>{r.status}</span></td>
                  <td className="flex-row">
                    <button className="btn btn-secondary btn-sm" onClick={() => markStatus(r.id, "in_progress")}>In Progress</button>
                    <button className="btn btn-sm" onClick={() => markStatus(r.id, "completed")}>Complete</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
