import pytest
import sys
import os
import uuid
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.main import app
from app.knowledge.knowledge_service import knowledge_service

from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.skill_health_service import skill_health_service, SkillUpdateInput
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput

client = TestClient(app)

# 1. Career Details Retrieval & 404 Handling Tests
def test_career_details_retrieval():
    response = client.get("/api/v1/careers/data-scientist")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "data-scientist"
    assert data["name"] == "Data Scientist"
    assert "core_skills" in data
    assert "projects" in data or "recommended_projects" in data

def test_career_details_invalid_404():
    response = client.get("/api/v1/careers/non-existent-career-xyz")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()

# 2. Skill State Transitions & Persistence Tests
def test_skill_state_transitions_and_persistence():
    user_id = f"skill_user_{uuid.uuid4().hex[:6]}"
    
    # Initial state: Python confirmed, Pandas developing
    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(
            skills=["Python"],
            developing_skills=["Pandas"],
            target_career_id="data-scientist"
        )
    )

    # 1. Confirmed -> Developing
    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(
            skills=[],
            developing_skills=["Python", "Pandas"]
        )
    )
    prof_1 = user_profile_service.get_profile(user_id)
    assert "Python" not in prof_1.skills
    assert "Python" in prof_1.developing_skills

    # 2. Developing -> Missing (remove from both)
    user_profile_service.update_profile(
        user_id=user_id,
        update_data=UserProfileUpdateInput(
            skills=[],
            developing_skills=[]
        )
    )
    prof_2 = user_profile_service.get_profile(user_id)
    assert "Python" not in prof_2.skills
    assert "Python" not in prof_2.developing_skills

# 3. Missing Core Skills Mutual Exclusion Tests
def test_missing_core_skills_definition():
    # User has Python confirmed, Pandas developing for Data Scientist
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=["Python", "SQL"],
            developing_skills=["Pandas"],
            target_career_id="data-scientist"
        )
    )

    # Python and SQL must be in confirmed
    assert "Python" in res.confirmed_skills
    assert "SQL" in res.confirmed_skills

    # Pandas must be in developing
    assert "Pandas" in res.developing_skills

    # Python, SQL, and Pandas MUST NOT appear in missing_core_skills
    assert "Python" not in res.missing_core_skills
    assert "SQL" not in res.missing_core_skills
    assert "Pandas" not in res.missing_core_skills

# 4. Roadmap Milestone Completion & Uncompletion (Reversibility) Tests
def test_roadmap_milestone_completion_and_uncompletion():
    user_id = f"road_user_{uuid.uuid4().hex[:6]}"
    
    # Mark stage 1 completed
    r1 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )
    assert r1.stages[0].is_completed is True

    # Uncheck stage 1 (send empty list)
    r2 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[]
        )
    )
    assert r2.stages[0].is_completed is False

# 5. Roadmap Completion Does Not Confirm Skill Test
def test_roadmap_completion_does_not_confirm_skills():
    user_id = f"road_skill_user_{uuid.uuid4().hex[:6]}"
    
    # Complete stage 1
    roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            user_id=user_id,
            target_career_id="data-scientist",
            completed_milestones=[1]
        )
    )
    
    prof = user_profile_service.get_profile(user_id)
    # Target skills in stage 1 must NOT be automatically added to confirmed skills
    assert "PyTorch" not in prof.skills

# 6. Compare Careers Validation Test
def test_compare_careers_validation_fewer_than_2():
    response = client.post("/api/v1/careers/compare", json={
        "career_ids": ["data-scientist"]
    })
    assert response.status_code == 400
    assert "at least 2 career ids" in response.json()["detail"].lower()

# 7. Resume Confirmation Deterministic Match Test
def test_resume_confirmation_deterministic():
    response = client.post("/api/v1/resume/confirm", json={
        "department": "CSE",
        "skills": ["Python", "SQL"],
        "interests": ["Data Science"],
        "career_goals": ["Data Scientist"]
    })
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert "assistant_message" in data
    assistant_content = data["assistant_message"]["content"]
    assert "Data Scientist" in assistant_content
    assert "Confirmed Profile from Resume" in data["user_message"]["content"]

if __name__ == "__main__":
    pytest.main([__file__])


def test_general_career_question_does_not_force_profile_recommendation():
    from pathlib import Path
    source = Path(__file__).parents[1] / "app" / "routes" / "chat.py"
    text = source.read_text(encoding="utf-8")
    assert '"career options"' not in text.split("is_recommendation_request =", 1)[1].split("if is_recommendation_request:", 1)[0]
    assert '"based on my profile"' in text
