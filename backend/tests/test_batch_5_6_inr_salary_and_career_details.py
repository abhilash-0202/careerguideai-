import pytest
import sys
import os

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.knowledge.knowledge_service import knowledge_service
from app.services.comparison_service import career_comparison_service, CareerComparisonInput
from app.services.roadmap_progress_service import roadmap_progress_service, ProgressUpdateInput
from app.services.skill_health_service import skill_health_service, SkillUpdateInput

# 1. career_kb.json records contain valid INR salary ranges
def test_career_kb_records_contain_inr_salary_ranges():
    careers = knowledge_service.get_all_careers()
    assert len(careers) >= 10

    for c in careers:
        salary = c.get("salary_range", "")
        assert salary.startswith("₹"), f"Career '{c['id']}' salary '{salary}' must start with ₹"
        assert "$" not in salary, f"Career '{c['id']}' salary must not contain $"
        assert "USD" not in salary, f"Career '{c['id']}' salary must not contain USD"

# 2. Career Details API returns structured INR salary info
def test_career_details_api_returns_inr_salary():
    career = knowledge_service.get_career_by_id("data-scientist")
    assert career is not None
    assert career["salary_range"].startswith("₹")
    assert "salary_breakdown" in career
    assert "Fresher (0-1 yrs)" in career["salary_breakdown"]
    assert career["salary_breakdown"]["Fresher (0-1 yrs)"].startswith("₹")

# 3. Compare Careers returns INR salary ranges (₹)
def test_compare_careers_returns_inr_salaries():
    res = career_comparison_service.compare_careers(
        CareerComparisonInput(
            career_ids=["data-scientist", "software-developer"]
        )
    )
    assert len(res.compared_careers) == 2
    for item in res.compared_careers:
        assert item.salary_range.startswith("₹")
        assert "$" not in item.salary_range

# 4. Existing Career Details data remains available & intact
def test_existing_career_details_data_integrity():
    for cid in ["software-developer", "data-analyst", "data-scientist", "machine-learning-engineer"]:
        career = knowledge_service.get_career_by_id(cid)
        assert career is not None
        assert len(career.get("core_skills", [])) > 0
        assert len(career.get("advanced_skills", [])) > 0
        assert len(career.get("job_roles", [])) > 0
        assert len(career.get("projects", [])) > 0
        assert len(career.get("certifications", [])) > 0

# 5. Generate Roadmap preserves selected career ID
def test_generate_roadmap_preserves_selected_career():
    res = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            target_career_id="ai-engineer",
            completed_milestones=[1]
        )
    )
    assert res.target_career_id == "ai-engineer"

# 6. Existing roadmap career isolation remains intact
def test_existing_roadmap_career_isolation_remains_intact():
    res1 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            target_career_id="cybersecurity-analyst",
            completed_milestones=[1]
        )
    )
    assert res1.stages[0].is_completed is True

    res2 = roadmap_progress_service.update_and_get_progress(
        ProgressUpdateInput(
            target_career_id="cloud-engineer",
            completed_milestones=[]
        )
    )
    assert res2.stages[0].is_completed is False

# 7. Existing Skill Health behavior remains intact
def test_skill_health_behavior_remains_intact():
    res = skill_health_service.get_skill_health(
        SkillUpdateInput(
            confirmed_skills=["Python"],
            developing_skills=["SQL"],
            missing_skills=["Docker"],
            target_career_id="devops-engineer"
        )
    )
    assert res.target_career_name == "DevOps Engineer"

if __name__ == "__main__":
    pytest.main([__file__])
