from fastapi import APIRouter, HTTPException, status
from typing import List, Optional
from app.schemas.chat import (
    ChatMessage,
    ChatSession,
    ChatRequest,
    ChatResponse,
    CreateSessionRequest,
)
from app.services.session_service import session_service
from app.services.groq_service import groq_service
from app.services.profile_parser import profile_parser
from app.services.matching_service import matching_service
from app.services.retrieval_service import retrieval_service
from app.services.auth_service import auth_service
from app.services.user_profile_service import user_profile_service
from app.services.career_guard import is_career_related
from app.services.roadmap_service import roadmap_service, RoadmapRequest
from app.knowledge.knowledge_service import knowledge_service
import re
import logging
from fastapi import Header

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])


NON_TECH_CATEGORIES = {
    "Business & Strategy", "Product & Strategy", "Product & Business", "Finance & Accounting",
    "Banking & Insurance", "Marketing & Media", "Sales & Customer Careers", "Human Resources",
    "Healthcare & Medicine", "Education & Academia", "Law & Legal", "Government & Public Service",
    "Community & Nonprofit", "Psychology & Counseling", "Sports & Fitness", "Dance & Theatre",
    "Music & Performing Arts", "Film, TV & Production", "Art & Crafts", "Photography & Visual Media",
    "Fashion & Beauty", "Writing, Publishing & Languages", "Travel, Hospitality & Culinary",
    "Agriculture & Food", "Architecture & Construction", "Skilled Trades", "Maritime, Aviation & Transport",
    "Logistics & Supply Chain", "Entrepreneurship & Freelance", "Environment & Sustainability",
    "Social Sciences & Humanities", "Gaming & Esports", "Religion & Spirituality", "Design & Creative"
}

def _explicit_career_from_message(message: str):
    """Return an exact KB career mentioned in the current user message."""
    text = re.sub(r"\s+", " ", (message or "").lower()).strip()
    careers = knowledge_service.get_all_careers()
    candidates = []
    for career in careers:
        names = [career.get("name", "")] + list(career.get("aliases") or [])
        for name in names:
            name = (name or "").strip()
            if not name:
                continue
            if re.search(r"\b" + re.escape(name.lower()) + r"\b", text):
                candidates.append((len(name), career))
    return max(candidates, key=lambda x: x[0])[1] if candidates else None

def _explicit_careers_from_message(message: str) -> List[dict]:
    """Return every known career explicitly named in the current user message."""
    text = re.sub(r"\s+", " ", (message or "").lower()).strip()
    found = {}
    for career in knowledge_service.get_all_careers():
        names = [career.get("name", "")] + list(career.get("aliases") or [])
        for raw_name in names:
            name = (raw_name or "").strip()
            if not name:
                continue
            # Ignore broad one-word aliases such as "Security" for Security Engineer.
            if raw_name in (career.get("aliases") or []) and len(name.split()) == 1 and len((career.get("name") or "").split()) > 1:
                continue
            if re.search(r"\b" + re.escape(name.lower()) + r"\b", text):
                found[career.get("id", career.get("name", ""))] = career
                break
    return list(found.values())

def _grounded_career_answer(career: dict, question: str) -> str:
    """Answer a clear single-career question from the local KB, without LLM drift."""
    name = career.get("name", "Career")
    q = (question or "").lower()
    salary = career.get("salary_range") or "Not specified in the CareerGuide knowledge base."
    core = career.get("core_skills") or []
    advanced = career.get("advanced_skills") or []
    roles = career.get("job_roles") or []
    path = career.get("learning_path") or []
    courses = career.get("courses") or []
    certs = career.get("certifications") or []

    lines = [f"# {name}", "", career.get("description", "")]
    if "salary" in q or "pay" in q or "package" in q:
        lines += ["", "## Salary", salary]
    elif any(k in q for k in ["skill", "learn", "what should i do", "how do i", "how can i", "roadmap", "path"]):
        lines += ["", "## What you should do", ""]
        for i, step in enumerate(path, 1):
            lines.append(f"{i}. {step}")
        if core:
            lines += ["", "## Core skills", "- " + "\n- ".join(core)]
        if advanced:
            lines += ["", "## Advanced skills", "- " + "\n- ".join(advanced[:6])]
        if courses:
            lines += ["", "## Useful learning options", "- " + "\n- ".join(courses[:4])]
        if certs:
            lines += ["", "## Certifications", "- " + "\n- ".join(certs[:4])]
    else:
        if core:
            lines += ["", "## Core skills", "- " + "\n- ".join(core)]
        if roles:
            lines += ["", "## Typical roles", "- " + "\n- ".join(roles[:6])]
        lines += ["", "## Next step", "Ask me for the skills, learning path, salary, courses, or a step-by-step roadmap for this career."]
    return "\n".join(lines).strip()

