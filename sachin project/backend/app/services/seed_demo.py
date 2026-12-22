from datetime import date, timedelta
import io
import pandas as pd
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.security import encrypt_secret
from app.models.analytics import HrReview, TrainingRecord
from app.models.camera import Camera
from app.models.tenant import Branch, Department
from app.models.work import Project, Task, TaskAssignment
from app.models.workforce import Employee, EmployeeResume, EmployeeSkill
from app.services.ai_engine import compute_diversity_analytics, generate_recommendations
from app.services.camera_cv import record_camera_event_and_summarize
from app.services.csv_pipeline import import_tabular_records

DEMO_EMPLOYEES = [
    ("EMP001", "Aarav Sharma", "Engineering", "Senior Developer", "Full-Time", "Bengaluru", "Male", "25-34", 6.5, ["Python", "SQL", "FastAPI", "React"], "improving"),
    ("EMP002", "Priya Nair", "Engineering", "Data Analyst", "Full-Time", "Bengaluru", "Female", "25-34", 4.5, ["Python", "Excel", "Data Analysis"], "declining_gap"),
    ("EMP003", "Rohan Verma", "Manufacturing", "CNC Lead", "Full-Time", "Pune", "Male", "35-44", 9.0, ["CNC Operation", "Safety Compliance", "Lean Manufacturing"], "consistent"),
    ("EMP004", "Ananya Iyer", "Quality Assurance", "QA Specialist", "Full-Time", "Bengaluru", "Female", "25-34", 5.0, ["Quality Control", "Six Sigma", "Excel"], "improving"),
    ("EMP005", "Vikram Singh", "Warehouse", "Logistics Coordinator", "Full-Time", "Pune", "Male", "35-44", 7.5, ["Inventory Management", "Supply Chain", "Forklift Operation"], "consistent"),
    ("EMP006", "Sneha Kulkarni", "Engineering", "ML Engineer", "Full-Time", "Bengaluru", "Female", "25-34", 5.5, ["Python", "Scikit-learn", "Pandas", "NumPy"], "improving"),
    ("EMP007", "Karan Malhotra", "Manufacturing", "Machine Operator", "Contract", "Pune", "Male", "35-44", 3.0, ["Safety Compliance", "Excel"], "declining_overload"),
    ("EMP008", "Meera Krishnan", "Quality Assurance", "Compliance Analyst", "Full-Time", "Bengaluru", "Female", "35-44", 8.0, ["Quality Control", "Safety Compliance", "SQL"], "consistent"),
    ("EMP009", "Deepak Joshi", "Warehouse", "Dispatch Supervisor", "Full-Time", "Pune", "Male", "25-34", 4.0, ["Inventory Management", "Excel", "Communication"], "consistent"),
    ("EMP010", "Neha Gupta", "Quality Assurance", "BI Reporting Analyst", "Contract", "Bengaluru", "Female", "35-44", 6.0, ["SQL", "Excel", "Data Analysis"], "declining_gap"),
]


