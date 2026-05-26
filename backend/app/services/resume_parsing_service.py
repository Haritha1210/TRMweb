import json
import logging
import re

import httpx

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger("wiserecruitment")

RESUME_PARSE_PROMPT = """You are an expert HR resume parser. Extract accurate structured data from the resume.
The person's FULL NAME must be extracted from the resume content itself — never guess or derive it from anything else.
Return ONLY valid JSON (no markdown) with this exact schema:
{
  "full_name": "string (extract from resume text/image, never from filename)",
  "email": "string or empty",
  "phone": "string or empty",
  "location": "city/country",
  "total_experience": number (years, decimal ok),
  "relevant_experience": number,
  "skills": ["technical skills, frameworks, languages"],
  "tools": ["software, platforms, IDEs, cloud tools, DevOps tools"],
  "certifications": ["strings"],
  "current_company": "string",
  "previous_companies": ["strings"],
  "education": ["strings"],
  "linkedin_url": "string or empty",
  "github_url": "string or empty",
  "portfolio_url": "string or empty",
  "preferred_role": "best job title fit",
  "summary": "one line professional summary",
  "current_ctc": number or null (monthly/annual CTC as a number, if mentioned),
  "expected_ctc": number or null (monthly/annual expected CTC as a number, if mentioned),
  "notice_period": "string or empty (e.g. 30 days, 2 months, Immediate)",
  "availability": "string or empty (e.g. Immediate, 1 week, etc.)",
  "work_mode": "online or hybrid or offline or null (strictly match one of these lowercase values if mentioned)",
  "domain_expertise": "string or empty (e.g. Finance, Healthcare, E-commerce, etc.)"
}
Extract as many skills, tools, certifications, education entries and companies as you can find.
Be thorough on skills and tools. Infer experience years from work history when not stated.
"""


