import React, { useState, useEffect } from 'react';
import { Sidebar } from './Sidebar';
import { ConversationHeader } from '../chat/ConversationHeader';
import { MessageList } from '../chat/MessageList';
import { EmptyState } from '../chat/EmptyState';
import { ChatComposer } from '../chat/ChatComposer';
import { ProfileConfirmationCard } from '../chat/ProfileConfirmationCard';
import { ExploreCareersView } from '../views/ExploreCareersView';
import { CareerDetailsView } from '../views/CareerDetailsView';
import { ProfileView } from '../views/ProfileView';
import { ViewMode, Message, ChatSession, HealthStatus, ExtractedProfile, User } from '../../types';
import { 
  checkHealth, 
  fetchChatHistory, 
  fetchSessionMessages, 
  sendChatMessage, 
  uploadResume, 
  confirmResumeProfile,
  deleteSessionApi,
  clearAllChatHistoryApi,
  setSessionPinnedApi,
  fetchUserProfileApi
} from '../../services/api';
import { Trash2 } from 'lucide-react';

interface AppShellProps {
  currentUser: User | null;
  onLogout: () => void;
  startAtProfile?: boolean;
}

export const AppShell: React.FC<AppShellProps> = ({ currentUser, onLogout, startAtProfile = false }) => {
  // New accounts start on Profile once. Existing accounts go directly to Chat.
  // Profile completion is optional; resume upload can populate the profile later.
  const [currentView, setCurrentView] = useState<ViewMode>(startAtProfile ? 'profile' : 'chat');
  const [selectedCareerId, setSelectedCareerId] = useState<string | null>(null);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [isMobileOpen, setIsMobileOpen] = useState(false);

  // Health and Chat state
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [isLoadingHealth, setIsLoadingHealth] = useState(true);
  const [chatHistory, setChatHistory] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

  // Clear Chat modal state
  const [showClearConfirmModal, setShowClearConfirmModal] = useState(false);
  const [clearMode, setClearMode] = useState<'session' | 'all'>('session');

  // Chat conversation state
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoadingMessage, setIsLoadingMessage] = useState(false);

  // Resume Upload & Extraction State
  const [extractedProfileData, setExtractedProfileData] = useState<{
    filename: string;
    profile: ExtractedProfile;
  } | null>(null);
  const [isUploadingResume, setIsUploadingResume] = useState(false);

  // Check health endpoint on initial mount & load chat history
  useEffect(() => {
    const initBackendCheck = async () => {
      setIsLoadingHealth(true);
      try {
        const data = await checkHealth();
        setHealth(data);
      } catch {
        setHealth(null);
      } finally {
        setIsLoadingHealth(false);
      }
    };

    const loadHistory = async () => {
      const history = await fetchChatHistory();
      setChatHistory(history);
    };

    setCurrentView(startAtProfile ? 'profile' : 'chat');
    // Consume the one-time new-account redirect. A refresh or later login
    // should behave like an existing account and open Chat directly.
    if (startAtProfile) localStorage.setItem('careerguide_new_user', 'false');

    initBackendCheck();
    loadHistory();
  }, []);

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setExtractedProfileData(null);
    setCurrentView('chat');
  };

  const handleSendMessage = async (content: string) => {
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setIsLoadingMessage(true);

    try {
      const response = await sendChatMessage(activeSessionId, content);
      setActiveSessionId(response.session_id);
      
      setMessages((prev) => {
        const filtered = prev.filter((m) => m.id !== userMsg.id);
        return [...filtered, response.user_message, response.assistant_message];
      });

      const updatedHistory = await fetchChatHistory();
      setChatHistory(updatedHistory);
    } catch (err: any) {
      console.error('Failed to send chat message:', err);
      let errorDetail =
        err?.response?.data?.detail ||
        err?.message ||
        'Error connecting to CareerGuide backend service.';

      if (errorDetail === 'Network Error' || errorDetail.toLowerCase().includes('network error')) {
        errorDetail = 'Unable to reach the backend server at `http://localhost:8000`. Please make sure your backend is running in terminal:\n\n```bash\ncd backend\nuvicorn app.main:app --reload --port 8000\n```';
      }

      const botErrorMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: `⚠️ **Service Notice**: ${errorDetail}`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, botErrorMsg]);
    } finally {
      setIsLoadingMessage(false);
    }
  };

  const handleSelectSession = async (id: string) => {
    setActiveSessionId(id);
    setCurrentView('chat');
    setIsLoadingMessage(true);
    setExtractedProfileData(null);
    try {
      const fetchedMsgs = await fetchSessionMessages(id);
      setMessages(fetchedMsgs);
    } catch (err) {
      console.error('Failed to fetch session messages:', err);
    } finally {
      setIsLoadingMessage(false);
    }
  };

  const handleDeleteSession = async (id: string) => {
    try {
      await deleteSessionApi(id);
      if (activeSessionId === id) { setActiveSessionId(null); setMessages([]); setCurrentView('chat'); }
      setChatHistory(await fetchChatHistory());
    } catch (err) { console.error('Failed to delete chat:', err); }
  };

  const handleTogglePinSession = async (id: string, pinned: boolean) => {
    try {
      await setSessionPinnedApi(id, !pinned);
      setChatHistory(await fetchChatHistory());
    } catch (err) { console.error('Failed to pin/unpin chat:', err); }
  };

  const handleConfirmClearChat = async () => {
    setShowClearConfirmModal(false);
    try {
      if (clearMode === 'all') {
        await clearAllChatHistoryApi();
      } else if (activeSessionId) {
        await deleteSessionApi(activeSessionId);
      }
    } catch (err) {
      console.error('Failed to clear chat session:', err);
    }
    setMessages([]);
    setActiveSessionId(null);
    setExtractedProfileData(null);
    const updatedHistory = await fetchChatHistory();
    setChatHistory(updatedHistory);
  };

  const handleUploadResumeFile = async (file: File) => {
    setIsUploadingResume(true);
    try {
      const resp = await uploadResume(file);
      if (resp.success && resp.extracted_profile) {
        setExtractedProfileData({
          filename: resp.filename,
          profile: resp.extracted_profile
        });
      }
    } catch (err: any) {
      const errorMsg = err?.response?.data?.detail || err?.message || "Failed to parse resume.";
      alert(`Resume Upload Error: ${errorMsg}`);
    } finally {
      setIsUploadingResume(false);
    }
  };

  const handleConfirmProfile = async (confirmedProfile: {
    department: string;
    skills: string[];
    interests: string[];
  }) => {
    setIsLoadingMessage(true);
    setExtractedProfileData(null);

    try {
      const resp = await confirmResumeProfile({
        session_id: activeSessionId || undefined,
        department: confirmedProfile.department,
        skills: confirmedProfile.skills,
        interests: confirmedProfile.interests
      });

      // The backend persists the confirmed resume profile against the
      // authenticated account. Refreshing here makes the Profile view reflect
      // the same data immediately when the user opens it.
      await fetchUserProfileApi();

      setActiveSessionId(resp.session_id);
      setMessages((prev) => [...prev, resp.user_message, resp.assistant_message]);

      const updatedHistory = await fetchChatHistory();
      setChatHistory(updatedHistory);
    } catch (err: any) {
      console.error('Failed to process confirmed profile:', err);
      alert(`Error matching profile: ${err?.response?.data?.detail || err?.message}`);
    } finally {
      setIsLoadingMessage(false);
    }
  };

  const handleOpenCareerDetails = (careerId: string) => {
    setSelectedCareerId(careerId);
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-brand-bg relative">
      {/* Clear Chat Confirmation Modal */}
      {showClearConfirmModal && (
        <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 max-w-sm w-full shadow-xl space-y-4 animate-fadeIn">
            <div className="flex items-center space-x-2 text-[#1E2923]">
              <Trash2 className="w-5 h-5 text-red-600" />
              <h3 className="text-base font-bold">{clearMode === 'all' ? 'Clear all recent chats?' : 'Clear conversation?'}</h3>
            </div>
            <p className="text-xs text-[#526B5C] leading-relaxed">
              {clearMode === 'all' ? 'This will permanently remove all recent conversations and their messages.' : 'This will remove the messages from this chat history.'}
            </p>
            <div className="flex items-center justify-end space-x-2 pt-2 border-t border-[#315C4A]/10">
              <button
                onClick={() => setShowClearConfirmModal(false)}
                className="px-4 py-2 bg-gray-100 hover:bg-gray-200 text-[#1E2923] text-xs font-semibold rounded-xl transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmClearChat}
                className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded-xl shadow-sm transition-colors"
              >
                Clear Chat
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Sidebar */}
      <Sidebar
        currentView={currentView}
        onSelectView={(v) => {
          setSelectedCareerId(null);
          setCurrentView(v);
        }}
        onNewChat={handleNewChat}
        chatHistory={chatHistory}
        activeSessionId={activeSessionId}
        onSelectSession={handleSelectSession}
        onTogglePin={handleTogglePinSession}
        onDeleteSession={handleDeleteSession}
        onClearAllHistory={() => { setClearMode('all'); setShowClearConfirmModal(true); }}
        isCollapsed={isSidebarCollapsed}
        onToggleCollapse={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
        isMobileOpen={isMobileOpen}
        onCloseMobile={() => setIsMobileOpen(false)}
        currentUser={currentUser}
        onLogout={onLogout}
      />

      {/* Main View Area */}
      <main className="flex-1 flex flex-col h-full min-w-0 overflow-hidden">
        {currentView === 'chat' && (
          <>
            <ConversationHeader
              title={
                activeSessionId
                  ? chatHistory.find((s) => s.id === activeSessionId)?.title || 'Career Chat'
                  : 'New Career Guidance Session'
              }
              onOpenMobileMenu={() => setIsMobileOpen(true)}
              health={health}
              isLoadingHealth={isLoadingHealth}
              onClearChat={() => { setClearMode('session'); setShowClearConfirmModal(true); }}
              hasMessages={messages.length > 0 || activeSessionId !== null}
            />

            {messages.length === 0 && !extractedProfileData ? (
              <EmptyState onSelectPrompt={handleSendMessage} />
            ) : (
              <div className="flex-1 overflow-y-auto px-4 py-6">
                <MessageList messages={messages} isLoading={isLoadingMessage} />
                
                {extractedProfileData && (
                  <div className="max-w-3xl mx-auto px-4">
                    <ProfileConfirmationCard
                      filename={extractedProfileData.filename}
                      extractedProfile={extractedProfileData.profile}
                      onConfirm={handleConfirmProfile}
                      onCancel={() => setExtractedProfileData(null)}
                      isLoading={isLoadingMessage}
                    />
                  </div>
                )}
              </div>
            )}

            <ChatComposer
              onSendMessage={handleSendMessage}
              onUploadResumeFile={handleUploadResumeFile}
              disabled={isLoadingMessage}
              isUploading={isUploadingResume}
            />
          </>
        )}

        {currentView === 'explore' && (
          selectedCareerId ? (
            <CareerDetailsView
              careerId={selectedCareerId}
              onBack={() => setSelectedCareerId(null)}
            />
          ) : (
            <ExploreCareersView onSelectCareer={handleOpenCareerDetails} />
          )
        )}

        {currentView === 'profile' && (
          <ProfileView onProfileSaved={() => {
            setActiveSessionId(null);
            setMessages([]);
            setExtractedProfileData(null);
            setCurrentView('chat');
          }} />
        )}
      </main>
    </div>
  );
};
