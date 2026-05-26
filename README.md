# Trainer Resource Management System (TRMS)

AI-powered full-stack recruitment platform for HR teams to manage trainer/candidate resumes, workflows, follow-ups, and lifecycle tracking.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐
│  Next.js    │────▶│   FastAPI    │────▶│  PostgreSQL  │
│  Frontend   │     │   Backend    │     │   Database   │
└─────────────┘     └──────┬───────┘     └──────────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
         ┌────────┐  ┌─────────┐  ┌─────────┐
         │ Redis  │  │Elastic- │  │  AWS    │
         │Celery  │  │ search  │  │S3/Textract│
         └────────┘  └─────────┘  └─────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS, Zustand, React Hook Form |
| Backend | FastAPI, SQLAlchemy, JWT, Celery |
| Database | PostgreSQL |
| Search | Elasticsearch |
| Storage | AWS S3 |
| OCR | AWS Textract |
| AI Parsing | OpenAI API |
| Email | Brevo API |

## Quick Start (Docker)

```bash
# 1. Clone and configure
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env.local

# 2. Start all services
docker-compose up -d

# 3. Seed sample data
docker-compose exec backend python scripts/seed_data.py

# 4. Access
# Frontend:  http://localhost:3000
# API Docs:  http://localhost:8000/docs
# Health:    http://localhost:8000/health
```

## Default Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@trms.com | Admin@123 |
| HR Recruiter | hr@trms.com | Hr@123456 |

## Local Development (without Docker)

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
cp .env.example .env
# Start PostgreSQL, Redis, Elasticsearch locally
uvicorn app.main:app --reload --port 8000

# Celery worker (separate terminal)
celery -A app.workers.celery_app worker --loglevel=info

# Seed data
python scripts/seed_data.py

# Run tests
pytest tests/ -v
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login/json` | Login |
| GET | `/api/v1/auth/me` | Current user |
| GET | `/api/v1/dashboard` | Dashboard metrics & charts |
| GET | `/api/v1/candidates` | List/filter candidates |
| POST | `/api/v1/candidates` | Create candidate (manual) |
| POST | `/api/v1/candidates/upload` | Upload resume |
| POST | `/api/v1/candidates/upload/bulk` | Bulk upload |
| PATCH | `/api/v1/candidates/{id}/status` | Update lifecycle status |
| GET | `/api/v1/search` | Elasticsearch search |
| POST | `/api/v1/export` | Export CSV/Excel/PDF |
| POST | `/api/v1/email/send` | Send/bulk email |
| POST | `/api/v1/candidates/{id}/interactions` | Add timeline entry |
| POST | `/api/v1/candidates/{id}/followups` | Schedule follow-up |

Full documentation at `http://localhost:8000/docs` (Swagger UI).

## Modules Implemented

- **Authentication** — JWT login, RBAC (Admin, HR Recruiter), forgot password
- **Dashboard** — Metrics cards, funnel/role/experience/location charts, activity feed
- **Resume Intake** — Drag & drop upload, bulk upload, manual entry
- **AI Resume Parsing** — Textract OCR + OpenAI extraction (Celery async pipeline)
- **Duplicate Detection** — Email, phone, name+phone matching
- **Candidate Profiles** — Full CRUD with skills, HR enrichment fields
- **Lifecycle Tracking** — New → Contacted → In Progress → Interested → Completed/Rejected
- **Interaction Timeline** — Calls, emails, notes, meetings
- **Follow-up Reminders** — Date/time scheduling with notes
- **Search & Filtering** — Multi-filter + Elasticsearch fallback
- **Export** — CSV, Excel, PDF
- **Email** — Brevo integration with templates
- **Assignment History** — Client/project tracking
- **Reports** — Analytics dashboard

## Database Schema

Tables: `users`, `resumes`, `candidate_profiles`, `skills`, `candidate_skills`, `interactions`, `followups`, `lifecycle_status`, `assignments`, `duplicate_logs`, `notifications`, `email_logs`

## Environment Variables

See `backend/.env.example` for all configuration options. Key variables:

- `OPENAI_API_KEY` — Enables AI resume parsing
- `AWS_*` — Enables S3 storage and Textract OCR
- `BREVO_API_KEY` — Enables email sending
- `ELASTICSEARCH_URL` — Enables fast search

Without external services, the app runs in development mode with local file storage, regex-based parsing, and PostgreSQL full-text fallback search.

## Deployment

| Service | Platform |
|---------|----------|
| Frontend | Vercel |
| Backend | AWS EC2 / Render |
| Database | AWS RDS PostgreSQL |
| Search | Elastic Cloud |
| Storage | AWS S3 |

## Project Structure

```
TRM Web WW/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entry
│   │   ├── config.py            # Settings
│   │   ├── database.py          # SQLAlchemy
│   │   ├── models/              # ORM models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routes/              # API endpoints
│   │   ├── services/            # Business logic
│   │   ├── middleware/          # Auth, logging
│   │   ├── workers/             # Celery tasks
│   │   └── utils/               # Helpers
│   ├── scripts/seed_data.py
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/                 # Next.js pages
│       ├── components/          # UI components
│       ├── services/            # API client
│       └── store/               # Zustand state
└── docker-compose.yml
```
