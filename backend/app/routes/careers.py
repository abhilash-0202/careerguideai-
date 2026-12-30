from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from app.knowledge.knowledge_service import knowledge_service
from app.services.comparison_service import comparison_service, CareerComparisonRequest, CareerComparisonResponse
from app.services.matching_service import matching_service, UserProfileInput
from app.services.user_profile_service import user_profile_service
from app.services.auth_service import auth_service
from fastapi import Header

careers_router = APIRouter(prefix="/api/v1/careers", tags=["careers"])

class CareerResponse(BaseModel):
    id: str
    name: str
    category: str
    description: str
    departments: List[str]
    interests: Optional[List[str]] = []
    core_skills: List[str]
    advanced_skills: List[str]
    job_roles: List[str]
    learning_path: Optional[List[str]] = []
    courses: Optional[List[str]] = []
    certifications: Optional[List[str]] = []
    projects: Optional[List[str]] = []
    related_careers: Optional[List[str]] = []
    salary_range: Optional[str] = None
    salary_breakdown: Optional[dict] = None
    market_demand: Optional[str] = None

CATEGORY_MAPPING = {
    "technology": ["software", "software engineering", "cloud", "devops", "cybersecurity", "information security", "ai", "data", "it", "technology"],
    "data & ai": ["data & analytics", "data & ai", "ai & engineering", "ai & generative tech", "ai & machine learning", "data"],
    "software development": ["software engineering", "frontend & full-stack", "software"],
    "cloud & devops": ["cloud & infrastructure", "infrastructure & automation", "cloud", "devops"],
    "security": ["information security", "security", "cybersecurity"],
    "business & product": ["business & strategy", "product & strategy", "product & business", "sales & customer"],
    "design & media": ["design & user experience", "design & creative", "marketing & media", "photography & visual media", "music & performing arts", "dance & theatre", "film, tv & production"],
    "finance": ["finance & accounting", "banking & insurance"],
    "healthcare & education": ["healthcare", "medicine", "education", "teaching", "psychology & counseling"],
    "government & public service": ["government & public service", "community & nonprofit", "public administration", "law & legal"],
    "other": ["entrepreneurship & freelance", "skilled trades", "sports & fitness", "maritime, aviation & transport", "logistics & supply chain", "religion & spirituality", "gaming & esports"]
}


@careers_router.get("/recommendations")
def get_recommended_careers(authorization: Optional[str] = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required.")
    token = authorization.split(" ")[1]
    user = auth_service.verify_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Session expired or invalid token.")

    profile = user_profile_service.get_profile(user.id)
    # Never show personalized recommendations until the user has supplied at
    # least one real profile signal. Department alone is not sufficient.
    if not (profile.skills or profile.interests):
        return []

    result = matching_service.evaluate_profile_matches(
        UserProfileInput(
            department=profile.department,
            skills=profile.skills,
            interests=profile.interests,
            career_goals=[],
            experience_level=profile.experience_level,
        ),
        top_n=5,
    )
    career_map = {c["id"]: c for c in knowledge_service.get_all_careers()}
    recommendations = []
    for match in result:
        career = career_map.get(match.career_id)
        if career:
            recommendations.append({
                **career,
                "compatibility_score": match.compatibility_score,
                "match_category": match.match_category,
                "matched_factors": match.matched_factors,
                "matched_skills": match.matched_skills,
                "missing_core_skills": match.missing_core_skills,
                "explanation": match.explanation,
            })
    return recommendations

@careers_router.get("", response_model=List[CareerResponse])
def get_careers(category: Optional[str] = Query(None)):
    careers = knowledge_service.get_all_careers()
    if category and category.strip() and category != "All":
        cat_lower = category.strip().lower()
        allowed = CATEGORY_MAPPING.get(cat_lower, [cat_lower])
        careers = [
            c for c in careers 
            if any(target in c.get("category", "").lower() for target in allowed)
            or cat_lower in c.get("category", "").lower()
        ]
    return careers

@careers_router.get("/search", response_model=List[CareerResponse])
def search_careers(q: str = Query(..., min_length=1)):
    return knowledge_service.search_careers(q)

@careers_router.post("/compare", response_model=CareerComparisonResponse)
def compare_careers(req: CareerComparisonRequest):
    if not req.career_ids or len([c for c in req.career_ids if c.strip()]) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 career IDs to compare.")
    try:
        return comparison_service.compare_careers(req)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))

@careers_router.get("/{career_id}", response_model=CareerResponse)
def get_career_by_id(career_id: str):
    career = knowledge_service.get_career_by_id(career_id)
    if not career:
        raise HTTPException(status_code=404, detail=f"Career with ID '{career_id}' not found.")
    return career
