import pytest
import sys
import os
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput

# 1. Career-Specific Milestone Persistence Test
def test_career_specific_milestone_persistence():
    user_id = f"iso_per_user_{uuid.uuid4().hex[:6]}"

    # Complete Stage 1 on Data Scientist
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )

    prof = user_profile_service.get_profile(user_id)
    ms_map = prof.completed_milestones_by_career
    assert ms_map.get("data-scientist") == [1]

# 2. Career A Milestone Does Not Appear in Career B Test
def test_career_a_milestone_does_not_appear_in_career_b():
    user_id = f"iso_cross_user_{uuid.uuid4().hex[:6]}"

    # Complete Stage 1 on Data Scientist
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )

    # Fetch Data Analyst progress -> Stage 1 MUST be False
    res_analyst = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-analyst",
            completed_milestones=[]
        )
    )

    assert res_analyst.target_career_id == "data-analyst"
    assert res_analyst.stages[0].is_completed is False

# 3. Career B Milestone Does Not Appear in Career A Test
def test_career_b_milestone_does_not_appear_in_career_a():
    user_id = f"iso_b_a_user_{uuid.uuid4().hex[:6]}"

    # Complete Stage 2 on Data Analyst
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-analyst",
            completed_milestones=[2]
        )
    )

    # Fetch Data Scientist progress -> Stage 2 MUST be False
    res_scientist = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )

    assert res_scientist.target_career_id == "data-scientist"
    assert res_scientist.stages[1].is_completed is False

# 4. Unchecking Removes Milestone from Persistence Test
def test_unchecking_removes_milestone_from_persistence():
    user_id = f"uncheck_user_{uuid.uuid4().hex[:6]}"

    # Step 1: Complete Stage 1
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )

    # Step 2: Uncheck Stage 1 (send empty list)
    res_uncheck = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )
    assert res_uncheck.stages[0].is_completed is False

    # Step 3: Verify persistent storage has empty list
    prof = user_profile_service.get_profile(user_id)
    assert prof.completed_milestones_by_career.get("data-scientist") == []

# 5. Empty Completed List Clears Previous Completion Test
def test_empty_completed_list_clears_previous_completion():
    user_id = f"clear_user_{uuid.uuid4().hex[:6]}"

    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="software-developer",
            completed_milestones=[1, 2, 3]
        )
    )

    res_cleared = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="software-developer",
            completed_milestones=[]
        )
    )

    for stage in res_cleared.stages:
        assert stage.is_completed is False

# 6. User Isolation Test for Career Progress
def test_user_isolation_career_progress():
    user_a = f"iso_user_a_{uuid.uuid4().hex[:6]}"
    user_b = f"iso_user_b_{uuid.uuid4().hex[:6]}"

    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_a,
            target_career_id="data-scientist",
            completed_milestones=[1]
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

if __name__ == "__main__":
    pytest.main([__file__])
