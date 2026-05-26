from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_, and_
from datetime import date, datetime

from app.models import (
    CandidateProfile, CandidateStatus, CandidateSkill, Skill,
    Interaction, FollowUp, LifecycleStatusLog, Assignment, Resume,
    User, Notification,
)
from app.schemas import (
    CandidateCreate, CandidateUpdate, CandidateFilter,
    CandidateResponse, SkillResponse, StatusUpdateRequest, DuplicateWarning,
)
from app.services.duplicate_service import DuplicateService


class CandidateService:
    @staticmethod
    def _serialize_candidate(candidate: CandidateProfile) -> dict:
        skills = [
            SkillResponse(id=cs.skill.id, name=cs.skill.name, proficiency=cs.proficiency)
            for cs in candidate.skills
        ]
        data = {c.name: getattr(candidate, c.name) for c in candidate.__table__.columns}
        data["skills"] = skills
        return data

    @staticmethod
    def _sync_skills(db: Session, candidate: CandidateProfile, skill_names: list[str]):
        db.query(CandidateSkill).filter(CandidateSkill.candidate_id == candidate.id).delete()
        db.flush()
        
        seen_skill_ids = set()
        for name in skill_names:
            name = name.strip()
            if not name:
                continue
            skill = db.query(Skill).filter(Skill.name.ilike(name)).first()
            if not skill:
                skill = Skill(name=name)
                db.add(skill)
                db.flush()
            
            if skill.id not in seen_skill_ids:
                seen_skill_ids.add(skill.id)
                db.add(CandidateSkill(candidate_id=candidate.id, skill_id=skill.id))

    @staticmethod
    def create(
        db: Session,
        data: CandidateCreate,
        user_id: int,
        resume_id: int | None = None,
        skip_duplicate_check: bool = False,
    ) -> tuple[CandidateProfile, DuplicateWarning | None]:
        dup_warning = None
        if not skip_duplicate_check:
            dup_warning = DuplicateService.check_duplicate(
                db, data.email, data.phone, data.full_name, user_id
            )
            if dup_warning.is_duplicate:
                candidate = CandidateProfile(
                    **data.model_dump(exclude={"skills"}),
                    resume_id=resume_id,
                    recruiter_id=user_id,
                    is_duplicate=True,
                    duplicate_of_id=dup_warning.matched_candidate_id,
                )
                db.add(candidate)
                db.flush()
                if data.skills:
                    CandidateService._sync_skills(db, candidate, data.skills)
                db.commit()
                db.refresh(candidate)
                return candidate, dup_warning

        candidate = CandidateProfile(
            **data.model_dump(exclude={"skills"}),
            resume_id=resume_id,
            recruiter_id=user_id,
        )
        db.add(candidate)
        db.flush()
        if data.skills:
            CandidateService._sync_skills(db, candidate, data.skills)

        log = LifecycleStatusLog(
            candidate_id=candidate.id,
            from_status=None,
            to_status=CandidateStatus.NEW,
            changed_by=user_id,
        )
        db.add(log)
        db.commit()
        db.refresh(candidate)
        return candidate, dup_warning

    @staticmethod
    def get_by_id(db: Session, candidate_id: int) -> CandidateProfile | None:
        return (
            db.query(CandidateProfile)
            .options(joinedload(CandidateProfile.skills).joinedload(CandidateSkill.skill))
            .filter(CandidateProfile.id == candidate_id)
            .first()
        )

    @staticmethod
    def update(db: Session, candidate_id: int, data: CandidateUpdate, user_id: int) -> CandidateProfile | None:
        candidate = CandidateService.get_by_id(db, candidate_id)
        if not candidate:
            return None

        update_data = data.model_dump(exclude_unset=True, exclude={"skills", "tools"})
        old_status = candidate.status

        for key, value in update_data.items():
            setattr(candidate, key, value)

        if data.tools is not None:
            candidate.tools = data.tools

        if data.skills is not None:
            CandidateService._sync_skills(db, candidate, data.skills)

        if data.status and data.status != old_status:
            log = LifecycleStatusLog(
                candidate_id=candidate.id,
                from_status=old_status,
                to_status=data.status,
                changed_by=user_id,
            )
            db.add(log)

        candidate.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(candidate)
        return candidate

    @staticmethod
    def update_status(
        db: Session,
        candidate_id: int,
        request: StatusUpdateRequest,
        user_id: int,
    ) -> CandidateProfile | None:
        candidate = CandidateService.get_by_id(db, candidate_id)
        if not candidate:
            return None

        old_status = candidate.status
        candidate.status = request.status
        candidate.updated_at = datetime.utcnow()

        log = LifecycleStatusLog(
            candidate_id=candidate.id,
            from_status=old_status,
            to_status=request.status,
            changed_by=user_id,
            reason=request.reason,
        )
        db.add(log)
        db.commit()
        db.refresh(candidate)
        return candidate

    @staticmethod
    def filter_candidates(db: Session, filters: CandidateFilter) -> tuple[list[CandidateProfile], int]:
        query = (
            db.query(CandidateProfile)
            .options(joinedload(CandidateProfile.skills).joinedload(CandidateSkill.skill))
            .filter(CandidateProfile.is_duplicate == False)
        )

        if filters.search:
            term = f"%{filters.search}%"
            query = query.filter(
                or_(
                    CandidateProfile.full_name.ilike(term),
                    CandidateProfile.email.ilike(term),
                    CandidateProfile.phone.ilike(term),
                    CandidateProfile.preferred_role.ilike(term),
                    CandidateProfile.location.ilike(term),
                )
            )

        if filters.role:
            query = query.filter(CandidateProfile.preferred_role.ilike(f"%{filters.role}%"))

        if filters.location:
            query = query.filter(CandidateProfile.location.ilike(f"%{filters.location}%"))

        if filters.status:
            query = query.filter(CandidateProfile.status == filters.status)

        if filters.work_mode:
            query = query.filter(CandidateProfile.work_mode == filters.work_mode)

        if filters.availability:
            query = query.filter(CandidateProfile.availability.ilike(f"%{filters.availability}%"))

        if filters.min_experience is not None:
            query = query.filter(CandidateProfile.total_experience >= filters.min_experience)

        if filters.max_experience is not None:
            query = query.filter(CandidateProfile.total_experience <= filters.max_experience)

        if filters.min_salary is not None:
            query = query.filter(CandidateProfile.expected_ctc >= filters.min_salary)

        if filters.max_salary is not None:
            query = query.filter(CandidateProfile.expected_ctc <= filters.max_salary)

        if filters.skills:
            for skill_name in filters.skills:
                query = query.filter(
                    CandidateProfile.skills.any(
                        CandidateSkill.skill.has(Skill.name.ilike(f"%{skill_name}%"))
                    )
                )

        total = query.count()
        offset = (filters.page - 1) * filters.page_size
        items = query.order_by(CandidateProfile.updated_at.desc()).offset(offset).limit(filters.page_size).all()
        return items, total

    @staticmethod
    def delete(db: Session, candidate_id: int) -> bool:
        candidate = db.query(CandidateProfile).filter(CandidateProfile.id == candidate_id).first()
        if not candidate:
            return False
        db.delete(candidate)
        db.commit()
        return True
