const PALETTE = ["#2563eb", "#0d9488", "#d97706", "#7c3aed", "#dc2626", "#059669", "#475569"];

export function BarChart({
  data,
  labelKey,
  valueKey,
  maxVal = 100,
}: {
  data: Record<string, any>[];
  labelKey: string;
  valueKey: string;
  maxVal?: number;
}) {
  if (!data.length) return <div className="stat-label">No chart data recorded yet.</div>;
  const ceiling = Math.max(maxVal, ...data.map((d) => Number(d[valueKey]) || 0), 1);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {data.map((row, idx) => {
        const val = Number(row[valueKey]) || 0;
        const pct = Math.min(100, Math.round((val / ceiling) * 100));
        return (
          <div key={idx}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, marginBottom: 3 }}>
              <span>{String(row[labelKey])}</span>
              <strong>{val}</strong>
            </div>
            <div style={{ background: "#e2e8f0", borderRadius: 6, height: 10, overflow: "hidden" }}>
              <div style={{ width: `${pct}%`, background: PALETTE[idx % PALETTE.length], height: "100%" }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}

export function TrendLineChart({
  data,
}: {
  data: { date: string; completion_rate: number; weighted_score: number }[];
}) {
  if (!data.length) return <div className="stat-label">Upload CSV/Excel records to view performance trends.</div>;
  const w = 520;
  const h = 170;
  const pad = 24;
  const n = data.length;
  const xAt = (i: number) => (n === 1 ? w / 2 : pad + (i / (n - 1)) * (w - pad * 2));
  const yAt = (v: number) => h - pad - (Math.min(100, Math.max(0, v)) / 100) * (h - pad * 2);

  const pathScore = data.map((d, i) => `${i === 0 ? "M" : "L"}${xAt(i)},${yAt(d.weighted_score)}`).join(" ");
  const pathComp = data.map((d, i) => `${i === 0 ? "M" : "L"}${xAt(i)},${yAt(d.completion_rate)}`).join(" ");

  return (
    <div>
      <svg viewBox={`0 0 ${w} ${h}`} style={{ width: "100%", height: "auto", display: "block" }}>
        {[0, 25, 50, 75, 100].map((tick) => (
          <line key={tick} x1={pad} x2={w - pad} y1={yAt(tick)} y2={yAt(tick)} stroke="#e2e8f0" strokeDasharray="3 3" />
        ))}
        <path d={pathComp} fill="none" stroke="#94a3b8" strokeWidth={2} />
        <path d={pathScore} fill="none" stroke="#2563eb" strokeWidth={2.5} />
        {data.map((d, i) => (
          <circle key={i} cx={xAt(i)} cy={yAt(d.weighted_score)} r={3.5} fill="#2563eb">
            <title>{`${d.date}: Score ${d.weighted_score}%, Completion ${d.completion_rate}%`}</title>
          </circle>
        ))}
      </svg>
      <div className="flex-row" style={{ fontSize: 12, color: "var(--text-muted)" }}>
        <span style={{ color: "#2563eb", fontWeight: 600 }}>● Complexity-Weighted Score</span>
        <span style={{ color: "#64748b", fontWeight: 600 }}>● Raw Completion Rate</span>
      </div>
    </div>
  );
}

export function DonutChart({ items }: { items: { bucket: string; employee_count: number; share_percent: number }[] }) {
  const total = items.reduce((s, i) => s + i.employee_count, 0);
  if (!total) return <div className="stat-label">No workforce records available.</div>;
  let offset = 0;
  const r = 54;
  const circ = 2 * Math.PI * r;

  return (
    <div className="flex-row" style={{ alignItems: "center", gap: 18 }}>
      <svg width={140} height={140} viewBox="0 0 140 140">
        <g transform="translate(70,70) rotate(-90)">
          {items.map((item, idx) => {
            const frac = item.employee_count / total;
            const len = frac * circ;
            const seg = (
              <circle
                key={idx}
                r={r}
                cx={0}
                cy={0}
                fill="transparent"
                stroke={PALETTE[idx % PALETTE.length]}
                strokeWidth={20}
                strokeDasharray={`${len} ${circ - len}`}
                strokeDashoffset={-offset}
              />
            );
            offset += len;
            return seg;
          })}
        </g>
        <text x="70" y="75" textAnchor="middle" fontSize="15" fontWeight="700" fill="#0f172a">
          {total}
        </text>
      </svg>
      <div style={{ display: "flex", flexDirection: "column", gap: 5, fontSize: 12 }}>
        {items.map((item, idx) => (
          <div key={idx} className="flex-row" style={{ gap: 6 }}>
            <span style={{ width: 10, height: 10, borderRadius: 2, background: PALETTE[idx % PALETTE.length], display: "inline-block" }} />
            <span>{item.bucket}</span>
            <strong>{item.employee_count} ({item.share_percent}%)</strong>
          </div>
        ))}
      </div>
    </div>
  );
}
