import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { BarChart, TrendLineChart } from "../components/Charts";
import { StatCard } from "../components/UiPrimitives";
import { useAuth } from "../context/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();
  const [dash, setDash] = useState<any>(null);
  const [deptComp, setDeptComp] = useState<any[]>([]);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [d, dc] = await Promise.all([
        apiRequest("/api/analysis/dashboard"),
        apiRequest("/api/performance/department-comparison"),
      ]);
      setDash(d);
      setDeptComp(dc);
    } catch (err: any) {
      setError(err.message);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const runUnifiedAnalysis = async () => {
    setStatusMsg("Running centralized Python AI analysis...");
    try {
      const res = await apiRequest("/api/analysis/run", { method: "POST" });
      setStatusMsg(`Analysis completed: ${res.recommendations_created} recommendations updated.`);
      load();
    } catch (err: any) {
      setStatusMsg(err.message);
    }
  };

  const loadDemoData = async () => {
    setStatusMsg("Loading 10 local demo employees & 7-day analytics...");
    try {
      const res = await apiRequest("/api/analysis/seed-demo", { method: "POST" });
      setStatusMsg(`Loaded ${res.total_employees} employees (${res.csv_imported_rows} task records, ${res.recommendations_created} AI recommendations).`);
      load();
    } catch (err: any) {
      setStatusMsg(err.message);
    }
  };

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!dash) return <div className="card">Loading real-time dashboard metrics...</div>;

  const k = dash.kpis;
  const canRunAi = user && ["super_admin", "company_admin", "hr_manager"].includes(user.role);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div className="flex-row" style={{ justifyContent: "space-between" }}>
        <div>
          <h2 style={{ margin: 0, fontSize: 20 }}>Workforce Analytics Overview</h2>
          <div className="stat-label">All KPIs computed directly from verified PostgreSQL/database task, resume, and camera records.</div>
        </div>
        {canRunAi && (
          <div className="flex-row">
            {k.total_employees === 0 && (
              <button className="btn btn-secondary" onClick={loadDemoData}>Load 10 Demo Employees</button>
            )}
            <button className="btn" onClick={runUnifiedAnalysis}>Run Centralized AI Analysis</button>
          </div>
        )}
      </div>

      {statusMsg && <div className="alert alert-info">{statusMsg}</div>}

      <div className="grid grid-4">
        <StatCard label="Total Companies" value={k.total_companies} />
        <StatCard label="Total / Active Employees" value={`${k.total_employees} / ${k.active_employees}`} />
        <StatCard label="Total Departments" value={k.total_departments} />
        <StatCard label="Avg Task Completion" value={`${k.average_task_completion}%`} />
        <StatCard label="Assigned Tasks" value={k.assigned_tasks} />
        <StatCard label="Completed / Pending Tasks" value={`${k.completed_tasks} / ${k.pending_tasks}`} />
        <StatCard label="Cameras Online" value={`${k.camera_status.online} / ${k.camera_status.total}`} hint="Supporting evidence only" />
        <StatCard label="Last CSV Import" value={k.csv_import_status.status} hint={k.csv_import_status.last_file || "Upload CSV/Excel to begin"} />
        <StatCard label="Employees Requiring Review" value={k.employees_requiring_review} hint="Pending HR human verification" />
        <StatCard label="Training Recommendations" value={k.training_recommendations} hint={`${k.active_trainings} active trainings`} />
      </div>

      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Daily & Historical Performance Trends</div>
          <TrendLineChart data={dash.performance_trend} />
        </div>
        <div className="card">
          <div className="card-title">Department Weighted Score Comparison</div>
          <BarChart data={deptComp} labelKey="department" valueKey="avg_weighted_score" />
        </div>
      </div>
    </div>
  );
}
