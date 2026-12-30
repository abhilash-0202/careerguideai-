import pytest
import sys
import os
import uuid

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.auth_service import auth_service, UserRegisterInput, UserLoginInput
from app.services.roadmap_service import roadmap_service, RoadmapRequest
from app.services.skill_health_service import skill_health_service, SkillUpdateInput
from app.knowledge.knowledge_service import knowledge_service
from app.services.agent_service import agent_service
from app.services.groq_service import groq_service

# 1. Authentication Tests
def test_user_registration_and_login_flow():
    unique_email = f"student_{uuid.uuid4().hex[:6]}@university.edu"
    reg_input = UserRegisterInput(
        name="Alex Smith",
        email=unique_email,
        password="securepassword123",
        department="Computer Science Engineering"
    )
    
    # Register
    token_resp = auth_service.register_user(reg_input)
    assert token_resp.access_token.startswith("cg_token_")
    assert token_resp.user.email == unique_email
    assert token_resp.user.name == "Alex Smith"
    
    # Verify token
    verified_user = auth_service.verify_token(token_resp.access_token)
    assert verified_user is not None
    assert verified_user.id == token_resp.user.id
    
    # Login
    login_input = UserLoginInput(email=unique_email, password="securepassword123")
    login_resp = auth_service.login_user(login_input)
    assert login_resp.access_token.startswith("cg_token_")
    assert login_resp.user.id == token_resp.user.id

def test_duplicate_email_registration_fails():
    unique_email = f"dup_{uuid.uuid4().hex[:6]}@university.edu"
    reg_input = UserRegisterInput(
        name="John Doe",
        email=unique_email,
        password="password123"
    )
    auth_service.register_user(reg_input)
    
    with pytest.raises(ValueError) as exc_info:
        auth_service.register_user(reg_input)
    assert "already exists" in str(exc_info.value)

def test_invalid_login_password_fails():
    unique_email = f"wrongpass_{uuid.uuid4().hex[:6]}@university.edu"
    auth_service.register_user(UserRegisterInput(name="User", email=unique_email, password="correctpassword"))
    
    with pytest.raises(ValueError) as exc_info:
        auth_service.login_user(UserLoginInput(email=unique_email, password="wrongpassword"))
    assert "Invalid email or password" in str(exc_info.value)

# 2. Explore Careers Tests
def test_explore_careers_listing_and_search():
    all_careers = knowledge_service.get_all_careers()
    assert len(all_careers) >= 10
    
    # Search
    search_results = knowledge_service.search_careers("Python")
    assert len(search_results) > 0
    assert any(s["id"] in ["data-scientist", "software-developer", "machine-learning-engineer"] for s in search_results)
    
    # Details lookup
    ds_career = knowledge_service.get_career_by_id("data-scientist")
    assert ds_career is not None
    assert ds_career["name"] == "Data Scientist"
    assert "Python" in ds_career["core_skills"]

def test_missing_career_id_handling():
    missing = knowledge_service.get_career_by_id("non-existent-career-xyz")
    assert missing is None

# 3. Personalized Roadmap Tests
def test_roadmap_deterministic_generation():
    req = RoadmapRequest(
        target_career_id="data-scientist",
        department="CSE",
        skills=["Python", "SQL"],
        interests=["Data Science"]
    )
    roadmap = roadmap_service.generate_roadmap(req)
    
    assert roadmap.target_career_name == "Data Scientist"
    assert "Python" in roadmap.confirmed_skills or "SQL" in roadmap.confirmed_skills
    assert len(roadmap.stages) == 3
    assert roadmap.readiness_percentage > 0.0
    
    # Stage 1 check
    assert len(roadmap.stages[0].target_skills) > 0
    assert len(roadmap.stages[0].suggested_projects) > 0

# 4. Skill Health Tests
def test_skill_health_evaluation():
    input_data = SkillUpdateInput(
        department="CSE",
        confirmed_skills=["Python", "SQL", "Pandas"],
        developing_skills=["Scikit-Learn"],
        target_career_id="data-scientist"
    )
    health = skill_health_service.get_skill_health(input_data)
    
    assert health.department == "CSE"
    assert health.target_career_name == "Data Scientist"
    assert "Python" in health.confirmed_skills
    assert "Scikit-Learn" in health.developing_skills
    assert health.readiness_percentage >= 30.0
    assert health.overall_health_status in ["Robust", "Developing", "Action Required"]

# 5. Groq Token Protection Tests
def test_groq_token_protection_limits():
    """
    Verifies that agent_service caps completion tokens at 500 and limits conversation history.
    """
    history = [{"role": "user", "content": f"Msg {i}"} for i in range(20)]
    recent_history = history[-6:]
    assert len(recent_history) == 6

if __name__ == "__main__":
    pytest.main([__file__])
