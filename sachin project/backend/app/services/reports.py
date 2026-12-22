import io
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_report_bytes(
    title: str,
    period_label: str,
    methodology: str,
    rows: list[dict],
    fmt: str = "csv",
) -> tuple[bytes, str, str]:
    df = pd.DataFrame(rows) if rows else pd.DataFrame([{"notice": "No records found for selected period"}])
    fmt = fmt.lower()

    if fmt == "csv":
        header_comment = f"# Report: {title} | Period: {period_label} | Methodology: {methodology}\n"
        content = header_comment + df.to_csv(index=False)
        return content.encode("utf-8"), "text/csv", "csv"

    if fmt in ("xlsx", "excel"):
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, sheet_name="Report Data", index=False)
            meta = pd.DataFrame(
                [
                    {"Field": "Title", "Value": title},
                    {"Field": "Evaluation Period", "Value": period_label},
                    {"Field": "Calculation Methodology", "Value": methodology},
                ]
            )
            meta.to_excel(writer, sheet_name="Methodology", index=False)
        return (
            buf.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "xlsx",
        )

    if fmt == "pdf":
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(f"<b>{title}</b>", styles["Title"]),
            Paragraph(f"<b>Evaluation Period:</b> {period_label}", styles["Normal"]),
            Paragraph(f"<b>Methodology:</b> {methodology}", styles["Normal"]),
            Spacer(1, 12),
        ]
        cols = list(df.columns)[:7]
        table_data = [cols] + [[str(r.get(c, ""))[:28] for c in cols] for r in df.head(40).to_dict(orient="records")]
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ]
            )
        )
        elements.append(tbl)
        doc.build(elements)
        return buf.getvalue(), "application/pdf", "pdf"

    raise ValueError("Unsupported export format. Choose csv, xlsx, or pdf.")
