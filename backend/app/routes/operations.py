from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from app.database import get_db
from app.models import User, Interaction, FollowUp, Assignment, CandidateProfile
from app.schemas import (
    InteractionCreate, InteractionResponse,
    FollowUpCreate, FollowUpResponse,
    AssignmentCreate, AssignmentResponse,
    DashboardResponse, ExportRequest, EmailRequest,
    NotificationResponse, CandidateFilter,
)
from app.middleware.auth import get_current_user
from app.services.dashboard_service import DashboardService
from app.services.export_service import ExportService
from app.services.email_service import EmailService
from app.services.elasticsearch_service import es_service
from app.services.candidate_service import CandidateService
from app.utils.serializers import candidate_to_response

router = APIRouter(tags=["Operations"])


# Dashboard
@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return DashboardService.get_dashboard(db)


# Interactions
@router.post("/candidates/{candidate_id}/interactions", response_model=InteractionResponse, status_code=201)
async def add_interaction(
    candidate_id: int,
    data: InteractionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    interaction = Interaction(
        candidate_id=candidate_id,
        recruiter_id=current_user.id,
        interaction_type=data.interaction_type,
        comments=data.comments,
        interaction_date=data.interaction_date,
        interaction_time=data.interaction_time,
    )
    db.add(interaction)
    db.commit()
    db.refresh(interaction)

    return InteractionResponse(
        id=interaction.id,
        interaction_type=interaction.interaction_type,
        comments=interaction.comments,
        interaction_date=interaction.interaction_date,
        interaction_time=interaction.interaction_time,
        recruiter_name=current_user.full_name,
        created_at=interaction.created_at,
    )


@router.get("/candidates/{candidate_id}/interactions", response_model=list[InteractionResponse])
async def get_interactions(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interactions = (
        db.query(Interaction)
        .filter(Interaction.candidate_id == candidate_id)
        .order_by(Interaction.created_at.desc())
        .all()
    )
    result = []
    for i in interactions:
        recruiter = db.query(User).filter(User.id == i.recruiter_id).first()
        result.append(InteractionResponse(
            id=i.id,
            interaction_type=i.interaction_type,
            comments=i.comments,
            interaction_date=i.interaction_date,
            interaction_time=i.interaction_time,
            recruiter_name=recruiter.full_name if recruiter else None,
            created_at=i.created_at,
        ))
    return result


# Follow-ups
@router.post("/candidates/{candidate_id}/followups", response_model=FollowUpResponse, status_code=201)
async def create_followup(
    candidate_id: int,
    data: FollowUpCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    followup = FollowUp(
        candidate_id=candidate_id,
        recruiter_id=current_user.id,
        follow_up_date=data.follow_up_date,
        follow_up_time=data.follow_up_time,
        reminder_note=data.reminder_note,
    )
    db.add(followup)
    db.commit()
    db.refresh(followup)

    from app.services.email_service import EmailService
    if candidate.email and data.reminder_note:
        EmailService.send_email(
            db,
            candidate.email,
            f"WiseRecruitment follow-up reminder",
            f"Hi {candidate.full_name},\n\n{data.reminder_note}\n\n— WiseRecruitment Team",
            current_user.id,
            candidate.id,
            "follow_up",
        )

    return FollowUpResponse(
        id=followup.id,
        candidate_id=candidate_id,
        follow_up_date=followup.follow_up_date,
        follow_up_time=followup.follow_up_time,
        reminder_note=followup.reminder_note,
        is_completed=followup.is_completed,
        candidate_name=candidate.full_name,
        created_at=followup.created_at,
    )


@router.get("/followups", response_model=list[FollowUpResponse])
async def list_followups(
    pending_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(FollowUp).filter(FollowUp.recruiter_id == current_user.id)
    if pending_only:
        query = query.filter(FollowUp.is_completed == False)
    followups = query.order_by(FollowUp.follow_up_date.asc(), FollowUp.follow_up_time.asc()).all()

    result = []
    for f in followups:
        candidate = db.query(CandidateProfile).filter(CandidateProfile.id == f.candidate_id).first()
        result.append(FollowUpResponse(
            id=f.id,
            candidate_id=f.candidate_id,
            follow_up_date=f.follow_up_date,
            follow_up_time=f.follow_up_time,
            reminder_note=f.reminder_note,
            is_completed=f.is_completed,
            candidate_name=candidate.full_name if candidate else None,
            created_at=f.created_at,
        ))
    return result


@router.patch("/followups/{followup_id}/complete")
async def complete_followup(
    followup_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    followup = db.query(FollowUp).filter(
        FollowUp.id == followup_id,
        FollowUp.recruiter_id == current_user.id,
    ).first()
    if not followup:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    followup.is_completed = True
    db.commit()
    return {"message": "Reminder marked as completed"}


@router.delete("/followups/{followup_id}", status_code=204)
async def delete_followup(
    followup_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    followup = db.query(FollowUp).filter(
        FollowUp.id == followup_id,
        FollowUp.recruiter_id == current_user.id,
    ).first()
    if not followup:
        raise HTTPException(status_code=404, detail="Follow-up not found")
    db.delete(followup)
    db.commit()


# Assignments
@router.post("/candidates/{candidate_id}/assignments", response_model=AssignmentResponse, status_code=201)
async def create_assignment(
    candidate_id: int,
    data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assignment = Assignment(candidate_id=candidate_id, **data.model_dump())
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


@router.get("/candidates/{candidate_id}/assignments", response_model=list[AssignmentResponse])
async def get_assignments(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Assignment).filter(Assignment.candidate_id == candidate_id).all()


# Search
@router.get("/search")
async def search_candidates(
    q: str = "",
    status: str | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    es_result = es_service.search(q, {"status": status} if status else None, page, page_size)
    if es_result["ids"]:
        candidates = [
            CandidateService.get_by_id(db, cid) for cid in es_result["ids"]
        ]
        candidates = [c for c in candidates if c]
        return {
            "items": [candidate_to_response(c) for c in candidates],
            "total": es_result["total"],
            "page": page,
            "page_size": page_size,
        }

    filters = CandidateFilter(search=q, status=status, page=page, page_size=page_size)
    items, total = CandidateService.filter_candidates(db, filters)
    return {
        "items": [candidate_to_response(c) for c in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# Export
@router.post("/export")
async def export_candidates(
    request: ExportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fmt = request.format.lower()
    timestamp = __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")

    if fmt == "csv":
        content = ExportService.export_csv(db, request)
        return StreamingResponse(
            io.StringIO(content),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=candidates_{timestamp}.csv"},
        )
    elif fmt == "excel":
        content = ExportService.export_excel(db, request)
        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=candidates_{timestamp}.xlsx"},
        )
    elif fmt == "pdf":
        content = ExportService.export_pdf(db, request)
        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=candidates_{timestamp}.pdf"},
        )
    raise HTTPException(status_code=400, detail="Invalid format. Use csv, excel, or pdf.")


# Email
@router.post("/email/send")
async def send_email(
    request: EmailRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    results = EmailService.send_bulk(
        db, request.candidate_ids, request.subject, request.body,
        current_user.id, request.template_name,
    )
    return results


@router.get("/email/templates")
async def get_email_templates(current_user: User = Depends(get_current_user)):
    from app.services.email_service import EMAIL_TEMPLATES
    return EMAIL_TEMPLATES


# Notifications
@router.get("/notifications", response_model=list[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models import Notification
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read == False)
    return query.order_by(Notification.created_at.desc()).limit(50).all()


@router.patch("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from app.models import Notification
    notif = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id,
    ).first()
    if notif:
        notif.is_read = True
        db.commit()
    return {"message": "Notification marked as read"}
