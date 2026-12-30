import React, { useEffect, useMemo, useState } from 'react';
import { Compass, Activity, Briefcase, ArrowRight } from 'lucide-react';
import { UserProfile } from '../../types';
import { fetchUserProfileApi } from '../../services/api';

interface EmptyStateProps {
  onSelectPrompt: (prompt: string) => void;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ onSelectPrompt }) => {
  const [profile, setProfile] = useState<UserProfile | null>(null);

  useEffect(() => {
    fetchUserProfileApi()
      .then(setProfile)
      .catch(() => setProfile(null));
  }, []);

  const profileSummary = useMemo(() => {
    if (!profile) return '';
    const parts = [
      profile.department?.trim(),
      ...(profile.skills || []).slice(0, 3),
      ...(profile.interests || []).slice(0, 2),
    ].filter(Boolean);
    return parts.join(', ');
  }, [profile]);

  const suggestions = [
    {
      title: 'Best Career Matches',
      desc: 'Find the careers that best fit your saved profile.',
      icon: Compass,
      prompt: 'Based on my profile, which careers are the best matches for me? Explain why and rank the top options.'
    },
    {
      title: 'Non-Technical Options',
      desc: 'Explore non-technical careers that still fit your interests and goals.',
      icon: Briefcase,
      prompt: 'NON_TECHNICAL_CAREER_OPTIONS: Based on my profile, what non-technical career options could suit me? Rank the strongest non-technical matches and explain why each fits, including what I should do next.'
    },
    {
      title: 'Skill Gap',
      desc: 'See what skills you should build next for your strongest career match.',
      icon: Activity,
      prompt: 'SKILL_GAP_ANALYSIS: Based on my profile and my strongest career match, what skills am I missing? Separate the skills I already have from the missing skills, prioritize what I should learn first, and suggest courses or practice.'
    },
  ];

  return (
    <div className="flex-1 flex flex-col items-center justify-center p-6 text-center max-w-3xl mx-auto">
      <div className="w-12 h-12 rounded-xl bg-brand-accent-light text-brand-accent flex items-center justify-center mb-4 shadow-subtle">
        <Compass className="w-6 h-6" />
      </div>

      <h2 className="text-xl font-bold text-brand-text-primary tracking-tight mb-2">
        Welcome to CareerGuide Intelligence
      </h2>
      <p className="text-sm text-brand-text-secondary max-w-lg mb-2 leading-relaxed">
        Your suggestions are now personalized from your saved profile instead of using example skills or careers.
      </p>
      {profileSummary && (
        <p className="text-[11px] text-brand-accent max-w-xl mb-8 leading-relaxed">
          Profile context available: {profileSummary}
        </p>
      )}
      {!profileSummary && <div className="mb-8" />}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full">
        {suggestions.map((item, idx) => {
          const Icon = item.icon;
          return (
            <button
              key={idx}
              onClick={() => onSelectPrompt(item.prompt)}
              className="flex flex-col text-left p-4 rounded-xl bg-brand-surface border border-brand-border hover:border-brand-accent/50 hover:shadow-subtle transition-all group"
            >
              <div className="flex items-center justify-between w-full mb-2">
                <div className="flex items-center space-x-2 text-brand-accent">
                  <Icon className="w-4 h-4" />
                  <span className="text-xs font-semibold">{item.title}</span>
                </div>
                <ArrowRight className="w-3.5 h-3.5 text-brand-text-secondary opacity-0 group-hover:opacity-100 group-hover:text-brand-accent transition-all" />
              </div>
              <p className="text-xs text-brand-text-secondary group-hover:text-brand-text-primary transition-colors leading-relaxed">
                {item.desc}
              </p>
            </button>
          );
        })}
      </div>
    </div>
  );
};
