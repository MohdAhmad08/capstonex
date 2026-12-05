import uuid
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import ensure_project_access, get_current_user
from app.models.intelligence import (
    AIMentorMessage,
    EvidenceItem,
    EvidenceSource,
    ProjectSimilarity,
    SecurityAssessment,
    SecurityFinding,
)
from app.models.profile import StudentProfile
from app.models.project import (
    ProjectArchitecture,
    ProjectMVP,
    Roadmap,
    RoadmapTask,
)
from app.models.team import Milestone, Task
from app.models.user import User
from app.schemas.intelligence import (
    AIMentorAskRequest,
    AIMentorMessageOut,
    EvidenceItemOut,
    EvidenceValidateRequest,
    SimilarityReportOut,
)
from app.schemas.project import (
    ArchitectureOut,
    MVPOut,
    MVPUpdate,
    RoadmapOut,
    RoadmapTaskOut,
    RoadmapTaskUpdate,
)
from app.services.audit import record_audit_log
from app.services.evidence_engine import run_evidence_and_research_validation
from app.services.project_intelligence import (
    answer_as_ai_mentor,
    build_project_architecture,
    build_project_mvp,
    build_project_roadmap,
    propose_adapted_roadmap,
)

router = APIRouter(prefix="/projects", tags=["Project Lifecycle & AI"])


@router.post("/evidence", response_model=SimilarityReportOut)
def validate_project_evidence(
    payload: EvidenceValidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=False)
    result = run_evidence_and_research_validation(
        project=project,
        custom_query=payload.custom_query,
        sources=payload.sources,
    )

    # Refresh evidence items for this project
    db.query(EvidenceItem).filter(EvidenceItem.project_id == project.id).delete()
    saved_items: list[EvidenceItem] = []
    for item in result["items"]:
        src_row = db.query(EvidenceSource).filter(EvidenceSource.name == item["source_name"]).first()
        ev_item = EvidenceItem(
            project_id=project.id,
            source_id=src_row.id if src_row else None,
            source_name=item["source_name"],
            title=item["title"][:300],
            description=item["description"],
            url=item["url"][:500],
            publication_date=item["publication_date"],
            repo_metadata=item["repo_metadata"],
            technologies=item["technologies"],
            embedding=item["embedding"],
            similarity_score=item["similarity_score"],
            retrieved_at=item["retrieved_at"],
        )
        db.add(ev_item)
        saved_items.append(ev_item)

    sim_report = ProjectSimilarity(
        project_id=project.id,
        max_similarity=result["max_similarity"],
        average_similarity=result["average_similarity"],
        overlap_level=result["overlap_level"],
        existing_work=result["existing_work"],
        similar_implementations=result["similar_implementations"],
        potential_differentiation=result["potential_differentiation"],
        research_opportunities=result["research_opportunities"],
        suggested_improvements=result["suggested_improvements"],
        research_analysis=result["research_analysis"],
        disclaimer=result["disclaimer"],
    )
    db.add(sim_report)
    db.commit()
    db.refresh(sim_report)
    for item in saved_items:
        db.refresh(item)

    record_audit_log(db, action="EVIDENCE_VALIDATED", resource_type="project", user_id=current_user.id, resource_id=str(project.id))
    return SimilarityReportOut(
        id=sim_report.id,
        project_id=sim_report.project_id,
        max_similarity=sim_report.max_similarity,
        average_similarity=sim_report.average_similarity,
        overlap_level=sim_report.overlap_level,
        existing_work=sim_report.existing_work,
        similar_implementations=sim_report.similar_implementations,
        potential_differentiation=sim_report.potential_differentiation,
        research_opportunities=sim_report.research_opportunities,
        suggested_improvements=sim_report.suggested_improvements,
        research_analysis=sim_report.research_analysis,
        disclaimer=sim_report.disclaimer,
        items=[EvidenceItemOut.model_validate(i) for i in saved_items],
        connector_status=result["connector_status"],
        created_at=sim_report.created_at,
    )


