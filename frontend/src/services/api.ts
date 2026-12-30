import axios from 'axios';
import { 
  HealthStatus, 
  ChatSession, 
  ChatResponse, 
  Message, 
  ResumeUploadResponse, 
  ConfirmProfileRequest,
  AuthResponse,
  User,
  Career,
  CareerRoadmapResponse,
  UserProfile,
  ProfileCompletenessResponse,
  CareerComparisonResponse,
  InteractiveRoadmapResponse
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 60000,
});

// Interceptor to attach auth token
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('careerguide_auth_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Health check
export const checkHealth = async (): Promise<HealthStatus> => {
  const response = await apiClient.get<HealthStatus>('/health');
  return response.data;
};

// Auth API
export const signupUser = async (data: { name: string; email: string; password: string }): Promise<AuthResponse> => {
  const response = await apiClient.post<AuthResponse>('/api/v1/auth/signup', data);
  return response.data;
};

export const loginUser = async (data: { email: string; password: string }): Promise<AuthResponse> => {
  const response = await apiClient.post<AuthResponse>('/api/v1/auth/login', data);
  return response.data;
};

export const fetchCurrentUser = async (): Promise<User> => {
  const response = await apiClient.get<User>('/api/v1/auth/me');
  return response.data;
};

export const updateCurrentUserApi = async (data: { name?: string; email?: string; password?: string }): Promise<User> => {
  const response = await apiClient.put<User>('/api/v1/auth/me', data);
  return response.data;
};

export const logoutUser = async (): Promise<void> => {
  await apiClient.post('/api/v1/auth/logout');
};

// Profile API
export const fetchUserProfileApi = async (): Promise<UserProfile> => {
  const response = await apiClient.get<UserProfile>('/api/v1/profile');
  return response.data;
};

export const updateUserProfileApi = async (data: Partial<UserProfile>): Promise<UserProfile> => {
  const response = await apiClient.put<UserProfile>('/api/v1/profile', data);
  return response.data;
};

export const fetchProfileCompletenessApi = async (): Promise<ProfileCompletenessResponse> => {
  const response = await apiClient.get<ProfileCompletenessResponse>('/api/v1/profile/completeness');
  return response.data;
};

export const fetchSavedCareersApi = async (): Promise<string[]> => {
  const response = await apiClient.get<string[]>('/api/v1/profile/saved-careers');
  return response.data;
};

export const saveCareerApi = async (careerId: string): Promise<UserProfile> => {
  const response = await apiClient.post<UserProfile>(`/api/v1/profile/saved-careers/${careerId}`);
  return response.data;
};

export const unsaveCareerApi = async (careerId: string): Promise<UserProfile> => {
  const response = await apiClient.delete<UserProfile>(`/api/v1/profile/saved-careers/${careerId}`);
  return response.data;
};

// Chat API
export const fetchChatHistory = async (): Promise<ChatSession[]> => {
  try {
    const response = await apiClient.get<ChatSession[]>('/api/v1/chat/history');
    return response.data;
  } catch (error) {
    console.error('Failed to fetch chat history:', error);
    return [];
  }
};

export const fetchSessionMessages = async (sessionId: string): Promise<Message[]> => {
  try {
    const response = await apiClient.get<Message[]>(`/api/v1/chat/sessions/${sessionId}`);
    return response.data;
  } catch (error) {
    console.error(`Failed to fetch messages for session ${sessionId}:`, error);
    return [];
  }
};

export const sendChatMessage = async (sessionId: string | null, message: string): Promise<ChatResponse> => {
  const payload = {
    session_id: sessionId || undefined,
    message: message,
  };
  const response = await apiClient.post<ChatResponse>('/api/v1/chat', payload);
  return response.data;
};

export const deleteSessionApi = async (sessionId: string): Promise<void> => {
  await apiClient.delete(`/api/v1/chat/sessions/${sessionId}`);
};

export const setSessionPinnedApi = async (sessionId: string, pinned: boolean): Promise<ChatSession> => {
  const response = await apiClient.patch<ChatSession>(`/api/v1/chat/sessions/${sessionId}/pin`, null, { params: { pinned } });
  return response.data;
};

export const clearAllChatHistoryApi = async (): Promise<void> => {
  await apiClient.delete('/api/v1/chat/history');
};

// Resume API
export const uploadResume = async (file: File): Promise<ResumeUploadResponse> => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await apiClient.post<ResumeUploadResponse>('/api/v1/resume/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
  return response.data;
};

export const confirmResumeProfile = async (payload: ConfirmProfileRequest): Promise<ChatResponse> => {
  const response = await apiClient.post<ChatResponse>('/api/v1/resume/confirm', payload);
  return response.data;
};

// Careers API
export const fetchCareers = async (category?: string): Promise<Career[]> => {
  const params = category && category !== 'All' ? { category } : {};
  const response = await apiClient.get<Career[]>('/api/v1/careers', { params });
  return response.data;
};

export const fetchCareerRecommendationsApi = async (): Promise<Career[]> => {
  const response = await apiClient.get<Career[]>('/api/v1/careers/recommendations');
  return response.data;
};

export const searchCareersApi = async (q: string): Promise<Career[]> => {
  const response = await apiClient.get<Career[]>('/api/v1/careers/search', { params: { q } });
  return response.data;
};

export const fetchCareerDetails = async (careerId: string): Promise<Career> => {
  const response = await apiClient.get<Career>(`/api/v1/careers/${careerId}`);
  return response.data;
};

export const compareCareersApi = async (data: {
  career_ids: string[];
  department?: string;
  skills?: string[];
  interests?: string[];
}): Promise<CareerComparisonResponse> => {
  const response = await apiClient.post<CareerComparisonResponse>('/api/v1/careers/compare', data);
  return response.data;
};

// Roadmap API
export const generateRoadmapApi = async (data: {
  target_career_id: string;
  department?: string;
  skills: string[];
  interests: string[];
}): Promise<CareerRoadmapResponse> => {
  const response = await apiClient.post<CareerRoadmapResponse>('/api/v1/roadmap/generate', data);
  return response.data;
};

export const updateRoadmapProgressApi = async (data: {
  target_career_id: string;
  completed_milestones: number[];
  completed_projects?: string[];
}): Promise<InteractiveRoadmapResponse> => {
  const response = await apiClient.post<InteractiveRoadmapResponse>('/api/v1/roadmap/progress', data);
  return response.data;
};
