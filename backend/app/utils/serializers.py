from app.models import CandidateProfile
from app.schemas import CandidateResponse, SkillResponse


def candidate_to_response(candidate: CandidateProfile) -> CandidateResponse:
    skills = [
        SkillResponse(id=cs.skill.id, name=cs.skill.name, proficiency=cs.proficiency)
        for cs in candidate.skills
    ]
    return CandidateResponse(
        id=candidate.id,
        full_name=candidate.full_name,
        email=candidate.email,
        phone=candidate.phone,
        location=candidate.location,
        preferred_role=candidate.preferred_role,
        total_experience=candidate.total_experience,
        relevant_experience=candidate.relevant_experience,
        current_company=candidate.current_company,
        linkedin_url=candidate.linkedin_url,
        github_url=candidate.github_url,
        portfolio_url=candidate.portfolio_url,
        status=candidate.status,
        is_duplicate=candidate.is_duplicate,
        work_mode=candidate.work_mode,
        salary_expectation=candidate.salary_expectation,
        current_ctc=candidate.current_ctc,
        expected_ctc=candidate.expected_ctc,
        notice_period=candidate.notice_period,
        availability=candidate.availability,
        notes=candidate.notes,
        skills=skills,
        tools=candidate.tools or [],
        resume_id=candidate.resume_id,
        created_at=candidate.created_at,
        updated_at=candidate.updated_at,
    )
