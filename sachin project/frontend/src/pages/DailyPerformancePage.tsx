import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export function DailyPerformancePage() {
  const [metrics, setMetrics] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [selectedEmp, setSelectedEmp] = useState("");
  const [period, setPeriod] = useState("30d");
  const [evaluation, setEvaluation] = useState<any>(null);

  const load = async () => {
    const qs = selectedEmp ? `?employee_id=${selectedEmp}` : "";
    const [m, e] = await Promise.all([apiRequest(`/api/performance/daily${qs}`), apiRequest("/api/employees")]);
    setMetrics(m);
    setEmployees(e.items);
  };

  useEffect(() => { load(); }, [selectedEmp]);

  const runEval = async () => {
    if (!selectedEmp) return;
    const res = await apiRequest(`/api/performance/employee/${selectedEmp}/evaluation?period_type=${period}`);
    setEvaluation(res);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Daily, Weekly & Monthly Performance</h2>
      <div className="card">
        <div className="card-title">Employee Multi-Period Evaluation</div>
        <div className="flex-row">
          <select className="select" style={{ width: 240 }} value={selectedEmp} onChange={(e) => setSelectedEmp(e.target.value)}>
            <option value="">All Employees</option>
            {employees.map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}
          </select>
          <select className="select" style={{ width: 140 }} value={period} onChange={(e) => setPeriod(e.target.value)}>
            <option value="daily">Daily</option>
            <option value="7d">7-Day</option>
            <option value="10d">10-Day</option>
            <option value="30d">30-Day</option>
          </select>
          <button className="btn" disabled={!selectedEmp} onClick={runEval}>Evaluate Period</button>
        </div>
        {evaluation && (
          <div className="alert alert-info" style={{ marginTop: 14, marginBottom: 0 }}>
            <strong>{evaluation.assessment_label}</strong> ({evaluation.days_with_data} days evaluated) · Avg Weighted Score: <strong>{evaluation.avg_weighted_score}%</strong> · Trend: <strong>{evaluation.trend_direction}</strong> (slope {evaluation.trend_slope}/day)
            <div style={{ fontSize: 12, marginTop: 4 }}>{evaluation.methodology_notes}</div>
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-title">Daily Complexity-Weighted Metrics ({metrics.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>Emp ID</th><th>Assigned</th><th>Completed</th><th>Pending</th><th>Completion %</th><th>Weighted Score</th><th>On-Time %</th><th>Source</th></tr></thead>
            <tbody>
              {metrics.map((m) => (
                <tr key={m.id}>
                  <td>{m.metric_date}</td><td>{m.employee_id}</td><td>{m.assigned_tasks}</td><td>{m.completed_tasks}</td><td>{m.pending_tasks}</td>
                  <td>{m.completion_rate}%</td><td><strong>{m.complexity_weighted_score}%</strong></td><td>{m.on_time_rate}%</td>
                  <td><span className="badge badge-info">{m.data_source}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
