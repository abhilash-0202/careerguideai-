import pytest
import sys
import os

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.matching_service import matching_service, UserProfileInput
from app.services.skill_normalizer import skill_normalizer
from app.services.skill_health_service import skill_health_service, SkillUpdateInput
from app.services.roadmap_service import roadmap_service, RoadmapRequest
from app.routes.careers import get_careers
from app.services.groq_service import groq_service
from app.services.agent_service import agent_service

# TEST 1: Data Science interest does not match Software Developer through generic token overlap
def test_no_false_token_overlap_interest_match():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=10)
    dev_match = next(m for m in matches if m.career_id == "software-developer")
    
    # Software Developer must have 0.0 interest score for Data Science
    assert dev_match.interest_score == 0.0

# TEST 2: Software Developer does not report interest match factor when interest_score is 0
def test_no_false_matched_factor_for_unrelated_interest():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=10)
    dev_match = next(m for m in matches if m.career_id == "software-developer")
    
    # Matched factors MUST NOT claim alignment with Data Science
    all_factor_text = " ".join(dev_match.matched_factors)
    assert "Data Science" not in all_factor_text
    assert "Direct alignment" not in all_factor_text
    assert "Related to" not in all_factor_text

# TEST 3: Direct primary interest produces higher interest score than related interest
def test_primary_interest_higher_than_related_interest():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=10)
    ds_match = next(m for m in matches if m.career_id == "data-scientist")
    da_match = next(m for m in matches if m.career_id == "data-analyst")
    
    # Primary match (Data Scientist) = 1.0, Related match (Data Analyst) = 0.6
    assert ds_match.interest_score == 1.0
    assert da_match.interest_score == 0.6
    assert ds_match.interest_score > da_match.interest_score
    assert "Direct alignment" in " ".join(ds_match.matched_factors)
    assert "Related to" in " ".join(da_match.matched_factors)

# TEST 4: Related interest produces higher interest score than no relationship
def test_related_interest_higher_than_no_relationship():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=10)
    da_match = next(m for m in matches if m.career_id == "data-analyst")
    dev_match = next(m for m in matches if m.career_id == "software-developer")
    
    # Related (Data Analyst) = 0.6 > No match (Software Developer) = 0.0
    assert da_match.interest_score == 0.6
    assert dev_match.interest_score == 0.0
    assert da_match.interest_score > dev_match.interest_score

# TEST 5: Identical profile produces identical results (Reproducibility)
def test_matching_reproducibility():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    run1 = matching_service.evaluate_profile_full(profile, top_n=3)
    run2 = matching_service.evaluate_profile_full(profile, top_n=3)

    assert len(run1.top_matches) == len(run2.top_matches)
    for m1, m2 in zip(run1.top_matches, run2.top_matches):
        assert m1.career_id == m2.career_id
        assert m1.compatibility_score == m2.compatibility_score
        assert m1.interest_score == m2.interest_score

# TEST 6: LLM / Groq cannot alter deterministic scores
def test_deterministic_matching_bypasses_llm():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    res = matching_service.evaluate_profile_full(profile, top_n=3)
    # The result is pure Python calculation without requiring any LLM/Groq mocks
    assert res.top_matches[0].career_id == "data-scientist"
    assert res.top_matches[0].compatibility_score == 0.65

# TEST 7: Missing skill count does not determine ranking
def test_missing_skill_count_does_not_rank_careers():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    res = matching_service.evaluate_profile_full(profile, top_n=5)
    
    # Data Scientist (4 gaps, score 0.65) outranks Software Developer (4 gaps, score 0.40)
    ds_match = next(m for m in res.top_matches if m.career_id == "data-scientist")
    dev_match = next(m for m in res.top_matches if m.career_id == "software-developer")
    
    assert len(ds_match.missing_core_skills) == len(dev_match.missing_core_skills)
    assert ds_match.compatibility_score > dev_match.compatibility_score

# TEST 8: Branch, skill, interest, goal scores remain independently inspectable
def test_matching_scores_independently_inspectable():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=3)
    top = matches[0]
    
    assert hasattr(top, "dept_score")
    assert hasattr(top, "skill_score")
    assert hasattr(top, "interest_score")
    assert hasattr(top, "goal_score")
    assert hasattr(top, "compatibility_score")

# TEST 9: Missing goals do not crash engine and use neutral default
def test_empty_goals_neutral_default():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"],
        career_goals=[]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=3)
    for m in matches:
        assert m.goal_score == 0.5

# Canonical skill normalization test
def test_canonical_skill_normalization():
    assert skill_normalizer.to_canonical_id("sklearn") == "scikit_learn"
    assert skill_normalizer.to_canonical_id("Scikit-Learn") == "scikit_learn"
    assert skill_normalizer.to_display_label("sklearn") == "Scikit-Learn"

# Mutually exclusive Skill Health test
def test_mutually_exclusive_skill_health_categories():
    input_data = SkillUpdateInput(
        department="CSE",
        confirmed_skills=["Python", "Scikit-Learn"],
        developing_skills=["Pandas"],
        target_career_id="data-scientist"
    )
    health = skill_health_service.get_skill_health(input_data)
    assert "Scikit-Learn" in health.confirmed_skills
    assert "Pandas" in health.developing_skills
    assert "Scikit-Learn" not in health.missing_core_skills
    assert "Pandas" not in health.missing_core_skills

# Skill-tailored roadmap project templates test
def test_skill_tailored_roadmap_projects():
    req = RoadmapRequest(
        target_career_id="data-scientist",
        department="CSE",
        skills=["Python"],
        interests=["Data Science"]
    )
    roadmap = roadmap_service.generate_roadmap(req)
    all_project_texts = " ".join([p for stage in roadmap.stages for p in stage.suggested_projects])
    assert "in Statistics & Probability" not in all_project_texts
    assert "Statistical Analysis Project" in all_project_texts or "Data Analysis Pipeline" in all_project_texts

# Career category filtering test
def test_career_category_filtering():
    data_careers = get_careers(category="Data & AI")
    assert len(data_careers) >= 3
    assert any(c["name"] == "Data Scientist" for c in data_careers)

# Bounded Groq retry behavior test
def test_bounded_groq_retry_configuration():
    assert groq_service.client.max_retries == 1
    assert agent_service.client.max_retries == 1

if __name__ == "__main__":
    pytest.main([__file__])
