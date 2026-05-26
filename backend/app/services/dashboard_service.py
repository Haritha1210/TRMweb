from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date, timedelta

from app.models import (
    CandidateProfile, CandidateStatus, Resume, FollowUp,
    Interaction, DuplicateLog, User,
)
from app.schemas import (
    DashboardMetrics, DashboardCharts, DashboardResponse,
    ChartDataPoint, ActivityItem, FollowUpResponse,
)


class DashboardService:
    @staticmethod
    def get_metrics(db: Session) -> DashboardMetrics:
        status_counts = dict(
            db.query(CandidateProfile.status, func.count(CandidateProfile.id))
            .filter(CandidateProfile.is_duplicate == False)
            .group_by(CandidateProfile.status)
            .all()
        )

        return DashboardMetrics(
            total_resumes=db.query(Resume).count(),
            interested=status_counts.get(CandidateStatus.INTERESTED, 0),
            in_progress=status_counts.get(CandidateStatus.IN_PROGRESS, 0),
            completed=status_counts.get(CandidateStatus.COMPLETED, 0),
            rejected=status_counts.get(CandidateStatus.REJECTED, 0),
            duplicates_removed=db.query(DuplicateLog).count(),
            followups_pending=db.query(FollowUp).filter(
                FollowUp.is_completed == False,
                FollowUp.follow_up_date >= date.today(),
            ).count(),
        )

    @staticmethod
    def get_charts(db: Session) -> DashboardCharts:
        funnel = [
            ChartDataPoint(label=s.value.replace("_", " ").title(), value=c)
            for s, c in db.query(CandidateProfile.status, func.count(CandidateProfile.id))
            .filter(CandidateProfile.is_duplicate == False)
            .group_by(CandidateProfile.status)
            .all()
        ]

        role_dist = [
            ChartDataPoint(label=r or "Unknown", value=c)
            for r, c in db.query(CandidateProfile.preferred_role, func.count(CandidateProfile.id))
            .filter(CandidateProfile.is_duplicate == False, CandidateProfile.preferred_role.isnot(None))
            .group_by(CandidateProfile.preferred_role)
            .order_by(func.count(CandidateProfile.id).desc())
            .limit(10)
            .all()
        ]

        exp_buckets = {"0-2": 0, "2-5": 0, "5-10": 0, "10+": 0}
        for exp, in db.query(CandidateProfile.total_experience).filter(
            CandidateProfile.is_duplicate == False,
            CandidateProfile.total_experience.isnot(None),
        ).all():
            if exp < 2:
                exp_buckets["0-2"] += 1
            elif exp < 5:
                exp_buckets["2-5"] += 1
            elif exp < 10:
                exp_buckets["5-10"] += 1
            else:
                exp_buckets["10+"] += 1

        experience_dist = [ChartDataPoint(label=k, value=v) for k, v in exp_buckets.items()]

        location_dist = [
            ChartDataPoint(label=l or "Unknown", value=c)
            for l, c in db.query(CandidateProfile.location, func.count(CandidateProfile.id))
            .filter(CandidateProfile.is_duplicate == False, CandidateProfile.location.isnot(None))
            .group_by(CandidateProfile.location)
            .order_by(func.count(CandidateProfile.id).desc())
            .limit(10)
            .all()
        ]

        return DashboardCharts(
            funnel=funnel,
            role_distribution=role_dist,
            experience_distribution=experience_dist,
            location_distribution=location_dist,
        )

    @staticmethod
    def get_recent_activity(db: Session, limit: int = 10) -> list[ActivityItem]:
        activities = []

        recent_resumes = db.query(Resume).order_by(Resume.created_at.desc()).limit(5).all()
        for r in recent_resumes:
            activities.append(ActivityItem(
                id=r.id,
                type="upload",
                title="Resume Uploaded",
                description=f"{r.file_name} uploaded",
                timestamp=r.created_at,
            ))

        recent_interactions = (
            db.query(Interaction)
            .order_by(Interaction.created_at.desc())
            .limit(5)
            .all()
        )
        for i in recent_interactions:
            activities.append(ActivityItem(
                id=i.id,
                type="interaction",
                title=f"{i.interaction_type.value.title()} logged",
                description=i.comments[:100],
                timestamp=i.created_at,
            ))

        activities.sort(key=lambda x: x.timestamp, reverse=True)
        return activities[:limit]

    @staticmethod
    def get_upcoming_followups(db: Session, limit: int = 5) -> list[FollowUpResponse]:
        followups = (
            db.query(FollowUp)
            .filter(FollowUp.is_completed == False, FollowUp.follow_up_date >= date.today())
            .order_by(FollowUp.follow_up_date.asc())
            .limit(limit)
            .all()
        )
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

    @staticmethod
    def get_dashboard(db: Session) -> DashboardResponse:
        return DashboardResponse(
            metrics=DashboardService.get_metrics(db),
            charts=DashboardService.get_charts(db),
            recent_activity=DashboardService.get_recent_activity(db),
            upcoming_followups=DashboardService.get_upcoming_followups(db),
        )
