from app.core.database import Base
from tests.conftest import auth_headers, register_company


def test_all_24_tables_exist():
    expected = {
        "companies", "branches", "departments", "users", "employees", "employee_skills",
        "employee_resumes", "projects", "tasks", "task_assignments", "daily_task_records",
        "csv_imports", "csv_import_errors", "cameras", "camera_events", "activity_summaries",
        "performance_metrics", "performance_evaluations", "ai_recommendations",
        "training_records", "hr_reviews", "diversity_aggregates", "subscriptions", "audit_logs",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_tenant_isolation_and_rbac(client):
    comp_a = register_company(client, "Alpha Corp", "admin@alpha.test")
    comp_b = register_company(client, "Beta Corp", "admin@beta.test")

    hdr_a = auth_headers(comp_a["access_token"])
    hdr_b = auth_headers(comp_b["access_token"])

    # Create department & employee in Alpha
    d = client.post("/api/departments", json={"name": "Engineering"}, headers=hdr_a)
    assert d.status_code == 201
    emp = client.post(
        "/api/employees",
        json={"employee_code": "EMP001", "full_name": "Alice Smith", "email": "alice@alpha.test", "department_id": d.json()["id"]},
        headers=hdr_a,
    )
    assert emp.status_code == 201
    emp_id = emp.json()["id"]

    # Beta cannot read Alpha's employee or pass Alpha's company_id
    assert client.get(f"/api/employees/{emp_id}/profile", headers=hdr_b).status_code == 404
    assert client.get(f"/api/employees?company_id={comp_a['user']['company_id']}", headers=hdr_b).status_code == 403
    assert client.get("/api/employees", headers=hdr_b).json()["total"] == 0

    # Create employee user in Alpha and verify strict RBAC
    u_resp = client.post(
        "/api/auth/users",
        json={"email": "alice@alpha.test", "full_name": "Alice Smith", "password": "UserPass123!", "role": "employee"},
        headers=hdr_a,
    )
    assert u_resp.status_code == 201
    login_emp = client.post("/api/auth/login", json={"email": "alice@alpha.test", "password": "UserPass123!"}).json()
    hdr_emp = auth_headers(login_emp["access_token"])

    # Employee cannot create another employee or access diversity/company settings
    assert client.post("/api/employees", json={"employee_code": "EMP999", "full_name": "Hacker"}, headers=hdr_emp).status_code == 403
    assert client.get("/api/diversity", headers=hdr_emp).status_code == 403
    # Employee can view own profile
    assert client.get(f"/api/employees/{emp_id}/profile", headers=hdr_emp).status_code == 200

    # Re-login with whitespace-padded email & password change work cleanly
    relogin = client.post("/api/auth/login", json={"email": "  ALICE@alpha.test  ", "password": "UserPass123!"})
    assert relogin.status_code == 200
    chg = client.post("/api/auth/change-password?current_password=UserPass123!&new_password=NewUserPass123!", headers=hdr_emp)
    assert chg.status_code == 200
    assert client.post("/api/auth/login", json={"email": "alice@alpha.test", "password": "NewUserPass123!"}).status_code == 200
