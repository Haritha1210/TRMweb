"""Seed database with sample users and candidates."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import SessionLocal, engine, Base
from app.models import User, UserRole, CandidateProfile, CandidateStatus, Skill, CandidateSkill, WorkMode
from app.middleware.auth import get_password_hash

SAMPLE_CANDIDATES = [
    {
        "full_name": "Rajesh Kumar",
        "email": "rajesh.kumar@email.com",
        "phone": "+91-9876543210",
        "location": "Bangalore",
        "preferred_role": "Python Trainer",
        "total_experience": 8.0,
        "current_company": "TechEd Solutions",
        "skills": ["Python", "Django", "FastAPI", "PostgreSQL"],
        "status": CandidateStatus.INTERESTED,
        "work_mode": WorkMode.HYBRID,
        "expected_ctc": 1500000,
    },
    {
        "full_name": "Priya Sharma",
        "email": "priya.sharma@email.com",
        "phone": "+91-9876543211",
        "location": "Mumbai",
        "preferred_role": "Java Trainer",
        "total_experience": 6.0,
        "current_company": "InfoTrain Academy",
        "skills": ["Java", "Spring Boot", "Microservices", "AWS"],
        "status": CandidateStatus.IN_PROGRESS,
        "work_mode": WorkMode.ONLINE,
        "expected_ctc": 1200000,
    },
    {
        "full_name": "Amit Patel",
        "email": "amit.patel@email.com",
        "phone": "+91-9876543212",
        "location": "Ahmedabad",
        "preferred_role": "DevOps Trainer",
        "total_experience": 10.0,
        "current_company": "CloudMasters",
        "skills": ["Docker", "Kubernetes", "CI/CD", "Terraform"],
        "status": CandidateStatus.NEW,
        "work_mode": WorkMode.OFFLINE,
        "expected_ctc": 1800000,
    },
    {
        "full_name": "Sneha Reddy",
        "email": "sneha.reddy@email.com",
        "phone": "+91-9876543213",
        "location": "Hyderabad",
        "preferred_role": "Data Science Trainer",
        "total_experience": 5.0,
        "current_company": "Analytics Pro",
        "skills": ["Python", "Machine Learning", "TensorFlow", "SQL"],
        "status": CandidateStatus.CONTACTED,
        "work_mode": WorkMode.HYBRID,
        "expected_ctc": 1400000,
    },
    {
        "full_name": "Vikram Singh",
        "email": "vikram.singh@email.com",
        "phone": "+91-9876543214",
        "location": "Delhi",
        "preferred_role": "Full Stack Trainer",
        "total_experience": 7.0,
        "current_company": "WebCraft Institute",
        "skills": ["React", "Node.js", "MongoDB", "TypeScript"],
        "status": CandidateStatus.COMPLETED,
        "work_mode": WorkMode.ONLINE,
        "expected_ctc": 1600000,
    },
    {
        "full_name": "Anita Desai",
        "email": "anita.desai@email.com",
        "phone": "+91-9876543215",
        "location": "Pune",
        "preferred_role": "Cloud Trainer",
        "total_experience": 9.0,
        "current_company": "AWS Academy",
        "skills": ["AWS", "Azure", "Cloud Architecture", "Serverless"],
        "status": CandidateStatus.REJECTED,
        "work_mode": WorkMode.HYBRID,
        "expected_ctc": 1700000,
    },
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        ADMIN_SEEDS = [
            {"email": "admin@trms.com", "password": "Admin@123", "name": "System Admin"},
            {"email": "talen@wrenchwise.in", "password": "Admin@123", "name": "Talent Admin"},
            {"email": "trainers@wrenchwise.in", "password": "Admin@123", "name": "Trainers Admin"},
            {"email": "faculty@wrenchwise.in", "password": "Admin@123", "name": "Faculty Admin"},
            {"email": "recruitment@wrenchwise.in", "password": "Admin@123", "name": "Recruitment Admin"},
            {"email": "harithathiru.04@gmail.com", "password": "123@456", "name": "Haritha Admin"},
        ]
        for u in ADMIN_SEEDS:
            if not db.query(User).filter(User.email == u["email"]).first():
                db.add(User(
                    email=u["email"],
                    hashed_password=get_password_hash(u["password"]),
                    full_name=u["name"],
                    role=UserRole.ADMIN,
                ))

        if not db.query(User).filter(User.email == "hr@trms.com").first():
            hr = User(
                email="hr@trms.com",
                hashed_password=get_password_hash("Hr@123456"),
                full_name="HR Recruiter",
                role=UserRole.HR_RECRUITER,
            )
            db.add(hr)

        db.commit()

        hr_user = db.query(User).filter(User.email == "hr@trms.com").first()

        for data in SAMPLE_CANDIDATES:
            if db.query(CandidateProfile).filter(CandidateProfile.email == data["email"]).first():
                continue

            skills = data.pop("skills", [])
            candidate = CandidateProfile(**data, recruiter_id=hr_user.id if hr_user else None)
            db.add(candidate)
            db.flush()

            for skill_name in skills:
                skill = db.query(Skill).filter(Skill.name == skill_name).first()
                if not skill:
                    skill = Skill(name=skill_name)
                    db.add(skill)
                    db.flush()
                db.add(CandidateSkill(candidate_id=candidate.id, skill_id=skill.id))

        db.commit()
        print("Seed data created successfully!")
        print("  Admins: admin@trms.com, talen@wrenchwise.in, trainers@wrenchwise.in, faculty@wrenchwise.in, recruitment@wrenchwise.in, harithathiru.04@gmail.com")
        print("  All admin passwords: Admin@123")
        print("  HR:    hr@trms.com / Hr@123456")

    finally:
        db.close()


if __name__ == "__main__":
    seed()
