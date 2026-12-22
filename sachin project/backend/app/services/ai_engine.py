from collections import Counter
from datetime import date, timedelta
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.models.analytics import (
    AiRecommendation,
    DiversityAggregate,
    PerformanceEvaluation,
    PerformanceMetric,
)
from app.models.camera import ActivitySummary
from app.models.tenant import Company, Department
from app.models.work import DailyTaskRecord, Task
from app.models.workforce import Employee, EmployeeSkill

COMPLEXITY_WEIGHTS = {"low": 0.8, "medium": 1.0, "high": 1.35, "critical": 1.6}
PRIORITY_WEIGHTS = {"low": 0.9, "medium": 1.0, "high": 1.2, "urgent": 1.35}
INSUFFICIENT_LABEL = "Insufficient Data for Reliable Assessment"


def _company_min_days(db: Session, company_id: int) -> int:
    comp = db.get(Company, company_id)
    if comp and isinstance(comp.settings_json, dict) and comp.settings_json.get("min_evaluation_days"):
        return int(comp.settings_json["min_evaluation_days"])
    return get_settings().min_evaluation_days


def _company_diversity_threshold(db: Session, company_id: int) -> int:
    comp = db.get(Company, company_id)
    if comp and isinstance(comp.settings_json, dict) and comp.settings_json.get("diversity_min_group_size"):
        return max(3, int(comp.settings_json["diversity_min_group_size"]))
    return get_settings().diversity_min_group_size


# 1. Daily Performance Engine
def recompute_employee_daily_metric(
    db: Session, company_id: int, employee_id: int, target_date: date
) -> PerformanceMetric | None:
    rows = (
        db.query(DailyTaskRecord)
        .filter(
            DailyTaskRecord.company_id == company_id,
            DailyTaskRecord.employee_id == employee_id,
            DailyTaskRecord.record_date == target_date,
        )
        .all()
    )
    if not rows:
        return None

    active_rows = [r for r in rows if not r.on_leave]
    if not active_rows:
        active_rows = rows

    assigned = sum(r.assigned_quantity for r in active_rows)
    completed = sum(r.completed_quantity for r in active_rows)
    partial = sum(r.partial_quantity for r in active_rows)
    pending = sum(r.pending_quantity for r in active_rows)

    weighted_assigned = 0.0
    weighted_done = 0.0
    on_time_hits = 0.0
    efficiency_scores: list[float] = []
    constraint_mitigations: list[float] = []

    for r in active_rows:
        cw = COMPLEXITY_WEIGHTS.get(r.task_complexity, 1.0)
        pw = PRIORITY_WEIGHTS.get(r.priority, 1.0)
        weight = cw * pw
        weighted_assigned += r.assigned_quantity * weight
        weighted_done += (r.completed_quantity + 0.5 * r.partial_quantity) * weight

        if r.deadline is None or r.record_date <= r.deadline:
            on_time_hits += r.completed_quantity + 0.5 * r.partial_quantity

        if r.estimated_hours > 0 and r.actual_hours > 0:
            efficiency_scores.append(min(1.15, r.estimated_hours / r.actual_hours))
        else:
            efficiency_scores.append(1.0)

        mitigation = 0.0
        if r.dependencies_blocked:
            mitigation += 0.12
        if r.resource_constrained:
            mitigation += 0.12
        if r.on_leave:
            mitigation += 0.25
        constraint_mitigations.append(mitigation)

    completion_rate = round(min(1.0, (completed + 0.5 * partial) / assigned) * 100, 2) if assigned > 0 else 0.0
    weighted_ratio = min(1.0, weighted_done / weighted_assigned) if weighted_assigned > 0 else 0.0
    on_time_ratio = min(1.0, on_time_hits / max(assigned, 1e-6))
    eff_score = float(np.mean(efficiency_scores)) if efficiency_scores else 1.0
    mitigation_bonus = float(np.mean(constraint_mitigations)) if constraint_mitigations else 0.0

    raw_score = (0.60 * weighted_ratio + 0.25 * on_time_ratio + 0.15 * min(1.0, eff_score) + mitigation_bonus) * 100.0
    weighted_score = round(min(100.0, max(0.0, raw_score)), 2)

    total_hours = sum(r.actual_hours or r.estimated_hours for r in active_rows)
    workload_index = round(max(0.25, total_hours / 8.0), 2) if total_hours > 0 else round(max(0.5, assigned / 10.0), 2)

    cam_rows = (
        db.query(ActivitySummary)
        .filter(
            ActivitySummary.company_id == company_id,
            ActivitySummary.employee_id == employee_id,
            ActivitySummary.summary_date == target_date,
        )
        .all()
    )
    cam_ratio = round(float(np.mean([c.task_relevant_ratio for c in cam_rows])), 3) if cam_rows else None
    data_source = "csv+camera" if cam_ratio is not None else "csv"

    metric = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.company_id == company_id,
            PerformanceMetric.employee_id == employee_id,
            PerformanceMetric.metric_date == target_date,
        )
        .first()
    )
    if not metric:
        metric = PerformanceMetric(company_id=company_id, employee_id=employee_id, metric_date=target_date)
        db.add(metric)

    metric.assigned_tasks = round(assigned, 2)
    metric.completed_tasks = round(completed, 2)
    metric.partial_tasks = round(partial, 2)
    metric.pending_tasks = round(pending, 2)
    metric.completion_rate = completion_rate
    metric.on_time_rate = round(on_time_ratio * 100, 2)
    metric.complexity_weighted_score = weighted_score
    metric.workload_index = workload_index
    metric.camera_supporting_ratio = cam_ratio
    metric.data_source = data_source
    db.flush()
    return metric


