import io
import re
from docx import Document
from pypdf import PdfReader
from sqlalchemy.orm import Session
from app.core.storage import storage
from app.models.workforce import EmployeeResume, EmployeeSkill

KNOWN_SKILLS = [
    "Python", "SQL", "Excel", "Data Analysis", "Pandas", "NumPy", "Scikit-learn",
    "FastAPI", "React", "TypeScript", "JavaScript", "PostgreSQL", "Docker", "Kubernetes",
    "Power BI", "Tableau", "Machine Learning", "NLP", "Computer Vision", "OpenCV",
    "Quality Control", "CNC Operation", "Safety Compliance", "Inventory Management",
    "Supply Chain", "Lean Manufacturing", "Six Sigma", "Forklift Operation",
    "Project Management", "Agile", "Scrum", "Communication", "Leadership",
]

CERT_KEYWORDS = ("certified", "certification", "aws", "pmp", "six sigma", "osha", "iso", "scrum master")
EDU_KEYWORDS = ("b.tech", "b.e", "b.sc", "m.sc", "m.tech", "mba", "bachelor", "master", "diploma", "ph.d")


def extract_resume_text(file_name: str, data: bytes) -> tuple[str, str]:
    lower = file_name.lower()
    if lower.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        return text.strip(), "pdf"
    if lower.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts).strip(), "docx"
    raise ValueError("Unsupported resume format. Please upload PDF or DOCX.")


def parse_resume_structured(text: str) -> dict:
    lower = text.lower()
    skills = [s for s in KNOWN_SKILLS if re.search(rf"\b{re.escape(s.lower())}\b", lower)]

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    education = [ln for ln in lines if any(k in ln.lower() for k in EDU_KEYWORDS)][:5]
    certifications = [ln for ln in lines if any(k in ln.lower() for k in CERT_KEYWORDS)][:5]
    projects = [ln for ln in lines if ln.lower().startswith(("project", "- project", "• project"))][:5]
    roles = [
        ln
        for ln in lines
        if any(w in ln.lower() for w in ("engineer", "analyst", "manager", "supervisor", "operator", "developer", "lead"))
    ][:5]

    exp_match = re.findall(r"(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", lower)
    exp_years = max((float(x) for x in exp_match), default=0.0)

    return {
        "skills": skills,
        "education": education,
        "certifications": certifications,
        "projects": projects,
        "previous_roles": roles,
        "estimated_experience_years": exp_years,
    }


def save_and_parse_resume(
    db: Session,
    company_id: int,
    employee_id: int,
    user_id: int,
    file_name: str,
    data: bytes,
) -> EmployeeResume:
    text, file_type = extract_resume_text(file_name, data)
    parsed = parse_resume_structured(text)
    key, _ = storage.save_bytes(company_id, "resumes", file_name, data)

    resume = EmployeeResume(
        company_id=company_id,
        employee_id=employee_id,
        file_name=file_name,
        file_type=file_type,
        storage_key=key,
        extracted_text=text,
        parsed_data_json=parsed,
        hr_verified=False,
        uploaded_by=user_id,
    )
    db.add(resume)
    db.flush()

    existing = {
        s.skill_name.lower()
        for s in db.query(EmployeeSkill)
        .filter(EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == employee_id)
        .all()
    }
    for skill in parsed["skills"]:
        if skill.lower() not in existing:
            db.add(
                EmployeeSkill(
                    company_id=company_id,
                    employee_id=employee_id,
                    skill_name=skill,
                    category="Technical",
                    proficiency="Intermediate",
                    source="resume",
                    verified_by_hr=False,
                )
            )
            existing.add(skill.lower())

    db.flush()
    return resume
