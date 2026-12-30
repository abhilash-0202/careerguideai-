from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.matching_service import matching_service, UserProfileInput
from app.knowledge.knowledge_service import knowledge_service
from app.services.skill_normalizer import skill_normalizer

SKILL_PROJECT_TEMPLATES: Dict[str, str] = {
    "statistics_probability": "Statistical Analysis Project: Analyze a real dataset, calculate descriptive statistics, perform hypothesis testing, and interpret statistical results.",
    "pandas": "Data Analysis Pipeline: Load and clean a real dataset, perform Pandas transformations, generate analytical summaries, and export clean data.",
    "scikit_learn": "Machine Learning Prediction Project: Prepare a dataset, train baseline classification/regression models, evaluate metrics, and tune hyperparameters.",
    "matplotlib_seaborn": "Data Visualization Project: Explore a dataset, build publication-ready chart visualizations, analyze distributions, and present key insights.",
    "python": "Python Utility Application: Build a modular Python script/CLI application incorporating data structures, logging, and robust error handling.",
    "sql": "Relational Database Modeling & Analytics: Design a normalized SQL database schema, write complex queries with aggregations/joins, and build reporting views.",
    "pytorch": "Deep Neural Network Project: Implement and train a PyTorch neural network model for image classification or sequence prediction.",
    "tensorflow": "Deep Learning Pipeline: Construct a TensorFlow/Keras deep learning pipeline with custom callbacks and model saving.",
    "docker": "Containerized Application Deployment: Write Dockerfiles, configure Docker Compose, and containerize a multi-service web application.",
    "aws": "Cloud Infrastructure Provisioning: Architect and deploy cloud application services, S3 buckets, and IAM security policies on AWS.",
    "fastapi": "Production REST API Service: Implement OpenAPI endpoints with Pydantic request validation, async routing, and CORS middleware.",
    "java": "Enterprise Java Application: Build a structured Java backend application incorporating design patterns, interfaces, and unit tests.",
    "dsa": "Algorithmic Efficiency Portfolio: Implement custom data structures (trees, graphs, hash maps) and optimize algorithmic time complexities.",
    "git": "Version Control & Branching Workflow: Manage team git repositories, implement feature branching strategies, and automate pull request checks.",
    "oop": "Object-Oriented Refactoring: Design clean domain models, enforce SOLID principles, and implement modular software abstractions.",
    "excel": "Business KPI Financial Model: Build dynamic Excel workbooks with XLOOKUP, Pivot Tables, data validation, and scenario analysis.",
    "powerbi": "Interactive BI Report Dashboard: Connect data sources, model relationships, and build executive analytics dashboards in PowerBI.",
    "tableau": "Interactive Analytics Storyboard: Create Tableau dashboards with calculated fields, dynamic filters, and visual storyboards.",
    "data_cleaning": "ETL & Data Preprocessing Pipeline: Detect and handle missing values, smooth outliers, normalize text fields, and scale raw features.",
    "figma": "Interactive UI/UX Design System: Create wireframes, responsive component libraries, and clickable interactive prototypes in Figma.",
}

class RoadmapRequest(BaseModel):
    target_career_id: str
    department: Optional[str] = None
    skills: List[str] = []
    interests: List[str] = []

class MilestoneStage(BaseModel):
    stage_number: int
    title: str
    description: str
    target_skills: List[str]
    suggested_projects: List[str]

class CareerRoadmapResponse(BaseModel):
    target_career_id: str
    target_career_name: str
    match_category: str
    compatibility_score: float
    confirmed_skills: List[str]
    missing_core_skills: List[str]
    missing_advanced_skills: List[str]
    stages: List[MilestoneStage]
    readiness_percentage: float