# 2. Historical Performance & 6. Performance Trend Engine
def evaluate_employee_period(
    db: Session,
    company_id: int,
    employee_id: int,
    period_type: str = "30d",
    start_date: date | None = None,
    end_date: date | None = None,
    persist: bool = True,
) -> PerformanceEvaluation:
    if end_date is None:
        end_date = date.today()
    if start_date is None:
        days_map = {"daily": 0, "7d": 6, "10d": 9, "30d": 29}
        start_date = end_date - timedelta(days=days_map.get(period_type, 29))

    metrics = (
        db.query(PerformanceMetric)
        .filter(
            PerformanceMetric.company_id == company_id,
            PerformanceMetric.employee_id == employee_id,
            PerformanceMetric.metric_date >= start_date,
            PerformanceMetric.metric_date <= end_date,
        )
        .order_by(PerformanceMetric.metric_date.asc())
        .all()
    )
    min_days = _company_min_days(db, company_id)
    days_with_data = len(metrics)
    sufficient = days_with_data >= min_days

    if not metrics:
        avg_comp, avg_score, avg_ontime, slope = 0.0, 0.0, 0.0, 0.0
        trend = "insufficient_data"
        label = INSUFFICIENT_LABEL
    else:
        df = pd.DataFrame(
            [
                {
                    "idx": i,
                    "completion": m.completion_rate,
                    "score": m.complexity_weighted_score,
                    "on_time": m.on_time_rate,
                }
                for i, m in enumerate(metrics)
            ]
        )
        avg_comp = round(float(df["completion"].mean()), 2)
        avg_score = round(float(df["score"].mean()), 2)
        avg_ontime = round(float(df["on_time"].mean()), 2)

        if not sufficient:
            slope = 0.0
            trend = "insufficient_data"
            label = INSUFFICIENT_LABEL
        else:
            reg = LinearRegression().fit(df[["idx"]], df["score"])
            slope = round(float(reg.coef_[0]), 3)
            if slope >= 0.8:
                trend = "improving"
            elif slope <= -0.8:
                trend = "declining"
            else:
                trend = "consistent"

            if avg_score >= 82:
                label = "High Performing"
            elif avg_score >= 65:
                label = "Solid / On Track"
            else:
                label = "Needs Support / Review"

    evaluation = PerformanceEvaluation(
        company_id=company_id,
        employee_id=employee_id,
        period_type=period_type,
        start_date=start_date,
        end_date=end_date,
        days_with_data=days_with_data,
        is_sufficient_data=sufficient,
        assessment_label=label,
        avg_completion_rate=avg_comp,
        avg_weighted_score=avg_score,
        on_time_rate=avg_ontime,
        trend_direction=trend,
        trend_slope=slope,
        methodology_notes=(
            f"Complexity-weighted score (60% complexity/priority completion, 25% deadline adherence, "
            f"15% hours efficiency + blocker mitigation). Minimum reliable window: {min_days} days."
        ),
    )
    if persist:
        db.add(evaluation)
        db.flush()
    return evaluation


