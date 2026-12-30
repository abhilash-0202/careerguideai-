import pytest
import sys
import os

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.auth_service import auth_service, UserRegisterInput, UserLoginInput, UserUpdateInput
from app.services.matching_service import matching_service, UserProfileInput
from app.services.session_service import session_service
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput

# 1. Profile editable fields update
def test_profile_editable_fields_update():
    user_id = "test_user_58_1"
    prof = user_profile_service.update_profile(
        user_id,
        UserProfileUpdateInput(
            department="Information Technology",
            skills=["Python", "SQL", "Machine Learning"],
            interests=["AI", "Data Science"]
        )
    )
    assert prof.department == "Information Technology"
    assert "Python" in prof.skills
    assert "Machine Learning" in prof.skills
    assert "AI" in prof.interests

# 2. Profile data persists after reload
def test_profile_data_persists_after_reload():
    user_id = "test_user_58_1"
    prof = user_profile_service.get_profile(user_id)
    assert prof.department == "Information Technology"
    assert "Python" in prof.skills
    assert "AI" in prof.interests

# 3. Skills persist as single list
def test_skills_persist_as_single_list():
    user_id = "test_user_58_2"
    prof = user_profile_service.update_profile(
        user_id,
        UserProfileUpdateInput(skills=["Java", "C++", "Docker"])
    )
    assert len(prof.skills) == 3
    assert "Java" in prof.skills
    assert "Docker" in prof.skills

# 4. Areas of interest persist
def test_areas_of_interest_persist():
    user_id = "test_user_58_2"
    prof = user_profile_service.update_profile(
        user_id,
        UserProfileUpdateInput(interests=["Cybersecurity", "Cloud Computing"])
    )
    assert "Cybersecurity" in prof.interests
    assert "Cloud Computing" in prof.interests

# 5. Saved career can be added
def test_saved_career_can_be_added():
    user_id = "test_user_58_3"
    prof = user_profile_service.save_career(user_id, "data-scientist")
    assert "data-scientist" in prof.saved_career_ids

# 6. Saved career can be removed
def test_saved_career_can_be_removed():
    user_id = "test_user_58_3"
    prof = user_profile_service.unsave_career(user_id, "data-scientist")
    assert "data-scientist" not in prof.saved_career_ids

# 7. Saved careers are isolated between users
def test_saved_careers_user_isolation():
    user_a = "user_a_58"
    user_b = "user_b_58"
    
    user_profile_service.save_career(user_a, "data-scientist")
    
    prof_a = user_profile_service.get_profile(user_a)
    prof_b = user_profile_service.get_profile(user_b)

    assert "data-scientist" in prof_a.saved_career_ids
    assert "data-scientist" not in prof_b.saved_career_ids

# 8. Saved career state survives reload
def test_saved_career_survives_reload():
    user_id = "test_user_58_4"
    user_profile_service.save_career(user_id, "ai-engineer")
    
    loaded = user_profile_service.get_profile(user_id)
    assert "ai-engineer" in loaded.saved_career_ids

# 9. Explore Careers saved state retrieval
def test_explore_careers_saved_state_retrieval():
    user_id = "test_user_58_4"
    saved = user_profile_service.get_profile(user_id).saved_career_ids
    assert "ai-engineer" in saved

# 10. Clear chat removes session history
def test_clear_chat_removes_session_history():
    sess = session_service.create_session("Temporary Test Session")
    session_service.add_message(sess.id, "user", "Hello career guide!")
    assert session_service.get_session(sess.id) is not None
    
    success = session_service.delete_session(sess.id)
    assert success is True
    assert session_service.get_session(sess.id) is None

# 11. Clear chat does not affect profile
def test_clear_chat_does_not_affect_profile():
    user_id = "test_user_58_1"
    sess = session_service.create_session("Dummy Session")
    session_service.delete_session(sess.id)
    
    prof = user_profile_service.get_profile(user_id)
    assert prof.department == "Information Technology"
    assert "Python" in prof.skills

# 12. Clear chat does not affect saved careers
def test_clear_chat_does_not_affect_saved_careers():
    user_id = "test_user_58_4"
    sess = session_service.create_session("Dummy Session 2")
    session_service.delete_session(sess.id)
    
    prof = user_profile_service.get_profile(user_id)
    assert "ai-engineer" in prof.saved_career_ids

# 13. Clear chat does not affect roadmap
def test_clear_chat_does_not_affect_roadmap():
    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(target_career_id="web-developer", completed_milestones=[1])
    )
    sess = session_service.create_session("Dummy Session 3")
    session_service.delete_session(sess.id)
    
    res_after = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(target_career_id="web-developer", completed_milestones=[1])
    )
    assert res_after.stages[0].is_completed is True

# 14. Existing career matching still works cleanly
def test_existing_career_matching_still_works():
    eval_res = matching_service.evaluate_profile_matches(
        UserProfileInput(
            department="CSE",
            skills=["Python", "SQL"],
            interests=["Data Science"],
            career_goals=[]
        )
    )
    assert len(eval_res) > 0
    top = eval_res[0]
    assert top.career_name in ["Data Scientist", "Data Analyst"]

# 15. Existing roadmap stage gating intact
def test_existing_roadmap_stage_gating_intact():
    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(target_career_id="ui-ux-designer", completed_milestones=[])
    )
    assert res.stages[0].is_locked is False
    assert res.stages[1].is_locked is True

# 16. Auth updates & user update functionality
def test_auth_updates_and_user_update():
    import uuid
    unique_email = f"b58user_{uuid.uuid4().hex[:6]}@example.com"
    auth_res = auth_service.register_user(
        UserRegisterInput(
            name="Batch58 User",
            email=unique_email,
            password="password123"
        )
    )
    u_id = auth_res.user.id
    updated = auth_service.update_user(u_id, UserUpdateInput(name="Updated Batch58 Name"))
    assert updated.name == "Updated Batch58 Name"

if __name__ == "__main__":
    pytest.main([__file__])
