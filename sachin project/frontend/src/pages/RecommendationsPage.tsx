import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function RecommendationsPage() {
  const { user } = useAuth();
  const [recs, setRecs] = useState<any[]>([]);
  const [filterType, setFilterType] = useState("");
  const [msg, setMsg] = useState("");

  const isHr = user && ["super_admin", "company_admin", "hr_manager"].includes(user.role);

  const load = async () => {
    const qs = filterType ? `?recommendation_type=${filterType}` : "";
    setRecs(await apiRequest(`/api/recommendations${qs}`));
  };

  useEffect(() => { load(); }, [filterType]);

  const generate = async () => {
    const res = await apiRequest<any[]>("/api/recommendations/generate", { method: "POST" });
    setMsg(`Generated ${res.length} explainable AI recommendations.`);
    load();
  };

  const verify = async (id: number, status: string) => {
    await apiRequest(`/api/recommendations/${id}/verify`, {
      method: "PATCH",
      body: JSON.stringify({ hr_verification_status: status, notes: `Updated to ${status}` }),
    });
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="flex-row" style={{ justifyContent: "space-between" }}>
        <h2 style={{ margin: 0 }}>AI HR Recommendations (Human-Reviewed)</h2>
        <div className="flex-row">
          <select className="select" style={{ width: 210 }} value={filterType} onChange={(e) => setFilterType(e.target.value)}>
            <option value="">All Recommendation Types</option>
            <option value="training_required">Option 1: Training Required</option>
            <option value="role_or_task_change">Option 2: Role / Task Change</option>
            <option value="hr_review">Option 3: HR Review</option>
          </select>
          {isHr && <button className="btn" onClick={generate}>Generate Recommendations</button>}
        </div>
      </div>

      <div className="alert alert-info">
        AI never terminates employees, reduces pay, or makes automated disciplinary decisions. All recommendations require authorized HR verification.
      </div>
      {msg && <div className="alert">{msg}</div>}

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {recs.map((r) => (
          <div className="card" key={r.id}>
            <div className="card-title">
              <div className="flex-row">
                <span className="badge badge-info">{r.recommendation_type.replace(/_/g, " ").toUpperCase()}</span>
                <span>Employee #{r.employee_id}</span>
                <span className="stat-label">{r.evaluation_period}</span>
              </div>
              <div className="flex-row">
                <span className="badge">Confidence: {Math.round(r.confidence_level * 100)}%</span>
                <span className={`badge ${r.hr_verification_status === "approved" ? "badge-success" : "badge-warning"}`}>{r.hr_verification_status}</span>
              </div>
            </div>
            <p style={{ margin: "4px 0" }}><strong>Performance Summary:</strong> {r.performance_summary}</p>
            <p style={{ margin: "4px 0" }}><strong>Identified Concern:</strong> {r.identified_concern}</p>
            <p style={{ margin: "4px 0" }}><strong>Supporting Evidence:</strong> {(r.supporting_evidence_json || []).join(" · ")}</p>
            <p style={{ margin: "4px 0" }}><strong>Possible Explanations:</strong> {(r.possible_explanations_json || []).join(" · ")}</p>
            <p style={{ margin: "4px 0" }}><strong>Data Sources:</strong> {(r.data_sources_json || []).join(", ")} · <strong>Recommended Action:</strong> {r.recommended_action}</p>
            {isHr && (
              <div className="flex-row" style={{ marginTop: 10 }}>
                <button className="btn btn-sm" onClick={() => verify(r.id, "approved")}>Approve</button>
                <button className="btn btn-secondary btn-sm" onClick={() => verify(r.id, "needs_follow_up")}>Needs Follow-up</button>
                <button className="btn btn-secondary btn-sm" onClick={() => verify(r.id, "dismissed")}>Dismiss</button>
              </div>
            )}
          </div>
        ))}
        {!recs.length && <div className="card">No recommendations generated yet. Upload daily records and run AI analysis.</div>}
      </div>
    </div>
  );
}
