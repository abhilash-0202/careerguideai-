from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from app.services.roadmap_service import roadmap_service, RoadmapRequest, CareerRoadmapResponse
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput, InteractiveRoadmapResponse
from app.services.auth_service import auth_service

roadmap_router = APIRouter(prefix="/api/v1/roadmap", tags=["roadmap"])

def get_current_user_id(authorization: Optional[str] = Header(None)) -> str:
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        user = auth_service.verify_token(token)
        if user:
            return user.id
    return "dev_user_default"

@roadmap_router.post("/generate", response_model=CareerRoadmapResponse)
def generate_roadmap(req: RoadmapRequest):
    try:
        return roadmap_service.generate_roadmap(req)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

@roadmap_router.post("/progress", response_model=InteractiveRoadmapResponse)
def update_roadmap_progress(
    input_data: ProgressUpdateInput,
    user_id: str = Depends(get_current_user_id)
):
    input_data.user_id = user_id
    try:
        return roadmap_progress_service.update_and_get_progress(input_data)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
