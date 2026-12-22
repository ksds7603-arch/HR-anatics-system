from datetime import date, timedelta
from tests.conftest import auth_headers, register_company


def test_insufficient_data_guardrail_trends_and_recommendations(client):
    comp = register_company(client, "AI Corp", "ai@corp.test")
    hdr = auth_headers(comp["access_token"])

    emp = client.post("/api/employees", json={"employee_code": "EMP001", "full_name": "Ravi Kumar"}, headers=hdr).json()
    emp_id = emp["id"]

    # Only 2 days of data -> MUST return Insufficient Data for Reliable Assessment
    base_day = date.today() - timedelta(days=6)
    csv_2d = (
        "employee_id,task_name,task_category,assigned_date,assigned_quantity,completed_quantity\n"
        f"EMP001,Assembly,Operations,{base_day.isoformat()},10,5\n"
        f"EMP001,Assembly,Operations,{(base_day + timedelta(days=1)).isoformat()},10,4\n"
    ).encode("utf-8")
    client.post("/api/csv/upload", files={"file": ("two_days.csv", csv_2d, "text/csv")}, headers=hdr)

    ev_short = client.get(f"/api/performance/employee/{emp_id}/evaluation?period_type=30d", headers=hdr).json()
    assert ev_short["is_sufficient_data"] is False
    assert ev_short["assessment_label"] == "Insufficient Data for Reliable Assessment"

    # Add 4 more declining days -> reaches 6 days (>= 5 threshold)
    lines = ["employee_id,task_name,task_category,assigned_date,assigned_quantity,completed_quantity,dependencies_blocked"]
    for i, comp_qty in enumerate([8, 7, 5, 3], start=2):
        d = (base_day + timedelta(days=i)).isoformat()
        lines.append(f"EMP001,Assembly,Operations,{d},10,{comp_qty},true")
    client.post("/api/csv/upload", files={"file": ("more_days.csv", "\n".join(lines).encode("utf-8"), "text/csv")}, headers=hdr)

    ev_full = client.get(f"/api/performance/employee/{emp_id}/evaluation?period_type=30d", headers=hdr).json()
    assert ev_full["is_sufficient_data"] is True
    assert ev_full["days_with_data"] == 6

    recs = client.post(f"/api/recommendations/generate?employee_id={emp_id}", headers=hdr).json()
    assert len(recs) >= 1
    for r in recs:
        assert r["hr_verification_status"] == "pending_review"
        assert r["supporting_evidence_json"]
        assert r["possible_explanations_json"]

    # HR verifies recommendation (human-in-the-loop)
    ver = client.patch(
        f"/api/recommendations/{recs[0]['id']}/verify",
        json={"hr_verification_status": "approved", "notes": "Confirmed training plan"},
        headers=hdr,
    )
    assert ver.status_code == 200
    assert ver.json()["hr_verification_status"] == "approved"
