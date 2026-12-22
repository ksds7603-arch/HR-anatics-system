import io
from docx import Document
from tests.conftest import auth_headers, register_company


def test_resume_upload_skill_edit_and_compatibility(client):
    comp = register_company(client, "Skill Corp", "hr@skill.test")
    hdr = auth_headers(comp["access_token"])

    emp = client.post("/api/employees", json={"employee_code": "EMP010", "full_name": "Priya Nair"}, headers=hdr).json()
    emp_id = emp["id"]

    # Create a real DOCX resume in memory
    doc = Document()
    doc.add_paragraph("Priya Nair - Senior Data Analyst (5 years experience)")
    doc.add_paragraph("Education: B.Tech Computer Science")
    doc.add_paragraph("Skills: Python, SQL, Excel, Data Analysis, Pandas")
    doc.add_paragraph("Certification: AWS Certified Data Engineer")
    buf = io.BytesIO()
    doc.save(buf)

    up = client.post(
        f"/api/resumes/upload/{emp_id}",
        files={"file": ("priya_resume.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        headers=hdr,
    )
    assert up.status_code == 201
    parsed = up.json()["parsed_data_json"]
    assert "Python" in parsed["skills"]
    assert parsed["estimated_experience_years"] == 5.0

    # Upload task records requiring Python, SQL, and Tableau (Tableau missing!)
    csv_data = (
        "employee_id,task_name,task_category,assigned_date,assigned_quantity,completed_quantity\n"
        "EMP010,Python ETL,Python,2026-12-01,10,9\n"
        "EMP010,Tableau BI,Tableau,2026-12-02,8,5\n"
    ).encode("utf-8")
    client.post("/api/csv/upload", files={"file": ("tasks.csv", csv_data, "text/csv")}, headers=hdr)

    compat = client.get(f"/api/resumes/employee/{emp_id}/compatibility", headers=hdr).json()
    assert "Python" in compat["skills_match"]
    assert "Tableau" in compat["missing_skills"]

    # HR/employee updates skills to add Tableau and mark verified
    patched = client.put(
        f"/api/resumes/employee/{emp_id}/skills",
        json={
            "hr_verified": True,
            "skills": [
                {"skill_name": "Python", "proficiency": "Expert", "verified_by_hr": True},
                {"skill_name": "Tableau", "proficiency": "Intermediate", "verified_by_hr": True},
            ],
        },
        headers=hdr,
    )
    assert patched.status_code == 200
    compat2 = client.get(f"/api/resumes/employee/{emp_id}/compatibility", headers=hdr).json()
    assert "Tableau" in compat2["skills_match"]
    assert compat2["missing_skills"] == []
