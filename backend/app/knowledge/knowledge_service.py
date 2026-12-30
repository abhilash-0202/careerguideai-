import json
import os
import re
from typing import Dict, Any, List, Optional
from difflib import SequenceMatcher
from app.database import SessionLocal

KB_PATH = os.path.join(os.path.dirname(__file__), "career_kb.json")

class KnowledgeService:
    def __init__(self):
        self._data: Dict[str, Any] = {}
        self.load_kb()

    def load_kb(self):
        if os.path.exists(KB_PATH):
            with open(KB_PATH, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = {"careers": [], "skills": [], "skill_relationships": []}

    def get_all_careers(self) -> List[Dict[str, Any]]:
        # Prefer the seeded database so the career dataset is part of the same
        # persistence layer as users and chat history. Fall back to the bundled
        # JSON if the service is called before database initialization.
        try:
            from app.models import CareerRecord
            db = SessionLocal()
            rows = db.query(CareerRecord).all()
            db.close()
            if rows:
                # Keep persistent career records compatible with the bundled
                # knowledge base when a new version adds corrected fields such as
                # INR salary ranges. Do not overwrite the whole DB record; only
                # backfill missing/placeholder salary metadata from the shipped KB.
                bundled = {c.get("id"): c for c in self._data.get("careers", [])}
                result = []
                for row in rows:
                    record = dict(row.data or {})
                    source = bundled.get(row.id) or {}
                    source_salary = str(source.get("salary_range", ""))
                    current_salary = str(record.get("salary_range", ""))
                    if source_salary.startswith("₹") and not current_salary.startswith("₹"):
                        record["salary_range"] = source_salary
                        if source.get("salary_breakdown"):
                            record["salary_breakdown"] = source["salary_breakdown"]
                        if source.get("salary_source"):
                            record["salary_source"] = source["salary_source"]
                    result.append(record)
                return result
        except Exception:
            pass
        return self._data.get("careers", [])

    def get_career_by_id(self, career_id: str) -> Optional[Dict[str, Any]]:
        wanted = (career_id or "").strip().lower()
        for career in self.get_all_careers():
            if career.get("id", "").lower() == wanted:
                return career
        return None

    @staticmethod
    def _tokens(text: str) -> set[str]:
        return set(re.findall(r"[a-z0-9+#.]+", (text or "").lower()))

    def search_careers(self, query: str, limit: int = 12) -> List[Dict[str, Any]]:
        """Rank career records using names, aliases, keywords, interests and skills.
        This deliberately works without Qdrant or another external vector service.
        """
        q = (query or "").strip().lower()
        if not q:
            return []
        qt = self._tokens(q)
        stop = {"what", "which", "how", "can", "i", "me", "my", "for", "the", "a", "an", "is", "are", "to", "do", "should", "could", "would", "based", "on", "profile", "career", "careers", "options", "please", "give", "roadmap"}
        signal_tokens = qt - stop
        scored = []
        for c in self.get_all_careers():
            fields = [c.get("name", ""), c.get("category", ""), c.get("description", "")]
            for key in ("aliases", "keywords", "interests", "primary_interests", "related_interests", "core_skills", "job_roles", "departments"):
                fields.extend(c.get(key, []) or [])
            text = " ".join(str(x) for x in fields).lower()
            tt = self._tokens(text)
            overlap = len(signal_tokens & tt)
            phrase = 8 if q in text else 0
            name = str(c.get("name", "")).lower()
            name_score = 5 if name in q else 0
            fuzzy = max(SequenceMatcher(None, q, name).ratio(), *(SequenceMatcher(None, tok, name).ratio() for tok in signal_tokens)) if signal_tokens else SequenceMatcher(None, q, name).ratio()
            score = phrase + name_score + overlap * 2.5 + fuzzy * 0.8
            if score > 0:
                scored.append((score, c))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [c for _, c in scored[:limit]]

    def get_grounded_system_context(self) -> str:
        careers = self.get_all_careers()
        categories = sorted({c.get("category", "") for c in careers})
        return (
            "GROUNDED CAREER KNOWLEDGE BASE: "
            f"{len(careers)} career records across {len(categories)} career families. "
            "Use retrieved records for factual career details; do not invent precise salary or licensing claims. "
            "Career families include: " + ", ".join(categories)
        )

knowledge_service = KnowledgeService()
