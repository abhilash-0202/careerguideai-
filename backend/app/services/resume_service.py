import io
import logging
from typing import Dict, Any, Optional
from app.services.profile_parser import profile_parser
from app.services.matching_service import UserProfileInput

logger = logging.getLogger("careerguide.resume")

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB limit

class ResumeService:
    def extract_text_from_file(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """
        Validates resume file, extracts readable text from PDF or DOCX format,
        and returns clean text metadata. Raises ValueError for invalid, empty, or corrupt files.
        """
        if not file_bytes or len(file_bytes) == 0:
            raise ValueError("The uploaded file is empty.")

        if len(file_bytes) > MAX_FILE_SIZE_BYTES:
            raise ValueError(f"File size exceeds maximum allowed limit of 5 MB ({len(file_bytes)/(1024*1024):.2f} MB uploaded).")

        ext = filename.split(".")[-1].lower() if "." in filename else ""
        if ext not in ["pdf", "docx"]:
            raise ValueError(f"Unsupported file type '.{ext}'. Please upload a PDF (.pdf) or Word document (.docx).")

        extracted_text = ""
        try:
            if ext == "pdf":
                import pypdf
                reader = pypdf.PdfReader(io.BytesIO(file_bytes))
                page_texts = []
                for page in reader.pages:
                    txt = page.extract_text()
                    if txt:
                        page_texts.append(txt)
                extracted_text = "\n".join(page_texts)

            elif ext == "docx":
                import docx
                doc = docx.Document(io.BytesIO(file_bytes))
                para_texts = [p.text for p in doc.paragraphs if p.text.strip()]
                extracted_text = "\n".join(para_texts)

        except Exception as e:
            logger.error(f"Text extraction failed for file '{filename}': {str(e)}")
            raise ValueError(f"Unable to read text from file '{filename}'. Ensure document is not corrupt or password-protected.") from e

        cleaned_text = extracted_text.strip()
        if not cleaned_text or len(cleaned_text) < 10:
            raise ValueError(f"No readable text could be extracted from '{filename}'. The file may contain scanned images or empty content.")

        logger.info(f"Successfully extracted {len(cleaned_text)} characters from resume '{filename}'")
        return {
            "text": cleaned_text,
            "filename": filename,
            "file_type": ext,
            "char_count": len(cleaned_text)
        }

    def extract_profile_from_resume_text(self, text: str) -> Dict[str, Any]:
        """
        Applies rule-based profile parsing on extracted resume text to identify
        confirmed department, skills, interests, and goals without hallucinating facts.
        """
        parsed = profile_parser.parse_profile_from_text(text)
        if not parsed:
            return {
                "department": "Not Found",
                "skills": [],
                "interests": [],
                "career_goals": [],
                "confirmed": False
            }

        return {
            "department": parsed.department or "Not Found",
            "skills": parsed.skills,
            "interests": parsed.interests if parsed.interests else [],
            "career_goals": parsed.career_goals if parsed.career_goals else [],
            "confirmed": True
        }

resume_service = ResumeService()
