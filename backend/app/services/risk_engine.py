from datetime import date, datetime, timezone
from typing import Any


def analyze_project_risks(
    project: Any,
    tasks: list[Any],
    milestones: list[Any],
    feedback_list: list[Any],
    security_assessment: Any | None = None,
    github_connection: Any | None = None,
) -> dict[str, Any]:
    """Transparent rule-based project risk analyzer.
    Never claims predictive accuracy without validated historical data.
    """
    today = date.today()
    active_tasks = [t for t in tasks if not getattr(t, "is_deleted", False)]
    total_tasks = len(active_tasks)
    done_tasks = [t for t in active_tasks if t.status == "DONE"]
    overdue_tasks = [t for t in active_tasks if t.due_date and t.due_date < today and t.status != "DONE"]
    delayed_milestones = [
        m for m in milestones if m.status == "DELAYED" or (m.due_date and m.due_date < today and m.status not in ("APPROVED", "DONE"))
    ]
    unresolved_feedback = [f for f in feedback_list if not f.is_resolved]

    completion_rate = round((len(done_tasks) / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0
    days_elapsed = max(1, (datetime.now(timezone.utc).date() - project.created_at.date()).days) if project.created_at else 1
    total_days = max(28, int(project.estimated_duration_weeks or 16) * 7)
    remaining_days = max(0, total_days - days_elapsed)

    risk_items: list[dict[str, Any]] = []
    recommendations: list[str] = []
    risk_score = 15.0

    # 1. Schedule Risk
    if overdue_tasks or delayed_milestones:
        pts = min(35.0, len(overdue_tasks) * 8.0 + len(delayed_milestones) * 12.0)
        risk_score += pts
        risk_items.append(
            {
                "category": "Schedule Risk",
                "severity": "HIGH" if pts >= 20 else "MEDIUM",
                "title": f"{len(overdue_tasks)} overdue task(s) and {len(delayed_milestones)} delayed milestone(s)",
                "evidence": "Detected tasks/milestones past due date without completion or approval.",
                "recommended_action": "Run Adaptive Roadmap proposal to rebalance downstream dependencies.",
            }
        )
        recommendations.append("Generate and review an Adaptive Roadmap proposal to shift dependent deliverables.")

    # 2. Task Velocity & Execution Risk
    if total_tasks == 0 or (days_elapsed > 14 and completion_rate < 20.0):
        risk_score += 18.0
        risk_items.append(
            {
                "category": "Team & Velocity Risk",
                "severity": "MEDIUM",
                "title": "Low observable task throughput",
                "evidence": f"Total tracked tasks: {total_tasks}; completion rate: {completion_rate}%.",
                "recommended_action": "Break current milestone into 2-4 day actionable Kanban tasks with assignees.",
            }
        )
        recommendations.append("Decompose active milestones into small, assigned Kanban tasks.")

    # 3. Technical & Security Risk
    if security_assessment and security_assessment.overall_risk_level in ("HIGH", "CRITICAL"):
        risk_score += 20.0
        risk_items.append(
            {
                "category": "Technical / Security Risk",
                "severity": "HIGH",
                "title": f"Security posture rated {security_assessment.overall_risk_level} (score {security_assessment.score})",
                "evidence": "Open high-severity security findings require remediation.",
                "recommended_action": "Resolve HIGH/CRITICAL security findings prior to milestone review.",
            }
        )
        recommendations.append("Triage open HIGH security findings in the Security Assessment workspace.")

    # 4. Integration & Mentor Feedback Risk
    if len(unresolved_feedback) >= 2:
        risk_score += 12.0
        risk_items.append(
            {
                "category": "Mentor Alignment Risk",
                "severity": "MEDIUM",
                "title": f"{len(unresolved_feedback)} unresolved mentor/faculty feedback item(s)",
                "evidence": "Pending mentor review notes may block milestone sign-off.",
                "recommended_action": "Address and resolve open mentor feedback items before submission.",
            }
        )
        recommendations.append("Schedule a sync with your mentor/faculty advisor to close open feedback.")

    if not github_connection:
        risk_score += 8.0
        risk_items.append(
            {
                "category": "Integration Risk",
                "severity": "LOW",
                "title": "No GitHub repository connected",
                "evidence": "Source control telemetry is not linked to this capstone workspace.",
                "recommended_action": "Connect your GitHub repository to synchronize branch and PR status.",
            }
        )
        recommendations.append("Connect a GitHub repository in the GitHub Integration tab.")

    if not risk_items:
        risk_items.append(
            {
                "category": "Schedule Risk",
                "severity": "LOW",
                "title": "No immediate schedule or integration blockers detected",
                "evidence": f"{len(done_tasks)}/{total_tasks} tasks completed; {remaining_days} days remaining in nominal window.",
                "recommended_action": "Maintain weekly milestone checkpoints.",
            }
        )
        recommendations.append("Continue regular milestone tracking and periodic security checks.")

    risk_score = round(min(100.0, risk_score), 1)
    risk_level = "HIGH" if risk_score >= 60 else ("MEDIUM" if risk_score >= 35 else "LOW")

    return {
        "overall_risk_score": risk_score,
        "risk_level": risk_level,
        "analysis_method": "transparent_rule_based_heuristics",
        "risk_items": risk_items,
        "metrics_snapshot": {
            "total_tasks": total_tasks,
            "done_tasks": len(done_tasks),
            "overdue_tasks": len(overdue_tasks),
            "delayed_milestones": len(delayed_milestones),
            "unresolved_feedback": len(unresolved_feedback),
            "completion_rate_pct": completion_rate,
            "remaining_days_estimate": remaining_days,
        },
        "recommendations": recommendations,
        "disclaimer": (
            "Risk scores are calculated via transparent rule-based heuristics over current workspace metrics. "
            "Insufficient longitudinal project history exists for calibrated statistical prediction."
        ),
    }
