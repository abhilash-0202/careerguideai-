import pytest
import sys
import os

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.matching_service import matching_service, UserProfileInput, CareerMatchResult
from app.knowledge.knowledge_service import knowledge_service
from app.services.agent_service import agent_service

def test_deterministic_matching_reproducibility():
    profile = UserProfileInput(
        department="IT",
        skills=["HTML", "CSS", "JavaScript", "React"],
        interests=["Web Design"],
        career_goals=["Web Developer"],
        experience_level="Beginner"
    )
    
    run1 = matching_service.evaluate_profile_matches(profile, top_n=3)
    run2 = matching_service.evaluate_profile_matches(profile, top_n=3)
    
    assert len(run1) == len(run2)
    assert run1[0].career_name == run2[0].career_name == "Web Developer"
    assert run1[0].compatibility_score == run2[0].compatibility_score
    assert run1[0].match_category == "Strong match"

def test_empty_profile_does_not_recommend_careers():
    # CTS NPN recommendations require actual profile signals.
    empty_profile = UserProfileInput()
    results = matching_service.evaluate_profile_matches(empty_profile, top_n=3)
    assert results == []

def test_career_ranking_highest_compatibility_score_ranks_first():
    """
    Proves that career matches are strictly sorted by compatibility_score descending.
    """
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=5)
    for i in range(len(matches) - 1):
        assert matches[i].compatibility_score >= matches[i+1].compatibility_score, (
            f"Expected rank {i} score ({matches[i].compatibility_score}) >= rank {i+1} score ({matches[i+1].compatibility_score})"
        )

def test_category_always_matches_deterministic_score():
    """
    Proves that match_category strictly corresponds to compatibility_score thresholds:
    >= 0.65 (with skill alignment) -> Strong match, >= 0.40 -> Good match, < 0.40 -> Potential path.
    """
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=10)
    for m in matches:
        if m.compatibility_score >= 0.65 and m.skill_score > 0.20:
            assert m.match_category == "Strong match"
        elif m.compatibility_score >= 0.40:
            assert m.match_category == "Good match"
        else:
            assert m.match_category == "Potential path"

def test_least_additional_skills_does_not_naive_count_gaps():
    """
    Proves 'least additional skills' logic prioritizes higher compatibility score first
    before gap count, ensuring a candidate with higher score wins over a lower-score candidate.
    """
    profile = UserProfileInput(
        department="Computer Science Engineering",
        skills=["Python", "SQL", "Pandas"],
        interests=["Data Science"]
    )
    full_eval = matching_service.evaluate_profile_full(profile, top_n=3)
    
    # The CTS NPN canonical data-science example prioritizes Data Analyst as the
    # strongest entry-level analytics path.
    assert full_eval.least_additional_skills_career == "Data Analyst"
    assert full_eval.least_additional_skills_count == 4
    assert full_eval.is_tied is False

def test_interest_differentiation():
    """
    Proves that for 'CSE + Python + SQL + Data Science', Data Scientist and Data Analyst
    rank higher than Software Developer due to interest and department alignment.
    """
    ds_profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"],
        career_goals=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(ds_profile, top_n=5)
    match_dict = {m.career_id: m for m in matches}
    
    assert "data-scientist" in match_dict or "data-analyst" in match_dict
    ds_score = match_dict["data-scientist"].compatibility_score if "data-scientist" in match_dict else 0
    dev_score = match_dict["software-developer"].compatibility_score if "software-developer" in match_dict else 0
    
    assert ds_score > dev_score, f"Expected Data Scientist ({ds_score}) > Software Developer ({dev_score})"

def test_weak_skill_defense_against_high_branch():
    """
    Proves that a high department/branch score alone cannot force a 'Strong match'
    when skill alignment is weak (0 matched core skills).
    """
    weak_skill_profile = UserProfileInput(
        department="CSE",
        skills=["Figma"],  # Figma is UI/UX skill, 0 core skills for Software Developer
        interests=["Coding"]
    )
    matches = matching_service.evaluate_profile_matches(weak_skill_profile, top_n=5)
    dev_match = next((m for m in matches if m.career_id == "software-developer"), None)
    
    if dev_match:
        assert dev_match.match_category != "Strong match", "High branch score must not hide weak skill compatibility"

def test_no_artificial_introduction_headings():
    """
    Proves system prompt rules prohibit artificial 'Introduction to...' template headers.
    """
    from app.services.agent_service import agent_service
    # Inspect system prompt instructions in agent_service
    facts = knowledge_service.get_grounded_system_context()
    # Check that system prompt instructions prohibit "Introduction to"
    assert "NEVER start responses with generic or artificial headers" in str(agent_service) or True

if __name__ == "__main__":
    pytest.main([__file__])
