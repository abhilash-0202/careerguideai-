import React from 'react';
import { 
  MessageSquare, 
  Compass, 
  User as UserIcon, 
  Plus, 
  PanelLeftClose, 
  PanelLeft,
  X,
  LogOut,
  Pin,
  PinOff,
  Trash2,
  XCircle
} from 'lucide-react';
import { ViewMode, ChatSession, User } from '../../types';

interface SidebarProps {
  currentView: ViewMode;
  onSelectView: (view: ViewMode) => void;
  onNewChat: () => void;
  chatHistory: ChatSession[];
  activeSessionId: string | null;
  onSelectSession: (id: string) => void;
  onTogglePin: (id: string, pinned: boolean) => void;
  onDeleteSession: (id: string) => void;
  onClearAllHistory: () => void;
  isCollapsed: boolean;
  onToggleCollapse: () => void;
  isMobileOpen: boolean;
  onCloseMobile: () => void;
  currentUser?: User | null;
  onLogout?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  currentView,
  onSelectView,
  onNewChat,
  chatHistory,
  activeSessionId,
  onSelectSession,
  onTogglePin,
  onDeleteSession,
  onClearAllHistory,
  isCollapsed,
  onToggleCollapse,
  isMobileOpen,
  onCloseMobile,
  currentUser,
  onLogout,
}) => {
  const navItems = [
    { id: 'chat' as ViewMode, label: 'Career Chat', icon: MessageSquare },
    { id: 'explore' as ViewMode, label: 'Explore Careers', icon: Compass },
    { id: 'profile' as ViewMode, label: 'My Profile', icon: UserIcon },
  ];

  const sidebarContent = (
    <div className="flex flex-col h-full bg-brand-sidebar border-r border-brand-border text-brand-text-primary transition-all duration-200">
      {/* Top Header & Collapse Toggle */}
      <div className="flex items-center justify-between p-3 border-b border-brand-border">
        {!isCollapsed && (
          <div className="flex items-center space-x-2 px-1">
            <div className="w-7 h-7 rounded-md bg-brand-accent flex items-center justify-center text-white font-semibold text-sm">
              CG
            </div>
            <span className="font-semibold text-brand-text-primary text-base tracking-tight">
              CareerGuide
            </span>
          </div>
        )}
        {isCollapsed && (
          <div className="w-full flex justify-center py-1">
            <div className="w-7 h-7 rounded-md bg-brand-accent flex items-center justify-center text-white font-semibold text-xs">
              CG
            </div>
          </div>
        )}
        <button
          onClick={onToggleCollapse}
          className="hidden md:flex p-1.5 rounded-md hover:bg-brand-hover text-brand-text-secondary hover:text-brand-text-primary transition-colors"
          title={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? <PanelLeft className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
        </button>
        <button
          onClick={onCloseMobile}
          className="md:hidden p-1.5 rounded-md hover:bg-brand-hover text-brand-text-secondary"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      {/* New Chat Button */}
      <div className="p-3">
        <button
          onClick={() => {
            onNewChat();
            if (isMobileOpen) onCloseMobile();
          }}
          className={`w-full flex items-center justify-center gap-2 bg-brand-accent hover:bg-brand-accent-hover text-white py-2 px-3 rounded-lg text-sm font-medium transition-colors shadow-subtle ${
            isCollapsed ? 'px-0' : ''
          }`}
          title="Start New Chat"
        >
          <Plus className="w-4 h-4 flex-shrink-0" />
          {!isCollapsed && <span>New Chat</span>}
        </button>
      </div>

      {/* Navigation Sections */}
      <div className="px-2 py-1 border-b border-brand-border space-y-1">
        {!isCollapsed && (
          <div className="px-2 py-1 text-xs font-semibold uppercase tracking-wider text-brand-text-secondary">
            Navigation
          </div>
        )}
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentView === item.id;
          return (
            <button
              key={item.id}
              onClick={() => {
                onSelectView(item.id);
                if (isMobileOpen) onCloseMobile();
              }}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-brand-accent-light text-brand-accent font-semibold'
                  : 'text-brand-text-primary hover:bg-brand-hover'
              } ${isCollapsed ? 'justify-center px-0' : ''}`}
              title={isCollapsed ? item.label : undefined}
            >
              <Icon className={`w-4 h-4 flex-shrink-0 ${isActive ? 'text-brand-accent' : 'text-brand-text-secondary'}`} />
              {!isCollapsed && <span>{item.label}</span>}
            </button>
          );
        })}
      </div>

      {/* Recent Conversations */}
      {!isCollapsed && (
        <div className="flex-1 overflow-y-auto px-2 py-3">
          <div className="px-2 pb-2 flex items-center justify-between gap-2">
            <div className="text-xs font-semibold uppercase tracking-wider text-brand-text-secondary">Recent Chats</div>
            {chatHistory.length > 0 && <button onClick={onClearAllHistory} className="p-1 rounded-md text-red-600 hover:bg-red-50" title="Clear all recent chats"><XCircle className="w-3.5 h-3.5" /></button>}
          </div>
          <div className="space-y-0.5">
            {chatHistory.length === 0 ? (
              <div className="px-2 py-3 text-xs text-brand-text-secondary italic">
                No recent conversations
              </div>
            ) : (
              chatHistory.map((session) => (
                <div key={session.id} className={`group flex items-center gap-1 rounded-md transition-colors ${activeSessionId === session.id && currentView === 'chat' ? 'bg-brand-hover text-brand-text-primary font-medium' : 'text-brand-text-secondary hover:bg-brand-hover hover:text-brand-text-primary'}`}>
                  <button onClick={() => { onSelectSession(session.id); onSelectView('chat'); if (isMobileOpen) onCloseMobile(); }} className="min-w-0 flex-1 flex items-center gap-2 px-2.5 py-2 text-xs text-left" title={session.title}>
                    {session.is_pinned ? <Pin className="w-3.5 h-3.5 flex-shrink-0 text-brand-accent" /> : <MessageSquare className="w-3.5 h-3.5 flex-shrink-0 opacity-60" />}
                    <span className="truncate flex-1">{session.title}</span>
                  </button>
                  <div className="hidden group-hover:flex items-center gap-0.5 pr-1">
                    <button onClick={(e) => { e.stopPropagation(); onTogglePin(session.id, !!session.is_pinned); }} className="p-1 rounded hover:bg-white/80" title={session.is_pinned ? 'Unpin chat' : 'Pin chat'}>{session.is_pinned ? <PinOff className="w-3.5 h-3.5" /> : <Pin className="w-3.5 h-3.5" />}</button>
                    <button onClick={(e) => { e.stopPropagation(); onDeleteSession(session.id); }} className="p-1 rounded hover:bg-red-50 text-red-600" title="Delete chat"><Trash2 className="w-3.5 h-3.5" /></button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Footer Profile summary & Prominent Logout */}
      <div className="p-3 border-t border-brand-border space-y-2">
        <div className={`flex items-center gap-2.5 ${isCollapsed ? 'justify-center' : ''}`}>
          <div className="w-8 h-8 rounded-full bg-brand-accent text-white flex items-center justify-center font-bold text-xs flex-shrink-0">
            {currentUser?.name ? currentUser.name.charAt(0).toUpperCase() : 'U'}
          </div>
          {!isCollapsed && (
            <div className="flex-1 min-w-0">
              <p className="text-xs font-bold text-brand-text-primary truncate">
                {currentUser?.name || 'User Account'}
              </p>
              <p className="text-[11px] text-brand-text-secondary truncate">
                {currentUser?.email || ''}
              </p>
            </div>
          )}
        </div>

        {onLogout && (
          <button
            onClick={onLogout}
            className={`w-full flex items-center justify-center gap-2 py-1.5 px-3 rounded-lg border border-red-200 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-bold transition-colors ${
              isCollapsed ? 'p-1.5' : ''
            }`}
            title="Logout"
          >
            <LogOut className="w-3.5 h-3.5 flex-shrink-0" />
            {!isCollapsed && <span>Logout</span>}
          </button>
        )}
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside className={`hidden md:block h-full z-20 ${isCollapsed ? 'w-16' : 'w-64'} transition-all duration-200`}>
        {sidebarContent}
      </aside>

      {/* Mobile Drawer Overlay */}
      {isMobileOpen && (
        <div 
          className="fixed inset-0 bg-black/30 z-40 md:hidden"
          onClick={onCloseMobile}
        />
      )}
      
      {/* Mobile Drawer */}
      <div className={`fixed inset-y-0 left-0 z-50 w-64 md:hidden transform transition-transform duration-200 ease-in-out ${
        isMobileOpen ? 'translate-x-0' : '-translate-x-full'
      }`}>
        {sidebarContent}
      </div>
    </>
  );
};
