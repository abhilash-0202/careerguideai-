from fastapi import APIRouter, UploadFile, File, HTTPException, status, Header
from typing import List, Optional
from pydantic import BaseModel
from app.services.resume_service import resume_service
from app.services.matching_service import matching_service, UserProfileInput
from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.session_service import session_service
from app.schemas.chat import ChatMessage, ChatResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/api/v1/resume", tags=["resume"])

class ConfirmProfileRequest(BaseModel):
    session_id: Optional[str] = None
    department: Optional[str] = None
    skills: List[str] = []
    interests: List[str] = []
    career_goals: List[str] = []

@router.post("/upload")
async def upload_resume(file: UploadFile = File(...), authorization: Optional[str] = Header(None)):
    """
    Uploads a PDF or DOCX resume, validates format and size, extracts text content,
    and returns a rule-based structured profile proposal for user confirmation.
    """
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No resume file attached."
        )

    try:
        content = await file.read()
        extracted = resume_service.extract_text_from_file(content, file.filename)
        profile_proposal = resume_service.extract_profile_from_resume_text(extracted["text"])

        return {
            "success": True,
            "filename": extracted["filename"],
            "file_type": extracted["file_type"],
            "char_count": extracted["char_count"],
            "extracted_profile": profile_proposal,
            "message": "Resume uploaded and text extracted successfully. Please review and confirm your extracted profile before proceeding to career matching."
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during resume processing: {str(e)}"
        )

@router.post("/confirm", response_model=ChatResponse)
def confirm_resume_profile(request: ConfirmProfileRequest, authorization: Optional[str] = Header(None)):
    """
    Accepts user-confirmed/edited profile extracted from resume, persists profile to user_profile_service,
    executes 100% deterministic career matching, and returns structured career recommendations without requiring Groq LLM.
    """
    user = auth_service.verify_token(authorization.split(" ", 1)[1]) if authorization and authorization.startswith("Bearer ") else None
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    session_id = request.session_id
    if not session_id:
        session = session_service.create_session(title="Resume Career Analysis", user_id=user.id)
        session_id = session.id
    else:
        session = session_service.get_session(session_id, user.id)
        if not session:
            session = session_service.create_session(title="Resume Career Analysis", user_id=user.id)
            session_id = session.id

    # Construct confirmed UserProfileInput
    profile = UserProfileInput(
        department=request.department if request.department and request.department != "Not Found" else None,
        skills=request.skills,
        interests=request.interests,
        career_goals=request.career_goals
    )

    # 1. Persist confirmed profile to user_profile_service
    user_profile_service.update_profile(
        user_id=user.id,
        update_data=UserProfileUpdateInput(
            department=profile.department or "",
            skills=profile.skills,
            interests=profile.interests,
            career_goals=profile.career_goals
        )
    )

    user_summary_msg = (
        f"Confirmed Profile from Resume: Dept={profile.department or 'N/A'}, "
        f"Skills={', '.join(profile.skills) if profile.skills else 'None'}, "
        f"Interests={', '.join(profile.interests) if profile.interests else 'None'}"
    )

    user_msg_internal = session_service.add_message(
        session_id=session_id,
        role="user",
        content=user_summary_msg,
    )
    user_msg_schema = ChatMessage(
        id=user_msg_internal.id,
        role=user_msg_internal.role,
        content=user_msg_internal.content,
        timestamp=user_msg_internal.timestamp,
    )

    # 2. Evaluate 100% deterministic career matches
    match_eval = matching_service.evaluate_profile_full(profile, top_n=3)

    # 3. Format structured response text deterministically
    lines = [
        "## Resume Profile Confirmed",
        f"Thank you! Your confirmed profile (**{profile.department or 'CSE'}**, **{len(profile.skills)} skills**) has been verified and persisted to your profile ecosystem.",
        "",
        "### Top Grounded Career Recommendations",
        ""
    ]

    for idx, match in enumerate(match_eval.top_matches, start=1):
        score_pct = round(match.compatibility_score * 100)
        lines.append(f"#### {idx}. {match.career_name} — {match.match_category} ({score_pct}%)")
        lines.append(f"- **Matched Core Skills**: {', '.join(match.matched_skills) if match.matched_skills else 'None'}")
        lines.append(f"- **Skill Gaps to Address**: {', '.join(match.missing_core_skills) if match.missing_core_skills else 'None'}")
        lines.append(f"- **Key Matching Factors**: {'; '.join(match.matched_factors)}")
        lines.append("")

    lines.append("---")
    lines.append("**Next Steps**: Navigate to **Explore Careers**, **Compare Careers**, or **My Roadmap** to view customized learning milestones!")

    assistant_content = "\n".join(lines)
    suggested_actions = [
        "Generate Learning Roadmap",
        "Compare Candidate Roles",
        "View Skill Health Dashboard"
    ]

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
