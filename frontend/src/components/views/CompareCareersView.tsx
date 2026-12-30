import React, { useState, useEffect } from 'react';
import { Career, CareerComparisonResponse, UserProfile } from '../../types';
import { fetchCareers, compareCareersApi, fetchUserProfileApi } from '../../services/api';
import { GitCompare, CheckCircle2, AlertCircle, Code, Award, Check, Sparkles, AlertTriangle } from 'lucide-react';
import { formatSalaryInINR } from '../../utils/formatters';

export const CompareCareersView: React.FC = () => {
  const [allCareers, setAllCareers] = useState<Career[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>(['data-scientist', 'software-developer']);
  const [comparisonResult, setComparisonResult] = useState<CareerComparisonResponse | null>(null);
  const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isComparing, setIsComparing] = useState<boolean>(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      setIsLoading(true);
      try {
        const [careersData, profData] = await Promise.all([
          fetchCareers(),
          fetchUserProfileApi().catch(() => null)
        ]);
        setAllCareers(careersData);
        if (profData) setUserProfile(profData);
        
        // Initial comparison
        const comp = await compareCareersApi({
          career_ids: ['data-scientist', 'software-developer'],
          department: profData?.department || 'CSE',
          skills: profData?.skills || [],
          interests: profData?.interests || []
        });
        setComparisonResult(comp);
      } catch (err) {
        console.error('Failed to initialize career comparison:', err);
      } finally {
        setIsLoading(false);
      }
    };
    init();
  }, []);

  const handleToggleSelect = (id: string) => {
    let next: string[];
    if (selectedIds.includes(id)) {
      next = selectedIds.filter(i => i !== id);
    } else {
      if (selectedIds.length >= 4) {
        setValidationError('You can compare a maximum of 4 careers side-by-side.');
        return;
      }
      next = [...selectedIds, id];
    }

    setSelectedIds(next);
    if (next.length >= 2) {
      setValidationError(null);
    }
  };

  const handleRunComparison = async () => {
    if (selectedIds.length < 2) {
      setValidationError('Please select at least 2 careers to compare.');
      return;
    }

    setValidationError(null);
    setIsComparing(true);
    try {
      const comp = await compareCareersApi({
        career_ids: selectedIds,
        department: userProfile?.department || 'CSE',
        skills: userProfile?.skills || [],
        interests: userProfile?.interests || []
      });
      setComparisonResult(comp);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || 'Failed to compare selected careers.';
      setValidationError(detail);
    } finally {
      setIsComparing(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#F6F8F5]">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#315C4A]/10 pb-5">
          <div>
            <div className="flex items-center space-x-2 text-xs font-semibold uppercase tracking-wider text-[#315C4A] mb-1">
              <GitCompare className="w-4 h-4" />
              <span>Multi-Career Comparison Engine</span>
            </div>
            <h1 className="text-2xl font-bold text-[#1E2923]">Compare Careers Side-by-Side</h1>
            <p className="text-sm text-[#526B5C] mt-0.5">
              Evaluate compatibility scores, skill overlaps, and market metrics across candidate roles.
            </p>
          </div>

          <button
            onClick={handleRunComparison}
            disabled={isComparing}
            className="inline-flex items-center space-x-2 bg-[#315C4A] hover:bg-[#254739] text-white px-5 py-2.5 rounded-xl text-sm font-semibold transition-colors shadow-sm disabled:opacity-50"
          >
            <GitCompare className="w-4 h-4" />
            <span>{isComparing ? 'Comparing...' : 'Run Comparison'}</span>
          </button>
        </div>

        {/* Career Selector Pills */}
        <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#315C4A]">
              Select Careers to Compare (2 to 4)
            </span>
            <span className="text-xs font-semibold text-[#526B5C]">
              Selected: {selectedIds.length} / 4
            </span>
          </div>

          {/* In-view validation error banner */}
          {validationError && (
            <div className="p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs font-semibold text-amber-900 flex items-center space-x-2">
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
              <span>{validationError}</span>
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {allCareers.map((c) => {
              const isSelected = selectedIds.includes(c.id);
              return (
                <button
                  key={c.id}
                  onClick={() => handleToggleSelect(c.id)}
                  className={`flex items-center space-x-2 px-3.5 py-2 rounded-xl text-xs font-semibold transition-all border ${
                    isSelected
                      ? 'bg-[#315C4A] text-white border-[#315C4A] shadow-sm'
                      : 'bg-[#F6F8F5] text-[#1E2923] border-[#315C4A]/15 hover:border-[#315C4A]/40'
                  }`}
                >
                  <div className={`w-4 h-4 rounded flex items-center justify-center border ${
                    isSelected ? 'bg-white text-[#315C4A] border-white' : 'border-[#315C4A]/30'
                  }`}>
                    {isSelected && <Check className="w-3 h-3 stroke-[3]" />}
                  </div>
                  <span>{c.name}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Loading / Comparison Table */}
        {isLoading || isComparing ? (
          <div className="h-64 bg-white/60 rounded-2xl border border-[#315C4A]/10 animate-pulse flex items-center justify-center text-xs font-semibold text-[#315C4A]">
            Evaluating comparative analytics...
          </div>
        ) : comparisonResult ? (
          <div className="space-y-6">
            {/* Deterministic Recommendation Notice */}
            <div className="bg-white border border-[#315C4A]/20 rounded-2xl p-5 shadow-sm flex items-start space-x-3">
              <Sparkles className="w-5 h-5 text-[#315C4A] shrink-0 mt-0.5" />
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] mb-1">
                  Comparative Insight
                </h4>
                <p className="text-xs text-[#1E2923] leading-relaxed">
                  {comparisonResult.recommendation_summary}
                </p>
              </div>
            </div>

            {/* Side-by-Side Comparison Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
              {comparisonResult.compared_careers.map((item) => (
                <div key={item.career_id} className="bg-white rounded-2xl p-5 border border-[#315C4A]/20 shadow-sm flex flex-col justify-between space-y-4">
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[10px] uppercase font-bold text-[#315C4A] px-2 py-0.5 rounded bg-[#315C4A]/10">
                        {item.category}
                      </span>
                      <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        item.match_category === 'Strong match'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-amber-100 text-amber-800'
                      }`}>
                        {item.match_category}
                      </span>
                    </div>

                    <h3 className="text-base font-bold text-[#1E2923] mb-1">{item.career_name}</h3>
                    
                    <div className="flex items-baseline space-x-2 my-3 bg-[#F6F8F5] p-3 rounded-xl border border-[#315C4A]/10">
                      <span className="text-2xl font-extrabold text-[#315C4A]">
                        {Math.round(item.compatibility_score * 100)}%
                      </span>
                      <span className="text-[11px] text-[#526B5C] font-semibold">Match Score</span>
                    </div>

                    {/* Matched Skills */}
                    <div className="space-y-1.5 mb-3">
                      <span className="text-[11px] font-bold text-[#1E2923] flex items-center space-x-1">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                        <span>Matched Skills ({item.matched_skills.length})</span>
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {item.matched_skills.map((s) => (
                          <span key={s} className="text-[10px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-800 border border-emerald-200">
                            {s}
                          </span>
                        ))}
                        {item.matched_skills.length === 0 && (
                          <span className="text-[10px] text-[#526B5C] italic">None confirmed</span>
                        )}
                      </div>
                    </div>

                    {/* Missing Core Skills */}
                    <div className="space-y-1.5 mb-3">
                      <span className="text-[11px] font-bold text-[#1E2923] flex items-center space-x-1">
                        <AlertCircle className="w-3.5 h-3.5 text-amber-600" />
                        <span>Missing Core Gaps ({item.missing_core_skills.length})</span>
                      </span>
                      <div className="flex flex-wrap gap-1">
                        {item.missing_core_skills.map((s) => (
                          <span key={s} className="text-[10px] px-2 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                            {s}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Unique Skills */}
                    {item.unique_core_skills.length > 0 && (
                      <div className="space-y-1.5">
                        <span className="text-[11px] font-bold text-[#1E2923] flex items-center space-x-1">
                          <Code className="w-3.5 h-3.5 text-[#315C4A]" />
                          <span>Role-Unique Skills</span>
                        </span>
                        <div className="flex flex-wrap gap-1">
                          {item.unique_core_skills.map((s) => (
                            <span key={s} className="text-[10px] px-2 py-0.5 rounded bg-[#315C4A]/5 text-[#315C4A] border border-[#315C4A]/10">
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Market Metrics */}
                  <div className="pt-3 border-t border-[#315C4A]/10 text-[11px] space-y-1 text-[#526B5C]">
                    <div><strong className="text-[#1E2923]">Salary (India):</strong> {formatSalaryInINR(item.salary_range)}</div>
                    <div><strong className="text-[#1E2923]">Demand:</strong> {item.market_demand}</div>
                  </div>
                </div>
              ))}
            </div>

            {/* Overlapping Core Skills */}
            <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] flex items-center space-x-2">
                <Award className="w-4 h-4" />
                <span>Overlapping Core Skills Across All Compared Careers</span>
              </h4>
              <div className="flex flex-wrap gap-2 pt-1">
                {comparisonResult.overlapping_core_skills.map((s) => (
                  <span key={s} className="text-xs font-semibold px-3 py-1 rounded-lg bg-[#315C4A]/10 text-[#315C4A] border border-[#315C4A]/20">
                    {s}
                  </span>
                ))}
                {comparisonResult.overlapping_core_skills.length === 0 && (
                  <span className="text-xs text-[#526B5C] italic">No single core skill is shared by all selected roles.</span>
                )}
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
