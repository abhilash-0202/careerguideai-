from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.knowledge.knowledge_service import knowledge_service
from app.services.skill_normalizer import skill_normalizer

class SkillUpdateInput(BaseModel):
    user_id: Optional[str] = None
    department: Optional[str] = None
    confirmed_skills: List[str] = []
    developing_skills: List[str] = []
    missing_skills: Optional[List[str]] = []
    target_career_id: Optional[str] = None

class SkillHealthResponse(BaseModel):
    department: str
    target_career_name: str
    confirmed_skills: List[str]
    developing_skills: List[str]
    missing_core_skills: List[str]
    other_missing_skills: List[str]
    readiness_percentage: float
    overall_health_status: str  # "Robust", "Developing", "Action Required"

class SkillHealthService:
    def get_skill_health(self, input_data: SkillUpdateInput) -> SkillHealthResponse:
        """
        Evaluates skill health using canonical skill IDs to guarantee 4 mutually exclusive
        categories (Confirmed, Developing, Missing Core Gaps, Other Missing Skills).
        No hardcoded maximum limit for Missing Core Gaps.
        """
        target_id = input_data.target_career_id
        career = knowledge_service.get_career_by_id(target_id) if target_id else None
        if not career:
            return SkillHealthResponse(
                department=input_data.department or "",
                target_career_name="No target career selected",
                confirmed_skills=[],
                developing_skills=[],
                missing_core_skills=[],
                other_missing_skills=[],
                readiness_percentage=0.0,
                overall_health_status="Action Required",
            )

        # 1. Canonical normalization for Confirmed skills
        confirmed_ids = set()
        confirmed_labels = []
        for s in input_data.confirmed_skills:
            if s and s.strip():
                cid, display = skill_normalizer.normalize_skill(s)
                if cid not in confirmed_ids:
                    confirmed_ids.add(cid)
                    confirmed_labels.append(display)

        # 2. Canonical normalization for Developing skills (strictly excluding confirmed)
        developing_ids = set()
        developing_labels = []
        for s in input_data.developing_skills:
            if s and s.strip():
                cid, display = skill_normalizer.normalize_skill(s)
                if cid not in confirmed_ids and cid not in developing_ids:
                    developing_ids.add(cid)
                    developing_labels.append(display)

        # 3. Canonical evaluation of Target Career Missing Core Skills
        # Evaluates ALL core skills from structured career metadata (No hardcoded limit!)
        missing_core_labels = []
        core_skill_cids = set()
        core_skills = career.get("core_skills", [])
        matched_core_count = 0

        for cs in core_skills:
            cs_cid, cs_display = skill_normalizer.normalize_skill(cs)
            core_skill_cids.add(cs_cid)

            if cs_cid in confirmed_ids:
                matched_core_count += 1
            elif cs_cid in developing_ids:
                matched_core_count += 0.5  # developing counts partially toward readiness
            else:
                if cs_display not in missing_core_labels:
                    missing_core_labels.append(cs_display)

        # 4. Other Missing Skills (non-core skills explicitly in missing_skills or demoted)
        other_missing_labels = []
        other_missing_ids = set()
        if input_data.missing_skills:
            for ms in input_data.missing_skills:
                if ms and ms.strip():
                    ms_cid, ms_display = skill_normalizer.normalize_skill(ms)
                    if (ms_cid not in confirmed_ids and 
                        ms_cid not in developing_ids and 
                        ms_cid not in core_skill_cids and 
                        ms_cid not in other_missing_ids):
                        other_missing_ids.add(ms_cid)
                        other_missing_labels.append(ms_display)

        total_core = max(1, len(core_skills))
        readiness = round((matched_core_count / total_core) * 100, 1)

        if readiness >= 70.0:
            health_status = "Robust"
        elif readiness >= 40.0:
            health_status = "Developing"
        else:
            health_status = "Action Required"

        return SkillHealthResponse(
            department=input_data.department or "",
            target_career_name=career["name"],
            confirmed_skills=confirmed_labels,
            developing_skills=developing_labels,
            missing_core_skills=missing_core_labels,
            other_missing_skills=other_missing_labels,
            readiness_percentage=min(100.0, readiness),
            overall_health_status=health_status
        )

skill_health_service = SkillHealthService()
