import React from 'react';
import { Compass, User, ArrowLeft } from 'lucide-react';
import { ViewMode } from '../../types';

interface PlaceholderViewProps {
  view: ViewMode;
  onBackToChat: () => void;
}

export const PlaceholderView: React.FC<PlaceholderViewProps> = ({ view, onBackToChat }) => {
  const configs: Record<Exclude<ViewMode, 'chat'>, { title: string; subtitle: string; icon: React.ElementType; phaseLabel: string }> = {
    'explore': {
      title: 'Explore Careers',
      subtitle: 'Discover candidate job roles, required skills, and career paths independently.',
      icon: Compass,
      phaseLabel: 'Explore Careers View',
    },
    'profile': {
      title: 'My Profile',
      subtitle: 'Verified career context, education, skills, interests, and experience level.',
      icon: User,
      phaseLabel: 'Profile View',
    },
  };

  if (view === 'chat') return null;

  const current = configs[view];
  const Icon = current.icon;

  return (
    <div className="flex-1 flex flex-col h-full bg-brand-bg">
      {/* Top Header */}
      <header className="h-14 border-b border-brand-border bg-brand-surface px-6 flex items-center justify-between shrink-0 shadow-subtle">
        <div className="flex items-center space-x-3">
          <button
            onClick={onBackToChat}
            className="flex items-center space-x-1 text-xs text-brand-text-secondary hover:text-brand-text-primary transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
            <span>Return to Chat</span>
          </button>
          <span className="text-brand-border">|</span>
          <div className="flex items-center space-x-2">
            <Icon className="w-4 h-4 text-brand-accent" />
            <h1 className="text-base font-semibold text-brand-text-primary">{current.title}</h1>
          </div>
        </div>

        <span className="text-xs px-2.5 py-1 rounded-full bg-brand-accent-light text-brand-accent font-medium">
          {current.phaseLabel}
        </span>
      </header>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 flex flex-col items-center justify-center text-center">
        <div className="max-w-xl w-full bg-brand-surface border border-brand-border rounded-xl p-8 shadow-subtle">
          <div className="w-14 h-14 rounded-2xl bg-brand-accent-light text-brand-accent flex items-center justify-center mx-auto mb-4">
            <Icon className="w-7 h-7" />
          </div>

          <h2 className="text-xl font-bold text-brand-text-primary mb-2">
            {current.title}
          </h2>
          <p className="text-sm text-brand-text-secondary mb-6 leading-relaxed">
            {current.subtitle}
          </p>

          <button
            onClick={onBackToChat}
            className="inline-flex items-center space-x-2 bg-brand-accent hover:bg-brand-accent-hover text-white px-4 py-2.5 rounded-lg text-sm font-medium transition-colors shadow-subtle"
          >
            <span>Ask CareerGuide AI</span>
          </button>
        </div>
      </div>
    </div>
  );
};