# 3. Task Complexity Engine
def analyze_task_complexity(db: Session, company_id: int) -> list[dict]:
    rows = db.query(DailyTaskRecord).filter(DailyTaskRecord.company_id == company_id).all()
    if not rows:
        return []
    df = pd.DataFrame(
        [
            {
                "category": r.task_category,
                "complexity": r.task_complexity,
                "assigned": r.assigned_quantity,
                "completed": r.completed_quantity,
                "est_hours": r.estimated_hours,
                "act_hours": r.actual_hours,
                "blocked": int(r.dependencies_blocked or r.resource_constrained),
            }
            for r in rows
        ]
    )
    grouped = df.groupby(["category", "complexity"], as_index=False).sum(numeric_only=True)
    results = []
    for _, row in grouped.iterrows():
        assigned = float(row["assigned"]) or 1.0
        results.append(
            {
                "task_category": row["category"],
                "task_complexity": row["complexity"],
                "total_assigned": round(float(row["assigned"]), 2),
                "completion_rate": round(min(1.0, float(row["completed"]) / assigned) * 100, 2),
                "avg_hour_ratio": round(float(row["act_hours"]) / max(float(row["est_hours"]), 1.0), 2),
                "constraint_incidents": int(row["blocked"]),
            }
        )
    return results


# 4 & 5. Resume Analysis + Skills Matching Engine
def compute_skills_compatibility(db: Session, company_id: int, employee_id: int) -> dict:
    emp_skills_rows = (
        db.query(EmployeeSkill)
        .filter(EmployeeSkill.company_id == company_id, EmployeeSkill.employee_id == employee_id)
        .all()
    )
    emp_skills = [s.skill_name.strip() for s in emp_skills_rows if s.skill_name.strip()]
    emp_skills_lower = {s.lower(): s for s in emp_skills}

    task_rows = (
        db.query(DailyTaskRecord)
        .filter(DailyTaskRecord.company_id == company_id, DailyTaskRecord.employee_id == employee_id)
        .all()
    )
    catalog_tasks = db.query(Task).filter(Task.company_id == company_id).all()

    required_skills: list[str] = []
    task_corpus: list[str] = []
    for r in task_rows:
        task_corpus.append(f"{r.task_name} {r.task_category}")
        if r.task_category and r.task_category.lower() != "general":
            required_skills.append(r.task_category)
    for t in catalog_tasks:
        if any(t.title.lower() in r.task_name.lower() or t.id == r.task_id for r in task_rows):
            required_skills.extend(t.required_skills_json or [])

    req_unique = list(dict.fromkeys(s.strip() for s in required_skills if s and s.strip()))
    matched = [s for s in req_unique if s.lower() in emp_skills_lower]
    missing = [s for s in req_unique if s.lower() not in emp_skills_lower]

    semantic_similarity = 0.0
    if emp_skills and task_corpus:
        docs = [" ".join(emp_skills), " ".join(task_corpus)]
        vec = TfidfVectorizer().fit_transform(docs)
        semantic_similarity = float(cosine_similarity(vec[0:1], vec[1:2])[0][0])

    overlap_score = (len(matched) / len(req_unique)) if req_unique else (1.0 if emp_skills else 0.0)
    compatibility_score = round((0.65 * overlap_score + 0.35 * semantic_similarity) * 100, 2)

    # Suggest alternative roles/tasks from company task catalog matching employee's skills
    alt_suggestions: list[dict] = []
    if emp_skills and catalog_tasks:
        emp_set = {s.lower() for s in emp_skills}
        for t in catalog_tasks:
            req = [x.lower() for x in (t.required_skills_json or [])]
            if not req:
                continue
            hit = len(emp_set.intersection(req))
            if hit > 0:
                alt_suggestions.append(
                    {
                        "task_or_role": t.title,
                        "category": t.category,
                        "match_score": round((hit / len(req)) * 100, 1),
                    }
                )
        alt_suggestions.sort(key=lambda x: x["match_score"], reverse=True)

    return {
        "employee_id": employee_id,
        "employee_skills": emp_skills,
        "required_task_skills": req_unique,
        "skills_match": matched,
        "missing_skills": missing,
        "compatibility_score": compatibility_score,
        "training_recommendations": [f"Targeted upskilling in {m}" for m in missing[:5]],
        "alternative_role_suggestions": alt_suggestions[:5],
        "advisory_note": "Resume skills and task matching are advisory; verified performance records remain authoritative.",
    }


