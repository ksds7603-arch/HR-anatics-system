import io
from reportlab.pdfgen import canvas
from tests.conftest import auth_headers, register_company


def test_org_projects_tasks_pdf_resume_training_hr_review_and_audit(client):
    comp = register_company(client, "FullFlow Corp", "admin@fullflow.test")
    hdr = auth_headers(comp["access_token"])

    # Branch, Department, Employee, User account for Employee
    br = client.post("/api/companies/branches", json={"name": "Plant 1", "location": "Pune"}, headers=hdr)
    assert br.status_code == 201
    dept = client.post("/api/departments", json={"name": "Data Ops", "branch_id": br.json()["id"]}, headers=hdr)
    assert dept.status_code == 201

    u_emp = client.post(
        "/api/auth/users",
        json={"email": "maya@fullflow.test", "full_name": "Maya Rao", "password": "EmployeePass123!", "role": "employee"},
        headers=hdr,
    ).json()

    emp = client.post(
        "/api/employees",
        json={
            "employee_code": "EMP050",
            "full_name": "Maya Rao",
            "email": "maya@fullflow.test",
            "department_id": dept.json()["id"],
            "branch_id": br.json()["id"],
            "user_id": u_emp["id"],
            "designation": "Data Analyst",
        },
        headers=hdr,
    ).json()
    emp_id = emp["id"]

    # Project, Task, Assignment
    proj = client.post("/api/projects", json={"code": "PRJ-10", "name": "Analytics Migration"}, headers=hdr)
    assert proj.status_code == 201
    task = client.post(
        "/api/tasks",
        json={
            "task_code": "TSK-101",
            "title": "Python Reporting Pipeline",
            "project_id": proj.json()["id"],
            "category": "Python",
            "required_skills_json": ["Python", "SQL"],
            "complexity": "high",
            "estimated_hours": 6,
        },
        headers=hdr,
    )
    assert task.status_code == 201
    assign = client.post(
        "/api/tasks/assignments",
        json={"task_id": task.json()["id"], "employee_id": emp_id, "assigned_date": "2026-12-01"},
        headers=hdr,
    )
    assert assign.status_code == 201

    # PDF Resume Upload & Parsing
    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.drawString(72, 750, "Maya Rao - Data Analyst with 4 years experience")
    c.drawString(72, 730, "Education: M.Sc Data Science")
    c.drawString(72, 710, "Skills: Python, SQL, FastAPI, Machine Learning")
    c.save()
    pdf_up = client.post(
        f"/api/resumes/upload/{emp_id}",
        files={"file": ("maya_resume.pdf", pdf_buf.getvalue(), "application/pdf")},
        headers=hdr,
    )
    assert pdf_up.status_code == 201
    assert "Python" in pdf_up.json()["parsed_data_json"]["skills"]

    # Training record lifecycle
    tr = client.post(
        "/api/training",
        json={"employee_id": emp_id, "topic": "Advanced SQL Optimization", "target_skills_json": ["SQL"]},
        headers=hdr,
    )
    assert tr.status_code == 201
    tr_upd = client.patch(f"/api/training/{tr.json()['id']}", json={"status": "completed", "completion_notes": "Passed"}, headers=hdr)
    assert tr_upd.status_code == 200
    assert tr_upd.json()["status"] == "completed"

    # HR Review & Employee explanation workflow
    hr_rev = client.post(
        "/api/hr/reviews",
        json={"employee_id": emp_id, "human_decision_notes": "Discuss Q4 sprint scope"},
        headers=hdr,
    )
    assert hr_rev.status_code == 201
    rev_id = hr_rev.json()["id"]

    emp_token = client.post("/api/auth/login", json={"email": "maya@fullflow.test", "password": "EmployeePass123!"}).json()["access_token"]
    emp_hdr = auth_headers(emp_token)

    expl = client.patch(f"/api/hr/reviews/{rev_id}", json={"employee_explanation": "Waiting on upstream schema"}, headers=emp_hdr)
    assert expl.status_code == 200
    assert expl.json()["employee_explanation"] == "Waiting on upstream schema"

    # Verify Audit Logs captured security events
    logs = client.get("/api/auth/audit-logs", headers=hdr).json()
    assert len(logs) >= 2
