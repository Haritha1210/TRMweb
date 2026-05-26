from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func

from app.models import (
    CandidateProfile, CandidateStatus, DuplicateLog, Skill, CandidateSkill,
)
from app.schemas import DuplicateWarning


class DuplicateService:
    @staticmethod
    def check_duplicate(
        db: Session,
        email: str | None,
        phone: str | None,
        full_name: str | None,
        user_id: int,
    ) -> DuplicateWarning:
        """Check for duplicate candidates by email, phone, or name+phone."""
        query = db.query(CandidateProfile).filter(CandidateProfile.is_duplicate == False)

        conditions = []
        match_type = None
        matched = None

        if email:
            matched = query.filter(CandidateProfile.email == email).first()
            if matched:
                match_type = "email"

        if not matched and phone:
            matched = query.filter(CandidateProfile.phone == phone).first()
            if matched:
                match_type = "phone"

        if not matched and full_name and phone:
            matched = query.filter(
                CandidateProfile.full_name.ilike(full_name),
                CandidateProfile.phone == phone,
            ).first()
            if matched:
                match_type = "name_phone"

        if matched:
            DuplicateService._log_duplicate(db, email, phone, full_name, matched.id, match_type, user_id)
            return DuplicateWarning(
                is_duplicate=True,
                match_type=match_type,
                matched_candidate_id=matched.id,
                matched_name=matched.full_name,
            )

        return DuplicateWarning(is_duplicate=False)

    @staticmethod
    def _log_duplicate(
        db: Session,
        email: str | None,
        phone: str | None,
        name: str | None,
        matched_id: int,
        match_type: str,
        user_id: int,
    ):
        log = DuplicateLog(
            attempted_email=email,
            attempted_phone=phone,
            attempted_name=name,
            matched_candidate_id=matched_id,
            match_type=match_type,
            detected_by=user_id,
        )
        db.add(log)
        db.commit()
