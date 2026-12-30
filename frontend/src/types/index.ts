export type ViewMode = 
  | 'chat' 
  | 'explore' 
  | 'profile';

export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at?: string;
  updated_at: string;
  message_count: number;
  is_pinned?: boolean;
}

export interface ChatResponse {
  session_id: string;
  user_message: Message;
  assistant_message: Message;
  suggested_actions?: string[];
}

export interface HealthStatus {
  status: string;
  app: string;
  version: string;
}

export interface ExtractedProfile {
  department: string;
  skills: string[];
  interests: string[];
  confirmed: boolean;
}

export interface ResumeUploadResponse {
  success: boolean;
  filename: string;
  file_type: string;
  char_count: number;
  extracted_profile: ExtractedProfile;
  message: string;
}

export interface ConfirmProfileRequest {
  session_id?: string;
  department?: string;
  skills: string[];
  interests: string[];
}

export interface User {
  id: string;
  name: string;
  email: string;
  department: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Career {
  id: string;
  name: string;
  category: string;
  description: string;
  departments: string[];
  core_skills: string[];
  advanced_skills: string[];
  job_roles: string[];
  projects?: string[];
  recommended_projects?: string[];
  certifications?: string[];
  courses?: string[];
  salary_range?: string;
  salary_breakdown?: Record<string, string>;
  market_demand?: string;
  compatibility_score?: number;
  match_category?: string;
  matched_factors?: string[];
  matched_skills?: string[];
  missing_core_skills?: string[];
  explanation?: string;
}

export interface MilestoneStage {
  stage_number: number;
  title: string;
  description: string;
  target_skills: string[];
  suggested_projects: string[];
}

export interface CareerRoadmapResponse {
  target_career_id: string;
  target_career_name: string;
  match_category: string;
  compatibility_score: number;
  confirmed_skills: string[];
  missing_core_skills: string[];
  missing_advanced_skills: string[];
  stages: MilestoneStage[];
  readiness_percentage: number;
}

export interface UserProfile {
  user_id: string;
  department: string;
  skills: string[];
  developing_skills?: string[];
  interests: string[];
  experience_level?: string;
  target_career_id?: string;
  saved_career_ids?: string[];
  completed_milestones?: number[];
  completed_milestones_by_career?: Record<string, number[]>;
  completed_projects?: string[];
  updated_at?: string;
}

export interface ProfileCompletenessResponse {
  user_id: string;
  completeness_percentage: number;
  is_complete: boolean;
  missing_elements: string[];
}

export interface CareerComparisonItem {
  career_id: string;
  career_name: string;
  category: string;
  compatibility_score: number;
  match_category: string;
  matched_skills: string[];
  missing_core_skills: string[];
  missing_advanced_skills: string[];
  unique_core_skills: string[];
  salary_range: string;
  market_demand: string;
}

export interface CareerComparisonResponse {
  compared_careers: CareerComparisonItem[];
  overlapping_core_skills: string[];
  recommendation_summary: string;
}

export interface DetailedMilestoneStage {
  stage_number: number;
  title: string;
  description: string;
  target_skills: string[];
  suggested_projects: string[];
  is_completed: boolean;
  is_locked: boolean;
  lock_reason?: string;
}

export interface InteractiveRoadmapResponse {
  target_career_id: string;
  target_career_name: string;
  match_category: string;
  compatibility_score: number;
  confirmed_skills: string[];
  missing_core_skills: string[];
  missing_advanced_skills: string[];
  stages: DetailedMilestoneStage[];
  readiness_percentage: number;
  overall_roadmap_progress: number;
}
