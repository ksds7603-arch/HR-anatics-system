import { downloadFile } from "../api/client";

const REPORTS = [
  { key: "daily", title: "Daily Employee Report" },
  { key: "weekly", title: "Weekly Performance Report" },
  { key: "monthly", title: "Monthly Performance Report" },
  { key: "department", title: "Department Comparison Report" },
  { key: "skills_compatibility", title: "Skills Compatibility Report" },
  { key: "training", title: "Training Recommendation Report" },
  { key: "diversity", title: "Workforce Diversity Report" },
  { key: "hr_review", title: "HR Review Report" },
];

export function ReportsPage() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <h2 style={{ margin: 0 }}>Exportable Enterprise Reports</h2>
      <div className="stat-label">Every report uses verified database records and embeds evaluation period and calculation methodology.</div>
      <div className="grid grid-2">
        {REPORTS.map((rep) => (
          <div className="card" key={rep.key}>
            <div className="card-title">{rep.title}</div>
            <div className="flex-row">
              {(["pdf", "csv", "xlsx"] as const).map((fmt) => (
                <button
                  key={fmt}
                  className="btn btn-secondary btn-sm"
                  onClick={() => downloadFile(`/api/reports/export?report_type=${rep.key}&fmt=${fmt}`, `${rep.key}_report.${fmt}`)}
                >
                  Export {fmt.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