class RoadmapService:
    def _generate_skill_project(self, skill_display_name: str) -> str:
        cid, display = skill_normalizer.normalize_skill(skill_display_name)
        if cid in SKILL_PROJECT_TEMPLATES:
            return SKILL_PROJECT_TEMPLATES[cid]
        return f"{display} Practical Project: Build a hands-on project demonstrating proficiency in {display} concepts and tools."

    def generate_roadmap(self, req: RoadmapRequest) -> CareerRoadmapResponse:
        career = knowledge_service.get_career_by_id(req.target_career_id)
        if not career:
            raise ValueError(f"Career with ID '{req.target_career_id}' not found.")

        profile_input = UserProfileInput(
            department=req.department,
            skills=req.skills,
            interests=req.interests,
            career_goals=[career["name"]]
        )

        matches = matching_service.evaluate_profile_matches(profile_input, top_n=10)
        matched_result = next((m for m in matches if m.career_id == req.target_career_id), None)

        if matched_result:
            match_category = matched_result.match_category
            compatibility_score = matched_result.compatibility_score
            confirmed_skills = matched_result.matched_skills
            missing_core = matched_result.missing_core_skills
            missing_adv = matched_result.missing_advanced_skills
        else:
            match_category = "Potential path"
            compatibility_score = 0.40
            confirmed_skills = skill_normalizer.normalize_skill_list(req.skills)
            missing_core = [s for s in career.get("core_skills", []) if s not in confirmed_skills]
            missing_adv = career.get("advanced_skills", [])

        # Calculate readiness percentage
        total_core = max(1, len(career.get("core_skills", [])))
        readiness = round((len(confirmed_skills) / total_core) * 100, 1)

        # Stage 1: Foundational Core Skills (first 2 missing core skills)
        stage1_skills = missing_core[:2] if missing_core else ["Advanced Optimization", "Architecture Design"]
        stage1_projects = [self._generate_skill_project(s) for s in stage1_skills]
        stage1 = MilestoneStage(
            stage_number=1,
            title="Stage 1: Core Fundamentals & Prerequisites",
            description=f"Build strong proficiency in foundational core skills required for {career['name']}.",
            target_skills=stage1_skills,
            suggested_projects=stage1_projects
        )

        # Stage 2: Applied Competencies & Frameworks (remaining core skills)
        stage2_skills = missing_core[2:] if len(missing_core) > 2 else (missing_adv[:2] if missing_adv else ["Framework Integration"])
        stage2_projects = [self._generate_skill_project(s) for s in stage2_skills]
        # Append grounded career project if available
        if career.get("recommended_projects"):
            stage2_projects.append(career["recommended_projects"][0])
        stage2 = MilestoneStage(
            stage_number=2,
            title="Stage 2: Applied Frameworks & Competency",
            description=f"Apply {', '.join(stage2_skills) if stage2_skills else 'production tools'} to solve real-world problems.",
            target_skills=stage2_skills,
            suggested_projects=stage2_projects[:3]
        )

        # Stage 3: Advanced Specialization & Deployment
        stage3_skills = missing_adv[2:] if len(missing_adv) > 2 else (career.get("advanced_skills", [])[:3])
        stage3_projects = [self._generate_skill_project(s) for s in stage3_skills[:2]]
        if len(career.get("recommended_projects", [])) > 1:
            stage3_projects.extend(career["recommended_projects"][1:])
        stage3 = MilestoneStage(
            stage_number=3,
            title="Stage 3: Advanced Specialization & Industry Portfolio",
            description=f"Master advanced specialization, production deployment, and complete portfolio projects.",
            target_skills=stage3_skills,
            suggested_projects=stage3_projects[:3]
        )

        return CareerRoadmapResponse(
            target_career_id=career["id"],
            target_career_name=career["name"],
            match_category=match_category,
            compatibility_score=compatibility_score,
            confirmed_skills=confirmed_skills,
            missing_core_skills=missing_core,
            missing_advanced_skills=missing_adv,
            stages=[stage1, stage2, stage3],
            readiness_percentage=min(100.0, readiness)
        )

roadmap_service = RoadmapService()
