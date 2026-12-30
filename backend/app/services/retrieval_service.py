import logging
import math
import re
from collections import Counter
from typing import List, Dict, Any, Optional, Tuple
from app.knowledge.knowledge_service import knowledge_service

logger = logging.getLogger("careerguide.retrieval")


class RetrievalService:
    """Hybrid RAG retriever for CareerGuide.

    Retrieval uses three signals:
      1. exact career/entity matches (highest priority),
      2. weighted lexical overlap,
      3. TF-IDF cosine similarity over the career knowledge base.

    The result is deliberately conservative: a weak retrieval is returned as
    "no reliable local context" so the chat layer can use the external Groq API
    instead of grounding an answer on an unrelated career.
    """

    STOP_WORDS = {
        "what", "which", "how", "can", "could", "would", "should", "i", "me", "my",
        "for", "the", "a", "an", "is", "are", "to", "do", "does", "did", "of", "in",
        "on", "with", "from", "and", "or", "about", "please", "give", "tell", "show",
        "based", "profile", "career", "careers", "option", "options", "path", "roadmap",
        "road", "map", "step", "steps", "become", "becoming", "want", "need", "me",
        "for", "this", "that", "would", "will", "into", "than", "then", "also", "just",
        "should", "could", "there", "their", "your", "you", "have", "has", "had", "do",
    }

    # Small domain expansion improves retrieval for common career phrasing while
    # remaining deterministic and offline. It is not used to invent facts.
    QUERY_EXPANSIONS = {
        "pay": ["salary", "compensation", "earnings"],
        "package": ["salary", "compensation"],
        "earn": ["salary", "compensation"],
        "job": ["role", "career", "employment"],
        "jobs": ["roles", "career", "employment"],
        "learn": ["skills", "training", "courses"],
        "skills": ["skill", "training", "competencies"],
        "study": ["education", "degree", "training"],
        "switch": ["transition", "career change"],
        "switching": ["transition", "career change"],
        "change": ["transition", "career change"],
        "nontechnical": ["business", "management", "creative", "healthcare", "education"],
        "non-technical": ["business", "management", "creative", "healthcare", "education"],
    }

    def __init__(self):
        self._index_signature: Optional[int] = None
        self._documents: List[Dict[str, Any]] = []
        self._idf: Dict[str, float] = {}
        self._doc_vectors: List[Dict[str, float]] = []
        self._norms: List[float] = []

    def _tokens(self, text: str) -> List[str]:
        return [t for t in re.findall(r"[a-z0-9+#.]+", (text or "").lower()) if t not in self.STOP_WORDS]

    def _expanded_tokens(self, text: str) -> List[str]:
        tokens = self._tokens(text)
        expanded = list(tokens)
        for token in tokens:
            expanded.extend(self.QUERY_EXPANSIONS.get(token, []))
        return expanded

    @staticmethod
    def _career_search_text(career: Dict[str, Any]) -> str:
        weighted = []
        # Repeating high-value fields is intentional: it is a simple way to give
        # names and aliases more weight without another dependency.
        for _ in range(6):
            weighted.append(str(career.get("name", "")))
        for _ in range(4):
            weighted.extend(str(x) for x in (career.get("aliases") or []))
        for _ in range(3):
            weighted.append(str(career.get("category", "")))
        weighted.extend(str(career.get("description", "")) for _ in range(1))
        for key in ("keywords", "interests", "primary_interests", "related_interests",
                    "core_skills", "advanced_skills", "job_roles", "departments",
                    "education", "courses", "certifications"):
            weighted.extend(str(x) for x in (career.get(key) or []))
        return " ".join(weighted)

    def _ensure_index(self) -> None:
        careers = knowledge_service.get_all_careers()
        signature = hash(tuple((c.get("id"), c.get("name"), c.get("description", "")) for c in careers))
        if self._index_signature == signature and self._documents:
            return

        self._documents = []
        document_tokens: List[List[str]] = []
        df = Counter()
        for career in careers:
            text = self._career_search_text(career)
            tokens = self._tokens(text)
            document_tokens.append(tokens)
            for token in set(tokens):
                df[token] += 1
            self._documents.append(career)

        n_docs = max(1, len(self._documents))
        self._idf = {term: math.log((1 + n_docs) / (1 + freq)) + 1.0 for term, freq in df.items()}
        self._doc_vectors = []
        self._norms = []
        for tokens in document_tokens:
            counts = Counter(tokens)
            total = max(1, len(tokens))
            vector = {term: (count / total) * self._idf.get(term, 1.0) for term, count in counts.items()}
            norm = math.sqrt(sum(v * v for v in vector.values())) or 1.0
            self._doc_vectors.append(vector)
            self._norms.append(norm)
        self._index_signature = signature
        logger.info("Built hybrid RAG index with %d career documents", len(self._documents))

    def _cosine(self, query_tokens: List[str], doc_vector: Dict[str, float], doc_norm: float) -> float:
        if not query_tokens:
            return 0.0
        counts = Counter(query_tokens)
        total = max(1, len(query_tokens))
        q_vector = {term: (count / total) * self._idf.get(term, 0.0) for term, count in counts.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vector.values())) or 1.0
        dot = sum(value * doc_vector.get(term, 0.0) for term, value in q_vector.items())
        return max(0.0, min(1.0, dot / (q_norm * doc_norm)))

    def _exact_name(self, query: str, career: Dict[str, Any]) -> bool:
        q = re.sub(r"\s+", " ", (query or "").lower()).strip()
        names = [career.get("name", "")] + list(career.get("aliases") or [])
        for raw in names:
            name = str(raw or "").strip().lower()
            if not name:
                continue
            # One-word aliases attached to multi-word careers are too broad.
            if raw in (career.get("aliases") or []) and len(name.split()) == 1 and len(str(career.get("name", "")).split()) > 1:
                continue
            if re.search(r"\b" + re.escape(name) + r"\b", q):
                return True
        return False

    def _score(self, query: str, career: Dict[str, Any], cosine: float) -> Tuple[float, Dict[str, float]]:
        q_tokens = set(self._expanded_tokens(query))
        text_tokens = set(self._tokens(self._career_search_text(career)))
        overlap = len(q_tokens & text_tokens)
        coverage = overlap / max(1, min(len(q_tokens), 8))
        exact = 1.0 if self._exact_name(query, career) else 0.0

        # Weighted hybrid score. Exact names dominate; TF-IDF supplies semantic-ish
        # relevance at corpus level; overlap stabilizes very short queries.
        score = (0.62 * exact) + (0.26 * cosine) + (0.12 * min(1.0, coverage))
        if exact:
            score = max(score, 0.92)
        return round(min(1.0, score), 4), {
            "exact_name": exact,
            "tfidf_cosine": round(cosine, 4),
            "token_coverage": round(coverage, 4),
        }

    def _unknown_explicit_target(self, query: str) -> bool:
        """Detect a user-specified target that is not represented in the KB.

        This is the key guard for questions such as `roadmap to become a security
        guard`: a broad word like `security` can otherwise retrieve Security Engineer.
        """
        text = re.sub(r"\s+", " ", (query or "").lower()).strip()
        if not text:
            return False
        patterns = [
            r"\b(?:roadmap|road map|steps?|path)\s+(?:for|to)\s+(?:(?:a|an|the)\s+)?([^?.!,]+)",
            r"\b(?:become|becoming|work as|career as)\s+(?:(?:a|an|the)\s+)?([^?.!,]+)",
            r"\b(?:salary|pay|skills?|courses?|training|jobs?|roles?)\s+(?:for|of|in)\s+(?:(?:a|an|the)\s+)?([^?.!,]+)",
        ]
        careers = self._documents
        known_names = []
        for career in careers:
            career_name = str(career.get("name", "")).lower().strip()
            if career_name:
                known_names.append(career_name)
            for alias in (career.get("aliases") or []):
                alias_name = str(alias).lower().strip()
                # A one-word alias such as `security` is too broad to establish
                # that an explicit target like `security guard` exists.
                if alias_name and not (len(alias_name.split()) == 1 and len(career_name.split()) > 1):
                    known_names.append(alias_name)
        for pattern in patterns:
            match = re.search(pattern, text)
            if not match:
                continue
            target = re.sub(r"\s+", " ", match.group(1)).strip(" .?!,;:")
            if not target:
                continue
            if any(re.search(r"\b" + re.escape(name) + r"\b", target) for name in known_names if name):
                return False
            # Only treat a multi-token target as an explicit unknown career. A
            # generic one-word phrase such as `a job` should not disable retrieval.
            target_tokens = [t for t in self._tokens(target) if t not in {"career", "job", "role", "path"}]
            if len(target_tokens) >= 2:
                logger.info("RAG target guard: no known career matches explicit target %r", target)
                return True
        return False

    def retrieve_relevant_documents(
        self,
        query: str,
        top_k: int = 4,
        category_filter: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not query or not query.strip():
            return []
        self._ensure_index()
        if self._unknown_explicit_target(query):
            return []
        q_tokens = self._expanded_tokens(query)
        if not q_tokens:
            return []

        scored = []
        for idx, career in enumerate(self._documents):
            if category_filter and career.get("category") != category_filter:
                continue
            cosine = self._cosine(q_tokens, self._doc_vectors[idx], self._norms[idx])
            score, signals = self._score(query, career, cosine)
            # A query with an exact career name is trusted. Otherwise require a
            # real vector/lexical signal so random careers never become context.
            if not signals["exact_name"] and cosine < 0.075 and signals["token_coverage"] < 0.25:
                continue
            content = (
                f"Career: {career.get('name', '')}\n"
                f"Category: {career.get('category', '')}\n"
                f"Description: {career.get('description', '')}\n"
                f"Core Skills: {', '.join(career.get('core_skills', []))}\n"
                f"Advanced Skills: {', '.join(career.get('advanced_skills', []))}\n"
                f"Job Roles: {', '.join(career.get('job_roles', []))}\n"
                f"Courses: {', '.join(career.get('courses', []))}\n"
                f"Certifications: {', '.join(career.get('certifications', []))}\n"
                f"Education: {career.get('education', '')}\n"
                f"Interests: {', '.join(career.get('interests', []))}\n"
                f"Salary Range: {career.get('salary_range', '')}\n"
                f"Salary Breakdown: {career.get('salary_breakdown', {})}\n"
                f"Roadmap/Learning Path: {'; '.join(career.get('learning_path', []))}"
            )
            scored.append({
                "id": career.get("id", career.get("name", "career")),
                "score": score,
                "signals": signals,
                "payload": {
                    "title": career.get("name", "Career"),
                    "content": content,
                    "entity_type": "career",
                    "career_id": career.get("id", ""),
                    "category": career.get("category", ""),
                    "source": "CareerGuide career knowledge base",
                },
            })

        scored.sort(key=lambda item: item["score"], reverse=True)
        hits = scored[: max(1, min(top_k, 6))]

        # IMPORTANT: do not pass every top-k record just because the first record
        # matched strongly. A query like "salary for Data Scientist" can have one
        # excellent exact match followed by weak, unrelated careers. Keep only
        # records that are both above the absolute floor and reasonably close to
        # the best result.
        if hits:
            top_score = float(hits[0].get("score", 0.0) or 0.0)
            relevance_floor = max(0.30, top_score * 0.55)
            hits = [
                hit for hit in hits
                if float(hit.get("score", 0.0) or 0.0) >= relevance_floor
            ]

        logger.info(
            "Hybrid RAG retrieved %d records for query=%r top_score=%s",
            len(hits), query, hits[0]["score"] if hits else 0.0,
        )
        return hits

    def build_rag_context_prompt(self, query: str, top_k: int = 4) -> str:
        hits = self.retrieve_relevant_documents(query=query, top_k=top_k)
        if not hits or float(hits[0].get("score", 0.0)) < 0.30:
            return (
                "RAG STATUS: No sufficiently relevant local knowledge was retrieved for the current question. "
                "Do not force a local career match. Use the configured external AI/API path for the current question."
            )
        context_blocks = [
            "RAG STATUS: Relevant local knowledge retrieved. Ground factual career details only in the records below.",
            "If the user asks about a career not represented below, do not substitute a nearby career.",
        ]
        for idx, hit in enumerate(hits):
            payload = hit.get("payload", {})
            context_blocks.append(
                f"--- Retrieved record {idx + 1} | relevance {hit.get('score', 0.0):.2f} ---\n"
                f"Title: {payload.get('title', 'Career Fact')}\n"
                f"Category: {payload.get('category', '')}\n"
                f"{payload.get('content', '')}"
            )
        return "\n\n".join(context_blocks)


retrieval_service = RetrievalService()
