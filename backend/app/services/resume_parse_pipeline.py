"""Fast synchronous resume parse → candidate profile pipeline."""
import logging
from sqlalchemy.orm import Session

from app.models import Resume
from app.schemas import CandidateCreate, DuplicateWarning
from app.services.resume_parsing_service import ResumeParsingService
from app.services.s3_service import s3_service
from app.services.candidate_service import CandidateService
from app.services.elasticsearch_service import es_service

logger = logging.getLogger("wiserecruitment")


def process_resume(db: Session, resume_id: int, file_content: bytes | None = None) -> dict:
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        return {"error": "Resume not found"}

    if file_content is None:
        file_content = s3_service.download_file(resume.s3_key)
    if not file_content:
        resume.parsing_status = "failed"
        db.commit()
        return {"error": "File not found", "parsing_status": "failed"}

    try:
        ocr_text, parsed = ResumeParsingService.parse_resume(file_content, resume.file_type)
        resume.ocr_text = ocr_text
        resume.parsed_data = parsed
        resume.parsing_status = "completed"
        db.commit()

        skills = list(parsed.get("skills") or [])
        tools = list(parsed.get("tools") or [])
        
        seen_skills = set()
        combined_skills = []
        for s in [*skills, *tools]:
            s_clean = s.strip()
            if s_clean and s_clean.lower() not in seen_skills:
                seen_skills.add(s_clean.lower())
                combined_skills.append(s_clean)

        candidate_data = CandidateCreate(
            full_name=(parsed.get("full_name") or "Unknown").strip()[:255],
            email=parsed.get("email") or None,
            phone=parsed.get("phone") or None,
            location=parsed.get("location") or None,
            preferred_role=parsed.get("preferred_role") or None,
            total_experience=parsed.get("total_experience"),
            relevant_experience=parsed.get("relevant_experience"),
            current_company=parsed.get("current_company") or None,
            linkedin_url=parsed.get("linkedin_url") or None,
            github_url=parsed.get("github_url") or None,
            portfolio_url=parsed.get("portfolio_url") or None,
            skills=combined_skills,
            notes=parsed.get("summary") or None,
            current_ctc=parsed.get("current_ctc"),
            expected_ctc=parsed.get("expected_ctc"),
            salary_expectation=parsed.get("expected_ctc"),
            notice_period=parsed.get("notice_period") or None,
            availability=parsed.get("availability") or None,
            work_mode=parsed.get("work_mode"),
        )

        # Check if name, email, and phone all three match an existing candidate
        if candidate_data.full_name and candidate_data.email and candidate_data.phone:
            from app.models import CandidateProfile
            def clean_phone(p: str | None) -> str:
                if not p: return ""
                return "".join(c for c in p if c.isdigit())
            clean_new_phone = clean_phone(candidate_data.phone)
            new_name = candidate_data.full_name.strip().lower()
            existing_candidates = db.query(CandidateProfile).filter(
                CandidateProfile.email == candidate_data.email.strip()
            ).all()
            for c in existing_candidates:
                if c.full_name and c.full_name.strip().lower() == new_name:
                    if clean_phone(c.phone) == clean_new_phone:
                        raise ValueError(f"Candidate already exists: {candidate_data.full_name}")

        candidate, dup = CandidateService.create(
            db, candidate_data, resume.uploaded_by, resume_id=resume.id
        )

        # Set extended list/json fields on candidate profile
        if tools:
            candidate.tools = tools
        if parsed.get("previous_companies"):
            candidate.previous_companies = parsed.get("previous_companies")
        if parsed.get("education"):
            candidate.education = parsed.get("education")
        if parsed.get("certifications"):
            candidate.certifications = parsed.get("certifications")
        if parsed.get("domain_expertise"):
            candidate.domain_expertise = parsed.get("domain_expertise")

        db.commit()
        db.refresh(candidate)

        if not dup or not dup.is_duplicate:
            es_service.index_candidate(candidate.id, {
                "full_name": candidate.full_name,
                "email": candidate.email,
                "phone": candidate.phone,
                "location": candidate.location,
                "preferred_role": candidate.preferred_role,
                "skills": combined_skills,
                "total_experience": candidate.total_experience,
                "status": candidate.status.value,
            })

        return {
            "candidate_id": candidate.id,
            "parsing_status": "completed",
            "duplicate": dup.is_duplicate if dup else False,
            "duplicate_warning": dup.model_dump() if dup and dup.is_duplicate else None,
            "parsed": {
                "skills": skills,
                "tools": tools,
                "full_name": candidate.full_name,
            },
        }
    except Exception as e:
        db.rollback()
        logger.exception(f"Resume parse failed for {resume_id}: {e}")
        # Fetch resume again in clean transaction state
        resume = db.query(Resume).filter(Resume.id == resume_id).first()
        if resume:
            resume.parsing_status = "failed"
            parsed = dict(resume.parsed_data or {})
            parsed["error"] = str(e)
            resume.parsed_data = parsed
            db.commit()
        return {"error": str(e), "parsing_status": "failed"}
