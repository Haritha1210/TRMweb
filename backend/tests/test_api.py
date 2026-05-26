import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.models import User, UserRole
from app.middleware.auth import get_password_hash

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    user = User(
        email="test@trms.com",
        hashed_password=get_password_hash("Test@123456"),
        full_name="Test User",
        role=UserRole.HR_RECRUITER,
    )
    db.add(user)
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_login():
    response = client.post(
        "/api/v1/auth/login",
        data={"username": "test@trms.com", "password": "Test@123456"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_create_candidate():
    login = client.post(
        "/api/v1/auth/login",
        data={"username": "test@trms.com", "password": "Test@123456"},
    )
    token = login.json()["access_token"]

    response = client.post(
        "/api/v1/candidates",
        json={
            "full_name": "John Doe",
            "email": "john@example.com",
            "phone": "+1234567890",
            "preferred_role": "Trainer",
            "skills": ["Python", "Java"],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 201
    assert response.json()["full_name"] == "John Doe"


def test_duplicate_detection():
    login = client.post(
        "/api/v1/auth/login",
        data={"username": "test@trms.com", "password": "Test@123456"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    client.post(
        "/api/v1/candidates",
        json={"full_name": "Jane Doe", "email": "jane@example.com", "phone": "+1111111111"},
        headers=headers,
    )

    response = client.post(
        "/api/v1/candidates",
        json={"full_name": "Jane Doe", "email": "jane@example.com", "phone": "+1111111111"},
        headers=headers,
    )
    assert response.status_code == 201
    assert response.json()["is_duplicate"] is True