def _career_query_needs_ai(message: str, explicit_career: Optional[dict]) -> bool:
    """Return True when the question needs the LLM instead of a canned single-career KB card."""
    q = re.sub(r"\s+", " ", (message or "").lower()).strip()
    if not q:
        return True
    # These questions require reasoning/comparison and must never be reduced to
    # the first career mentioned in the sentence.
    complex_markers = [
        "challenge", "challenges", "switch", "switching", "change my career",
        "changing my career", "compare", "difference", "versus", " vs ",
        "should i", "can i", "am i suitable", "fit", "transition",
        "from ", " to ", "roadmap", "road map", "step by step",
    ]
    if any(marker in q for marker in complex_markers):
        return True
    # A simple named-career lookup can stay grounded in the local KB.
    if explicit_career:
        detail_markers = [
            "salary", "pay", "package", "skills", "skill", "learn",
            "courses", "course", "certification", "job roles", "roles",
            "what is", "what does", "how to become", "how do i become",
        ]
        return not any(marker in q for marker in detail_markers)
    return True

def _build_retrieval_context_for_question(message: str) -> str:
    """Only send locally retrieved facts to the LLM when they are actually relevant.

    A weak/zero match is intentionally treated as an API-only question so a previous
    or semantically nearby career cannot leak into the current answer.
    """
    try:
        hits = retrieval_service.retrieve_relevant_documents(message, top_k=6)

        # Named careers and common abbreviations are authoritative for the current
        # turn. This prevents a previous/nearby career from leaking into the answer.
        explicit_ids = {c.get("id") for c in _explicit_careers_from_message(message)}
        shorthand_map = {
            "ml": "machine-learning-engineer",
            "aiml": "machine-learning-engineer",
            "ai": "ai-engineer",
            "ds": "data-scientist",
            "data science": "data-scientist",
            "web developer": "web-developer",
            "web development": "web-developer",
            "web dev": "web-developer",
            "frontend": "frontend-developer",
            "front end": "frontend-developer",
            "backend": "backend-developer",
            "back end": "backend-developer",
            "full stack": "full-stack-developer",
            "fullstack": "full-stack-developer",
        }
        message_lower = re.sub(r"\s+", " ", (message or "").lower()).strip()
        for phrase, career_id in shorthand_map.items():
            if re.search(r"\b" + re.escape(phrase) + r"\b", message_lower):
                explicit_ids.add(career_id)

        if explicit_ids:
            hits = [
                h for h in hits
                if h.get("payload", {}).get("career_id") in explicit_ids
            ]

        # Never send a large noisy retrieval set to the LLM. Keep at most the
        # strongest three grounded records after entity filtering.
        hits = hits[:3]
    except Exception as exc:
        return f"No local career records were confidently matched. External AI/API answer is allowed. Retrieval error: {str(exc)[:180]}"
    if not hits:
        return "No local career records were confidently matched. Use the external AI/API path for the current question."
    # Retrieval scores in this project are normalized around 0..1. Require a
    # meaningful top result; otherwise the context is more likely to distract than help.
    top_score = float(hits[0].get("score", 0.0) or 0.0)
    if top_score < 0.30:
        return "No local career record is a strong enough match for this question. Use the external AI/API path and do not reuse unrelated local records."
    blocks = ["RELEVANT LOCAL CAREER KNOWLEDGE (use only if it directly answers the current question):"]
    for idx, hit in enumerate(hits, 1):
        payload = hit.get("payload", {})
        blocks.append(
            f"--- Record {idx} ---\nTitle: {payload.get('title', 'Career fact')}\n"
            f"Score: {hit.get('score', 0.0)}\n{payload.get('content', '')}"
        )
    return "\n\n".join(blocks)


