from fastapi import APIRouter, Depends, HTTPException, Header
from typing import Optional, List
from app.services.user_profile_service import (
    user_profile_service, 
    UserProfile, 
    UserProfileUpdateInput, 
    ProfileCompletenessResponse
)
from app.services.auth_service import auth_service

profile_router = APIRouter(prefix="/api/v1/profile", tags=["profile"])

def get_current_user_id(authorization: Optional[str] = Header(None)) -> str:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        user = auth_service.verify_token(token)
        if user:
            return user.id
    # Fallback default user_id for dev/testing when unauthenticated
    return "dev_user_default"

@profile_router.get("", response_model=UserProfile)
def get_user_profile(user_id: str = Depends(get_current_user_id)):
    return user_profile_service.get_profile(user_id)

@profile_router.put("", response_model=UserProfile)
def update_user_profile(
    input_data: UserProfileUpdateInput,
    user_id: str = Depends(get_current_user_id)
):
    return user_profile_service.update_profile(user_id, input_data)

@profile_router.get("/completeness", response_model=ProfileCompletenessResponse)
def get_profile_completeness(user_id: str = Depends(get_current_user_id)):
    return user_profile_service.get_completeness(user_id)

@profile_router.get("/saved-careers", response_model=List[str])
def get_saved_careers(user_id: str = Depends(get_current_user_id)):
    profile = user_profile_service.get_profile(user_id)
    return profile.saved_career_ids

@profile_router.post("/saved-careers/{career_id}", response_model=UserProfile)
def save_career(career_id: str, user_id: str = Depends(get_current_user_id)):
    return user_profile_service.save_career(user_id, career_id)

@profile_router.delete("/saved-careers/{career_id}", response_model=UserProfile)
def unsave_career(career_id: str, user_id: str = Depends(get_current_user_id)):
    return user_profile_service.unsave_career(user_id, career_id)
