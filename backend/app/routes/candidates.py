import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Resume, CandidateProfile
from app.schemas import (
    CandidateCreate, CandidateUpdate, CandidateResponse, CandidateListResponse,
    CandidateFilter, StatusUpdateRequest, ManualCandidateCreate,
    ResumeUploadResponse, DuplicateWarning,
)
from app.middleware.auth import get_current_user
from app.services.candidate_service import CandidateService
from app.services.s3_service import s3_service
from app.services.elasticsearch_service import es_service
from app.services.resume_parse_pipeline import process_resume
from app.config import get_settings
from app.utils.serializers import candidate_to_response

router = APIRouter(prefix="/candidates", tags=["Candidates"])
settings = get_settings()


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
async def create_candidate(
    data: CandidateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate, dup = CandidateService.create(db, data, current_user.id)
    if not dup or not dup.is_duplicate:
        es_service.index_candidate(candidate.id, {
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "location": candidate.location,
            "preferred_role": candidate.preferred_role,
            "skills": data.skills or [],
            "total_experience": candidate.total_experience,
            "status": candidate.status.value,
        })
    return candidate_to_response(candidate)


@router.post("/manual", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
async def create_manual_candidate(
    data: ManualCandidateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payload = CandidateCreate(**data.model_dump(exclude={"tools"}))
    candidate, dup = CandidateService.create(db, payload, current_user.id)
    if data.tools:
        candidate.tools = data.tools
        db.commit()
        db.refresh(candidate)
    if not dup or not dup.is_duplicate:
        es_service.index_candidate(candidate.id, {
            "full_name": candidate.full_name,
            "email": candidate.email,
            "phone": candidate.phone,
            "location": candidate.location,
            "preferred_role": candidate.preferred_role,
            "skills": data.skills or [],
            "total_experience": candidate.total_experience,
            "status": candidate.status.value,
        })
    return candidate_to_response(candidate)


@router.get("", response_model=CandidateListResponse)
async def list_candidates(
    filters: CandidateFilter = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = CandidateService.filter_candidates(db, filters)
    total_pages = (total + filters.page_size - 1) // filters.page_size
    return CandidateListResponse(
        items=[candidate_to_response(c) for c in items],
        total=total,
        page=filters.page,
        page_size=filters.page_size,
        total_pages=total_pages,
    )


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = CandidateService.get_by_id(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate_to_response(candidate)


@router.put("/{candidate_id}", response_model=CandidateResponse)
async def update_candidate(
    candidate_id: int,
    data: CandidateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = CandidateService.update(db, candidate_id, data, current_user.id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate_to_response(candidate)


@router.patch("/{candidate_id}/status", response_model=CandidateResponse)
async def update_status(
    candidate_id: int,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = CandidateService.update_status(db, candidate_id, request, current_user.id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate_to_response(candidate)


@router.delete("/{candidate_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_candidate(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not CandidateService.delete(db, candidate_id):
        raise HTTPException(status_code=404, detail="Candidate not found")
    es_service.delete_candidate(candidate_id)


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(status_code=400, detail=f"File type {ext} not allowed")

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.max_upload_size_mb}MB limit")

    s3_key, file_path = s3_service.upload_file(content, file.filename, file.content_type or "application/octet-stream")

    resume = Resume(
        file_name=file.filename,
        file_path=file_path,
        file_type=ext,
        file_size=len(content),
        s3_key=s3_key,
        parsing_status="processing",
        uploaded_by=current_user.id,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    background_tasks.add_task(_run_parse_pipeline, resume.id, content)

    return ResumeUploadResponse(
        id=resume.id,
        file_name=resume.file_name,
        parsing_status="processing",
        candidate_id=None,
        duplicate_warning=None,
        parsed_skills=[],
        parsed_tools=[],
        parsed_name=None,
        parsed_email=None,
        parsed_phone=None,
        parsed_location=None,
        parsed_role=None,
        parsed_experience=None,
        parsed_ctc=None,
        parsed_notice_period=None,
        parsed_work_mode=None,
        parsed_education=[],
        parsed_companies=[],
    )


def _run_parse_pipeline(resume_id: int, file_content: bytes):
    import logging
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        process_resume(db, resume_id, file_content=file_content)
    except Exception as e:
        logging.getLogger("wiserecruitment").exception(f"Background parse failed for resume {resume_id}: {e}")
    finally:
        db.close()


@router.get("/by-resume/{resume_id}", response_model=ResumeUploadResponse)
async def get_resume_status(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")

    candidate = None
    if resume.parsing_status == "completed":
        candidate = db.query(CandidateProfile).filter(CandidateProfile.resume_id == resume_id).first()

    parsed = resume.parsed_data or {}
    return ResumeUploadResponse(
        id=resume.id,
        file_name=resume.file_name,
        parsing_status=resume.parsing_status,
        candidate_id=candidate.id if candidate else None,
        duplicate_warning=None,
        error_message=parsed.get("error") if resume.parsing_status == "failed" else None,
        parsed_skills=parsed.get("skills", []),
        parsed_tools=parsed.get("tools", []),
        parsed_name=parsed.get("full_name"),
        parsed_email=parsed.get("email"),
        parsed_phone=parsed.get("phone"),
        parsed_location=parsed.get("location"),
        parsed_role=parsed.get("preferred_role"),
        parsed_experience=parsed.get("total_experience"),
        parsed_ctc=parsed.get("expected_ctc"),
        parsed_notice_period=parsed.get("notice_period"),
        parsed_work_mode=parsed.get("work_mode"),
        parsed_education=parsed.get("education", []),
        parsed_companies=parsed.get("previous_companies", []),
    )


@router.post("/upload/bulk", status_code=status.HTTP_202_ACCEPTED)
async def upload_bulk(
    files: list[UploadFile] = File(...),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if len(files) > 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Maximum 10 files can be uploaded at once."
        )
    results = []
    for file in files:
        ext = Path(file.filename).suffix.lower()
        if ext not in settings.allowed_extensions_list:
            results.append({"file": file.filename, "status": "rejected", "reason": "Invalid file type"})
            continue

        content = await file.read()
        s3_key, file_path = s3_service.upload_file(content, file.filename, file.content_type or "application/octet-stream")

        resume = Resume(
            file_name=file.filename,
            file_path=file_path,
            file_type=ext,
            file_size=len(content),
            s3_key=s3_key,
            parsing_status="processing",
            uploaded_by=current_user.id,
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        background_tasks.add_task(_run_parse_pipeline, resume.id, content)
        results.append({
            "file": file.filename,
            "status": "processing",
            "resume_id": resume.id,
            "candidate_id": None,
        })

    return {"uploaded": len(results), "results": results}


@router.post("/{candidate_id}/reparse", response_model=CandidateResponse)
async def reparse_candidate_resume(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    candidate = CandidateService.get_by_id(db, candidate_id)
    if not candidate or not candidate.resume_id:
        raise HTTPException(status_code=404, detail="Candidate or resume not found")
    resume = db.query(Resume).filter(Resume.id == candidate.resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    content = s3_service.download_file(resume.s3_key)
    if not content:
        raise HTTPException(status_code=400, detail="Resume file unavailable")
    from app.services.resume_parsing_service import ResumeParsingService
    _, parsed = ResumeParsingService.parse_resume(content, resume.file_type)
    skills = list(parsed.get("skills") or [])
    tools = list(parsed.get("tools") or [])
    update = CandidateUpdate(
        full_name=parsed.get("full_name") or candidate.full_name,
        email=parsed.get("email") or candidate.email,
        phone=parsed.get("phone") or candidate.phone,
        location=parsed.get("location") or candidate.location,
        preferred_role=parsed.get("preferred_role") or candidate.preferred_role,
        total_experience=parsed.get("total_experience"),
        current_company=parsed.get("current_company"),
        linkedin_url=parsed.get("linkedin_url"),
        github_url=parsed.get("github_url"),
        skills=skills,
        tools=tools,
    )
    updated = CandidateService.update(db, candidate_id, update, current_user.id)
    return candidate_to_response(updated)
