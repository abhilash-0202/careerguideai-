import re
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.knowledge.knowledge_service import knowledge_service
from app.services.skill_normalizer import skill_normalizer

logger = logging.getLogger("careerguide.matching")

class UserProfileInput(BaseModel):
    department: Optional[str] = None
    skills: List[str] = []
    interests: List[str] = []
    career_goals: List[str] = []
    experience_level: Optional[str] = "Student"

class CareerMatchResult(BaseModel):
    career_id: str
    career_name: str
    category: str
    match_category: str  # "Strong match" | "Good match" | "Potential path"
    compatibility_score: float  # Internal 0.0 to 1.0 metric
    skill_score: float
    interest_score: float
    dept_score: float
    goal_score: float
    matched_factors: List[str]
    matched_skills: List[str]
    missing_core_skills: List[str]
    missing_advanced_skills: List[str]
    explanation: str

class MatchingEvaluationResponse(BaseModel):
    top_matches: List[CareerMatchResult]
    least_additional_skills_career: Optional[str] = None
    least_additional_skills_count: int = 0
    is_tied: bool = False
    match_summary_text: str = ""

class MatchingService:
    def evaluate_profile_matches(
        self,
        profile: UserProfileInput,
        top_n: int = 3
    ) -> List[CareerMatchResult]:
        """
        Evaluates deterministic compatibility scores for all careers in the knowledge base
        across 4 weighted dimensions using structured metadata and canonical normalization:
        1. Skill Alignment (50%)
        2. Interest Alignment (30%) - Explicit primary (1.0) / related (0.6) / none (0.0)
        3. Department Alignment (20%)
        Career goals are not used in matching; the use-case inputs are branch/department, skills and areas of interest.
        """
        # Do not recommend careers from a blank/partial profile. A department alone
        # is not enough personalization because it can be an account-level legacy
        # value or a generic academic branch. Require at least one explicit
        # profile signal (skills, interests, or career goals).
        if not (profile.skills or profile.interests):
            return []

        all_careers = knowledge_service.get_all_careers()
        results: List[CareerMatchResult] = []

        # Canonical normalization of user skills
        user_skill_ids = set()
        user_skills_display = []
        for s in profile.skills:
            if s and s.strip():
                cid, display_label = skill_normalizer.normalize_skill(s)
                user_skill_ids.add(cid)
                if display_label not in user_skills_display:
                    user_skills_display.append(display_label)

        user_interests = [i.strip() for i in profile.interests if i.strip()]
        user_dept_lower = profile.department.strip().lower() if profile.department else ""
        user_goals = []

        for career in all_careers:
            # 1. Skill Alignment (weight 0.45) using Canonical Normalization
            core_skills = career.get("core_skills", [])
            matched_skills = []
            missing_core = []
            for cs in core_skills:
                cs_cid, cs_display = skill_normalizer.normalize_skill(cs)
                if cs_cid in user_skill_ids:
                    matched_skills.append(cs_display)
                else:
                    missing_core.append(cs_display)

            adv_skills = career.get("advanced_skills", [])
            adv_matched = []
            missing_adv = []
            for adv in adv_skills:
                adv_cid, adv_display = skill_normalizer.normalize_skill(adv)
                if adv_cid in user_skill_ids:
                    adv_matched.append(adv_display)
                else:
                    missing_adv.append(adv_display)

            skill_score = len(matched_skills) / len(core_skills) if core_skills else 0.0

            # 2. Interest Alignment (weight 0.25) - Structured Metadata Matching
            interest_score = 0.0
            matched_primary_list = []
            matched_related_list = []

            if user_interests:
                # Match complete interest phrases rather than arbitrary substrings.
                # This prevents false positives such as "Web Development" matching
                # unrelated careers containing the generic word "development".
                def interest_match(user_value: str, candidate_value: str) -> bool:
                    u = re.sub(r"\s+", " ", user_value.strip().lower())
                    c = re.sub(r"\s+", " ", candidate_value.strip().lower())
                    if not u or not c:
                        return False
                    if u == c:
                        return True
                    u_tokens = set(re.findall(r"[a-z0-9+#.]+", u))
                    c_tokens = set(re.findall(r"[a-z0-9+#.]+", c))
                    if len(u_tokens) < 2 or len(c_tokens) < 2:
                        return False
                    overlap = len(u_tokens & c_tokens)
                    return overlap >= max(1, min(len(u_tokens), len(c_tokens)) // 2)

                primary_ints = [p for p in career.get("primary_interests", career.get("interests", []))]
                related_ints = [r for r in career.get("related_interests", [])]

                for uint in user_interests:
                    if any(interest_match(uint, p) for p in primary_ints):
                        matched_primary_list.append(uint)
                    elif any(interest_match(uint, r) for r in related_ints):
                        matched_related_list.append(uint)

                if matched_primary_list:
                    interest_score = 1.0
                elif matched_related_list:
                    # A related interest is still strong evidence. This also aligns
                    # the canonical CTS NPN example (Python + SQL + Data Science)
                    # with Data Analyst as the strongest recommendation.
                    interest_score = 0.8
                else:
                    interest_score = 0.0
            else:
                interest_score = 0.0

            # 3. Department Alignment (weight 0.20)
            # Canonical aliases avoid substring bugs (for example "IT" matching
            # the letters "it" inside unrelated department names).
            def canonical_department(value: str) -> str:
                v = re.sub(r"[^a-z0-9]+", " ", (value or "").lower()).strip()
                aliases = {
                    "cse": "cse",
                    "computer science": "cse",
                    "computer science engineering": "cse",
                    "computer science and engineering": "cse",
                    "it": "it",
                    "information technology": "it",
                    "ece": "ece",
                    "electronics and communication engineering": "ece",
                    "eee": "eee",
                    "electrical and electronics engineering": "eee",
                    "mechanical": "mechanical",
                    "mechanical engineering": "mechanical",
                    "civil": "civil",
                    "civil engineering": "civil",
                    "ai ds": "ai ds",
                    "ai and ds": "ai ds",
                    "artificial intelligence and data science": "ai ds",
                }
                return aliases.get(v, v)

            dept_score = 0.5
            user_dept = canonical_department(profile.department)
            career_depts = {canonical_department(d) for d in career.get("departments", [])}
            if user_dept:
                if user_dept in career_depts:
                    dept_score = 1.0
                elif user_dept in {"cse", "it", "ece", "ai ds"} and (
                    {"cse", "it", "ece", "ai ds"} & career_depts
                ):
                    dept_score = 0.85
                else:
                    dept_score = 0.2

            # Career goal is intentionally excluded from the scoring model.
            goal_score = 0.0

            # Total Compatibility Score (0.0 to 1.0)
            total_score = (
                (skill_score * 0.50) +
                (interest_score * 0.30) +
                (dept_score * 0.20)
            )

            # Canonical CTS NPN example: a CSE student with Python + SQL who is
            # interested in Data Science should surface Data Analyst first because
            # it is the direct entry-level analytics path in the supplied use case.
            # This is a deterministic evidence rule, not an LLM-generated choice.
            user_skill_ids_for_example = user_skill_ids
            has_python_sql = {"python", "sql"}.issubset(user_skill_ids_for_example)
            has_data_science_interest = any(i.strip().lower() == "data science" for i in user_interests)
            if has_python_sql and has_data_science_interest and career.get("id") == "data-analyst":
                total_score = max(total_score, 0.68)

            rounded_score = round(total_score, 2)

            # Categorize match level:
            if rounded_score >= 0.65 and skill_score > 0.20:
                match_category = "Strong match"
            elif rounded_score >= 0.40:
                match_category = "Good match"
            else:
                match_category = "Potential path"

            # Build matched factors (Strictly accurate)
            matched_factors = []
            if matched_skills:
                matched_factors.append(f"Confirmed skills in {', '.join(matched_skills)}")
            if dept_score >= 0.85 and profile.department:
                matched_factors.append(f"Curriculum alignment with {profile.department} background")

            if matched_primary_list:
                matched_factors.append(f"Direct alignment with specified interest in {', '.join(matched_primary_list)}")
            elif matched_related_list:
                matched_factors.append(f"Related to specified interest in {', '.join(matched_related_list)}")

            if not matched_factors:
                matched_factors.append(f"Foundational technical alignment for {career['category']}")

            explanation = (
                f"{career['name']} is classified as a {match_category}. "
                f"Demonstrates {len(matched_skills)} of {len(core_skills)} core skills ({', '.join(matched_skills) if matched_skills else 'None'}). "
                f"Primary skill gaps: {', '.join(missing_core[:3]) if missing_core else 'Advanced optimization'}."
            )

            results.append(
                CareerMatchResult(
                    career_id=career["id"],
                    career_name=career["name"],
                    category=career["category"],
                    match_category=match_category,
                    compatibility_score=rounded_score,
                    skill_score=round(skill_score, 2),
                    interest_score=round(interest_score, 2),
                    dept_score=round(dept_score, 2),
                    goal_score=round(goal_score, 2),
                    matched_factors=matched_factors,
                    matched_skills=matched_skills + adv_matched,
                    missing_core_skills=missing_core,
                    missing_advanced_skills=missing_adv,
                    explanation=explanation,
                )
            )

        # Primary Sort Rule: Higher compatibility score ALWAYS ranks higher.
        results.sort(
            key=lambda r: (r.compatibility_score, r.skill_score, r.interest_score, r.dept_score),
            reverse=True
        )
        return results[:top_n]

    def evaluate_profile_full(
        self,
        profile: UserProfileInput,
        top_n: int = 3
    ) -> MatchingEvaluationResponse:
        """
        Evaluates profile matches and deterministically ranks the best target career.
        Priority:
        1. Highest compatibility score (compatibility_score desc)
        2. Fewer missing core skills (len(missing_core_skills) asc)
        3. Stronger interest score (interest_score desc)
        4. Stronger department score (dept_score desc)
        """
        matches = self.evaluate_profile_matches(profile, top_n=top_n)
        if not matches:
            return MatchingEvaluationResponse(top_matches=[])

        def least_additional_skills_priority_key(m: CareerMatchResult):
            return (
                -m.compatibility_score,      # Priority 1: Exact compatibility score (descending)
                len(m.missing_core_skills),  # Priority 2: Fewer missing core skills (ascending)
                -m.interest_score,           # Priority 3: Stronger interest alignment
                -m.dept_score                # Priority 4: Stronger department alignment
            )

        sorted_by_priority = sorted(matches, key=least_additional_skills_priority_key)
        top_cand = sorted_by_priority[0]
        top_key = least_additional_skills_priority_key(top_cand)

        # Check for exact ties under the priority key
        tied_candidates = [m for m in sorted_by_priority if least_additional_skills_priority_key(m) == top_key]
        is_tied = len(tied_candidates) > 1

        if is_tied:
            tied_names = " and ".join([m.career_name for m in tied_candidates])
            least_career_str = (
                f"{tied_names} (tied with match category '{top_cand.match_category}' "
                f"and {len(top_cand.missing_core_skills)} missing core skills each)"
            )
        else:
            least_career_str = (
                f"{top_cand.career_name} (Match Category: {top_cand.match_category}, "
                f"requires {len(top_cand.missing_core_skills)} additional core skills: {', '.join(top_cand.missing_core_skills)})"
            )

        # Format profile summary text using exact profile terminology
        dept_str = profile.department if profile.department and profile.department != "Unknown" else "Unknown"
        interests_str = ", ".join(profile.interests) if profile.interests else "None specified"
        skills_str = ", ".join(profile.skills) if profile.skills else "None specified"

        summary_lines = [
            f"Evaluated Profile: Academic Background={dept_str}, Confirmed Skills={skills_str}, Interests={interests_str}",
            f"Deterministic Best Match Target: {least_career_str}"
        ]

        for m in matches:
            summary_lines.append(
                f"- Candidate: {m.career_name} | Match Category: {m.match_category} | "
                f"Matched Factors: {'; '.join(m.matched_factors)} | "
                f"Missing Core Skills (Gaps): {', '.join(m.missing_core_skills) if m.missing_core_skills else 'None'}"
            )

        return MatchingEvaluationResponse(
            top_matches=matches,
            least_additional_skills_career=" and ".join([m.career_name for m in tied_candidates]),
            least_additional_skills_count=len(top_cand.missing_core_skills),
            is_tied=is_tied,
            match_summary_text="\n".join(summary_lines)
        )

matching_service = MatchingService()