# 7. Diversity Analytics Engine (strictly isolated from individual performance!)
def compute_diversity_analytics(db: Session, company_id: int, persist: bool = True) -> dict:
    employees = (
        db.query(Employee)
        .filter(Employee.company_id == company_id, Employee.is_active.is_(True))
        .all()
    )
    depts = {d.id: d.name for d in db.query(Department).filter(Department.company_id == company_id).all()}
    threshold = _company_diversity_threshold(db, company_id)
    total = len(employees)

    def _bucketize(values: list[str], sensitive: bool) -> list[dict]:
        counts = Counter(values)
        items = []
        suppressed_count = 0
        for label, cnt in sorted(counts.items()):
            if sensitive and 0 < cnt < threshold and label != "Not Disclosed":
                suppressed_count += cnt
                continue
            items.append(
                {
                    "bucket": label,
                    "employee_count": cnt,
                    "share_percent": round((cnt / total) * 100, 2) if total else 0.0,
                    "suppressed_for_privacy": False,
                }
            )
        if suppressed_count > 0:
            items.append(
                {
                    "bucket": f"Suppressed (<{threshold} employees)",
                    "employee_count": suppressed_count,
                    "share_percent": round((suppressed_count / total) * 100, 2) if total else 0.0,
                    "suppressed_for_privacy": True,
                }
            )
        return items

    exp_buckets = []
    hire_years = []
    for e in employees:
        if e.experience_years < 2:
            exp_buckets.append("0-2 yrs")
        elif e.experience_years < 5:
            exp_buckets.append("2-5 yrs")
        elif e.experience_years < 10:
            exp_buckets.append("5-10 yrs")
        else:
            exp_buckets.append("10+ yrs")
        if e.hire_date:
            hire_years.append(str(e.hire_date.year))

    distributions = {
        "department": _bucketize([depts.get(e.department_id, "Unassigned") for e in employees], False),
        "designation": _bucketize([e.designation or "Unspecified" for e in employees], False),
        "gender": _bucketize([e.gender or "Not Disclosed" for e in employees], True),
        "age_group": _bucketize([e.age_group or "Not Disclosed" for e in employees], True),
        "experience": _bucketize(exp_buckets, False),
        "employment_type": _bucketize([e.employment_type or "Unspecified" for e in employees], False),
        "location": _bucketize([e.location or "Unspecified" for e in employees], False),
        "hiring_year": _bucketize(hire_years, False) if hire_years else [],
    }

    if persist:
        today = date.today()
        db.query(DiversityAggregate).filter(
            DiversityAggregate.company_id == company_id,
            DiversityAggregate.snapshot_date == today,
        ).delete()
        for dim, buckets in distributions.items():
            for b in buckets:
                db.add(
                    DiversityAggregate(
                        company_id=company_id,
                        snapshot_date=today,
                        dimension=dim,
                        bucket=b["bucket"],
                        employee_count=b["employee_count"],
                        share_percent=b["share_percent"],
                        suppressed_for_privacy=b["suppressed_for_privacy"],
                    )
                )
        db.flush()

    return {
        "total_active_employees": total,
        "privacy_min_group_size": threshold,
        "isolation_policy": "Diversity data is strictly aggregated and excluded from individual performance and AI scoring.",
        "distributions": distributions,
    }