# Roadmaps are rendered deterministically from the selected career record.
# Do not ask the LLM to invent the roadmap layout: doing so previously caused
# generic placeholder content (CAD, PMP/LEED, "Course Title", etc.) and mixed
# unrelated career templates into otherwise correct answers.
def _format_grounded_roadmap(career: dict, roadmap) -> str:
    name = career.get("name", "Target Career")
    core = list(career.get("core_skills") or [])
    advanced = list(career.get("advanced_skills") or [])
    courses = list(career.get("courses") or [])
    certifications = list(career.get("certifications") or [])
    projects = list(career.get("projects") or [])
    learning_path = list(career.get("learning_path") or [])
    job_roles = list(career.get("job_roles") or [])
    salary = career.get("salary_range", "")
    demand = career.get("market_demand", "")

    def bullets(items, fallback):
        return "\n".join(f"- {item}" for item in items) if items else f"- {fallback}"

    # Use the actual KB skills/projects and the user's deterministic readiness,
    # rather than generating generic skills or placeholder examples.
    confirmed = list(roadmap.confirmed_skills or [])
    missing_core = list(roadmap.missing_core_skills or [])
    missing_adv = list(roadmap.missing_advanced_skills or [])
    confirmed_display = confirmed if confirmed else []

    stage1 = missing_core[:2] or core[:2]
    stage2 = missing_core[2:] or core[2:]
    stage3 = missing_adv[:3] or advanced[:3]

    text = [
        f"# {name} Roadmap",
        "",
        f"**Current readiness:** {roadmap.readiness_percentage}%  | **Profile fit:** {round(roadmap.compatibility_score * 100)}% ({roadmap.match_category})",
        f"**Market demand:** {demand or 'Not specified'}" + (f"  |  **Salary range:** {salary}" if salary else ""),
        "",
        "## 1. Build the Core Foundation",
        "Focus on the skills that form the day-to-day foundation of the role.",
        bullets(stage1, "Build the role's foundational skills from the career knowledge base."),
        "",
        "## 2. Master the Essential Tools",
        "Practice the remaining core skills through small exercises and guided datasets/projects.",
        bullets(stage2, "Complete practical exercises using the core tools for this career."),
        "",
        "## 3. Develop Advanced Skills",
        "Move from basic tool usage to analysis, decision-making and production-level problem solving.",
        bullets(stage3, "Develop the advanced skills listed for this career."),
        "",
        "## 4. Follow the Recommended Learning Path",
        bullets(learning_path, "Follow a structured course-and-project learning plan."),
        "",
        "## 5. Build a Job-Ready Portfolio",
        bullets(projects, "Build at least two practical projects that demonstrate the core skills."),
        "",
        "### Recommended Courses",
        bullets(courses, "Use reputable courses focused on the core skills for this career."),
        "",
        "### Certifications (Optional)",
        bullets(certifications, "Choose a certification only when it is relevant to your target role."),
        "",
        "### Related Job Roles",
        bullets(job_roles, "Explore entry-level roles aligned with this career."),
        "",
        "## 1-Week Action Plan",
        "### Day 1",
        f"- Review {', '.join(core[:2]) if core else 'the core fundamentals'} and identify your current gaps.",
        "### Day 2",
        f"- Practice {core[2] if len(core) > 2 else (core[0] if core else 'a core skill')} with a small exercise.",
        "### Day 3",
        f"- Build a mini-project using {core[0] if core else 'a core skill'}.",
        "### Day 4",
        f"- Practice {core[1] if len(core) > 1 else (advanced[0] if advanced else 'an advanced skill')} and document what you learned.",
        "### Day 5",
        f"- Start one portfolio project: {projects[0] if projects else 'a practical project relevant to the role'}.",
        "### Day 6",
        "- Review your project, improve the README and explain the results in simple terms.",
        "### Day 7",
        "- Review the week, identify the next skill gap and set the next 7-day target.",
        "",
        "### Recommended Next Step",
        f"Start with **{stage1[0] if stage1 else (core[0] if core else name)}**, then build the first portfolio project before moving to advanced topics.",
    ]
    return "\n".join(text)