def seed_company_demo_data(db: Session, company_id: int, user_id: int) -> dict:
    if get_settings().environment == "production":
        raise PermissionError("Demo data seeding is strictly forbidden in production")

    # Branches
    branch_map = {b.name: b for b in db.query(Branch).filter(Branch.company_id == company_id).all()}
    for b_name, loc in (("HQ Campus", "Bengaluru"), ("Pune Plant", "Pune")):
        if b_name not in branch_map:
            b = Branch(company_id=company_id, name=b_name, location=loc, timezone="Asia/Kolkata")
            db.add(b)
            db.flush()
            branch_map[b_name] = b

    # Departments
    dept_map = {d.name: d for d in db.query(Department).filter(Department.company_id == company_id).all()}
    for d_name, cat, b_key in (
        ("Engineering", "Software & Data", "HQ Campus"),
        ("Manufacturing", "Production", "Pune Plant"),
        ("Warehouse", "Logistics", "Pune Plant"),
        ("Quality Assurance", "Compliance & Analytics", "HQ Campus"),
    ):
        if d_name not in dept_map:
            d = Department(company_id=company_id, branch_id=branch_map[b_key].id, name=d_name, category=cat)
            db.add(d)
            db.flush()
            dept_map[d_name] = d

    # Projects & Tasks
    proj = db.query(Project).filter(Project.company_id == company_id, Project.code == "PRJ-DEMO").first()
    if not proj:
        proj = Project(company_id=company_id, department_id=dept_map["Engineering"].id, code="PRJ-DEMO", name="Q4 Operations & Analytics Rollout", status="active")
        db.add(proj)
        db.flush()

    task_specs = [
        ("TSK-PY", "Python ETL Automation", "Python", ["Python", "SQL", "FastAPI"], "high"),
        ("TSK-QA", "Quality & Six Sigma Audit", "Quality Control", ["Quality Control", "Six Sigma"], "medium"),
        ("TSK-MFG", "CNC Production Batch", "CNC Operation", ["CNC Operation", "Safety Compliance"], "high"),
        ("TSK-WH", "Inventory & Dispatch Cycle", "Inventory Management", ["Inventory Management", "Supply Chain"], "medium"),
    ]
    task_map = {t.task_code: t for t in db.query(Task).filter(Task.company_id == company_id).all()}
    for t_code, title, cat, req_skills, comp in task_specs:
        if t_code not in task_map:
            t = Task(company_id=company_id, project_id=proj.id, task_code=t_code, title=title, category=cat, required_skills_json=req_skills, complexity=comp, estimated_hours=7.0)
            db.add(t)
            db.flush()
            task_map[t_code] = t

    # Employees, Resumes, Skills
    emp_map = {e.employee_code: e for e in db.query(Employee).filter(Employee.company_id == company_id).all()}
    created_employees = 0
    for code, name, dept_name, role, emp_type, loc, gender, age_grp, exp, skills, _profile in DEMO_EMPLOYEES:
        if code in emp_map:
            continue
        b_id = branch_map["HQ Campus"].id if loc == "Bengaluru" else branch_map["Pune Plant"].id
        emp = Employee(
            company_id=company_id,
            branch_id=b_id,
            department_id=dept_map[dept_name].id,
            employee_code=code,
            full_name=name,
            email=f"{code.lower()}@demo.local",
            designation=role,
            employment_type=emp_type,
            hire_date=date(2023 + (int(code[-2:]) % 3), 3, 15),
            location=loc,
            gender=gender,
            age_group=age_grp,
            experience_years=exp,
        )
        db.add(emp)
        db.flush()
        emp_map[code] = emp
        created_employees += 1

        db.add(
            EmployeeResume(
                company_id=company_id,
                employee_id=emp.id,
                file_name=f"{code.lower()}_resume.pdf",
                file_type="pdf",
                storage_key=f"demo/{code.lower()}_resume.pdf",
                extracted_text=f"{name} - {role} ({exp} yrs). Skills: {', '.join(skills)}",
                parsed_data_json={"skills": skills, "estimated_experience_years": exp, "education": ["B.Tech / B.Sc"]},
                hr_verified=True,
                uploaded_by=user_id,
            )
        )
        for sk in skills:
            db.add(
                EmployeeSkill(
                    company_id=company_id,
                    employee_id=emp.id,
                    skill_name=sk,
                    category="Technical",
                    proficiency="Advanced" if exp >= 6 else "Intermediate",
                    source="resume",
                    verified_by_hr=True,
                )
            )
        db.add(
            TaskAssignment(
                company_id=company_id,
                task_id=task_map["TSK-PY" if dept_name == "Engineering" else "TSK-MFG" if dept_name == "Manufacturing" else "TSK-WH" if dept_name == "Warehouse" else "TSK-QA"].id,
                employee_id=emp.id,
                assigned_date=date.today() - timedelta(days=7),
                deadline=date.today() + timedelta(days=3),
                assigned_quantity=10.0,
            )
        )
    db.flush()

    # 7-day Excel/CSV batch import (70 records -> populates daily/7d/30d trends cleanly!)
    rows = []
    base_day = date.today() - timedelta(days=6)
    dept_task = {
        "Engineering": ("Python ETL Automation", "Python", "high"),
        "Manufacturing": ("CNC Production Batch", "CNC Operation", "high"),
        "Warehouse": ("Inventory & Dispatch Cycle", "Inventory Management", "medium"),
        "Quality Assurance": ("Quality & Six Sigma Audit", "Tableau", "medium"),
    }
    for code, _name, dept_name, _role, _et, _loc, _g, _a, _exp, _skills, pattern in DEMO_EMPLOYEES:
        t_name, t_cat, comp = dept_task[dept_name]
        for day_idx in range(7):
            d = base_day + timedelta(days=day_idx)
            if pattern == "improving":
                done, blocked, act_h = min(10, 6 + day_idx), False, 7.5
            elif pattern == "declining_gap":
                done, blocked, act_h = max(3, 8 - day_idx), False, 8.5
            elif pattern == "declining_overload":
                done, blocked, act_h = max(3, 8 - day_idx), True, 10.5
            else:
                done, blocked, act_h = 8 + (day_idx % 2), False, 8.0
            rows.append(
                {
                    "employee_id": code,
                    "task_name": t_name,
                    "task_category": t_cat,
                    "assigned_date": d.isoformat(),
                    "deadline": (d + timedelta(days=1)).isoformat(),
                    "assigned_quantity": 10,
                    "completed_quantity": done,
                    "partial_quantity": 10 - done if done < 10 else 0,
                    "pending_quantity": 0,
                    "task_complexity": comp,
                    "priority": "high" if comp == "high" else "medium",
                    "estimated_hours": 8.0,
                    "actual_hours": act_h,
                    "dependencies_blocked": str(blocked).lower(),
                    "status": "completed" if done == 10 else "partial",
                }
            )
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame(rows).to_excel(writer, index=False)
    imp = import_tabular_records(db, company_id, user_id, "demo_10_employees_7days.xlsx", buf.getvalue())

    # Cameras + Today's Supporting Activity Summary for EMP001 & EMP003
    if db.query(Camera).filter(Camera.company_id == company_id).count() == 0:
        cam_office = Camera(
            company_id=company_id,
            branch_id=branch_map["HQ Campus"].id,
            department_id=dept_map["Engineering"].id,
            name="Local PC Webcam",
            work_zone="Workstation Zone",
            zone_type="office",
            protocol="LOCAL",
            stream_url_encrypted=encrypt_secret("local://0"),
            status="configured",
        )
        cam_plant = Camera(
            company_id=company_id,
            branch_id=branch_map["Pune Plant"].id,
            department_id=dept_map["Manufacturing"].id,
            name="Assembly Line Cam 1",
            work_zone="Assembly Zone A",
            zone_type="factory",
            protocol="RTSP",
            stream_url_encrypted=encrypt_secret("rtsp://192.168.1.50:554/stream1"),
            status="configured",
        )
        db.add_all([cam_office, cam_plant])
        db.flush()
        record_camera_event_and_summarize(db, company_id, cam_office, emp_map["EMP001"].id, "Workstation Zone", "authorized_workstation_task", 0.88, 2400)
        record_camera_event_and_summarize(db, company_id, cam_plant, emp_map["EMP003"].id, "Assembly Zone A", "machine_operation", 0.91, 3600)

    # Generate AI Recommendations, Diversity Aggregates, Sample Training & HR Review
    recs = generate_recommendations(db, company_id)
    div = compute_diversity_analytics(db, company_id, persist=True)

    if db.query(TrainingRecord).filter(TrainingRecord.company_id == company_id).count() == 0:
        db.add(TrainingRecord(company_id=company_id, employee_id=emp_map["EMP002"].id, topic="Tableau BI Dashboarding", target_skills_json=["Tableau"], assigned_by=user_id, due_date=date.today() + timedelta(days=21), status="assigned"))
        db.add(TrainingRecord(company_id=company_id, employee_id=emp_map["EMP007"].id, topic="CNC Setup & Preventive Maintenance", target_skills_json=["CNC Operation"], assigned_by=user_id, due_date=date.today() + timedelta(days=14), status="in_progress"))

    if db.query(HrReview).filter(HrReview.company_id == company_id).count() == 0:
        db.add(HrReview(company_id=company_id, employee_id=emp_map["EMP007"].id, reviewer_id=user_id, review_status="open", human_decision_notes="Check workload & machine dependency blocks on Line 2."))

    db.commit()
    return {
        "employees_created": created_employees,
        "total_employees": len(emp_map),
        "csv_imported_rows": imp.imported_rows,
        "recommendations_created": len(recs),
        "diversity_employees": div["total_active_employees"],
    }
