import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export function ProjectsPage() {
  const [projects, setProjects] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [complexity, setComplexity] = useState<any[]>([]);
  const [projForm, setProjForm] = useState({ code: "", name: "", description: "" });
  const [taskForm, setTaskForm] = useState({ task_code: "", title: "", category: "General", complexity: "medium", priority: "medium", estimated_hours: "4", required_skills: "" });

  const load = async () => {
    const [p, t, c] = await Promise.all([
      apiRequest("/api/projects"),
      apiRequest("/api/tasks"),
      apiRequest("/api/analysis/task-complexity"),
    ]);
    setProjects(p);
    setTasks(t);
    setComplexity(c);
  };

  useEffect(() => { load(); }, []);

  const addProject = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/projects", { method: "POST", body: JSON.stringify(projForm) });
    setProjForm({ code: "", name: "", description: "" });
    load();
  };

  const addTask = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/tasks", {
      method: "POST",
      body: JSON.stringify({
        ...taskForm,
        estimated_hours: Number(taskForm.estimated_hours) || 1,
        required_skills_json: taskForm.required_skills.split(",").map((s) => s.trim()).filter(Boolean),
      }),
    });
    setTaskForm({ task_code: "", title: "", category: "General", complexity: "medium", priority: "medium", estimated_hours: "4", required_skills: "" });
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Projects, Tasks & Complexity Analysis</h2>
      <div className="grid grid-2">
        <div className="card">
          <div className="card-title">Create Project</div>
          <form onSubmit={addProject} className="form-grid">
            <div className="field"><label>Code</label><input className="input" required value={projForm.code} onChange={(e) => setProjForm({ ...projForm, code: e.target.value })} placeholder="PRJ-01" /></div>
            <div className="field"><label>Name</label><input className="input" required value={projForm.name} onChange={(e) => setProjForm({ ...projForm, name: e.target.value })} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Add Project</button></div>
          </form>
        </div>
        <div className="card">
          <div className="card-title">Create Task Definition</div>
          <form onSubmit={addTask} className="form-grid">
            <div className="field"><label>Task Code</label><input className="input" required value={taskForm.task_code} onChange={(e) => setTaskForm({ ...taskForm, task_code: e.target.value })} placeholder="TSK-01" /></div>
            <div className="field"><label>Title</label><input className="input" required value={taskForm.title} onChange={(e) => setTaskForm({ ...taskForm, title: e.target.value })} /></div>
            <div className="field"><label>Category</label><input className="input" value={taskForm.category} onChange={(e) => setTaskForm({ ...taskForm, category: e.target.value })} /></div>
            <div className="field"><label>Required Skills (comma)</label><input className="input" value={taskForm.required_skills} onChange={(e) => setTaskForm({ ...taskForm, required_skills: e.target.value })} placeholder="Python, SQL" /></div>
            <div className="field">
              <label>Complexity</label>
              <select className="select" value={taskForm.complexity} onChange={(e) => setTaskForm({ ...taskForm, complexity: e.target.value })}>
                <option value="low">low</option><option value="medium">medium</option><option value="high">high</option><option value="critical">critical</option>
              </select>
            </div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Add Task</button></div>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Projects ({projects.length}) & Tasks ({tasks.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Task Code</th><th>Title</th><th>Category</th><th>Complexity</th><th>Required Skills</th></tr></thead>
            <tbody>
              {tasks.map((t) => (
                <tr key={t.id}><td>{t.task_code}</td><td>{t.title}</td><td>{t.category}</td><td><span className="badge">{t.complexity}</span></td><td>{(t.required_skills_json || []).join(", ")}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Task Complexity & Constraint Breakdown (from Daily Records)</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Category</th><th>Complexity</th><th>Total Assigned</th><th>Completion %</th><th>Actual/Est Hours Ratio</th><th>Blocked Incidents</th></tr></thead>
            <tbody>
              {complexity.map((c, i) => (
                <tr key={i}><td>{c.task_category}</td><td>{c.task_complexity}</td><td>{c.total_assigned}</td><td>{c.completion_rate}%</td><td>{c.avg_hour_ratio}x</td><td>{c.constraint_incidents}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