@router.get("/{project_id}/evidence", response_model=SimilarityReportOut | None)
def get_latest_evidence(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    report = (
        db.query(ProjectSimilarity)
        .filter(ProjectSimilarity.project_id == project_id)
        .order_by(ProjectSimilarity.created_at.desc())
        .first()
    )
    if not report:
        return None
    items = (
        db.query(EvidenceItem)
        .filter(EvidenceItem.project_id == project_id)
        .order_by(EvidenceItem.similarity_score.desc())
        .all()
    )
    return SimilarityReportOut(
        id=report.id,
        project_id=report.project_id,
        max_similarity=report.max_similarity,
        average_similarity=report.average_similarity,
        overlap_level=report.overlap_level,
        existing_work=report.existing_work,
        similar_implementations=report.similar_implementations,
        potential_differentiation=report.potential_differentiation,
        research_opportunities=report.research_opportunities,
        suggested_improvements=report.suggested_improvements,
        research_analysis=report.research_analysis,
        disclaimer=report.disclaimer,
        items=[EvidenceItemOut.model_validate(i) for i in items],
        connector_status={},
        created_at=report.created_at,
    )


@router.post("/architecture", response_model=ArchitectureOut)
def generate_architecture(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    latest = (
        db.query(ProjectArchitecture)
        .filter(ProjectArchitecture.project_id == project.id)
        .order_by(ProjectArchitecture.version.desc())
        .first()
    )
    next_ver = (latest.version + 1) if latest else 1
    arch_data, mode = build_project_architecture(project)
    arch = ProjectArchitecture(
        project_id=project.id,
        version=next_ver,
        generation_mode=mode,
        **arch_data,
    )
    db.add(arch)
    db.commit()
    db.refresh(arch)
    return arch


@router.get("/{project_id}/architecture", response_model=ArchitectureOut | None)
def get_architecture(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(ProjectArchitecture)
        .filter(ProjectArchitecture.project_id == project_id)
        .order_by(ProjectArchitecture.version.desc())
        .first()
    )


@router.patch("/{project_id}/architecture/review", response_model=ArchitectureOut)
def review_architecture(
    project_id: uuid.UUID,
    notes: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in ("FACULTY", "MENTOR", "ADMIN"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Faculty, Mentor, or Admin can add architecture reviews")
    ensure_project_access(db, project_id, current_user, require_write=False)
    arch = (
        db.query(ProjectArchitecture)
        .filter(ProjectArchitecture.project_id == project_id)
        .order_by(ProjectArchitecture.version.desc())
        .first()
    )
    if not arch:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No architecture generated for this project yet")
    arch.mentor_review_notes = notes
    db.commit()
    db.refresh(arch)
    return arch


@router.post("/mvp", response_model=MVPOut)
def generate_mvp(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    profile = db.query(StudentProfile).filter(StudentProfile.user_id == project.owner_id).first()
    team_size = profile.team_size if profile else 4
    budget = profile.budget_tier if profile else "Free / Open Source"
    mvp_data, mode = build_project_mvp(project, team_size=team_size, budget=budget)

    existing = db.query(ProjectMVP).filter(ProjectMVP.project_id == project.id).first()
    if existing:
        for k, v in mvp_data.items():
            setattr(existing, k, v)
        existing.generation_mode = mode
        mvp = existing
    else:
        mvp = ProjectMVP(project_id=project.id, generation_mode=mode, **mvp_data)
        db.add(mvp)
    db.commit()
    db.refresh(mvp)
    return mvp


@router.get("/{project_id}/mvp", response_model=MVPOut | None)
def get_mvp(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return db.query(ProjectMVP).filter(ProjectMVP.project_id == project_id).first()


@router.put("/{project_id}/mvp", response_model=MVPOut)
def update_mvp(
    project_id: uuid.UUID,
    payload: MVPUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=True)
    mvp = db.query(ProjectMVP).filter(ProjectMVP.project_id == project_id).first()
    if not mvp:
        mvp = ProjectMVP(project_id=project_id, generation_mode="manual_edit", **payload.model_dump())
        db.add(mvp)
    else:
        mvp.must_have = payload.must_have
        mvp.should_have = payload.should_have
        mvp.could_have = payload.could_have
        mvp.out_of_scope = payload.out_of_scope
    db.commit()
    db.refresh(mvp)
    return mvp


@router.post("/roadmap", response_model=RoadmapOut)
def generate_roadmap(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    # Archive previous active roadmaps except ORIGINAL provenance
    db.query(Roadmap).filter(Roadmap.project_id == project.id, Roadmap.is_active == True).update({"is_active": False})
    has_original = db.query(Roadmap).filter(Roadmap.project_id == project.id, Roadmap.roadmap_type == "ORIGINAL").first()

    roadmap = Roadmap(
        project_id=project.id,
        name=f"{project.title[:60]} Roadmap",
        roadmap_type="ACTIVE" if has_original else "ORIGINAL",
        total_weeks=project.estimated_duration_weeks,
        is_active=True,
        is_approved=True,
    )
    db.add(roadmap)
    db.flush()

    today = date.today()
    for t in build_project_roadmap(project):
        db.add(
            RoadmapTask(
                roadmap_id=roadmap.id,
                due_date=today + timedelta(weeks=t["week_number"]),
                **t,
            )
        )
    db.commit()
    db.refresh(roadmap)
    return roadmap


@router.get("/{project_id}/roadmaps", response_model=list[RoadmapOut])
def list_project_roadmaps(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return db.query(Roadmap).filter(Roadmap.project_id == project_id).order_by(Roadmap.created_at.asc()).all()


@router.patch("/roadmap/tasks/{task_id}", response_model=RoadmapTaskOut)
def update_roadmap_task(
    task_id: uuid.UUID,
    payload: RoadmapTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rt = db.query(RoadmapTask).filter(RoadmapTask.id == task_id).first()
    if not rt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap task not found")
    roadmap = db.query(Roadmap).filter(Roadmap.id == rt.roadmap_id).first()
    ensure_project_access(db, roadmap.project_id, current_user, require_write=True)

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(rt, k, v)
    db.commit()
    db.refresh(rt)
    return rt


@router.post("/{project_id}/roadmap/adapt", response_model=RoadmapOut)
def propose_adaptive_roadmap(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates a RECOMMENDED roadmap proposal based on delayed milestones and overdue tasks.
    Never silently overwrites the ORIGINAL or ACTIVE roadmap; requires explicit approval.
    """
    project = ensure_project_access(db, project_id, current_user, require_write=True)
    current_roadmap = (
        db.query(Roadmap)
        .filter(Roadmap.project_id == project.id, Roadmap.is_active == True)
        .order_by(Roadmap.created_at.desc())
        .first()
    )
    if not current_roadmap:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Generate a baseline roadmap first")

    today = date.today()
    milestones = db.query(Milestone).filter(Milestone.project_id == project.id).all()
    delayed_milestones = [
        m for m in milestones if m.status == "DELAYED" or (m.due_date and m.due_date < today and m.status != "APPROVED")
    ]
    tasks = db.query(Task).filter(Task.project_id == project.id, Task.is_deleted == False).all()
    overdue_count = sum(1 for t in tasks if t.due_date and t.due_date < today and t.status != "DONE")

    proposal = propose_adapted_roadmap(
        original_tasks=current_roadmap.roadmap_tasks,
        delayed_milestones=delayed_milestones,
        overdue_tasks_count=overdue_count,
        total_weeks=current_roadmap.total_weeks,
    )

    rec = Roadmap(
        project_id=project.id,
        name=f"Recommended Adaptation ({len(proposal['affected_items'])} changes)",
        roadmap_type="RECOMMENDED",
        total_weeks=proposal["proposed_total_weeks"],
        is_active=False,
        is_approved=False,
        parent_roadmap_id=current_roadmap.id,
        adaptation_reason=proposal["adaptation_reason"],
    )
    db.add(rec)
    db.flush()
    for t in proposal["proposed_tasks"]:
        db.add(
            RoadmapTask(
                roadmap_id=rec.id,
                due_date=today + timedelta(weeks=t["week_number"]),
                **t,
            )
        )
    db.commit()
    db.refresh(rec)
    return rec


@router.post("/{project_id}/roadmap/{roadmap_id}/approve", response_model=RoadmapOut)
def approve_adapted_roadmap(
    project_id: uuid.UUID,
    roadmap_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=True)
    rec = db.query(Roadmap).filter(Roadmap.id == roadmap_id, Roadmap.project_id == project_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommended roadmap not found")

    db.query(Roadmap).filter(Roadmap.project_id == project_id, Roadmap.is_active == True).update({"is_active": False})
    rec.is_approved = True
    rec.is_active = True
    if rec.roadmap_type == "RECOMMENDED":
        rec.roadmap_type = "ACTIVE"
    db.commit()
    db.refresh(rec)
    record_audit_log(db, action="ADAPTIVE_ROADMAP_APPROVED", resource_type="roadmap", user_id=current_user.id, resource_id=str(rec.id))
    return rec


@router.post("/mentor-ai", response_model=AIMentorMessageOut)
def ask_ai_mentor(
    payload: AIMentorAskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = ensure_project_access(db, payload.project_id, current_user, require_write=False)
    arch = (
        db.query(ProjectArchitecture)
        .filter(ProjectArchitecture.project_id == project.id)
        .order_by(ProjectArchitecture.version.desc())
        .first()
    )
    mvp = db.query(ProjectMVP).filter(ProjectMVP.project_id == project.id).first()
    sec_assessment = (
        db.query(SecurityAssessment)
        .filter(SecurityAssessment.project_id == project.id)
        .order_by(SecurityAssessment.created_at.desc())
        .first()
    )
    sec_findings = sec_assessment.findings if sec_assessment else []
    evidence_items = db.query(EvidenceItem).filter(EvidenceItem.project_id == project.id).all()

    user_msg = AIMentorMessage(
        project_id=project.id,
        user_id=current_user.id,
        role="user",
        topic=payload.topic,
        content=payload.question,
        references=[],
        generation_mode="user_input",
    )
    db.add(user_msg)

    answer, refs, mode = answer_as_ai_mentor(
        project=project,
        question=payload.question,
        topic=payload.topic,
        architecture=arch,
        mvp=mvp,
        security_findings=sec_findings,
        evidence_items=evidence_items,
    )
    assistant_msg = AIMentorMessage(
        project_id=project.id,
        user_id=current_user.id,
        role="assistant",
        topic=payload.topic,
        content=answer,
        references=refs,
        generation_mode=mode,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)
    return assistant_msg


@router.get("/{project_id}/mentor-ai/history", response_model=list[AIMentorMessageOut])
def get_ai_mentor_history(
    project_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_project_access(db, project_id, current_user, require_write=False)
    return (
        db.query(AIMentorMessage)
        .filter(AIMentorMessage.project_id == project_id)
        .order_by(AIMentorMessage.created_at.asc())
        .all()
    )
