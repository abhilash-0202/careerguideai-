import React, { useState } from 'react';
import { ExtractedProfile } from '../../types';

interface ProfileConfirmationCardProps {
  filename: string;
  extractedProfile: ExtractedProfile;
  onConfirm: (confirmedProfile: {
    department: string;
    skills: string[];
    interests: string[];
  }) => void;
  onCancel: () => void;
  isLoading: boolean;
}

export const ProfileConfirmationCard: React.FC<ProfileConfirmationCardProps> = ({
  filename,
  extractedProfile,
  onConfirm,
  onCancel,
  isLoading
}) => {
  const [dept, setDept] = useState<string>(
    extractedProfile.department !== 'Not Found' ? extractedProfile.department : 'Not Specified'
  );
  const [skillsText, setSkillsText] = useState<string>(extractedProfile.skills.join(', '));
  const [interestsText, setInterestsText] = useState<string>(
    extractedProfile.interests.length > 0 ? extractedProfile.interests.join(', ') : 'No interest detected'
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const skills = skillsText.split(',').map(s => s.trim()).filter(Boolean);
    const interests = interestsText.split(',').map(i => i.trim()).filter(Boolean);
    onConfirm({
      department: dept,
      skills,
      interests
    });
  };

  return (
    <div className="my-4 p-5 rounded-2xl bg-[#EEF1EC] border border-[#315C4A]/20 shadow-sm max-w-xl text-[#1E2923]">
      <div className="flex items-center justify-between pb-3 border-b border-[#315C4A]/10">
        <div className="flex items-center gap-2">
          <span className="p-2 rounded-lg bg-[#315C4A] text-white">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </span>
          <div>
            <h3 className="text-base font-semibold text-[#1E2923]">Resume Profile Extracted</h3>
            <p className="text-xs text-[#526B5C]">File: <span className="font-mono font-medium">{filename}</span></p>
          </div>
        </div>
        <button
          type="button"
          onClick={onCancel}
          className="text-[#526B5C] hover:text-[#1E2923] p-1 rounded-md"
          title="Dismiss"
        >
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      <p className="text-xs text-[#526B5C] mt-3">
        Review the details extracted from your resume. You can make quick corrections before generating your personalized career evaluation.
      </p>

      <form onSubmit={handleSubmit} className="mt-4 space-y-3">
        <div>
          <label className="block text-xs font-semibold text-[#1E2923] mb-1">Academic Branch / Department</label>
          <input
            type="text"
            value={dept}
            onChange={(e) => setDept(e.target.value)}
            className="w-full px-3 py-1.5 text-xs rounded-lg border border-[#315C4A]/30 bg-white text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
            placeholder="e.g. CSE, IT, ECE, Mechanical"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#1E2923] mb-1">
            Confirmed Skills <span className="text-[#526B5C] font-normal">(comma-separated)</span>
          </label>
          <input
            type="text"
            value={skillsText}
            onChange={(e) => setSkillsText(e.target.value)}
            className="w-full px-3 py-1.5 text-xs rounded-lg border border-[#315C4A]/30 bg-white text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
            placeholder="e.g. Python, SQL, Pandas"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#1E2923] mb-1">
            Career Interests <span className="text-[#526B5C] font-normal">(comma-separated)</span>
          </label>
          <input
            type="text"
            value={interestsText}
            onChange={(e) => setInterestsText(e.target.value)}
            className="w-full px-3 py-1.5 text-xs rounded-lg border border-[#315C4A]/30 bg-white text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
            placeholder="e.g. Data Science, Machine Learning"
          />
        </div>

        <div className="flex items-center justify-end gap-2 pt-2">
          <button
            type="button"
            onClick={onCancel}
            disabled={isLoading}
            className="px-3 py-1.5 text-xs font-medium text-[#526B5C] hover:text-[#1E2923] rounded-lg transition-colors"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={isLoading}
            className="px-4 py-1.5 text-xs font-semibold text-white bg-[#315C4A] hover:bg-[#25483a] rounded-lg shadow-sm transition-colors flex items-center gap-1.5 disabled:opacity-50"
          >
            {isLoading ? (
              <>
                <svg className="w-3.5 h-3.5 animate-spin" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                <span>Evaluating Matches...</span>
              </>
            ) : (
              <span>Confirm & Find Matches</span>
            )}
          </button>
        </div>
      </form>
    </div>
  );
};
