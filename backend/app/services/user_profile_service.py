import json
import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pydantic import BaseModel
from app.services.skill_normalizer import skill_normalizer
from app.database import SessionLocal
from app.models import UserProfileRecord

logger = logging.getLogger("careerguide.user_profile")

PROFILES_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "user_profiles.json")

class UserProfile(BaseModel):
    user_id: str
    department: str = ""
    skills: List[str] = []
    developing_skills: List[str] = []
    interests: List[str] = []
    career_goals: List[str] = []
    experience_level: str = "Student"
    target_career_id: str = ""
    saved_career_ids: List[str] = []
    completed_milestones: List[int] = []
    completed_milestones_by_career: Dict[str, List[int]] = {}
    completed_projects: List[str] = []
    updated_at: str = ""

class UserProfileUpdateInput(BaseModel):
    department: Optional[str] = None
    skills: Optional[List[str]] = None
    developing_skills: Optional[List[str]] = None
    interests: Optional[List[str]] = None
    career_goals: Optional[List[str]] = None
    experience_level: Optional[str] = None
    target_career_id: Optional[str] = None
    saved_career_ids: Optional[List[str]] = None
    completed_milestones: Optional[List[int]] = None
    completed_milestones_by_career: Optional[Dict[str, List[int]]] = None
    completed_projects: Optional[List[str]] = None

class ProfileCompletenessResponse(BaseModel):
    user_id: str
    completeness_percentage: float
    is_complete: bool
    missing_elements: List[str]

class UserProfileService:
    def _derive_best_career(self, data: Dict[str, Any]) -> str:
        """Return the current deterministic best match; never use a hardcoded career."""
        # Department/branch alone must never select a career. Recommendations
        # require an explicit skill, interest, or career-goal signal.
        if not (data.get("skills") or data.get("interests")):
            return ""
        try:
            from app.services.matching_service import matching_service, UserProfileInput
            ranked = matching_service.evaluate_profile_matches(
                UserProfileInput(
                    department=data.get("department") or None,
                    skills=data.get("skills", []),
                    interests=data.get("interests", []),
                    career_goals=[],
                    experience_level=data.get("experience_level", "Student"),
                ),
                top_n=1,
            )
            return ranked[0].career_id if ranked else ""
        except Exception as exc:
            logger.warning("Could not derive best career from profile: %s", exc)
            return ""

    def get_profile(self, user_id: str) -> UserProfile:
        with SessionLocal() as db:
            row = db.get(UserProfileRecord, user_id)
            if row:
                data = dict(row.data)
                # Remove legacy placeholder values from older profile versions.
                if data.get("skills") == ["Python", "SQL"]:
                    data["skills"] = []
                if data.get("interests") == ["Data Science"]:
                    data["interests"] = []
                data["career_goals"] = []  # Removed from the user-facing profile; kept only for API compatibility.
                if not data.get("department"):
                    data["department"] = ""

                # Older builds populated CSE automatically during signup. If the
                # profile still contains that legacy value but has no actual profile
                # signals, clear it so the new profile flow starts blank. Once the
                # user adds skills/interests/goals, an explicitly entered branch is kept.
                legacy_dept = (data.get("department") or "").strip().lower()
                if legacy_dept in {"cse", "computer science engineering", "computer science and engineering"} and not (
                    data.get("skills") or data.get("interests")
                ):
                    data["department"] = ""

                # target_career_id is derived from the current profile. It is not a
                # user-facing default, so refresh it whenever profile data changes.
                derived_target = self._derive_best_career(data)
                if derived_target:
                    data["target_career_id"] = derived_target
                else:
                    data["target_career_id"] = ""

                target = data.get("target_career_id", "")
                data["completed_milestones"] = data.get("completed_milestones_by_career", {}).get(target, [])
                return UserProfile(**data)
            profile = UserProfile(user_id=user_id, updated_at=datetime.utcnow().isoformat())
            db.add(UserProfileRecord(user_id=user_id, data=profile.model_dump(), updated_at=datetime.utcnow()))
            db.commit()
            return profile

    def update_profile(self, user_id: str, update_data: UserProfileUpdateInput) -> UserProfile:
        current = self.get_profile(user_id)
        data = current.model_dump()
        if update_data.department is not None: data["department"] = update_data.department.strip()
        if update_data.skills is not None: data["skills"] = skill_normalizer.normalize_skill_list(update_data.skills)
        if update_data.developing_skills is not None:
            confirmed = {skill_normalizer.to_canonical_id(x) for x in data["skills"]}
            data["developing_skills"] = [d for d in [skill_normalizer.normalize_skill(x)[1] for x in update_data.developing_skills] if skill_normalizer.to_canonical_id(d) not in confirmed]
        if update_data.interests is not None: data["interests"] = [x.strip() for x in update_data.interests if x.strip()]
        data["career_goals"] = []
        if update_data.experience_level is not None: data["experience_level"] = update_data.experience_level.strip()
        # target_career_id is system-derived from the profile. Only accept an explicit
        # target when an internal workflow supplies one; normal Profile updates do not.
        if update_data.target_career_id is not None:
            data["target_career_id"] = update_data.target_career_id.strip()
        if update_data.saved_career_ids is not None: data["saved_career_ids"] = list(dict.fromkeys(update_data.saved_career_ids))

        # Recalculate after any profile change so the roadmap always follows the
        # current best career match instead of an old Data Scientist target.
        if update_data.target_career_id is None:
            derived_target = self._derive_best_career(data)
            data["target_career_id"] = derived_target

        milestones = dict(data.get("completed_milestones_by_career", {}))
        target = data.get("target_career_id", "")
        if update_data.completed_milestones_by_career is not None: milestones.update(update_data.completed_milestones_by_career)
        if update_data.completed_milestones is not None: milestones[target] = sorted(set(update_data.completed_milestones))
        data["completed_milestones_by_career"] = milestones
        data["completed_milestones"] = milestones.get(target, [])
        if update_data.completed_projects is not None: data["completed_projects"] = list(set(update_data.completed_projects))

        data["updated_at"] = datetime.utcnow().isoformat()
        with SessionLocal() as db:
            row = db.get(UserProfileRecord, user_id)
            if row: row.data = data; row.updated_at = datetime.utcnow()
            else: db.add(UserProfileRecord(user_id=user_id, data=data, updated_at=datetime.utcnow()))
            db.commit()
        return UserProfile(**data)

    def save_career(self, user_id: str, career_id: str) -> UserProfile:
        p = self.get_profile(user_id); ids = list(p.saved_career_ids)
        if career_id not in ids: ids.append(career_id)
        return self.update_profile(user_id, UserProfileUpdateInput(saved_career_ids=ids))

    def unsave_career(self, user_id: str, career_id: str) -> UserProfile:
        p = self.get_profile(user_id)
        return self.update_profile(user_id, UserProfileUpdateInput(saved_career_ids=[x for x in p.saved_career_ids if x != career_id]))

    def get_completeness(self, user_id: str) -> ProfileCompletenessResponse:
        p = self.get_profile(user_id); score = 0.0; missing = []
        if p.department.strip(): score += 33.34
        else: missing.append("Academic Department")
        if p.skills: score += 33.33
        else: missing.append("Confirmed Skills")
        if p.interests: score += 33.33
        else: missing.append("Areas of Interest")
        return ProfileCompletenessResponse(user_id=user_id, completeness_percentage=score, is_complete=score >= 100, missing_elements=missing)

user_profile_service = UserProfileService()
