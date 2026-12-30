from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from app.services.user_profile_service import user_profile_service, UserProfileUpdateInput
from app.services.roadmap_service import roadmap_service, RoadmapRequest, CareerRoadmapResponse, MilestoneStage

class ProgressUpdateInput(BaseModel):
    user_id: Optional[str] = "dev_user_default"
    target_career_id: str
    completed_milestones: List[int] = []
    completed_projects: List[str] = []

class DetailedMilestoneStage(BaseModel):
    stage_number: int
    title: str
    description: str
    target_skills: List[str]
    suggested_projects: List[str]
    is_completed: bool
    is_locked: bool = False
    lock_reason: Optional[str] = None

class InteractiveRoadmapResponse(BaseModel):
    target_career_id: str
    target_career_name: str
    match_category: str
    compatibility_score: float
    confirmed_skills: List[str]
    missing_core_skills: List[str]
    missing_advanced_skills: List[str]
    stages: List[DetailedMilestoneStage]
    readiness_percentage: float
    overall_roadmap_progress: float

class RoadmapProgressService:
    def update_and_get_progress(self, input_data: ProgressUpdateInput) -> InteractiveRoadmapResponse:
        user_id = input_data.user_id or "dev_user_default"
        profile = user_profile_service.get_profile(user_id)

        target_cid = input_data.target_career_id
        raw_submitted_milestones = sorted(list(set(input_data.completed_milestones)))
        updated_projects = list(set(input_data.completed_projects))

        # Generate base roadmap to inspect stages
        req = RoadmapRequest(
            target_career_id=target_cid,
            department=profile.department,
            skills=profile.skills,
            interests=profile.interests
        )
        base_roadmap = roadmap_service.generate_roadmap(req)

        # Enforce sequential stage dependency rules:
        # Stage 1: Always unlocked
        # Stage 2: Unlocked ONLY if Stage 1 is completed
        # Stage 3: Unlocked ONLY if Stage 2 is completed
        valid_completed: List[int] = []

        # Step A: Evaluate Stage 1
        stage1_done = (1 in raw_submitted_milestones)
        if stage1_done:
            valid_completed.append(1)

        # Step B: Evaluate Stage 2
        stage2_done = False
        if stage1_done:
            stage2_done = (2 in raw_submitted_milestones)
            if stage2_done:
                valid_completed.append(2)

        # Step C: Evaluate Stage 3
        stage3_done = False
        if stage1_done and stage2_done:
            stage3_done = (3 in raw_submitted_milestones)
            if stage3_done:
                valid_completed.append(3)

        # Save ONLY valid_completed to persistent user profile map
        milestone_map = dict(profile.completed_milestones_by_career)
        milestone_map[target_cid] = valid_completed

        user_profile_service.update_profile(
            user_id=user_id,
            update_data=UserProfileUpdateInput(
                target_career_id=target_cid,
                completed_milestones=valid_completed,
                completed_milestones_by_career=milestone_map,
                completed_projects=updated_projects
            )
        )

        # Annotate stages with completion and sequential lock status
        detailed_stages = []
        completed_stage_count = 0
        total_stages = len(base_roadmap.stages)

        for stage in base_roadmap.stages:
            num = stage.stage_number
            is_done = num in valid_completed
            is_locked = False
            lock_reason = None

            if num == 1:
                is_locked = False
            elif num == 2:
                if 1 not in valid_completed:
                    is_locked = True
                    lock_reason = "Complete Stage 1 first."
            elif num == 3:
                if 2 not in valid_completed:
                    is_locked = True
                    lock_reason = "Complete Stage 2 first." if 1 in valid_completed else "Complete Stage 1 first."
                elif 1 not in valid_completed:
                    is_locked = True
                    lock_reason = "Complete Stage 1 first."

            if is_done:
                completed_stage_count += 1
            
            detailed_stages.append(
                DetailedMilestoneStage(
                    stage_number=stage.stage_number,
                    title=stage.title,
                    description=stage.description,
                    target_skills=stage.target_skills,
                    suggested_projects=stage.suggested_projects,
                    is_completed=is_done,
                    is_locked=is_locked,
                    lock_reason=lock_reason
                )
            )

        progress_pct = round((completed_stage_count / max(1, total_stages)) * 100, 1)

        return InteractiveRoadmapResponse(
            target_career_id=base_roadmap.target_career_id,
            target_career_name=base_roadmap.target_career_name,
            match_category=base_roadmap.match_category,
            compatibility_score=base_roadmap.compatibility_score,
            confirmed_skills=base_roadmap.confirmed_skills,
            missing_core_skills=base_roadmap.missing_core_skills,
            missing_advanced_skills=base_roadmap.missing_advanced_skills,
            stages=detailed_stages,
            readiness_percentage=base_roadmap.readiness_percentage,
            overall_roadmap_progress=progress_pct
        )

roadmap_progress_service = RoadmapProgressService()
