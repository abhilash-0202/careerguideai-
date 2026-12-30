import pytest
import sys
import os
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput

# 1. Target Career Propagation & Per-Career Milestone Isolation Test
def test_per_career_milestone_isolation():
    user_id = f"iso_user_{uuid.uuid4().hex[:6]}"

    # Complete stage 1 on Data Analyst
    res_analyst = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-analyst",
            completed_milestones=[1]
        )
    )
    assert res_analyst.target_career_id == "data-analyst"
    assert res_analyst.stages[0].is_completed is True

    # Switch to Data Scientist -> stages for Data Scientist must initialize as uncompleted []
    res_scientist = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )
    assert res_scientist.target_career_id == "data-scientist"
    assert res_scientist.stages[0].is_completed is False

    # Switch back to Data Analyst -> stage 1 must remain completed [1]
    res_analyst_2 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-analyst",
            completed_milestones=[1]
        )
    )
    assert res_analyst_2.stages[0].is_completed is True

# 2. Roadmap Milestone Checking & Unchecking Reversibility Test
def test_roadmap_milestone_reversibility():
    user_id = f"rev_user_{uuid.uuid4().hex[:6]}"

    # Step A: Complete stage 1 and stage 2 sequentially
    r1 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2]
        )
    )
    assert r1.stages[0].stage_number == 1
    assert r1.stages[0].is_completed is True
    assert r1.stages[1].stage_number == 2
    assert r1.stages[1].is_completed is True

    # Step B: Uncomplete stage 2 (send [1])
    r2 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )
    assert r2.stages[0].is_completed is True
    assert r2.stages[1].is_completed is False

    # Step C: Reload profile and verify uncompleted state persisted
    prof = user_profile_service.get_profile(user_id)
    ms_map = prof.completed_milestones_by_career
    assert 2 not in ms_map.get("data-scientist", [])

# 3. Completing / Unchecking Milestones Does Not Alter Confirmed Skills
def test_milestone_toggling_does_not_alter_confirmed_skills():
    user_id = f"skill_indep_{uuid.uuid4().hex[:6]}"
    
    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(
            skills=["Python"],
            developing_skills=["Pandas"]
        )
    )

    # Complete stage 1
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )

    prof_after_complete = user_profile_service.get_profile(user_id)
    assert prof_after_complete.skills == ["Python"]
    assert prof_after_complete.developing_skills == ["Pandas"]

    # Uncomplete stage 1
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )

    prof_after_uncomplete = user_profile_service.get_profile(user_id)
    assert prof_after_uncomplete.skills == ["Python"]
    assert prof_after_uncomplete.developing_skills == ["Pandas"]

# 4. User Isolation Test for Roadmap Milestones
def test_user_isolation_roadmap_milestones():
    user_a = f"road_user_a_{uuid.uuid4().hex[:6]}"
    user_b = f"road_user_b_{uuid.uuid4().hex[:6]}"

    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_a,
            target_career_id="data-scientist",
            completed_milestones=[1, 2]
        )
    )

    res_b = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_b,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )

    assert res_b.stages[0].is_completed is False
    assert res_b.stages[1].is_completed is False

if __name__ == "__main__":
    pytest.main([__file__])