class ResumeParsingService:
    """Fast resume parsing: pypdf/docx text extraction + Google Gemini."""

    @staticmethod
    def extract_text_local(file_content: bytes, file_type: str) -> str:
        ft = file_type.lower()
        if ft == ".pdf":
            try:
                from pypdf import PdfReader
                from io import BytesIO
                reader = PdfReader(BytesIO(file_content))
                parts = []
                for page in reader.pages[:15]:
                    t = page.extract_text()
                    if t:
                        parts.append(t)
                text = "\n".join(parts).strip()
                if len(text) > 100:
                    return text[:20000]
            except Exception as e:
                logger.warning(f"pypdf extract failed: {e}")

        if ft in (".docx",):
            try:
                from docx import Document
                from io import BytesIO
                doc = Document(BytesIO(file_content))
                return "\n".join(p.text for p in doc.paragraphs if p.text.strip())[:20000]
            except Exception as e:
                logger.warning(f"docx extract failed: {e}")

        if ft in (".doc",):
            return file_content.decode("utf-8", errors="ignore")[:15000]

        if ft in (".jpg", ".jpeg", ".png"):
            return ""

        text = file_content.decode("utf-8", errors="ignore")
        if ft == ".pdf" and len(text) < 200:
            readable = re.findall(r"[\x20-\x7E\n\r\t]{4,}", file_content.decode("latin-1", errors="ignore"))
            return "\n".join(readable[:800])[:15000]
        return text[:15000]

    @staticmethod
    def ocr_with_textract(file_content: bytes) -> str:
        if not settings.aws_access_key_id:
            return ""
        try:
            import boto3
            client = boto3.client(
                "textract",
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
                region_name=settings.aws_region,
            )
            response = client.detect_document_text(Document={"Bytes": file_content})
            lines = [b["Text"] for b in response["Blocks"] if b["BlockType"] == "LINE"]
            return "\n".join(lines)
        except Exception as e:
            logger.warning(f"Textract failed: {e}")
            return ""

    @classmethod
    def parse_with_gemini(cls, text: str, file_content: bytes | None = None, file_type: str | None = None) -> dict:
        if not settings.gemini_api_key:
            return cls._fallback_parse(text)

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
        )

        parts = []

        # Check if we should use multimodal input
        is_image = file_type and file_type.lower() in (".jpg", ".jpeg", ".png")
        is_scanned_pdf = file_type and file_type.lower() == ".pdf" and len(text.strip()) < 80

        if file_content and (is_image or is_scanned_pdf):
            import base64
            mime_type = "application/pdf"
            if is_image:
                mime_type = "image/png" if file_type.lower() == ".png" else "image/jpeg"

            b64_data = base64.b64encode(file_content).decode("utf-8")

            parts.append({"text": RESUME_PARSE_PROMPT})
            parts.append({
                "inlineData": {
                    "mimeType": mime_type,
                    "data": b64_data
                }
            })
        else:
            if not text.strip():
                return cls._fallback_parse(text)
            parts.append({"text": RESUME_PARSE_PROMPT + "\n\nResume text:\n" + text[:15000]})

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": 4096,
                "responseMimeType": "application/json",
            },
        }
        try:
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            raw = data["candidates"][0]["content"]["parts"][0]["text"]
            raw = raw.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?\n?", "", raw)
                raw = re.sub(r"\n?```$", "", raw)
            parsed = json.loads(raw)
            return cls._normalize_parsed(parsed)
        except Exception as e:
            logger.warning(f"Gemini parse failed: {e}")
            return cls._fallback_parse(text)

    @staticmethod
    def _normalize_parsed(parsed: dict) -> dict:
        for key in ("skills", "tools", "certifications", "previous_companies", "education"):
            val = parsed.get(key)
            if val is None:
                parsed[key] = []
            elif isinstance(val, str):
                parsed[key] = [s.strip() for s in val.split(",") if s.strip()]
        for num_key in ("total_experience", "relevant_experience", "current_ctc", "expected_ctc"):
            try:
                val = parsed.get(num_key)
                if val is not None:
                    parsed[num_key] = float(val)
                else:
                    parsed[num_key] = None if num_key in ("current_ctc", "expected_ctc") else 0.0
            except (TypeError, ValueError):
                parsed[num_key] = None if num_key in ("current_ctc", "expected_ctc") else 0.0

        # Ensure work_mode matches the enum values lowercase (online, hybrid, offline)
        wm = parsed.get("work_mode")
        if isinstance(wm, str):
            wm = wm.lower().strip()
            if wm in ("online", "hybrid", "offline"):
                parsed["work_mode"] = wm
            else:
                parsed["work_mode"] = None
        else:
            parsed["work_mode"] = None

        return parsed

    @staticmethod
    def _extract_name_from_text(text: str) -> str:
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        skip_patterns = re.compile(
            r"^(resume|cv|curriculum vitae|professional summary|profile|"
            r"contact|experience|education|skills|objective|summary|"
            r"work history|employment|qualification|about me|"
            r"phone|email|address|linkedin|github|portfolio)$",
            re.I,
        )
        for line in lines[:10]:
            cleaned = line.strip().strip("|–-—.:;#*")
            if skip_patterns.match(cleaned):
                continue
            if len(cleaned) < 2 or len(cleaned) > 60:
                continue
            if re.match(r"^[\d\s\+\-\(\)]+$", cleaned):
                continue
            if re.match(r"^[\w.+-]+@[\w-]+\.[\w.-]+$", cleaned):
                continue
            if re.match(r"^https?://", cleaned, re.I):
                continue
            if re.match(r"^[A-Z][a-z]+ [A-Z][a-z]+", cleaned):
                return cleaned
            if re.match(r"^[A-Z][a-z]+ [A-Z]\. [A-Z][a-z]+", cleaned):
                return cleaned
            if re.match(r"^[A-Z][a-z]+ [A-Z][a-z]+ [A-Z][a-z]+", cleaned):
                return cleaned
        return lines[0][:100] if lines else "Unknown"

    @staticmethod
    def _fallback_parse(text: str) -> dict:
        email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
        phone_match = re.search(r"(\+?\d[\d\s\-().]{8,}\d)", text)
        linkedin_match = re.search(r"(https?://(?:www\.)?linkedin\.com/in/[\w\-]+)", text, re.I)
        github_match = re.search(r"(https?://(?:www\.)?github\.com/[\w\-]+)", text, re.I)
        name = ResumeParsingService._extract_name_from_text(text)

        skill_keywords = re.findall(
            r"\b(Python|Java|JavaScript|TypeScript|React|Node\.?js|SQL|AWS|Docker|Kubernetes|"
            r"FastAPI|Django|Spring|Angular|Vue|PostgreSQL|MongoDB|Git|CI/CD|Azure|GCP|"
            r"Machine Learning|TensorFlow|PyTorch|Excel|Power BI|Tableau|Jira|Figma)\b",
            text,
            re.I,
        )
        skills = list(dict.fromkeys(s.title() if s.islower() else s for s in skill_keywords))

        return {
            "full_name": name,
            "email": email_match.group(0) if email_match else "",
            "phone": phone_match.group(0).strip() if phone_match else "",
            "location": "",
            "total_experience": 0.0,
            "relevant_experience": 0.0,
            "skills": skills,
            "tools": [],
            "certifications": [],
            "current_company": "",
            "previous_companies": [],
            "education": [],
            "linkedin_url": linkedin_match.group(0) if linkedin_match else "",
            "github_url": github_match.group(0) if github_match else "",
            "portfolio_url": "",
            "preferred_role": "",
            "summary": "",
            "current_ctc": None,
            "expected_ctc": None,
            "notice_period": "",
            "availability": "",
            "work_mode": None,
            "domain_expertise": "",
        }

    @classmethod
    def parse_resume(cls, file_content: bytes, file_type: str) -> tuple[str, dict]:
        ocr_text = cls.extract_text_local(file_content, file_type)
        if len(ocr_text.strip()) < 80:
            textract_text = cls.ocr_with_textract(file_content)
            if textract_text:
                ocr_text = textract_text
        parsed = cls.parse_with_gemini(ocr_text, file_content=file_content, file_type=file_type)
        return ocr_text, parsed