# 8. AI Recommendation Engine (3 options with evidence, explanations, confidence, human review)
def generate_recommendations(db: Session, company_id: int, employee_id: int | None = None) -> list[AiRecommendation]:
    q = db.query(Employee).filter(Employee.company_id == company_id, Employee.is_active.is_(True))
    if employee_id is not None:
        q = q.filter(Employee.id == employee_id)
    employees = q.all()
    created: list[AiRecommendation] = []

    for emp in employees:
        eval_res = evaluate_employee_period(db, company_id, emp.id, period_type="30d", persist=False)
        compat = compute_skills_compatibility(db, company_id, emp.id)
        records = (
            db.query(DailyTaskRecord)
            .filter(DailyTaskRecord.company_id == company_id, DailyTaskRecord.employee_id == emp.id)
            .all()
        )
        metrics = (
            db.query(PerformanceMetric)
            .filter(PerformanceMetric.company_id == company_id, PerformanceMetric.employee_id == emp.id)
            .all()
        )
        sources = sorted({m.data_source for m in metrics}) or ["csv"]
        if compat["employee_skills"]:
            sources.append("resume_skills")

        blocked_count = sum(1 for r in records if r.dependencies_blocked or r.resource_constrained)
        avg_workload = round(float(np.mean([m.workload_index for m in metrics])), 2) if metrics else 1.0
        period_str = f"{eval_res.start_date.isoformat()} to {eval_res.end_date.isoformat()} ({eval_res.days_with_data}d)"

        # Option 1: TRAINING REQUIRED
        if compat["missing_skills"] or (eval_res.is_sufficient_data and eval_res.avg_weighted_score < 72):
            missing_list = compat["missing_skills"] or ["Task Execution & Estimation"]
            rec = AiRecommendation(
                company_id=company_id,
                employee_id=emp.id,
                recommendation_type="training_required",
                evaluation_period=period_str,
                data_sources_json=sources,
                performance_summary=f"Avg weighted score {eval_res.avg_weighted_score}%, completion {eval_res.avg_completion_rate}%.",
                identified_concern=f"Skill gaps or recurring execution friction detected in: {', '.join(missing_list[:4])}.",
                supporting_evidence_json=[
                    f"Skills compatibility: {compat['compatibility_score']}%",
                    f"Missing skills: {', '.join(missing_list[:4])}",
                    f"Evaluated days: {eval_res.days_with_data}",
                ],
                possible_explanations_json=[
                    "Newly assigned tooling or workflow outside prior resume experience",
                    "High task complexity without structured onboarding",
                ],
                confidence_level=round(min(0.92, 0.55 + 0.05 * eval_res.days_with_data), 2),
                recommended_action=f"Assign targeted 14-30 day training in {', '.join(missing_list[:3])}.",
                hr_verification_status="pending_review",
            )
            db.add(rec)
            created.append(rec)

        # Option 2: ROLE OR TASK CHANGE
        if compat["alternative_role_suggestions"] and compat["compatibility_score"] < 65 and compat["employee_skills"]:
            best_alt = compat["alternative_role_suggestions"][0]
            rec = AiRecommendation(
                company_id=company_id,
                employee_id=emp.id,
                recommendation_type="role_or_task_change",
                evaluation_period=period_str,
                data_sources_json=sources,
                performance_summary=f"Current task-skill compatibility is {compat['compatibility_score']}%; alternative match is {best_alt['match_score']}%.",
                identified_concern="Strong verified skills under-utilized in current task assignments.",
                supporting_evidence_json=[
                    f"Strongest skills: {', '.join(compat['employee_skills'][:5])}",
                    f"Suggested alignment: {best_alt['task_or_role']} ({best_alt['match_score']}% match)",
                ],
                possible_explanations_json=[
                    "Temporary project allocation mismatch",
                    "Role evolved faster than task assignment updates",
                ],
                confidence_level=round(min(0.88, 0.5 + 0.004 * best_alt["match_score"]), 2),
                recommended_action=f"Evaluate reassignment toward {best_alt['task_or_role']} ({best_alt['category']}).",
                hr_verification_status="pending_review",
            )
            db.add(rec)
            created.append(rec)

        # Option 3: HR REVIEW (only when sufficient data threshold is met!)
        if eval_res.is_sufficient_data and (eval_res.trend_direction == "declining" or eval_res.avg_weighted_score < 62):
            explanations = []
            if avg_workload > 1.2:
                explanations.append(f"Elevated workload index ({avg_workload}x standard capacity)")
            if blocked_count > 0:
                explanations.append(f"{blocked_count} task records flagged dependency or resource constraints")
            if not explanations:
                explanations.append("Possible shift change, unclear task scope, or unrecorded leave")

            rec = AiRecommendation(
                company_id=company_id,
                employee_id=emp.id,
                recommendation_type="hr_review",
                evaluation_period=period_str,
                data_sources_json=sources,
                performance_summary=f"Trend: {eval_res.trend_direction} (slope {eval_res.trend_slope}/day), avg score {eval_res.avg_weighted_score}%.",
                identified_concern="Sustained performance decline or repeated incomplete tasks requiring human context.",
                supporting_evidence_json=[
                    f"{eval_res.days_with_data} evaluated days (meets >= {_company_min_days(db, company_id)}d threshold)",
                    f"Avg workload index: {avg_workload}",
                    f"Dependency/resource blocks: {blocked_count}",
                ],
                possible_explanations_json=explanations,
                confidence_level=round(min(0.9, 0.6 + 0.02 * eval_res.days_with_data), 2),
                recommended_action="Schedule supportive HR & manager check-in to review workload, blockers, and goals. No automated adverse action.",
                hr_verification_status="pending_review",
            )
            db.add(rec)
            created.append(rec)

    db.flush()
    return created
