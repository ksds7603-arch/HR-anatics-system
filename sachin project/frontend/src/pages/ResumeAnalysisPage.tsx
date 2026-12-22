import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export function ResumeAnalysisPage() {
  const [employees, setEmployees] = useState<any[]>([]);
  const [empId, setEmpId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [resumes, setResumes] = useState<any[]>([]);
  const [skills, setSkills] = useState<any[]>([]);
  const [compat, setCompat] = useState<any>(null);
  const [newSkill, setNewSkill] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    apiRequest("/api/employees").then((res) => {
      setEmployees(res.items);
      if (res.items.length) setEmpId(String(res.items[0].id));
    });
  }, []);

  const loadEmpData = async (id: string) => {
    if (!id) return;
    const [r, s, c] = await Promise.all([
      apiRequest(`/api/resumes/employee/${id}`),
      apiRequest(`/api/resumes/employee/${id}/skills`),
      apiRequest(`/api/resumes/employee/${id}/compatibility`),
    ]);
    setResumes(r);
    setSkills(s);
    setCompat(c);
  };

  useEffect(() => { loadEmpData(empId); }, [empId]);

  const uploadResume = async () => {
    if (!file || !empId) return;
    const fd = new FormData();
    fd.append("file", file);
    await apiRequest(`/api/resumes/upload/${empId}`, { method: "POST", body: fd });
    setFile(null);
    setMsg("Resume uploaded, parsed, and skills updated.");
    loadEmpData(empId);
  };

  const saveSkills = async (updatedList: any[], verify = false) => {
    await apiRequest(`/api/resumes/employee/${empId}/skills`, {
      method: "PUT",
      body: JSON.stringify({
        hr_verified: verify,
        skills: updatedList.map((s) => ({
          skill_name: s.skill_name,
          category: s.category || "Technical",
          proficiency: s.proficiency || "Intermediate",
          verified_by_hr: verify || Boolean(s.verified_by_hr),
        })),
      }),
    });
    setMsg("Skills updated and compatibility recomputed.");
    loadEmpData(empId);
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Resume Parsing & Skills-to-Task Compatibility</h2>
      {msg && <div className="alert alert-info">{msg}</div>}

      <div className="card">
        <div className="flex-row">
          <select className="select" style={{ maxWidth: 280 }} value={empId} onChange={(e) => setEmpId(e.target.value)}>
            {employees.map((e) => <option key={e.id} value={e.id}>{e.employee_code} — {e.full_name}</option>)}
          </select>
          <input className="input" style={{ maxWidth: 320 }} type="file" accept=".pdf,.docx" onChange={(e) => setFile(e.target.files?.[0] || null)} />
          <button className="btn" disabled={!file || !empId} onClick={uploadResume}>Upload & Parse Resume (PDF/DOCX)</button>
        </div>
      </div>

      {compat && (
        <div className="grid grid-2">
          <div className="card">
            <div className="card-title">
              <span>Skills Editor & Verification</span>
              <button className="btn btn-sm" onClick={() => saveSkills(skills, true)}>Save & HR Verify</button>
            </div>
            <div className="flex-row" style={{ marginBottom: 12 }}>
              <input className="input" style={{ flex: 1 }} placeholder="Add skill (e.g. Python, CNC Operation)..." value={newSkill} onChange={(e) => setNewSkill(e.target.value)} />
              <button className="btn btn-secondary btn-sm" onClick={() => {
                if (!newSkill.trim()) return;
                const next = [...skills, { skill_name: newSkill.trim(), category: "Technical", proficiency: "Intermediate", verified_by_hr: false }];
                setNewSkill("");
                saveSkills(next, false);
              }}>Add Skill</button>
            </div>
            <div className="flex-row">
              {skills.map((s, idx) => (
                <span key={idx} className={`badge ${s.verified_by_hr ? "badge-success" : "badge-info"}`} style={{ cursor: "pointer" }} onClick={() => saveSkills(skills.filter((_, i) => i !== idx), false)}>
                  {s.skill_name} ×
                </span>
              ))}
            </div>
            <div className="stat-label" style={{ marginTop: 10 }}>Click any skill badge to remove/correct it. Uploaded resumes: {resumes.length}</div>
          </div>

          <div className="card">
            <div className="card-title">Skills-to-Task Compatibility Report: {compat.compatibility_score}%</div>
            <p><strong>Matched Skills:</strong> {compat.skills_match.join(", ") || "None"}</p>
            <p><strong>Missing Skills:</strong> {compat.missing_skills.join(", ") || "None"}</p>
            <p><strong>Training Suggestions:</strong> {compat.training_recommendations.join("; ") || "None"}</p>
            <p><strong>Alternative Roles:</strong> {compat.alternative_role_suggestions.map((a: any) => `${a.task_or_role} (${a.match_score}%)`).join(", ") || "No alternatives suggested"}</p>
            <div className="stat-label">{compat.advisory_note}</div>
          </div>
        </div>
      )}
    </div>
  );
}
