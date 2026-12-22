import React, { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export function HrReviewsPage() {
  const { user } = useAuth();
  const [reviews, setReviews] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [form, setForm] = useState({ employee_id: "", human_decision_notes: "" });
  const [explanationById, setExplanationById] = useState<Record<number, string>>({});

  const isHr = user && ["super_admin", "company_admin", "hr_manager"].includes(user.role);

  const load = async () => {
    const [r, e] = await Promise.all([apiRequest("/api/hr/reviews"), apiRequest("/api/employees")]);
    setReviews(r);
    setEmployees(e.items);
    if (!form.employee_id && e.items.length) setForm((f) => ({ ...f, employee_id: String(e.items[0].id) }));
  };

  useEffect(() => { load(); }, []);

  const createReview = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/hr/reviews", {
      method: "POST",
      body: JSON.stringify({ employee_id: Number(form.employee_id), human_decision_notes: form.human_decision_notes }),
    });
    setForm({ ...form, human_decision_notes: "" });
    load();
  };

  const submitExplanation = async (id: number) => {
    await apiRequest(`/api/hr/reviews/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ employee_explanation: explanationById[id] || "" }),
    });
    load();
  };

  const closeReview = async (id: number) => {
    await apiRequest(`/api/hr/reviews/${id}`, { method: "PATCH", body: JSON.stringify({ review_status: "resolved" }) });
    load();
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>HR Human-in-the-Loop Reviews</h2>
      {isHr && (
        <div className="card">
          <div className="card-title">Open HR Review</div>
          <form onSubmit={createReview} className="form-grid">
            <div className="field">
              <label>Employee</label>
              <select className="select" value={form.employee_id} onChange={(e) => setForm({ ...form, employee_id: e.target.value })}>
                {employees.map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}
              </select>
            </div>
            <div className="field"><label>HR Review Notes</label><input className="input" required value={form.human_decision_notes} onChange={(e) => setForm({ ...form, human_decision_notes: e.target.value })} /></div>
            <div style={{ display: "flex", alignItems: "flex-end" }}><button className="btn" type="submit">Create Review</button></div>
          </form>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {reviews.map((rev) => (
          <div className="card" key={rev.id}>
            <div className="card-title">
              <span>Review #{rev.id} — Employee #{rev.employee_id}</span>
              <span className={`badge ${rev.review_status === "resolved" ? "badge-success" : "badge-warning"}`}>{rev.review_status}</span>
            </div>
            <p><strong>HR Decision Notes:</strong> {rev.human_decision_notes || "None"}</p>
            <p><strong>Employee Explanation / Context:</strong> {rev.employee_explanation || "Pending employee input"}</p>
            <div className="flex-row">
              <input className="input" style={{ flex: 1 }} placeholder="Submit employee explanation or context..." value={explanationById[rev.id] ?? ""} onChange={(e) => setExplanationById({ ...explanationById, [rev.id]: e.target.value })} />
              <button className="btn btn-secondary btn-sm" onClick={() => submitExplanation(rev.id)}>Save Explanation</button>
              {isHr && rev.review_status !== "resolved" && (
                <button className="btn btn-sm" onClick={() => closeReview(rev.id)}>Resolve Review</button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
