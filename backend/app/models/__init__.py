import enum
from datetime import datetime, date, time
from typing import Optional

from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, Date, Time,
    ForeignKey, Enum, JSON, UniqueConstraint, Index,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    HR_RECRUITER = "hr_recruiter"


class CandidateStatus(str, enum.Enum):
    NEW = "new"
    CONTACTED = "contacted"
    IN_PROGRESS = "in_progress"
    INTERESTED = "interested"
    COMPLETED = "completed"
    REJECTED = "rejected"


class WorkMode(str, enum.Enum):
    ONLINE = "online"
    HYBRID = "hybrid"
    OFFLINE = "offline"


class InteractionType(str, enum.Enum):
    CALL = "call"
    EMAIL = "email"
    FOLLOW_UP = "follow_up"
    NOTE = "note"
    MEETING = "meeting"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.HR_RECRUITER)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    candidates: Mapped[list["CandidateProfile"]] = relationship(back_populates="recruiter")
    interactions: Mapped[list["Interaction"]] = relationship(back_populates="recruiter")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user")


class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1000), nullable=False)
    file_type: Mapped[str] = mapped_column(String(50), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, default=0)
    s3_key: Mapped[Optional[str]] = mapped_column(String(1000))
    ocr_text: Mapped[Optional[str]] = mapped_column(Text)
    parsing_status: Mapped[str] = mapped_column(String(50), default="pending")
    parsed_data: Mapped[Optional[dict]] = mapped_column(JSON)
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate: Mapped[Optional["CandidateProfile"]] = relationship(back_populates="resume", uselist=False)


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resume_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resumes.id"), unique=True)

    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255))
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500))
    github_url: Mapped[Optional[str]] = mapped_column(String(500))
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(500))

    total_experience: Mapped[Optional[float]] = mapped_column(Float)
    relevant_experience: Mapped[Optional[float]] = mapped_column(Float)
    preferred_role: Mapped[Optional[str]] = mapped_column(String(255), index=True)
    current_company: Mapped[Optional[str]] = mapped_column(String(255))
    previous_companies: Mapped[Optional[list]] = mapped_column(JSON)
    education: Mapped[Optional[list]] = mapped_column(JSON)
    certifications: Mapped[Optional[list]] = mapped_column(JSON)
    tools: Mapped[Optional[list]] = mapped_column(JSON)
    domain_expertise: Mapped[Optional[str]] = mapped_column(String(255))

    salary_expectation: Mapped[Optional[float]] = mapped_column(Float)
    current_ctc: Mapped[Optional[float]] = mapped_column(Float)
    expected_ctc: Mapped[Optional[float]] = mapped_column(Float)
    notice_period: Mapped[Optional[str]] = mapped_column(String(100))
    availability: Mapped[Optional[str]] = mapped_column(String(255))
    work_mode: Mapped[Optional[WorkMode]] = mapped_column(Enum(WorkMode))

    status: Mapped[CandidateStatus] = mapped_column(Enum(CandidateStatus), default=CandidateStatus.NEW, index=True)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    duplicate_of_id: Mapped[Optional[int]] = mapped_column(ForeignKey("candidate_profiles.id"))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    recruiter_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    resume: Mapped[Optional["Resume"]] = relationship(back_populates="candidate")
    recruiter: Mapped[Optional["User"]] = relationship(back_populates="candidates")
    skills: Mapped[list["CandidateSkill"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    interactions: Mapped[list["Interaction"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    followups: Mapped[list["FollowUp"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    assignments: Mapped[list["Assignment"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")
    lifecycle_logs: Mapped[list["LifecycleStatusLog"]] = relationship(back_populates="candidate", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_candidate_name_phone", "full_name", "phone"),
    )


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    category: Mapped[Optional[str]] = mapped_column(String(100))

    candidates: Mapped[list["CandidateSkill"]] = relationship(back_populates="skill")


class CandidateSkill(Base):
    __tablename__ = "candidate_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), nullable=False)
    proficiency: Mapped[Optional[str]] = mapped_column(String(50))

    candidate: Mapped["CandidateProfile"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship(back_populates="candidates")

    __table_args__ = (UniqueConstraint("candidate_id", "skill_id"),)


class Interaction(Base):
    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False)
    recruiter_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    interaction_type: Mapped[InteractionType] = mapped_column(Enum(InteractionType), nullable=False)
    comments: Mapped[str] = mapped_column(Text, nullable=False)
    interaction_date: Mapped[date] = mapped_column(Date, default=date.today)
    interaction_time: Mapped[Optional[time]] = mapped_column(Time)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate: Mapped["CandidateProfile"] = relationship(back_populates="interactions")
    recruiter: Mapped["User"] = relationship(back_populates="interactions")


class FollowUp(Base):
    __tablename__ = "followups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False)
    recruiter_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    follow_up_date: Mapped[date] = mapped_column(Date, nullable=False)
    follow_up_time: Mapped[Optional[time]] = mapped_column(Time)
    reminder_note: Mapped[Optional[str]] = mapped_column(Text)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    email_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate: Mapped["CandidateProfile"] = relationship(back_populates="followups")


class LifecycleStatusLog(Base):
    __tablename__ = "lifecycle_status"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False)
    from_status: Mapped[Optional[CandidateStatus]] = mapped_column(Enum(CandidateStatus))
    to_status: Mapped[CandidateStatus] = mapped_column(Enum(CandidateStatus), nullable=False)
    changed_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    reason: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate: Mapped["CandidateProfile"] = relationship(back_populates="lifecycle_logs")


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"), nullable=False)
    client_name: Mapped[str] = mapped_column(String(255), nullable=False)
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    duration: Mapped[Optional[str]] = mapped_column(String(100))
    technologies: Mapped[Optional[list]] = mapped_column(JSON)
    performance_notes: Mapped[Optional[str]] = mapped_column(Text)
    start_date: Mapped[Optional[date]] = mapped_column(Date)
    end_date: Mapped[Optional[date]] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    candidate: Mapped["CandidateProfile"] = relationship(back_populates="assignments")


class DuplicateLog(Base):
    __tablename__ = "duplicate_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    attempted_email: Mapped[Optional[str]] = mapped_column(String(255))
    attempted_phone: Mapped[Optional[str]] = mapped_column(String(50))
    attempted_name: Mapped[Optional[str]] = mapped_column(String(255))
    matched_candidate_id: Mapped[int] = mapped_column(ForeignKey("candidate_profiles.id"))
    match_type: Mapped[str] = mapped_column(String(50))
    detected_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(String(50), default="info")
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    link: Mapped[Optional[str]] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="notifications")


class EmailLog(Base):
    __tablename__ = "email_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    candidate_id: Mapped[Optional[int]] = mapped_column(ForeignKey("candidate_profiles.id"))
    sent_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    template_name: Mapped[Optional[str]] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(50), default="sent")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
