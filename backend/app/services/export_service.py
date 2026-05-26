import csv
import io
import logging
from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models import CandidateProfile, CandidateSkill, CandidateStatus, Skill
from app.schemas import ExportRequest

logger = logging.getLogger("trms")


class ExportService:
    HEADERS = [
        "ID", "Full Name", "Email", "Phone", "Location", "Role",
        "Experience (Years)", "Current Company", "Status", "Skills",
        "Expected CTC", "Work Mode", "Created At",
    ]

    @staticmethod
    def _get_candidates(db: Session, request: ExportRequest) -> list[CandidateProfile]:
        query = (
            db.query(CandidateProfile)
            .options(joinedload(CandidateProfile.skills).joinedload(CandidateSkill.skill))  # type: ignore[arg-type]
            .filter(CandidateProfile.is_duplicate == False)
        )

        if request.candidate_ids:
            query = query.filter(CandidateProfile.id.in_(request.candidate_ids))
        elif request.status:
            query = query.filter(CandidateProfile.status == request.status)

        return query.order_by(CandidateProfile.full_name).all()

    @staticmethod
    def _row(candidate: CandidateProfile) -> list:
        skills = ", ".join(cs.skill.name for cs in candidate.skills)
        return [
            candidate.id,
            candidate.full_name,
            candidate.email or "",
            candidate.phone or "",
            candidate.location or "",
            candidate.preferred_role or "",
            candidate.total_experience or "",
            candidate.current_company or "",
            candidate.status.value,
            skills,
            candidate.expected_ctc or "",
            candidate.work_mode.value if candidate.work_mode else "",
            candidate.created_at.strftime("%Y-%m-%d"),
        ]

    @classmethod
    def export_csv(cls, db: Session, request: ExportRequest) -> str:
        candidates = cls._get_candidates(db, request)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(cls.HEADERS)
        for c in candidates:
            writer.writerow(cls._row(c))
        return output.getvalue()

    @classmethod
    def export_excel(cls, db: Session, request: ExportRequest) -> bytes:
        from openpyxl import Workbook
        candidates = cls._get_candidates(db, request)
        wb = Workbook()
        ws = wb.active
        ws.title = "Candidates"
        ws.append(cls.HEADERS)
        for c in candidates:
            ws.append(cls._row(c))
        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    @classmethod
    def export_pdf(cls, db: Session, request: ExportRequest) -> bytes:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
        from reportlab.lib.styles import getSampleStyleSheet

        candidates = cls._get_candidates(db, request)
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
        styles = getSampleStyleSheet()

        data = [cls.HEADERS]
        for c in candidates:
            data.append([str(v) for v in cls._row(c)])

        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))

        elements = [
            Paragraph(f"TRMS Export - {datetime.now().strftime('%Y-%m-%d %H:%M')}", styles["Title"]),
            table,
        ]
        doc.build(elements)
        return buffer.getvalue()
