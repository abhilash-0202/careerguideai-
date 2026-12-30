import re
from typing import Optional, List
from app.services.matching_service import UserProfileInput

# Explicit academic department mapping
ACADEMIC_DEPARTMENTS_MAP = [
    (r'\b(computer science engineering|computer science and engineering|computer science|cse)\b', "Computer Science Engineering"),
    (r'\b(information technology|\bit\b)\b', "Information Technology"),
    (r'\b(electronics and communication engineering|electronics and communication|\bece\b)\b', "Electronics and Communication"),
    (r'\b(electrical and electronics engineering|\beee\b)\b', "Electrical and Electronics Engineering"),
    (r'\b(software engineering)\b', "Software Engineering"),
    (r'\b(mechanical engineering)\b', "Mechanical Engineering"),
    (r'\b(civil engineering)\b', "Civil Engineering"),
    (r'\b(data science engineering|b\.tech in data science)\b', "Data Science"),
    (r'\b(business administration|management)\b', "Management"),
]

KNOWN_SKILLS = [
    "Python", "Java", "C++", "SQL", "HTML", "CSS", "JavaScript", "React", "Node",
    "Machine Learning", "Data Structures", "Git", "Docker", "AWS", "Azure",
    "Figma", "PowerBI", "Tableau", "Pandas", "Scikit-Learn", "PyTorch", "TensorFlow",
    "Linux", "Excel"
]

KNOWN_INTERESTS = [
    "Data Science", "Machine Learning", "Artificial Intelligence", "AI",
    "Data Analytics", "Cybersecurity", "Cloud Computing", "DevOps", "Web Design",
    "UI/UX", "Product Strategy", "Business Analytics", "Software Development"
]

class ProfileParser:
    def parse_profile_from_text(self, text: str) -> Optional[UserProfileInput]:
        """
        Parses department, skills, and interests from text queries or resumes with strict
        section awareness and degree-indicator priority.
        """
        if not text or not text.strip():
            return None

        text_lower = text.lower()

        # 1. Extract Department with strict academic indicator / section priority
        detected_dept = self._extract_department(text)

        # 2. Extract Skills
        detected_skills = []
        for skill in KNOWN_SKILLS:
            # Word boundary search for skills
            pattern = r'\b' + re.escape(skill.lower()) + r'\b'
            if re.search(pattern, text_lower):
                detected_skills.append(skill)

        # 3. Extract Interests
        detected_interests = []
        for interest in KNOWN_INTERESTS:
            pattern = r'\b' + re.escape(interest.lower()) + r'\b'
            if re.search(pattern, text_lower):
                detected_interests.append(interest)

        # Check if prompt expresses a student background or profile trigger
        profile_triggers = [
            "student", "fresher", "graduate", "i know", "my skills", "i'm a", "i am a",
            "interested in", "background in", "skills are", "branch is", "education",
            "b.tech", "bachelor", "resume", "cv", "experience"
        ]

        has_trigger = any(t in text_lower for t in profile_triggers)

        if has_trigger or len(detected_skills) >= 2 or (detected_dept and detected_skills):
            return UserProfileInput(
                department=detected_dept,  # None if unknown, never defaulted to CSE or interest
                skills=detected_skills,
                interests=detected_interests,
                career_goals=detected_interests,  # Keep goals aligned with interest unless explicitly set
                experience_level="Student"
            )

        return None

    def _extract_department(self, text: str) -> Optional[str]:
        text_lower = text.lower()

        # Check if text contains explicit sections (e.g. resume layout)
        education_section = ""
        interests_section = ""

        sections = re.split(r'\n(?=[A-Z\s]{3,}:|\b(education|experience|projects|skills|interests|objective)\b)', text, flags=re.IGNORECASE)
        for sec in sections:
            if not sec:
                continue
            sec_lower = sec.lower()
            if any(h in sec_lower[:30] for h in ["education", "academic", "degree", "qualification", "branch"]):
                education_section += sec + "\n"
            elif any(h in sec_lower[:30] for h in ["interest", "areas of interest", "projects", "hobbies"]):
                interests_section += sec + "\n"

        # Search education section first if present
        search_target = education_section if education_section.strip() else text_lower

        # Scan for explicit degree patterns first
        explicit_branch_match = re.search(
            r'\b(branch|department|major|degree|b\.tech in|bachelor of technology in|b\.e\. in)\s*:\s*([a-z\s]+)',
            search_target,
            re.IGNORECASE
        )
        if explicit_branch_match:
            branch_text = explicit_branch_match.group(2).strip().lower()
            for regex_pat, canonical_name in ACADEMIC_DEPARTMENTS_MAP:
                if re.search(regex_pat, branch_text):
                    return canonical_name

        # Scan search target against academic department map
        for regex_pat, canonical_name in ACADEMIC_DEPARTMENTS_MAP:
            if re.search(regex_pat, search_target):
                return canonical_name

        # If not found in education section, scan entire text excluding interests section
        if education_section.strip():
            remaining_text = text_lower.replace(interests_section.lower(), "")
            for regex_pat, canonical_name in ACADEMIC_DEPARTMENTS_MAP:
                if re.search(regex_pat, remaining_text):
                    return canonical_name

        return None

profile_parser = ProfileParser()
