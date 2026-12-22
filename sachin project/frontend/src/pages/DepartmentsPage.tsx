import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { BarChart } from "../components/Charts";

export function DepartmentsPage() {
  const [depts, setDepts] = useState<any[]>([]);
  const [comp, setComp] = useState<any[]>([]);
  const [form, setForm] = useState({ name: "", category: "Operations" });

  const load = async () => {
    const [d, c] = await Promise.all([apiRequest("/api/departments"), apiRequest("/api/performance/department-comparison")]);
    setDepts(d);
    setComp(c);
  };

  useEffect(() => { load(); }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/departments", { method: "POST", body: JSON.stringify(form) });
    setForm({ name: "", category: "Operations" });
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Departments & Performance Comparison</h2>
      <div className="card">
        <div className="card-title">Create Department</div>
        <form onSubmit={submit} className="form-grid">
          <div className="field"><label>Department Name</label><input className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
          <div className="field"><label>Category</label><input className="input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} /></div>
          <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Add Department</button></div>
        </form>
      </div>
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Departments ({depts.length})</div>
          <table>
            <thead><tr><th>ID</th><th>Name</th><th>Category</th></tr></thead>
            <tbody>{depts.map((d) => <tr key={d.id}><td>{d.id}</td><td>{d.name}</td><td>{d.category}</td></tr>)}</tbody>
          </table>
        </div>
        <div className="card">
          <div className="card-title">Department Avg Weighted Score</div>
          <BarChart data={comp} labelKey="department" valueKey="avg_weighted_score" />
        </div>
      </div>
    </div>
  );
}
