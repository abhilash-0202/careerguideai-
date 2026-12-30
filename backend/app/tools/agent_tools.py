import json
import logging
from typing import List, Dict, Any, Optional
from app.services.matching_service import matching_service, UserProfileInput
from app.services.retrieval_service import retrieval_service
from app.knowledge.knowledge_service import knowledge_service
from app.services.profile_parser import profile_parser

logger = logging.getLogger("careerguide.agent_tools")

# Definition of inspectable tool declarations for Groq API tool calling
AGENT_TOOL_DECLARATIONS = [
    {
        "type": "function",
        "function": {
            "name": "career_match",
            "description": "Evaluates deterministic career compatibility scores, match levels (Strong match, Good match, Potential path), matched factors, and skill gaps for a student profile.",
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {"type": "string", "description": "Student department or branch from the saved profile; never invent or default it"},
                    "skills": {"type": "array", "items": {"type": "string"}, "description": "List of confirmed student skills from the saved profile or the user's explicit message"},
                    "interests": {"type": "array", "items": {"type": "string"}, "description": "List of student career interests from the saved profile or the user's explicit message"},
                    "goals": {"type": "array", "items": {"type": "string"}, "description": "Target career goals if specified"}
                },
                "required": ["skills"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "skill_gap_analysis",
            "description": "Performs deterministic skill-gap analysis for a user profile against a target career, identifying existing vs missing core skills.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skills": {"type": "array", "items": {"type": "string"}, "description": "List of current user skills"},
                    "career_id": {"type": "string", "description": "Target career identifier, e.g. 'machine-learning-engineer', 'data-scientist', 'software-developer'"}
                },
                "required": ["skills", "career_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "career_search",
            "description": "Searches the structured career knowledge base to retrieve grounded career records, learning paths, skills and certifications.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Natural language query, e.g. 'What certifications are useful for Cybersecurity?'"},
                    "top_k": {"type": "integer", "description": "Number of document chunks to retrieve (default 4)"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "career_details",
            "description": "Retrieves detailed structured facts (overview, core skills, courses, certifications, learning path) for a specific career from the knowledge base.",
            "parameters": {
                "type": "object",
                "properties": {
                    "career_id": {"type": "string", "description": "Unique career ID, e.g. 'data-scientist', 'cloud-engineer'"}
                },
                "required": ["career_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "resume_profile_analysis",
            "description": "Extracts confirmed branch, skills, and interests from resume text using rule-based pattern extraction.",
            "parameters": {
                "type": "object",
                "properties": {
                    "resume_text": {"type": "string", "description": "Extracted text content of the resume"}
                },
                "required": ["resume_text"]
            }
        }
    }
]

def execute_agent_tool(tool_name: str, tool_args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes a requested agent tool deterministically and returns structured json result payload.
    The LLM cannot alter tool results; deterministic tools win over LLM assumptions.
    """
    logger.info(f"Executing explicit agent tool: {tool_name} with args: {tool_args}")

    if tool_name == "career_match":
        profile = UserProfileInput(
            department=tool_args.get("department"),
            skills=tool_args.get("skills", []),
            interests=tool_args.get("interests", []),
            career_goals=tool_args.get("goals", []),
        )
        eval_resp = matching_service.evaluate_profile_full(profile, top_n=3)
        matches_payload = []
        for m in eval_resp.top_matches:
            matches_payload.append({
                "career_id": m.career_id,
                "career_name": m.career_name,
                "category": m.category,
                "match_category": m.match_category,
                "matched_factors": m.matched_factors,
                "matched_skills": m.matched_skills,
                "missing_core_skills": m.missing_core_skills,
                "missing_advanced_skills": m.missing_advanced_skills,
                "explanation": m.explanation
            })
        return {
            "success": True,
            "tool": "career_match",
            "matches": matches_payload,
            "least_additional_skills_career": eval_resp.least_additional_skills_career,
            "least_additional_skills_count": eval_resp.least_additional_skills_count,
            "summary": eval_resp.match_summary_text
        }

    elif tool_name == "skill_gap_analysis":
        skills = tool_args.get("skills", [])
        career_id = tool_args.get("career_id", "").strip().lower()
        career = knowledge_service.get_career_by_id(career_id)
        if not career:
            # Fallback search by career name if id not matched
            for c in knowledge_service.get_all_careers():
                if career_id in c["id"] or career_id in c["name"].lower():
                    career = c
                    break

        if not career:
            return {"success": False, "tool": "skill_gap_analysis", "error": f"Career '{career_id}' not found in knowledge base."}

        skills_lower = {s.lower() for s in skills}
        core = career.get("core_skills", [])
        matched_core = [s for s in core if any(us in s.lower() or s.lower() in us for us in skills_lower)]
        missing_core = [s for s in core if not any(us in s.lower() or s.lower() in us for us in skills_lower)]

        return {
            "success": True,
            "tool": "skill_gap_analysis",
            "career_name": career["name"],
            "existing_skills": matched_core,
            "missing_core_skills": missing_core,
            "missing_advanced_skills": career.get("advanced_skills", [])
        }

    elif tool_name == "career_search":
        query = tool_args.get("query", "")
        top_k = tool_args.get("top_k", 4)
        hits = retrieval_service.retrieve_relevant_documents(query, top_k=top_k)
        docs = []
        for h in hits:
            payload = h.get("payload", {})
            docs.append({
                "title": payload.get("title"),
                "entity_type": payload.get("entity_type"),
                "career": payload.get("career"),
                "content": payload.get("content"),
                "source": payload.get("source"),
                "last_updated": payload.get("last_updated"),
                "content_version": payload.get("content_version")
            })
        return {
            "success": True,
            "tool": "career_search",
            "query": query,
            "retrieved_documents": docs
        }

    elif tool_name == "career_details":
        career_id = tool_args.get("career_id", "").strip().lower()
        career = knowledge_service.get_career_by_id(career_id)
        if not career:
            return {"success": False, "tool": "career_details", "error": f"Career '{career_id}' not found."}

        return {
            "success": True,
            "tool": "career_details",
            "career": career
        }

    elif tool_name == "resume_profile_analysis":
        resume_text = tool_args.get("resume_text", "")
        parsed = profile_parser.parse_profile_from_text(resume_text)
        if parsed:
            return {
                "success": True,
                "tool": "resume_profile_analysis",
                "department": parsed.department or "Unknown",
                "skills": parsed.skills,
                "interests": parsed.interests,
                "goals": parsed.career_goals
            }
        return {
            "success": True,
            "tool": "resume_profile_analysis",
            "department": "Unknown",
            "skills": [],
            "interests": [],
            "goals": []
        }

    else:
        return {"success": False, "tool": tool_name, "error": f"Unknown tool: {tool_name}"}
