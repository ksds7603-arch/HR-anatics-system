import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { BarChart, DonutChart } from "../components/Charts";

export function DiversityPage() {
  const [data, setData] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    apiRequest("/api/diversity").then(setData).catch((e) => setErr(e.message));
  }, []);

  if (err) return <div className="alert alert-error">{err}</div>;
  if (!data) return <div className="card">Loading diversity distributions...</div>;

  const d = data.distributions;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Workforce Diversity Dashboard</h2>
      <div className="alert alert-info">
        <strong>Ethical & Privacy Policy:</strong> {data.isolation_policy} Minimum group-size suppression threshold: <strong>{data.privacy_min_group_size}</strong> employees.
      </div>

      <div className="grid grid-2">
        <div className="card"><div className="card-title">Department Distribution</div><DonutChart items={d.department} /></div>
        <div className="card"><div className="card-title">Gender Distribution (Privacy-Protected)</div><DonutChart items={d.gender} /></div>
        <div className="card"><div className="card-title">Age Group Distribution (Privacy-Protected)</div><DonutChart items={d.age_group} /></div>
        <div className="card"><div className="card-title">Experience Distribution</div><BarChart data={d.experience} labelKey="bucket" valueKey="employee_count" maxVal={data.total_active_employees || 1} /></div>
        <div className="card"><div className="card-title">Employment Type Distribution</div><BarChart data={d.employment_type} labelKey="bucket" valueKey="employee_count" maxVal={data.total_active_employees || 1} /></div>
        <div className="card"><div className="card-title">Location Distribution</div><BarChart data={d.location} labelKey="bucket" valueKey="employee_count" maxVal={data.total_active_employees || 1} /></div>
        <div className="card"><div className="card-title">Designation Distribution</div><BarChart data={d.designation} labelKey="bucket" valueKey="employee_count" maxVal={data.total_active_employees || 1} /></div>
        <div className="card"><div className="card-title">Hiring Year Trend</div><BarChart data={d.hiring_year} labelKey="bucket" valueKey="employee_count" maxVal={data.total_active_employees || 1} /></div>
      </div>
    </div>
  );
}
