import time
from datetime import date, timedelta
from tests.conftest import auth_headers, register_company


def test_reports_export_background_job_and_batch_load(client):
    comp = register_company(client, "Scale Corp", "scale@corp.test")
    hdr = auth_headers(comp["access_token"])

    # Create 25 employees and 250 task records (10 days each)
    lines = ["employee_id,employee_name,department,task_name,task_category,assigned_date,assigned_quantity,completed_quantity,task_complexity"]
    base = date.today() - timedelta(days=10)
    for e in range(1, 26):
        for d in range(10):
            day = (base + timedelta(days=d)).isoformat()
            lines.append(f"EMP{e:03d},Worker {e},Production,Line Task,Operations,{day},10,8,medium")

    t0 = time.perf_counter()
    up = client.post(
        "/api/csv/upload",
        files={"file": ("load_250.csv", "\n".join(lines).encode("utf-8"), "text/csv")},
        data={"auto_create_employees": "true"},
        headers=hdr,
    )
    elapsed = time.perf_counter() - t0
    assert up.status_code == 201
    assert up.json()["imported_rows"] == 250
    assert elapsed < 10.0

    # Background analysis job
    job = client.post("/api/analysis/run", headers=hdr).json()
    assert job["status"] == "completed"
    job_status = client.get(f"/api/analysis/jobs/{job['job_id']}", headers=hdr)
    assert job_status.status_code == 200

    # Dashboard & exports (CSV, XLSX, PDF)
    dash = client.get("/api/analysis/dashboard", headers=hdr).json()
    assert dash["kpis"]["total_employees"] == 25
    assert dash["kpis"]["assigned_tasks"] == 2500.0

    for fmt, prefix in (("csv", b"# Report:"), ("xlsx", b"PK"), ("pdf", b"%PDF")):
        rep = client.get(f"/api/reports/export?report_type=monthly&fmt={fmt}", headers=hdr)
        assert rep.status_code == 200
        assert rep.content.startswith(prefix)

    # Verify SPA frontend root serves cleanly when built
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "HR Analytics Employee Performance and Diversity Dashboard" in root_res.text

    # Verify demo seeder works in dev/test on a fresh company
    demo_comp = register_company(client, "Demo Co", "demo@co.test")
    demo_res = client.post("/api/analysis/seed-demo", headers=auth_headers(demo_comp["access_token"]))
    assert demo_res.status_code == 200
    assert demo_res.json()["employees_created"] == 10
    assert demo_res.json()["csv_imported_rows"] == 70
