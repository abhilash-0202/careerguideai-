import pytest
import sys
import os
import io
from docx import Document

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.tools.agent_tools import execute_agent_tool
from app.services.resume_service import resume_service
from app.services.matching_service import matching_service, UserProfileInput
from app.services.profile_parser import profile_parser

# 1. Agent Tool Execution Tests
def test_career_match_tool_returns_unchanged_scores():
    tool_args = {
        "department": "CSE",
        "skills": ["Python", "SQL"],
        "interests": ["Data Science"]
    }
    result = execute_agent_tool("career_match", tool_args)
    assert result["success"] is True
    assert result["tool"] == "career_match"
    assert len(result["matches"]) > 0
    
    top = result["matches"][0]
    assert "match_category" in top
    assert top["match_category"] in ["Strong match", "Good match", "Potential path"]
    assert "missing_core_skills" in top
    assert result["least_additional_skills_career"] is not None

def test_skill_gap_analysis_tool():
    tool_args = {
        "skills": ["Python", "SQL"],
        "career_id": "data-scientist"
    }
    result = execute_agent_tool("skill_gap_analysis", tool_args)
    assert result["success"] is True
    assert result["career_name"] == "Data Scientist"
    assert "Python" in result["existing_skills"]
    assert any(s in result["missing_core_skills"] for s in ["Statistics & Probability", "Scikit-Learn", "Pandas"])

def test_career_search_tool():
    tool_args = {"query": "What skills do I need for Machine Learning Engineer?", "top_k": 3}
    result = execute_agent_tool("career_search", tool_args)
    assert result["success"] is True
    assert len(result["retrieved_documents"]) > 0

# 2. Resume Extraction & Field Separation Tests
def test_resume_department_extraction_priority():
    """
    Proves that 'Computer Science Engineering' with 'Data Science, Machine Learning'
    extracts Department = Computer Science Engineering, NOT Data Science.
    """
    resume_text = (
        "Education:\n"
        "Bachelor of Technology in Computer Science Engineering\n\n"
        "Skills:\n"
        "Python, SQL, Pandas\n\n"
        "Areas of Interest:\n"
        "Data Science, Machine Learning"
    )
    extracted = resume_service.extract_profile_from_resume_text(resume_text)
    
    assert extracted["department"] == "Computer Science Engineering", f"Expected CSE, got '{extracted['department']}'"
    assert "Data Science" not in extracted["department"]
    assert "Python" in extracted["skills"]
    assert "SQL" in extracted["skills"]
    assert "Pandas" in extracted["skills"]
    assert "Data Science" in extracted["interests"]
    assert "Machine Learning" in extracted["interests"]

def test_profile_field_separation():
    """
    Verifies separate fields (department, skills, interests) and ensures Data Science interest
    is never converted into Data Science department.
    """
    text = "I am a CSE student skilled in Python and SQL, interested in Data Science."
    parsed = profile_parser.parse_profile_from_text(text)
    
    assert parsed is not None
    assert parsed.department in ["Computer Science Engineering", "CSE"]
    assert "Python" in parsed.skills
    assert "SQL" in parsed.skills
    assert "Data Science" in parsed.interests
    assert parsed.department != "Data Science"

def test_verification_test_resume_profile():
    """
    Verifies extracted profile for test resume containing:
    Computer Science Engineering, Python, SQL, Pandas, Data Science, Machine Learning
    """
    resume_text = (
        "Degree: Computer Science Engineering\n"
        "Technical Skills: Python, SQL, Pandas, Machine Learning\n"
        "Interests: Data Science, Machine Learning"
    )
    extracted = resume_service.extract_profile_from_resume_text(resume_text)
    
    assert extracted["department"] == "Computer Science Engineering"
    assert set(extracted["skills"]) == {"Python", "SQL", "Pandas", "Machine Learning"}
    assert set(extracted["interests"]) == {"Data Science", "Machine Learning"}
    assert "PyTorch" not in extracted["skills"]
    assert "TensorFlow" not in extracted["skills"]

def test_correct_profile_terminology_formatting():
    """
    Verifies that match evaluation summary uses precise profile terminology
    ('Academic Background=Computer Science Engineering', 'Interests=Data Science')
    and never says 'your Data Science background'.
    """
    profile = UserProfileInput(
        department="Computer Science Engineering",
        skills=["Python", "SQL", "Pandas"],
        interests=["Data Science"]
    )
    full_eval = matching_service.evaluate_profile_full(profile, top_n=3)
    summary = full_eval.match_summary_text
    
    assert "Academic Background=Computer Science Engineering" in summary
    assert "Interests=Data Science" in summary
    assert "Data Science background" not in summary

def test_invalid_and_empty_file_handling():
    with pytest.raises(ValueError) as exc_info:
        resume_service.extract_text_from_file(b"invalid content", "image.png")
    assert "Unsupported file type" in str(exc_info.value)

    with pytest.raises(ValueError) as exc_info:
        resume_service.extract_text_from_file(b"", "empty.pdf")
    assert "uploaded file is empty" in str(exc_info.value)

if __name__ == "__main__":
    pytest.main([__file__])
