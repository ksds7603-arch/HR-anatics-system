import io
import json
import pandas as pd
from tests.conftest import auth_headers, register_company


def test_csv_preview_validation_dedup_and_excel(client):
    comp = register_company(client, "Csv Corp", "csv@corp.test")
    hdr = auth_headers(comp["access_token"])

    client.post("/api/employees", json={"employee_code": "EMP001", "full_name": "John Doe"}, headers=hdr)

    csv_content = (
        "emp_id,task_title,category,work_date,deadline,assigned,completed,partial,task_complexity,priority,estimated_hours,actual_hours\n"
        "EMP001,Build ETL,Python,2026-12-01,2026-12-02,10,8,1,high,high,8,7.5\n"
        "EMP001,Build ETL,Python,2026-12-01,2026-12-02,10,8,1,high,high,8,7.5\n"
        "UNKNOWN,Bad Row,SQL,2026-12-01,2026-12-02,5,3,0,medium,medium,4,4\n"
        "EMP001,Negative Row,SQL,bad-date,2026-12-02,-2,0,0,low,low,2,2\n"
    ).encode("utf-8")

    prev = client.post("/api/csv/preview", files={"file": ("daily.csv", csv_content, "text/csv")}, headers=hdr)
    assert prev.status_code == 200
    assert prev.json()["total_rows"] == 4
    assert prev.json()["suggested_mapping"]["employee_id"] == "emp_id"

    mapping = {
        "employee_id": "emp_id",
        "task_name": "task_title",
        "task_category": "category",
        "assigned_date": "work_date",
        "deadline": "deadline",
        "assigned_quantity": "assigned",
        "completed_quantity": "completed",
        "partial_quantity": "partial",
        "task_complexity": "task_complexity",
        "priority": "priority",
        "estimated_hours": "estimated_hours",
        "actual_hours": "actual_hours",
    }
    up = client.post(
        "/api/csv/upload",
        files={"file": ("daily.csv", csv_content, "text/csv")},
        data={"column_mapping": json.dumps(mapping)},
        headers=hdr,
    )
    assert up.status_code == 201
    res = up.json()
    assert res["imported_rows"] == 1
    assert res["duplicate_rows"] == 1
    assert res["error_rows"] == 2

    errs = client.get(f"/api/csv/imports/{res['id']}/errors", headers=hdr).json()
    assert len(errs) == 2

    # Second upload of same valid row must detect duplicate
    up2 = client.post(
        "/api/csv/upload",
        files={"file": ("daily.csv", csv_content, "text/csv")},
        data={"column_mapping": json.dumps(mapping)},
        headers=hdr,
    ).json()
    assert up2["imported_rows"] == 0
    assert up2["duplicate_rows"] == 2

    # Excel upload test (.xlsx)
    buf = io.BytesIO()
    pd.DataFrame(
        [
            {
                "employee_id": "EMP001",
                "task_name": "Excel Audit",
                "task_category": "Excel",
                "assigned_date": "2026-12-02",
                "assigned_quantity": 5,
                "completed_quantity": 5,
                "task_complexity": "medium",
            }
        ]
    ).to_excel(buf, index=False)
    up_xlsx = client.post(
        "/api/csv/upload",
        files={"file": ("daily.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        headers=hdr,
    )
    assert up_xlsx.status_code == 201
    assert up_xlsx.json()["imported_rows"] == 1

    # Verify downloadable Excel sample template
    tpl = client.get("/api/csv/sample-template?fmt=xlsx", headers=hdr)
    assert tpl.status_code == 200
    assert tpl.content.startswith(b"PK")
