import React from 'react';
import { Menu, Activity, ShieldCheck, AlertCircle, Trash2 } from 'lucide-react';
import { HealthStatus } from '../../types';

interface ConversationHeaderProps {
  title: string;
  onOpenMobileMenu: () => void;
  health: HealthStatus | null;
  isLoadingHealth: boolean;
  onClearChat?: () => void;
  hasMessages?: boolean;
}

export const ConversationHeader: React.FC<ConversationHeaderProps> = ({
  title,
  onOpenMobileMenu,
  health,
  isLoadingHealth,
  onClearChat,
  hasMessages,
}) => {
  return (
    <header className="h-14 border-b border-brand-border bg-brand-surface px-4 flex items-center justify-between shadow-subtle shrink-0">
      <div className="flex items-center space-x-3 min-w-0">
        <button
          onClick={onOpenMobileMenu}
          className="md:hidden p-1.5 rounded-md hover:bg-brand-hover text-brand-text-secondary shrink-0"
          title="Open menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <h1 className="text-base font-semibold text-brand-text-primary truncate">
          {title}
        </h1>
      </div>

      {/* Right Header Controls: Clear Chat & Backend Health Pill */}
      <div className="flex items-center space-x-3 shrink-0">
        {hasMessages && onClearChat && (
          <button
            onClick={onClearChat}
            className="px-3 py-1.5 rounded-lg border border-red-200 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-semibold transition-colors flex items-center space-x-1.5"
            title="Clear Chat History"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Clear Chat</span>
          </button>
        )}

        {/* Backend Health Status Pill */}
        <div className="flex items-center space-x-2 text-xs">
          {isLoadingHealth ? (
            <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-brand-bg text-brand-text-secondary border border-brand-border">
              <Activity className="w-3.5 h-3.5 animate-spin" />
              <span>Connecting...</span>
            </div>
          ) : health?.status === 'ok' ? (
            <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-brand-accent-light text-brand-accent font-medium">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>API Online</span>
            </div>
          ) : (
            <div className="flex items-center space-x-1.5 px-2.5 py-1 rounded-full bg-red-50 text-red-700 border border-red-200">
              <AlertCircle className="w-3.5 h-3.5" />
              <span>API Offline</span>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
