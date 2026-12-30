from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.knowledge.knowledge_service import knowledge_service
from app.services.matching_service import matching_service, UserProfileInput

class CareerComparisonInput(BaseModel):
    career_ids: List[str]
    department: Optional[str] = None
    skills: List[str] = []
    interests: List[str] = []

CareerComparisonRequest = CareerComparisonInput

class CareerComparisonItem(BaseModel):
    career_id: str
    career_name: str
    category: str
    compatibility_score: float
    match_category: str
    matched_skills: List[str]
    missing_core_skills: List[str]
    missing_advanced_skills: List[str]
    unique_core_skills: List[str]
    salary_range: str
    market_demand: str

class CareerComparisonResponse(BaseModel):
    compared_careers: List[CareerComparisonItem]
    overlapping_core_skills: List[str]
    recommendation_summary: str

class CareerComparisonService:
    def compare_careers(self, input_data: CareerComparisonInput) -> CareerComparisonResponse:
        c_ids = [cid.strip() for cid in input_data.career_ids if cid.strip()]
        if not c_ids:
            return CareerComparisonResponse(
                compared_careers=[],
                overlapping_core_skills=[],
                recommendation_summary="No valid careers provided for comparison."
            )

        profile_input = UserProfileInput(
            department=input_data.department or None,
            skills=input_data.skills,
            interests=input_data.interests,
            career_goals=[]
        )

        all_matches = matching_service.evaluate_profile_matches(profile_input, top_n=20)
        match_by_id = {m.career_id: m for m in all_matches}

        compared_items = []
        all_core_sets = []

        for cid in c_ids:
            career = knowledge_service.get_career_by_id(cid)
            if not career:
                continue

            matched_res = match_by_id.get(cid)
            if matched_res:
                score = matched_res.compatibility_score
                m_category = matched_res.match_category
                m_skills = matched_res.matched_skills
                missing_core = matched_res.missing_core_skills
                missing_adv = matched_res.missing_advanced_skills
            else:
                score = 0.40
                m_category = "Potential path"
                m_skills = [s for s in input_data.skills if s in career.get("core_skills", [])]
                missing_core = [s for s in career.get("core_skills", []) if s not in m_skills]
                missing_adv = career.get("advanced_skills", [])

            core_list = career.get("core_skills", [])
            all_core_sets.append(set(core_list))

            compared_items.append(
                CareerComparisonItem(
                    career_id=career["id"],
                    career_name=career["name"],
                    category=career.get("category", "General"),
                    compatibility_score=score,
                    match_category=m_category,
                    matched_skills=m_skills,
                    missing_core_skills=missing_core,
                    missing_advanced_skills=missing_adv,
                    unique_core_skills=core_list,
                    salary_range=career.get("salary_range", "₹10L – ₹24L / year"),
                    market_demand=career.get("market_demand", "High Demand")
                )
            )

        # Compute overlapping core skills
        overlapping_skills = []
        if all_core_sets:
            common_set = set.intersection(*all_core_sets)
            overlapping_skills = sorted(list(common_set))

        # Compute unique core skills per career
        for item in compared_items:
            item_core = set(item.unique_core_skills)
            item.unique_core_skills = sorted(list(item_core - set(overlapping_skills)))

        # Summary sentence
        if compared_items:
            best_match = max(compared_items, key=lambda x: x.compatibility_score)
            summary = (
                f"Based on your profile, {best_match.career_name} offers the highest compatibility score "
                f"({Math_round_score(best_match.compatibility_score)}% - {best_match.match_category}). "
                f"Shared foundational skills across these roles include: {', '.join(overlapping_skills) if overlapping_skills else 'None'}."
            )
        else:
            summary = "No career matches found."

        return CareerComparisonResponse(
            compared_careers=compared_items,
            overlapping_core_skills=overlapping_skills,
            recommendation_summary=summary
        )

def Math_round_score(val: float) -> int:
    return int(round(val * 100))

career_comparison_service = CareerComparisonService()
comparison_service = career_comparison_service
