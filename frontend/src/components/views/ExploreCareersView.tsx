import React, { useState, useEffect } from 'react';
import { Career } from '../../types';
import { fetchCareers, searchCareersApi, fetchSavedCareersApi, fetchCareerRecommendationsApi, fetchProfileCompletenessApi } from '../../services/api';
import { formatSalaryInINR } from '../../utils/formatters';
import { Search, Compass, ChevronRight, Code, Briefcase, Star } from 'lucide-react';

interface ExploreCareersViewProps {
  onSelectCareer: (careerId: string) => void;
}

export const ExploreCareersView: React.FC<ExploreCareersViewProps> = ({ onSelectCareer }) => {
  const [careers, setCareers] = useState<Career[]>([]);
  const [recommendations, setRecommendations] = useState<Career[]>([]);
  const [savedCareerIds, setSavedCareerIds] = useState<string[]>([]);
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [profileReady, setProfileReady] = useState<boolean>(false);

  const categories = ['All', 'Saved', 'Technology', 'Data & AI', 'Business & Product', 'Design & Media', 'Finance', 'Healthcare & Education', 'Government & Public Service', 'Other'];

  useEffect(() => {
    const loadSaved = async () => {
      try {
        const savedList = await fetchSavedCareersApi();
        setSavedCareerIds(savedList);
      } catch (err) {
        console.error('Failed to fetch saved career IDs:', err);
      }
    };
    const loadRecommendations = async () => {
      try {
        const completeness = await fetchProfileCompletenessApi();
        setProfileReady(completeness.is_complete);
        if (!completeness.is_complete) {
          setRecommendations([]);
          return;
        }
        const results = await fetchCareerRecommendationsApi();
        setRecommendations(results);
      } catch (err) {
        console.error('Failed to fetch career recommendations:', err);
        setRecommendations([]);
      }
    };
    loadSaved();
    loadRecommendations();
  }, []);

  useEffect(() => {
    const loadCareers = async () => {
      setIsLoading(true);
      try {
        if (searchQuery.trim()) {
          const results = await searchCareersApi(searchQuery);
          setCareers(results);
        } else if (selectedCategory === 'Saved') {
          const all = await fetchCareers();
          const filtered = all.filter(c => savedCareerIds.includes(c.id));
          setCareers(filtered);
        } else {
          const results = await fetchCareers(selectedCategory);
          setCareers(results);
        }
      } catch (err) {
        console.error('Failed to fetch careers:', err);
      } finally {
        setIsLoading(false);
      }
    };

    const timer = setTimeout(() => {
      loadCareers();
    }, 200);

    return () => clearTimeout(timer);
  }, [selectedCategory, searchQuery, savedCareerIds]);

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#F6F8F5]">
      <div className="max-w-6xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#315C4A]/10 pb-5">
          <div>
            <div className="flex items-center space-x-2 text-xs font-semibold uppercase tracking-wider text-[#315C4A] mb-1">
              <Compass className="w-4 h-4" />
              <span>Career Intelligence Catalog</span>
            </div>
            <h1 className="text-2xl font-bold text-[#1E2923]">Explore Careers</h1>
            <p className="text-sm text-[#526B5C] mt-0.5">
              Discover technical and non-technical roles, required skills, and grounded learning paths.
            </p>
          </div>

          {/* Search bar */}
          <div className="relative w-full md:w-72">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-[#526B5C]" />
            <input
              type="text"
              placeholder="Search careers, skills..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-white border border-[#315C4A]/20 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30 text-[#1E2923]"
            />
          </div>
        </div>

        {/* Personalized Recommendations */}
        {!searchQuery && selectedCategory === 'All' && recommendations.length > 0 && profileReady && (
          <section className="space-y-3">
            <div>
              <h2 className="text-lg font-bold text-[#1E2923]">Recommended Careers for You</h2>
              <p className="text-xs text-[#526B5C]">
                Ranked from your branch/department, skills, and areas of interest.
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {recommendations.map((career) => (
                <div key={career.id} onClick={() => onSelectCareer(career.id)}
                  className="bg-white border-2 border-[#315C4A]/20 hover:border-[#315C4A]/50 rounded-xl p-5 shadow-sm hover:shadow-md transition-all cursor-pointer">
                  <div className="flex items-center justify-between gap-3">
                    <span className="text-[10px] px-2 py-1 rounded-full bg-[#315C4A]/10 text-[#315C4A] font-bold">
                      {career.match_category || 'Recommended'}
                    </span>
                    <span className="text-sm font-extrabold text-[#315C4A]">
                      {Math.round((career.compatibility_score || 0) * 100)}% match
                    </span>
                  </div>
                  <h3 className="text-base font-bold text-[#1E2923] mt-3">{career.name}</h3>
                  <p className="text-xs text-[#526B5C] mt-1 line-clamp-2">{career.description}</p>
                  {career.matched_factors && career.matched_factors.length > 0 && (
                    <p className="text-[11px] text-[#315C4A] mt-3 font-medium">{career.matched_factors[0]}</p>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {!searchQuery && selectedCategory === 'All' && !profileReady && (
          <section className="bg-white border border-[#315C4A]/15 rounded-xl p-5">
            <h2 className="text-base font-bold text-[#1E2923]">Complete your profile to get recommendations</h2>
            <p className="text-xs text-[#526B5C] mt-1 text-[#526B5C]">
              Add your department/branch, skills, and areas of interest. CareerGuide will then rank careers from your actual profile instead of using defaults.
            </p>
          </section>
        )}

        {/* Category Pills */}
        <div className="flex items-center space-x-2 overflow-x-auto pb-2 scrollbar-none">
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => {
                setSelectedCategory(cat);
                setSearchQuery('');
              }}
              className={`px-3.5 py-1.5 rounded-full text-xs font-medium whitespace-nowrap transition-colors ${
                selectedCategory === cat && !searchQuery
                  ? 'bg-[#315C4A] text-white shadow-sm font-semibold'
                  : 'bg-white text-[#526B5C] border border-[#315C4A]/20 hover:bg-[#315C4A]/5 hover:text-[#1E2923]'
              }`}
            >
              {cat === 'Saved' ? `★ Saved (${savedCareerIds.length})` : cat}
            </button>
          ))}
        </div>

        {/* Loading State */}
        {isLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="h-48 bg-white/60 animate-pulse rounded-xl border border-[#315C4A]/10" />
            ))}
          </div>
        ) : careers.length === 0 ? (
          <div className="text-center py-12 bg-white rounded-xl border border-[#315C4A]/10 p-8 max-w-md mx-auto">
            <Briefcase className="w-10 h-10 text-[#315C4A]/40 mx-auto mb-3" />
            <h3 className="text-base font-semibold text-[#1E2923] mb-1">
              {selectedCategory === 'Saved'
                ? 'No saved careers yet.'
                : searchQuery
                ? `No careers match '${searchQuery}'`
                : `No careers in ${selectedCategory}`}
            </h3>
            <p className="text-xs text-[#526B5C]">
              {selectedCategory === 'Saved'
                ? 'Click "Save Career" on any career details page to save it for quick access here.'
                : searchQuery
                ? 'Try adjusting your search terms or clearing filters.'
                : 'No careers are currently listed under this category filter.'}
            </p>
          </div>
        ) : (
          /* Career Cards Grid */
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {careers.map((career) => {
              const isSaved = savedCareerIds.includes(career.id);
              return (
                <div
                  key={career.id}
                  onClick={() => onSelectCareer(career.id)}
                  className="bg-white border border-[#315C4A]/15 hover:border-[#315C4A]/40 rounded-xl p-5 shadow-sm hover:shadow-md transition-all cursor-pointer flex flex-col justify-between group relative"
                >
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center space-x-1.5">
                        <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#315C4A]/10 text-[#315C4A] font-semibold">
                          {career.category}
                        </span>
                        {isSaved && (
                          <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 font-bold border border-amber-300 flex items-center space-x-1">
                            <Star className="w-3 h-3 fill-amber-500 text-amber-500" />
                            <span>Saved</span>
                          </span>
                        )}
                      </div>
                      <span className="text-[10px] font-extrabold text-emerald-800 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200/60">
                        {formatSalaryInINR(career.salary_range)}
                      </span>
                    </div>

                    <h3 className="text-base font-bold text-[#1E2923] group-hover:text-[#315C4A] transition-colors flex items-center justify-between">
                      <span>{career.name}</span>
                      <ChevronRight className="w-4 h-4 text-[#526B5C] group-hover:translate-x-0.5 transition-transform" />
                    </h3>

                    <p className="text-xs text-[#526B5C] mt-2 line-clamp-2 leading-relaxed">
                      {career.description}
                    </p>

                    <div className="mt-4 pt-3 border-t border-[#315C4A]/10 space-y-2">
                      <div className="flex items-center space-x-1 text-xs text-[#1E2923] font-medium">
                        <Code className="w-3.5 h-3.5 text-[#315C4A]" />
                        <span>Core Skills:</span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {career.core_skills.slice(0, 4).map((sk) => (
                          <span key={sk} className="text-[11px] px-2 py-0.5 rounded bg-[#F6F8F5] text-[#315C4A] border border-[#315C4A]/10">
                            {sk}
                          </span>
                        ))}
                        {career.core_skills.length > 4 && (
                          <span className="text-[10px] text-[#526B5C] self-center font-medium">
                            +{career.core_skills.length - 4} more
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="mt-4 text-xs font-semibold text-[#315C4A] flex items-center justify-between pt-2">
                    <span>View Details & Roadmap</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
