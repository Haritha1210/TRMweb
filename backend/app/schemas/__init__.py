from datetime import datetime, date, time
from typing import Optional
from pydantic import BaseModel, EmailStr, Field

from app.models import UserRole, CandidateStatus, WorkMode, InteractionType


# Auth
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str
    role: UserRole = UserRole.HR_RECRUITER


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# Candidate
class SkillCreate(BaseModel):
    name: str
    proficiency: Optional[str] = None


class SkillResponse(BaseModel):
    id: int
    name: str
    proficiency: Optional[str] = None

    model_config = {"from_attributes": True}


class ManualCandidateCreate(BaseModel):
    """Manual entry — personal fields required."""
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=50)
    location: str = Field(min_length=2, max_length=255)
    preferred_role: Optional[str] = None
    total_experience: Optional[float] = None
    relevant_experience: Optional[float] = None
    current_company: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    skills: Optional[list[str]] = None
    tools: Optional[list[str]] = None
    notes: Optional[str] = None
    salary_expectation: Optional[float] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period: Optional[str] = None
    availability: Optional[str] = None
    work_mode: Optional[WorkMode] = None


class CandidateCreate(BaseModel):
    full_name: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    total_experience: Optional[float] = None
    relevant_experience: Optional[float] = None
    current_company: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    skills: Optional[list[str]] = None
    notes: Optional[str] = None
    salary_expectation: Optional[float] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period: Optional[str] = None
    availability: Optional[str] = None
    work_mode: Optional[WorkMode] = None


class CandidateUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    total_experience: Optional[float] = None
    relevant_experience: Optional[float] = None
    current_company: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    skills: Optional[list[str]] = None
    tools: Optional[list[str]] = None
    notes: Optional[str] = None
    salary_expectation: Optional[float] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period: Optional[str] = None
    availability: Optional[str] = None
    work_mode: Optional[WorkMode] = None
    status: Optional[CandidateStatus] = None


class CandidateResponse(BaseModel):
    id: int
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    preferred_role: Optional[str] = None
    total_experience: Optional[float] = None
    relevant_experience: Optional[float] = None
    current_company: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    status: CandidateStatus
    is_duplicate: bool
    work_mode: Optional[WorkMode] = None
    salary_expectation: Optional[float] = None
    current_ctc: Optional[float] = None
    expected_ctc: Optional[float] = None
    notice_period: Optional[str] = None
    availability: Optional[str] = None
    notes: Optional[str] = None
    skills: list[SkillResponse] = []
    tools: list[str] = []
    resume_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CandidateListResponse(BaseModel):
    items: list[CandidateResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class StatusUpdateRequest(BaseModel):
    status: CandidateStatus
    reason: Optional[str] = None


# Interaction
class InteractionCreate(BaseModel):
    interaction_type: InteractionType
    comments: str
    interaction_date: Optional[date] = None
    interaction_time: Optional[time] = None


class InteractionResponse(BaseModel):
    id: int
    interaction_type: InteractionType
    comments: str
    interaction_date: date
    interaction_time: Optional[time] = None
    recruiter_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# Follow-up
class FollowUpCreate(BaseModel):
    follow_up_date: date
    follow_up_time: Optional[time] = None
    reminder_note: Optional[str] = None


class FollowUpResponse(BaseModel):
    id: int
    candidate_id: int
    follow_up_date: date
    follow_up_time: Optional[time] = None
    reminder_note: Optional[str] = None
    is_completed: bool
    candidate_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# Assignment
class AssignmentCreate(BaseModel):
    client_name: str
    project_name: str
    duration: Optional[str] = None
    technologies: Optional[list[str]] = None
    performance_notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class AssignmentResponse(BaseModel):
    id: int
    client_name: str
    project_name: str
    duration: Optional[str] = None
    technologies: Optional[list] = None
    performance_notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# Search & Filter
class CandidateFilter(BaseModel):
    search: Optional[str] = None
    role: Optional[str] = None
    skills: Optional[list[str]] = None
    min_experience: Optional[float] = None
    max_experience: Optional[float] = None
    location: Optional[str] = None
    status: Optional[CandidateStatus] = None
    work_mode: Optional[WorkMode] = None
    availability: Optional[str] = None
    min_salary: Optional[float] = None
    max_salary: Optional[float] = None
    page: int = 1
    page_size: int = 20


# Dashboard
class DashboardMetrics(BaseModel):
    total_resumes: int
    interested: int
    in_progress: int
    completed: int
    rejected: int
    duplicates_removed: int
    followups_pending: int


class ChartDataPoint(BaseModel):
    label: str
    value: int


class DashboardCharts(BaseModel):
    funnel: list[ChartDataPoint]
    role_distribution: list[ChartDataPoint]
    experience_distribution: list[ChartDataPoint]
    location_distribution: list[ChartDataPoint]


class ActivityItem(BaseModel):
    id: int
    type: str
    title: str
    description: str
    timestamp: datetime


class DashboardResponse(BaseModel):
    metrics: DashboardMetrics
    charts: DashboardCharts
    recent_activity: list[ActivityItem]
    upcoming_followups: list[FollowUpResponse]


# Export
class ExportRequest(BaseModel):
    candidate_ids: Optional[list[int]] = None
    status: Optional[CandidateStatus] = None
    format: str = "csv"


# Email
class EmailRequest(BaseModel):
    candidate_ids: list[int]
    subject: str
    body: str
    template_name: Optional[str] = None


class DuplicateWarning(BaseModel):
    is_duplicate: bool
    match_type: Optional[str] = None
    matched_candidate_id: Optional[int] = None
    matched_name: Optional[str] = None


# Resume
class ResumeUploadResponse(BaseModel):
    id: int
    file_name: str
    parsing_status: str
    candidate_id: Optional[int] = None
    duplicate_warning: Optional[DuplicateWarning] = None
    error_message: Optional[str] = None
    parsed_skills: list[str] = []
    parsed_tools: list[str] = []
    parsed_name: Optional[str] = None
    parsed_email: Optional[str] = None
    parsed_phone: Optional[str] = None
    parsed_location: Optional[str] = None
    parsed_role: Optional[str] = None
    parsed_experience: Optional[float] = None
    parsed_ctc: Optional[float] = None
    parsed_notice_period: Optional[str] = None
    parsed_work_mode: Optional[str] = None
    parsed_education: list[str] = []
    parsed_companies: list[str] = []

    model_config = {"from_attributes": True}


# Notification
class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    notification_type: str
    is_read: bool
    link: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
