import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { apiRequest, downloadFile } from "../api/client";
import { Modal } from "../components/UiPrimitives";

const CANONICAL_FIELDS = [
  "employee_id", "employee_name", "department", "designation", "project_id",
  "task_id", "task_name", "task_category", "assigned_date", "deadline",
  "assigned_quantity", "completed_quantity", "partial_quantity", "pending_quantity",
  "task_complexity", "priority", "estimated_hours", "actual_hours", "status",
  "on_leave", "dependencies_blocked", "resource_constrained",
];

export function CsvManagementPage() {
  const navigate = useNavigate();
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<any>(null);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [autoCreate, setAutoCreate] = useState(true);
  const [imports, setImports] = useState<any[]>([]);
  const [records, setRecords] = useState<any[]>([]);
  const [errorsModal, setErrorsModal] = useState<any[] | null>(null);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadData = async () => {
    const [imp, rec] = await Promise.all([
      apiRequest<any[]>("/api/csv/imports"),
      apiRequest<any[]>("/api/csv/records?limit=50"),
    ]);
    setImports(imp);
    setRecords(rec);
  };

  useEffect(() => { loadData(); }, []);

  const handlePreview = async () => {
    if (!file) return;
    setErr("");
    setMsg("");
    const fd = new FormData();
    fd.append("file", file);
    try {
      const prev = await apiRequest("/api/csv/preview", { method: "POST", body: fd });
      setPreview(prev);
      setMapping(prev.suggested_mapping || {});
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const handleImport = async () => {
    if (!file) return;
    setErr("");
    const fd = new FormData();
    fd.append("file", file);
    fd.append("column_mapping", JSON.stringify(mapping));
    fd.append("auto_create_employees", String(autoCreate));
    try {
      const res = await apiRequest("/api/csv/upload", { method: "POST", body: fd });
      setMsg(`Import complete: ${res.imported_rows} imported, ${res.duplicate_rows} duplicates skipped, ${res.error_rows} errors. Daily performance metrics computed locally.`);
      setPreview(null);
      setFile(null);
      loadData();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const viewErrors = async (impId: number) => {
    const errs = await apiRequest<any[]>(`/api/csv/imports/${impId}/errors`);
    setErrorsModal(errs);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="flex-row" style={{ justifyContent: "space-between" }}>
        <h2 style={{ margin: 0 }}>CSV & Excel Daily Task Management</h2>
        <div className="flex-row">
          <button className="btn btn-secondary btn-sm" onClick={() => downloadFile("/api/csv/sample-template?fmt=xlsx", "sample_daily_tasks.xlsx")}>
            Download Sample Excel (.xlsx)
          </button>
          <button className="btn btn-secondary btn-sm" onClick={() => downloadFile("/api/csv/sample-template?fmt=csv", "sample_daily_tasks.csv")}>
            Download Sample CSV (.csv)
          </button>
        </div>
      </div>

      {err && <div className="alert alert-error">{err}</div>}
      {msg && (
        <div className="alert alert-info flex-row" style={{ justifyContent: "space-between" }}>
          <span>{msg}</span>
          <div className="flex-row">
            <button className="btn btn-sm" onClick={() => navigate("/daily-performance")}>View Daily Analysis</button>
            <button className="btn btn-secondary btn-sm" onClick={() => navigate("/recommendations")}>AI Recommendations</button>
            <button className="btn btn-secondary btn-sm" onClick={() => navigate("/")}>Dashboard</button>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-title">1. Upload & Preview Excel / CSV File (.xlsx, .xls, .csv)</div>
        <div className="flex-row">
          <input className="input" style={{ maxWidth: 360 }} type="file" accept=".csv,.xlsx,.xls" onChange={(e) => { setFile(e.target.files?.[0] || null); setPreview(null); }} />
          <button className="btn" disabled={!file} onClick={handlePreview}>Preview & Auto-Map Columns</button>
        </div>
        <label className="flex-row" style={{ marginTop: 10, fontSize: 13 }}>
          <input type="checkbox" checked={autoCreate} onChange={(e) => setAutoCreate(e.target.checked)} />
          Auto-create employees & departments from new employee_id values during import (stored locally)
        </label>
      </div>

      {preview && (
        <div className="card">
          <div className="card-title">
            <span>2. Column Mapping & Sample Preview ({preview.total_rows} rows)</span>
            <button className="btn" onClick={handleImport}>Validate, Import & Analyze</button>
          </div>
          <div className="form-grid" style={{ marginBottom: 16 }}>
            {CANONICAL_FIELDS.map((field) => (
              <div className="field" key={field}>
                <label>{field}</label>
                <select className="select" value={mapping[field] || ""} onChange={(e) => setMapping({ ...mapping, [field]: e.target.value })}>
                  <option value="">(Skip / Unmapped)</option>
                  {preview.columns.map((c: string) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
            ))}
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr>{preview.columns.map((c: string) => <th key={c}>{c}</th>)}</tr></thead>
              <tbody>
                {preview.sample_rows.slice(0, 5).map((r: any, idx: number) => (
                  <tr key={idx}>{preview.columns.map((c: string) => <td key={c}>{String(r[c] ?? "")}</td>)}</tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card">
        <div className="card-title">Import History ({imports.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>File</th><th>Total</th><th>Imported</th><th>Duplicates</th><th>Errors</th><th>Status</th><th>Inspect</th></tr></thead>
            <tbody>
              {imports.map((imp) => (
                <tr key={imp.id}>
                  <td>{imp.file_name}</td><td>{imp.total_rows}</td><td><strong>{imp.imported_rows}</strong></td>
                  <td>{imp.duplicate_rows}</td><td>{imp.error_rows}</td>
                  <td><span className={`badge ${imp.error_rows ? "badge-warning" : "badge-success"}`}>{imp.status}</span></td>
                  <td>{imp.error_rows > 0 && <button className="btn btn-secondary btn-sm" onClick={() => viewErrors(imp.id)}>View Errors</button>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <div className="card-title">Stored Local Task Records ({records.length})</div>
        <div className="table-wrap">
          <table>
            <thead><tr><th>Date</th><th>Emp ID</th><th>Task</th><th>Category</th><th>Assigned</th><th>Completed</th><th>Complexity</th><th>Status</th></tr></thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.record_date}</td><td>#{r.employee_id}</td><td>{r.task_name}</td><td>{r.task_category}</td>
                  <td>{r.assigned_quantity}</td><td>{r.completed_quantity}</td><td>{r.task_complexity}</td><td>{r.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {errorsModal && (
        <Modal title={`Import Validation Errors (${errorsModal.length})`} onClose={() => setErrorsModal(null)}>
          <table>
            <thead><tr><th>Row #</th><th>Error Message</th></tr></thead>
            <tbody>
              {errorsModal.map((e) => <tr key={e.id}><td>{e.row_number}</td><td>{e.error_message}</td></tr>)}
            </tbody>
          </table>
        </Modal>
      )}
    </div>
  );
}