@router.get("/history", response_model=List[ChatSession])
def get_chat_history(authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    """Returns list of active chat sessions."""
    sessions = session_service.get_all_sessions(user.id)
    return [
        ChatSession(
            id=s.id,
            title=s.title,
            created_at=s.created_at,
            updated_at=s.updated_at,
            message_count=len(s.messages),
            is_pinned=bool(getattr(s, 'is_pinned', 0)),
        )
        for s in sessions
    ]

@router.delete("/history")
def clear_all_chat_history(authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    """Clears all active chat sessions."""
    session_service.clear_all_sessions(user.id)
    return {"message": "All chat history cleared successfully."}

@router.patch("/sessions/{session_id}/pin", response_model=ChatSession)
def set_session_pin(session_id: str, pinned: bool = True, authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    session = session_service.set_pinned(session_id, user.id, pinned)
    if not session: raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    return ChatSession(id=session.id, title=session.title, created_at=session.created_at, updated_at=session.updated_at, message_count=len(session.messages), is_pinned=bool(getattr(session, 'is_pinned', 0)))

@router.get("/sessions/{session_id}", response_model=List[ChatMessage])
def get_session_messages(session_id: str, authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    """Returns message transcript for a given session."""
    session = session_service.get_session(session_id, user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found."
        )
    return [
        ChatMessage(
            id=m.id,
            role=m.role,
            content=m.content,
            timestamp=m.timestamp,
        )
        for m in session.messages
    ]

@router.delete("/sessions/{session_id}")
def delete_session(session_id: str, authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    """Deletes a specific chat session."""
    success = session_service.delete_session(session_id, user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found."
        )
    return {"message": f"Session '{session_id}' cleared successfully."}

@router.post("/sessions", response_model=ChatSession)
def create_session(req: Optional[CreateSessionRequest] = None, authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    """Creates a new empty chat session."""
    title = req.title if req and req.title else "New Career Guidance Session"
    session = session_service.create_session(title=title, user_id=user.id)
    return ChatSession(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        message_count=len(session.messages),
    )

@router.post("", response_model=ChatResponse)
def send_chat_message(request: ChatRequest, authorization: Optional[str] = Header(None)):
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user: raise HTTPException(status_code=401, detail="Authentication required.")
    if not is_career_related(request.message):
        raise HTTPException(status_code=422, detail="I can answer career-related questions only. Ask me about careers, skills, jobs, interviews, resumes, internships, placements, or career roadmaps.")
    """
    Sends a user message, parses student profile (if present), performs deterministic
    career matching, retrieves grounded career knowledge context, and synthesizes natural-language response via Groq.
    """
    session_id = request.session_id
    if not session_id:
        session = session_service.create_session(user_id=user.id)
        session_id = session.id
    else:
        session = session_service.get_session(session_id, user.id)
        if not session:
            session = session_service.create_session(user_id=user.id)
            session_id = session.id

    user_msg_internal = session_service.add_message(
        session_id=session_id,
        role="user",
        content=request.message,
    )
    user_msg_schema = ChatMessage(
        id=user_msg_internal.id,
        role=user_msg_internal.role,
        content=user_msg_internal.content,
        timestamp=user_msg_internal.timestamp,
    )

    # The just-added user message is passed separately to the agent, so keep it
    # out of history to avoid sending the same prompt twice.
    # Do not include the just-added user message in history because it is passed
    # separately as user_message below. Sending it twice was causing turn drift
    # and made some answers appear to respond to the previous/next question.
    history_context = [
        {"role": m.role, "content": m.content}
        for m in session.messages
        if m.id != user_msg_internal.id
    ]

    profile = user_profile_service.get_profile(user.id)
    profile_context = (
        f"Student profile: Department={profile.department}; Skills={', '.join(profile.skills)}; "
        f"Developing skills={', '.join(profile.developing_skills)}; Interests={', '.join(profile.interests)}; "
        f"Experience={profile.experience_level}; "
        f"Target career={profile.target_career_id}."
    )

    # Always ground recommendations in the saved profile. A department alone
    # does not create a recommendation.
    match_context = None
    from app.services.matching_service import UserProfileInput
    saved_profile_input = UserProfileInput(
        department=profile.department or None,
        skills=profile.skills,
        interests=profile.interests,
        career_goals=[],
        experience_level=profile.experience_level,
    )
    if profile.skills or profile.interests:
        match_eval = matching_service.evaluate_profile_full(saved_profile_input, top_n=5)
        match_context = match_eval.match_summary_text

    # If the user explicitly supplies new profile details in a message, merge
    # them into the saved profile for this turn. Never replace the saved profile
    # with a partial parser result.
    parsed_profile = profile_parser.parse_profile_from_text(request.message)
    profile_declaration_markers = (
        "my skills", "i know ", "i have experience", "i have worked",
        "i am interested", "i like ", "i enjoy ", "my goal",
        "i want to become", "i want a career", "my department", "i study "
    )
    if parsed_profile and any(marker in request.message.lower() for marker in profile_declaration_markers):
        merged = UserProfileInput(
            department=parsed_profile.department or profile.department or None,
            skills=list(dict.fromkeys((profile.skills or []) + (parsed_profile.skills or []))),
            interests=list(dict.fromkeys((profile.interests or []) + (parsed_profile.interests or []))),
            career_goals=[],
            experience_level=profile.experience_level,
        )
        match_eval = matching_service.evaluate_profile_full(merged, top_n=5)
        match_context = match_eval.match_summary_text

    # Normalize message for intent analysis
    normalized_message = re.sub(r"\s+", " ", request.message.lower()).strip()
    q_lower = request.message.lower()

    # Contextual career resolution helper: resolves the active career for roadmaps,
    # resources, skill gaps, or follow-up questions from the current message,
    # recent conversation history, or saved user profile.
    def resolve_context_career_id() -> str:
        careers = knowledge_service.get_all_careers()
        lower = normalized_message
        explicit = _explicit_career_from_message(request.message)
        if explicit:
            return explicit.get("id", "")
        # Common career shorthands & abbreviations
        abbrev_map = {
            "ml": "machine-learning-engineer",
            "ai": "ai-engineer",
            "aiml": "machine-learning-engineer",
            "ds": "data-scientist",
            "datascience": "data-scientist",
            "data science": "data-scientist",
            "webdev": "web-developer",
            "web dev": "web-developer",
            "devops": "devops-engineer",
            "cloud": "cloud-engineer",
            "cybersecurity": "cyber-security-engineer",
            "cyber security": "cyber-security-engineer",
            "sde": "software-developer",
            "swe": "software-developer",
            "frontend": "frontend-developer",
            "backend": "backend-developer",
            "fullstack": "full-stack-developer",
            "full stack": "full-stack-developer",
        }
        for token, cid in abbrev_map.items():
            if re.search(r"\b" + re.escape(token) + r"\b", lower):
                return cid

        # Explicit career name in the current request wins.
        for c in sorted(careers, key=lambda x: len(x.get("name", "")), reverse=True):
            name = c.get("name", "")
            if name and re.search(r"\b" + re.escape(name.lower()) + r"\b", lower):
                return c["id"]

        # Follow-ups referring to the most recent assistant answer.
        previous_assistant = " ".join(
            m.content for m in reversed(session.messages) if m.role == "assistant"
        )
        previous_lower = previous_assistant.lower()
        positions = []
        for c in careers:
            name = c.get("name", "")
            if name:
                pos = previous_lower.find(name.lower())
                if pos >= 0:
                    positions.append((pos, c["id"]))
        if positions:
            return sorted(positions)[0][1]

        # Saved user profile target career or best profile match
        if getattr(profile, "target_career_id", None):
            return profile.target_career_id
        if profile.skills or profile.interests:
            ranked = matching_service.evaluate_profile_matches(saved_profile_input, top_n=1)
            if ranked:
                return ranked[0].career_id
        return ""

    # Detect specialized user intents
    is_nontech_intent = "non_technical_career_options:" in q_lower or "non-technical" in q_lower or "non technical" in q_lower
    is_skill_gap_intent = "skill_gap_analysis:" in q_lower or bool(re.search(r"\b(skill gaps?|skills? (?:i am |am i )?missing|skills? to build|missing skills?)\b", normalized_message))
    is_roadmap_intent = "career_roadmap:" in q_lower or bool(re.search(r"\broad ?map\b|\broadmap\b", normalized_message))
    is_resource_intent = bool(re.search(r"\b(resources?|courses?|books?|learning materials?|study materials?|tutorials?|where to learn|how to learn)\b", normalized_message))
    is_comparison_intent = bool(re.search(r"\b(compare|comparison|versus|\bvs\b|difference between|which (?:career )?is better|which one should i choose|best career paths)\b", normalized_message))
    is_recommendation_intent = is_nontech_intent or any(phrase in q_lower for phrase in [
        "based on my profile", "my strongest career match", "my best career match",
        "career match for me", "best career for me", "best career path for me",
        "which career should i choose", "what career should i choose",
        "what career should i pursue", "which career should i pursue",
        "recommend a career for me", "recommend careers for me",
        "recommend a career based on my profile", "recommend careers based on my profile",
        "rank my career options", "rank the best careers for me"
    ])

    # Deterministic roadmap response: this guarantees complete structure and prevents
    # the general LLM agent from mixing in unrelated roadmap templates.
    if is_roadmap_intent:
        resolved_cid = resolve_context_career_id()
        if resolved_cid:
            target_career = knowledge_service.get_career_by_id(resolved_cid)
            if target_career:
                try:
                    grounded_roadmap = roadmap_service.generate_roadmap(RoadmapRequest(
                        target_career_id=resolved_cid,
                        department=profile.department or None,
                        skills=profile.skills,
                        interests=profile.interests,
                    ))
                    assistant_content = _format_grounded_roadmap(target_career, grounded_roadmap)
                    assistant_msg_internal = session_service.add_message(
                        session_id=session_id,
                        role="assistant",
                        content=assistant_content,
                    )
                    assistant_msg_schema = ChatMessage(
                        id=assistant_msg_internal.id,
                        role=assistant_msg_internal.role,
                        content=assistant_msg_internal.content,
                        timestamp=assistant_msg_internal.timestamp,
                    )
                    return ChatResponse(
                        session_id=session_id,
                        user_message=user_msg_schema,
                        assistant_message=assistant_msg_schema,
                        suggested_actions=[
                            "Show my skill gaps",
                            f"Give me resources for {target_career.get('name', 'this career')}",
                            f"Compare {target_career.get('name', 'this career')} with another career",
                        ],
                    )
                except Exception as exc:
                    logger.warning("Deterministic roadmap formatting failed; falling back to agent: %s", exc)

    # Do not let an unresolved roadmap request fall through to the general LLM.
    # That could produce a generic roadmap for an unrelated career.
    if is_roadmap_intent and not resolve_context_career_id():
        assistant_content = (
            "## Career Roadmap\n\n"
            "I can create a detailed, profile-aware roadmap, but I need the target career first.\n\n"
            "For example, ask:\n"
            "- Roadmap for Data Analyst\n"
            "- Roadmap for Machine Learning Engineer\n"
            "- Roadmap for Software Developer\n\n"
            "Once you name the career, I will structure it into stages, skills, projects, resources, "
            "and a 1-week action plan."
        )
        assistant_msg_internal = session_service.add_message(
            session_id=session_id,
            role="assistant",
            content=assistant_content,
        )
        assistant_msg_schema = ChatMessage(
            id=assistant_msg_internal.id,
            role=assistant_msg_internal.role,
            content=assistant_content,
            timestamp=assistant_msg_internal.timestamp,
        )
        return ChatResponse(
            session_id=session_id,
            user_message=user_msg_schema,
            assistant_message=assistant_msg_schema,
            suggested_actions=[
                "Roadmap for Data Analyst",
                "Roadmap for Software Developer",
                "Roadmap for Machine Learning Engineer",
            ],
        )

    extra_grounding = ""
    suggested_actions = []


    # 1. Career Comparison Grounding
    if is_comparison_intent:
        from app.services.comparison_service import comparison_service, CareerComparisonInput
        explicit_c_list = _explicit_careers_from_message(request.message)
        c_ids = [c["id"] for c in explicit_c_list]
        if len(c_ids) < 2:
            # Pick top 2-3 matching careers from student profile
            top_m = matching_service.evaluate_profile_matches(saved_profile_input, top_n=3)
            c_ids = list(dict.fromkeys(c_ids + [m.career_id for m in top_m]))[:3]
        if len(c_ids) >= 2:
            comp_res = comparison_service.compare_careers(CareerComparisonInput(
                career_ids=c_ids,
                department=profile.department or None,
                skills=profile.skills,
                interests=profile.interests
            ))
            comp_lines = ["\n\nGROUNDED MULTI-CAREER COMPARISON DATA:"]
            for item in comp_res.compared_careers:
                comp_lines.append(
                    f"- {item.career_name} (Category: {item.category}, Match: {round(item.compatibility_score * 100)}% {item.match_category}): "
                    f"Salary: {item.salary_range}, Market Demand: {item.market_demand}. "
                    f"Matched Skills: {', '.join(item.matched_skills) if item.matched_skills else 'None yet'}. "
                    f"Missing Core Gaps: {', '.join(item.missing_core_skills[:5])}. "
                    f"Unique Skills for this Role: {', '.join(item.unique_core_skills[:4])}."
                )
            comp_lines.append(f"- Shared Overlapping Core Skills: {', '.join(comp_res.overlapping_core_skills) if comp_res.overlapping_core_skills else 'None'}")
            comp_lines.append(f"- Recommendation Summary: {comp_res.recommendation_summary}")
            extra_grounding += "\n".join(comp_lines)

    # 2. Skill Gap Analysis Grounding
    elif is_skill_gap_intent:
        resolved_cid = resolve_context_career_id()
        if resolved_cid:
            c_obj = knowledge_service.get_career_by_id(resolved_cid)
            ranked = matching_service.evaluate_profile_matches(saved_profile_input, top_n=5)
            matched_obj = next((m for m in ranked if m.career_id == resolved_cid), ranked[0] if ranked else None)
            if c_obj and matched_obj:
                missing_core = list(dict.fromkeys(matched_obj.missing_core_skills or []))
                missing_adv = list(dict.fromkeys(matched_obj.missing_advanced_skills or []))
                courses = c_obj.get("courses", [])
                projects = c_obj.get("projects", [])
                extra_grounding += (
                    f"\n\nGROUNDED SKILL GAP DATA FOR {matched_obj.career_name}:\n"
                    f"- Compatibility: {round(matched_obj.compatibility_score * 100)}% ({matched_obj.match_category})\n"
                    f"- Explanation: {matched_obj.explanation}\n"
                    f"- Skills Confirmed in Profile: {', '.join(matched_obj.matched_skills) if matched_obj.matched_skills else 'None yet'}\n"
                    f"- Priority 1 Missing Core Skills: {', '.join(missing_core[:6]) if missing_core else 'None - core skills complete'}\n"
                    f"- Priority 2 Missing Advanced Skills: {', '.join(missing_adv[:6]) if missing_adv else 'None'}\n"
                    f"- Recommended Learning Courses: {', '.join(courses[:3]) if courses else 'Standard tutorials'}\n"
                    f"- Suggested Projects to Build: {', '.join(projects[:3]) if projects else 'Portfolio projects'}"
                )

    # 3. Learning Resources Grounding
    elif is_resource_intent:
        resolved_cid = resolve_context_career_id()
        if resolved_cid:
            c_obj = knowledge_service.get_career_by_id(resolved_cid)
            if c_obj:
                c_name = c_obj.get("name", "Target Career")
                c_courses = c_obj.get("courses", [])
                c_certs = c_obj.get("certifications", [])
                c_skills = c_obj.get("core_skills", [])
                c_adv = c_obj.get("advanced_skills", [])
                c_path = c_obj.get("learning_path", [])
                extra_grounding += (
                    f"\n\nGROUNDED CAREER RESOURCES FOR {c_name}:\n"
                    f"- Verified Courses in KB: {', '.join(c_courses) if c_courses else 'None specified'}\n"
                    f"- Verified Certifications in KB: {', '.join(c_certs) if c_certs else 'None specified'}\n"
                    f"- Core Skills: {', '.join(c_skills)}\n"
                    f"- Advanced Skills: {', '.join(c_adv)}\n"
                    f"- Suggested Learning Path: {' -> '.join(c_path)}"
                )

    # 4. Roadmap Grounding
    elif is_roadmap_intent:
        resolved_cid = resolve_context_career_id()
        if resolved_cid:
            try:
                roadmap = roadmap_service.generate_roadmap(RoadmapRequest(
                    target_career_id=resolved_cid,
                    department=profile.department or None,
                    skills=profile.skills,
                    interests=profile.interests,
                ))
                stages_text = []
                for stg in roadmap.stages:
                    stages_text.append(f"Stage {stg.stage_number} ({stg.title}): {stg.description}. Target Skills: {', '.join(stg.target_skills)}. Suggested Projects: {', '.join(stg.suggested_projects[:2])}")
                extra_grounding += (
                    f"\n\nGROUNDED ROADMAP FOR {roadmap.target_career_name}:\n"
                    f"- Match: {round(roadmap.compatibility_score * 100)}% ({roadmap.match_category}), Current Readiness: {roadmap.readiness_percentage}%\n"
                    + "\n".join(stages_text)
                )
            except Exception:
                pass

    # Retrieve grounded knowledge base documents
    rag_context = _build_retrieval_context_for_question(request.message) + extra_grounding

    try:
        from app.services.agent_service import agent_service
        agent_match_context = match_context if (is_recommendation_intent or is_comparison_intent) else ""
        assistant_content, suggested_actions, _ = agent_service.run_agent_pipeline(
            conversation_history=history_context,
            user_message=request.message,
            profile_context=profile_context,
            match_context=agent_match_context,
            rag_context=rag_context,
        )

    except ValueError as e:
        err_msg = str(e)
        if "Rate limit" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=err_msg
            )
        elif "Authentication" in err_msg or "GROQ_API_KEY" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=err_msg
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Groq Chat Error: {err_msg}"
            )

    assistant_msg_internal = session_service.add_message(
        session_id=session_id,
        role="assistant",
        content=assistant_content,
    )
    assistant_msg_schema = ChatMessage(
        id=assistant_msg_internal.id,
        role=assistant_msg_internal.role,
        content=assistant_msg_internal.content,
        timestamp=assistant_msg_internal.timestamp,
    )

    return ChatResponse(
        session_id=session_id,
        user_message=user_msg_schema,
        assistant_message=assistant_msg_schema,
        suggested_actions=suggested_actions,
    )
