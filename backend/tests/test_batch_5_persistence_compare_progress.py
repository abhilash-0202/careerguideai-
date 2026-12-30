import pytest
import sys
import os
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.comparison_service import comparison_service, CareerComparisonRequest
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput

# 1. User Profile Persistence & Data Isolation Tests
def test_user_profile_persistence_and_isolation():
    user_a = f"user_a_{uuid.uuid4().hex[:6]}"
    user_b = f"user_b_{uuid.uuid4().hex[:6]}"

    # Get profiles
    prof_a = user_profile_service.get_profile(user_a)
    prof_b = user_profile_service.get_profile(user_b)
    assert prof_a.user_id == user_a
    assert prof_b.user_id == user_b

    # Update User A
    user_profile_service.update_profile(
        user_id=user_a,
        update_data=UserProfileUpdateInput(
            skills=["Python", "PyTorch"],
            target_career_id="ai-engineer"
        )
    )

    updated_a = user_profile_service.get_profile(user_a)
    updated_b = user_profile_service.get_profile(user_b)

    # Verify User A has updated skills & target career
    assert "PyTorch" in updated_a.skills
    assert updated_a.target_career_id == "ai-engineer"

    # Verify User B is completely isolated and unchanged
    assert "PyTorch" not in updated_b.skills
    assert updated_b.target_career_id == "data-scientist"

# 2. Profile Completeness Score Tests
def test_profile_completeness_calculation():
    user_id = f"comp_user_{uuid.uuid4().hex[:6]}"
    completeness = user_profile_service.get_completeness(user_id)
    
    assert completeness.completeness_percentage >= 80.0
    assert completeness.is_complete is not None

    # Clear skills to test completeness reduction
    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(skills=[])
    )
    incomplete = user_profile_service.get_completeness(user_id)
    assert incomplete.completeness_percentage < 100.0
    assert "Confirmed Skills" in incomplete.missing_elements

# 3. Multi-Career Comparison Engine Tests
def test_multi_career_comparison_engine():
    req = CareerComparisonRequest(
        career_ids=["data-scientist", "software-developer"],
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    res = comparison_service.compare_careers(req)
    
    assert len(res.compared_careers) == 2
    names = [c.career_name for c in res.compared_careers]
    assert "Data Scientist" in names
    assert "Software Developer" in names

    # Overlapping core skills across both roles
    assert "Python" in res.overlapping_core_skills or "SQL" in res.overlapping_core_skills
    # Recommendation summary
    assert "Data Scientist offers the highest compatibility score" in res.recommendation_summary

# 4. Interactive Roadmap Progress Tracking Tests
def test_interactive_roadmap_progress_tracking():
    user_id = f"roadmap_user_{uuid.uuid4().hex[:6]}"
    
    # Complete Stage 1
    prog_input = ProgressUpdateInput(
        user_id=user_id,
        target_career_id="data-scientist",
        completed_milestones=[1]
    )
    res = roadmap_progress_service.update_and_get_progress(prog_input)
    
    assert res.target_career_name == "Data Scientist"
    assert res.overall_roadmap_progress > 0.0
    assert res.stages[0].stage_number == 1
    assert res.stages[0].is_completed is True
    assert res.stages[1].is_completed is False

if __name__ == "__main__":
    pytest.main([__file__])
