import logging
import httpx

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import EmailLog, CandidateProfile

settings = get_settings()
logger = logging.getLogger("trms")

EMAIL_TEMPLATES = {
    "interview_invitation": {
        "subject": "Interview Invitation - {role} | WiseRecruitment",
        "body": "Dear {name},\n\nWe are pleased to invite you for an interview for the {role} position.\n\nBest regards,\nWiseRecruitment Team",
    },
    "follow_up": {
        "subject": "Follow-up: {role} Opportunity | WiseRecruitment",
        "body": "Dear {name},\n\nWe wanted to follow up regarding the {role} opportunity we discussed.\n\nBest regards,\nWiseRecruitment Team",
    },
    "general": {
        "subject": "Update from WiseRecruitment",
        "body": "Dear {name},\n\n{message}\n\nBest regards,\nWiseRecruitment Team",
    },
}


class EmailService:
    BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"

    @staticmethod
    def send_email(
        db: Session,
        recipient_email: str,
        subject: str,
        body: str,
        sent_by: int,
        candidate_id: int | None = None,
        template_name: str | None = None,
    ) -> bool:
        success = False

        if settings.brevo_api_key:
            try:
                with httpx.Client() as client:
                    response = client.post(
                        EmailService.BREVO_API_URL,
                        headers={
                            "api-key": settings.brevo_api_key,
                            "Content-Type": "application/json",
                        },
                        json={
                            "sender": {"name": settings.brevo_sender_name, "email": settings.brevo_sender_email},
                            "to": [{"email": recipient_email}],
                            "subject": subject,
                            "textContent": body,
                        },
                        timeout=30,
                    )
                    success = response.status_code in (200, 201, 202)
            except Exception as e:
                logger.error(f"Brevo email failed: {e}")
        else:
            logger.info(f"[DEV] Email to {recipient_email}: {subject}")
            success = True

        log = EmailLog(
            candidate_id=candidate_id,
            sent_by=sent_by,
            recipient_email=recipient_email,
            subject=subject,
            template_name=template_name,
            status="sent" if success else "failed",
        )
        db.add(log)
        db.commit()
        return success

    @staticmethod
    def send_bulk(
        db: Session,
        candidate_ids: list[int],
        subject: str,
        body: str,
        sent_by: int,
        template_name: str | None = None,
    ) -> dict:
        results = {"sent": 0, "failed": 0, "skipped": 0}
        candidates = db.query(CandidateProfile).filter(CandidateProfile.id.in_(candidate_ids)).all()

        for candidate in candidates:
            if not candidate.email:
                results["skipped"] += 1
                continue

            personalized_subject = subject.replace("{name}", candidate.full_name).replace("{role}", candidate.preferred_role or "")
            personalized_body = body.replace("{name}", candidate.full_name).replace("{role}", candidate.preferred_role or "")

            if EmailService.send_email(
                db, candidate.email, personalized_subject, personalized_body,
                sent_by, candidate.id, template_name,
            ):
                results["sent"] += 1
            else:
                results["failed"] += 1

        return results

    @staticmethod
    def get_template(name: str) -> dict | None:
        return EMAIL_TEMPLATES.get(name)
