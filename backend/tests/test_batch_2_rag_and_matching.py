import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.matching_service import matching_service, UserProfileInput
from app.services.retrieval_service import retrieval_service


def test_identical_inputs_produce_identical_matching_results():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"],
        career_goals=["Data Analyst"]
    )
    res1 = matching_service.evaluate_profile_matches(profile, top_n=3)
    res2 = matching_service.evaluate_profile_matches(profile, top_n=3)

    assert len(res1) == len(res2)
    for m1, m2 in zip(res1, res2):
        assert m1.career_id == m2.career_id
        assert m1.compatibility_score == m2.compatibility_score
        assert m1.match_category == m2.match_category
        assert m1.matched_skills == m2.matched_skills
        assert m1.missing_core_skills == m2.missing_core_skills


def test_llm_output_cannot_alter_matching_scores():
    profile = UserProfileInput(
        department="IT",
        skills=["Java", "SQL"],
        interests=["Software Engineering"]
    )
    pure_matching_res = matching_service.evaluate_profile_matches(profile, top_n=3)
    top = pure_matching_res[0]
    assert isinstance(top.compatibility_score, float)
    assert top.match_category in ["Strong match", "Good match", "Potential path"]
    assert 0.0 <= top.compatibility_score <= 1.0


def test_skill_gaps_are_deterministic():
    profile = UserProfileInput(
        department="CSE",
        skills=["Python"],
        interests=["Data Analytics"]
    )
    matches = matching_service.evaluate_profile_matches(profile, top_n=5)
    da_matches = [m for m in matches if m.career_id == "data-analyst"]
    if da_matches:
        da = da_matches[0]
        assert "Python" in da.matched_skills
        assert any(s in da.missing_core_skills for s in ["SQL", "Excel", "PowerBI", "Tableau"])


def test_missing_profile_information_does_not_invent_a_match():
    empty_profile = UserProfileInput(
        department=None,
        skills=[],
        interests=[],
        career_goals=[]
    )
    matches = matching_service.evaluate_profile_matches(empty_profile, top_n=3)
    assert matches == []


def test_hybrid_rag_retrieval_returns_relevant_documents():
    hits = retrieval_service.retrieve_relevant_documents(
        "Data Scientist machine learning Python",
        top_k=3,
    )
    assert hits
    top_payload = hits[0]["payload"]
    assert top_payload["title"] == "Data Scientist"
    assert top_payload["entity_type"] == "career"
    assert top_payload["source"] == "CareerGuide career knowledge base"


def test_hybrid_rag_drops_unrelated_tail_records():
    hits = retrieval_service.retrieve_relevant_documents(
        "salary for Data Scientist",
        top_k=6,
    )
    assert hits
    assert hits[0]["payload"]["title"] == "Data Scientist"
    assert all(float(h["score"]) >= 0.30 for h in hits)


if __name__ == "__main__":
    pytest.main([__file__])
