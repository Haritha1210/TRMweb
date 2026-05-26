from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.config import get_settings
from app.database import engine, Base, SessionLocal
import app.models  # noqa: F401 — register ORM models with Base.metadata
from app.database_migrate import run_migrations
from app.routes import auth, candidates, operations
from app.middleware.logging_config import logger
from app.models import User, UserRole
from app.middleware.auth import get_password_hash

settings = get_settings()
limiter = Limiter(key_func=get_remote_address)

ADMIN_SEEDS = [
    {"email": "admin@trms.com", "password": "Admin@123", "name": "System Admin"},
    {"email": "talen@wrenchwise.in", "password": "Admin@123", "name": "Talent Admin"},
    {"email": "trainers@wrenchwise.in", "password": "Admin@123", "name": "Trainers Admin"},
    {"email": "faculty@wrenchwise.in", "password": "Admin@123", "name": "Faculty Admin"},
    {"email": "recruitment@wrenchwise.in", "password": "Admin@123", "name": "Recruitment Admin"},
    {"email": "harithathiru.04@gmail.com", "password": "Admin@123", "name": "Haritha Admin"},
]


def seed_admin_users():
    db = SessionLocal()
    try:
        for u in ADMIN_SEEDS:
            if not db.query(User).filter(User.email == u["email"]).first():
                db.add(User(
                    email=u["email"],
                    hashed_password=get_password_hash(u["password"]),
                    full_name=u["name"],
                    role=UserRole.ADMIN,
                ))
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    run_migrations()
    seed_admin_users()
    logger.info("WiseRecruitment API started")
    yield
    logger.info("WiseRecruitment API shutting down")


app = FastAPI(
    title="WiseRecruitment API",
    description="WiseRecruitment - AI-powered recruitment platform",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"

app.include_router(auth.router, prefix=API_PREFIX)
app.include_router(candidates.router, prefix=API_PREFIX)
app.include_router(operations.router, prefix=API_PREFIX)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "WiseRecruitment API", "version": "1.0.0"}


@app.get("/")
async def root():
    return {
        "message": "WiseRecruitment API",
        "docs": "/docs",
        "health": "/health",
    }
