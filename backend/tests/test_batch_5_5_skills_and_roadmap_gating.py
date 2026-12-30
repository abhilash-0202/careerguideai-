import pytest
import sys
import os
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.skill_health_service import skill_health_service, SkillUpdateInput
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput
from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput

# 1. Missing Core Gaps has no hardcoded maximum
def test_missing_core_gaps_no_hardcoded_maximum():
    # User with empty confirmed and developing skills for Data Scientist (has 6 core skills)
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=[],
            developing_skills=[],
            target_career_id="data-scientist"
        )
    )
    # Data Scientist core skills count = 6
    assert len(res.missing_core_skills) == 6
    assert "Python" in res.missing_core_skills
    assert "SQL" in res.missing_core_skills
    assert "Pandas" in res.missing_core_skills
    assert "Scikit-Learn" in res.missing_core_skills
    assert "Statistics & Probability" in res.missing_core_skills
    assert "Matplotlib/Seaborn" in res.missing_core_skills

# 2. Core skill demoted Developing -> Missing appears in Missing Core
def test_core_skill_developing_to_missing_appears_in_missing_core():
    # Pandas is a core skill for Data Scientist
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=["Python", "SQL"],
            developing_skills=[], # Pandas removed from developing
            missing_skills=["Pandas"],
            target_career_id="data-scientist"
        )
    )
    assert "Pandas" in res.missing_core_skills
    assert "Pandas" not in res.other_missing_skills

# 3. Non-core missing skill is separated from Missing Core
def test_non_core_missing_skill_separated_from_missing_core():
    # Docker is NOT a core skill for Data Scientist
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=["Python", "SQL"],
            developing_skills=["Pandas"],
            missing_skills=["Docker"],
            target_career_id="data-scientist"
        )
    )
    assert "Docker" not in res.missing_core_skills
    assert "Docker" in res.other_missing_skills

# 4. Skill categories are 100% mutually exclusive
def test_skill_categories_mutually_exclusive():
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=["Python"],
            developing_skills=["Pandas"],
            missing_skills=["Docker"],
            target_career_id="data-scientist"
        )
    )

    set_conf = set(res.confirmed_skills)
    set_dev = set(res.developing_skills)
    set_miss_core = set(res.missing_core_skills)
    set_other_miss = set(res.other_missing_skills)

    assert set_conf.isdisjoint(set_dev)
    assert set_conf.isdisjoint(set_miss_core)
    assert set_conf.isdisjoint(set_other_miss)

    assert set_dev.isdisjoint(set_miss_core)
    assert set_dev.isdisjoint(set_other_miss)

    assert set_miss_core.isdisjoint(set_other_miss)

# 5. Stage 2 cannot be completed before Stage 1
def test_stage2_cannot_be_completed_before_stage1():
    user_id = f"gate_user_{uuid.uuid4().hex[:6]}"

    # Submit [2] without 1
    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[2]
        )
    )

    stage1 = res.stages[0]
    stage2 = res.stages[1]

    assert stage1.is_completed is False
    assert stage1.is_locked is False

    assert stage2.is_completed is False
    assert stage2.is_locked is True
    assert stage2.lock_reason == "Complete Stage 1 first."

# 6. Stage 3 cannot be completed before Stage 2
def test_stage3_cannot_be_completed_before_stage2():
    user_id = f"gate3_user_{uuid.uuid4().hex[:6]}"

    # Submit [1, 3] without 2
    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 3]
        )
    )

    stage1 = res.stages[0]
    stage2 = res.stages[1]
    stage3 = res.stages[2]

    assert stage1.is_completed is True
    assert stage2.is_completed is False
    assert stage2.is_locked is False

    assert stage3.is_completed is False
    assert stage3.is_locked is True
    assert stage3.lock_reason == "Complete Stage 2 first."

# 7. Completing Stage 1 unlocks Stage 2
def test_completing_stage1_unlocks_stage2():
    user_id = f"unlock2_user_{uuid.uuid4().hex[:6]}"

    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )

    assert res.stages[0].is_completed is True
    assert res.stages[1].is_locked is False

# 8. Completing Stage 2 unlocks Stage 3
def test_completing_stage2_unlocks_stage3():
    user_id = f"unlock3_user_{uuid.uuid4().hex[:6]}"

    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2]
        )
    )

    assert res.stages[0].is_completed is True
    assert res.stages[1].is_completed is True
    assert res.stages[2].is_locked is False

# 9. Unchecking Stage 1 invalidates dependent later stages
def test_unchecking_stage1_invalidates_dependent_later_stages():
    user_id = f"inval_user_{uuid.uuid4().hex[:6]}"

    # Step 1: Complete 1, 2, 3
    r1 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2, 3]
        )
    )
    assert r1.stages[0].is_completed is True
    assert r1.stages[1].is_completed is True
    assert r1.stages[2].is_completed is True

    # Step 2: Uncheck Stage 1 (submit [])
    r2 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )

    assert r2.stages[0].is_completed is False
    assert r2.stages[1].is_completed is False
    assert r2.stages[1].is_locked is True

    assert r2.stages[2].is_completed is False
    assert r2.stages[2].is_locked is True

    # Step 3: Verify backend persistence holds []
    prof = user_profile_service.get_profile(user_id)
    assert prof.completed_milestones_by_career.get("data-scientist") == []

# 10. Roadmap dependency state persists after reload
def test_roadmap_dependency_state_persists_after_reload():
    user_id = f"reload_gate_{uuid.uuid4().hex[:6]}"

    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2]
        )
    )

    prof = user_profile_service.get_profile(user_id)
    assert prof.completed_milestones_by_career.get("data-scientist") == [1, 2]

# 11. Career-specific roadmap isolation remains intact
def test_career_specific_roadmap_gating_isolation():
    user_id = f"iso_gate_{uuid.uuid4().hex[:6]}"

    # Data Scientist completes 1, 2
    res_sci = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2]
        )
    )
    assert res_sci.stages[1].is_completed is True

    # Data Analyst remains incomplete and stage 2 locked
    res_ana = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-analyst",
            completed_milestones=[]
        )
    )
    assert res_ana.stages[0].is_completed is False
    assert res_ana.stages[1].is_locked is True

# 12. Roadmap changes do not modify skill confirmation
def test_roadmap_changes_do_not_modify_skill_confirmation():
    user_id = f"no_skill_change_{uuid.uuid4().hex[:6]}"

    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(
            skills=["Python"],
            developing_skills=["Pandas"]
        )
    )

    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1, 2, 3]
        )
    )

    prof = user_profile_service.get_profile(user_id)
    assert prof.skills == ["Python"]
    assert prof.developing_skills == ["Pandas"]

if __name__ == "__main__":
    pytest.main([__file__])
