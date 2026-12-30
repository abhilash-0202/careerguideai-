from fastapi import APIRouter, HTTPException
from app.services.skill_health_service import skill_health_service, SkillUpdateInput, SkillHealthResponse

router = APIRouter(prefix="/api/v1/skills", tags=["Skill Health & Evolution"])

@router.post("/health", response_model=SkillHealthResponse)
def evaluate_skill_health(payload: SkillUpdateInput):
    try:
        return skill_health_service.get_skill_health(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to evaluate skill health: {str(e)}")

@router.post("/confirm", response_model=SkillHealthResponse)
def confirm_skill_update(payload: SkillUpdateInput):
    try:
        return skill_health_service.get_skill_health(payload)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to confirm skill update: {str(e)}")
