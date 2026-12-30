import React, { useState, useEffect } from 'react';
import { Career } from '../../types';
import { fetchCareerDetails, fetchSavedCareersApi, saveCareerApi, unsaveCareerApi } from '../../services/api';
import { formatSalaryInINR } from '../../utils/formatters';
import { 
  ArrowLeft, 
  Award, 
  BookOpen, 
  Code, 
  Layers,  AlertTriangle,
  Star,
  TrendingUp,
  Briefcase,
  Building2,
  ChevronRight,
  Info
} from 'lucide-react';

interface CareerDetailsViewProps {
  careerId: string;
  onBack: () => void;
}

type TabType = 'overview' | 'skills' | 'roles' | 'projects' | 'certifications' | 'salary';

export const CareerDetailsView: React.FC<CareerDetailsViewProps> = ({
  careerId,
  onBack,
}) => {
  const [career, setCareer] = useState<Career | null>(null);
  const [activeTab, setActiveTab] = useState<TabType>('overview');
  const [isSaved, setIsSaved] = useState<boolean>(false);
  const [isTogglingSave, setIsTogglingSave] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    const loadDetails = async () => {
      setIsLoading(true);
      setError('');
      try {
        const [data, savedList] = await Promise.all([
          fetchCareerDetails(careerId),
          fetchSavedCareersApi().catch(() => [] as string[])
        ]);
        setCareer(data);
        setIsSaved(savedList.includes(careerId));
      } catch (err: any) {
        console.error('Failed to load career details:', err);
        setError(err?.response?.data?.detail || 'Career record not found or unavailable in knowledge base.');
      } finally {
        setIsLoading(false);
      }
    };
    loadDetails();
  }, [careerId]);

  const handleToggleSave = async () => {
    if (!career || isTogglingSave) return;
    setIsTogglingSave(true);
    try {
      if (isSaved) {
        await unsaveCareerApi(career.id);
        setIsSaved(false);
      } else {
        await saveCareerApi(career.id);
        setIsSaved(true);
      }
    } catch (err) {
      console.error('Failed to toggle save state:', err);
    } finally {
      setIsTogglingSave(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center p-6 bg-[#F6F8F5]">
        <div className="text-xs font-semibold text-[#315C4A] animate-pulse">
          Loading career details from knowledge base...
        </div>
      </div>
    );
  }

  if (error || !career) {
    return (
      <div className="flex-1 p-6 bg-[#F6F8F5] flex flex-col items-center justify-center">
        <div className="bg-white p-8 rounded-2xl border border-[#315C4A]/15 text-center max-w-md shadow-sm space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-amber-100 text-amber-800 flex items-center justify-center mx-auto">
            <AlertTriangle className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-base font-bold text-[#1E2923]">Career Not Found</h2>
            <p className="text-xs text-[#526B5C] mt-1">{error || 'The requested career ID is unavailable.'}</p>
          </div>
          <button
            onClick={onBack}
            className="px-4 py-2 text-xs font-semibold bg-[#315C4A] hover:bg-[#254739] text-white rounded-xl shadow-sm transition-colors"
          >
            Back to Explore Careers
          </button>
        </div>
      </div>
    );
  }

  const projectsList = career.projects || career.recommended_projects || [];
  const coreSkillsList = career.core_skills || [];
  const advancedSkillsList = career.advanced_skills || [];
  const jobRolesList = career.job_roles || [];
  const deptsList = career.departments || [];
  const certsList = career.certifications || [];
  const formattedSalary = formatSalaryInINR(career.salary_range);
  const salaryBreakdown = career.salary_breakdown || {};

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#F6F8F5]">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Top Breadcrumbs & Action Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-2">
          {/* Breadcrumbs */}
          <nav className="flex items-center space-x-2 text-xs text-[#526B5C]">
            <button
              onClick={onBack}
              className="hover:underline hover:text-[#1E2923] font-medium flex items-center space-x-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              <span>Explore Careers</span>
            </button>
            <ChevronRight className="w-3 h-3 text-[#526B5C]/60" />
            <span className="font-semibold text-[#1E2923]">{career.name}</span>
          </nav>

          {/* Top Actions */}
          <div className="flex items-center space-x-3">
            <button
              onClick={handleToggleSave}
              disabled={isTogglingSave}
              className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border transition-all flex items-center space-x-1.5 ${
                isSaved
                  ? 'bg-amber-50 border-amber-300 text-amber-900 shadow-sm'
                  : 'bg-white border-[#315C4A]/20 text-[#1E2923] hover:border-[#315C4A]/40'
              }`}
            >
              <Star className={`w-3.5 h-3.5 ${isSaved ? 'fill-amber-500 text-amber-500' : 'text-[#526B5C]'}`} />
              <span>{isSaved ? 'Saved' : 'Save Career'}</span>
            </button>
          </div>
        </div>

        {/* Hero Card Section */}
        <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-6">
          <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-6">
            {/* Left Hero Content */}
            <div className="space-y-4 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="px-2.5 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-[#315C4A]/10 text-[#315C4A]">
                  {career.category}
                </span>
                <span className="px-2.5 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-emerald-100 text-emerald-800 flex items-center space-x-1">
                  <TrendingUp className="w-3 h-3" />
                  <span>{career.market_demand || 'High Demand'}</span>
                </span>
                {isSaved && (
                  <span className="px-2.5 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-amber-100 text-amber-900 flex items-center space-x-1 border border-amber-300">
                    <Star className="w-3 h-3 fill-amber-500 text-amber-500" />
                    <span>Saved Career</span>
                  </span>
                )}
              </div>

              <div>
                <h1 className="text-3xl font-extrabold text-[#1E2923] tracking-tight">{career.name}</h1>
                <p className="text-xs text-[#526B5C] mt-2 leading-relaxed max-w-2xl">{career.description}</p>
              </div>

              {/* Tag Badges */}
              <div className="flex flex-wrap gap-1.5">
                {coreSkillsList.slice(0, 4).map((sk) => (
                  <span key={sk} className="px-2.5 py-1 text-[11px] font-medium rounded-lg bg-[#F6F8F5] text-[#315C4A] border border-[#315C4A]/10">
                    {sk}
                  </span>
                ))}
              </div>
            </div>

            {/* Right Side Salary Hero Card (INR) */}
            <div className="w-full lg:w-80 bg-[#F6F8F5] rounded-2xl p-5 border border-[#315C4A]/15 shrink-0 space-y-3">
              <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-3">
                <div className="w-7 h-7 rounded-lg bg-[#315C4A]/10 flex items-center justify-center text-[#315C4A]">
                  <Briefcase className="w-4 h-4" />
                </div>
                <div>
                  <span className="text-[10px] uppercase font-bold text-[#526B5C] block">Average Annual Salary in India</span>
                  <span className="text-lg font-extrabold text-[#315C4A]">{formattedSalary}</span>
                </div>
              </div>

              {/* Experience Salary Breakdown */}
              <div className="space-y-1.5 text-xs">
                <span className="text-[10px] font-bold uppercase text-[#526B5C] block mb-1">Pay Range by Experience</span>
                {Object.keys(salaryBreakdown).length > 0 ? Object.entries(salaryBreakdown).map(([level, range]) => (
                  <div key={level} className="flex justify-between items-center text-[11px]">
                    <span className="text-[#526B5C] font-medium">{level}:</span>
                    <span className="font-bold text-[#1E2923]">{range}</span>
                  </div>
                )) : <span className="text-[11px] text-[#526B5C]">Experience-level salary data is not available in the knowledge base.</span>}
              </div>
            </div>
          </div>
        </div>

        {/* Horizontal Functional Tabs Bar */}
        <div className="border-b border-[#315C4A]/15 flex space-x-2 overflow-x-auto pb-0">
          {[
            { id: 'overview', label: 'Overview' },
            { id: 'skills', label: 'Skills & Tools' },
            { id: 'roles', label: 'Job Roles' },
            { id: 'projects', label: 'Recommended Projects' },
            { id: 'certifications', label: 'Certifications' },
            { id: 'salary', label: 'Salary Insights' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as TabType)}
              className={`px-4 py-2.5 text-xs font-bold border-b-2 transition-all whitespace-nowrap ${
                activeTab === tab.id
                  ? 'border-[#315C4A] text-[#315C4A] bg-white rounded-t-xl'
                  : 'border-transparent text-[#526B5C] hover:text-[#1E2923]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Tab 1: Overview */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {/* Department Eligibility & Target Roles */}
              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <Building2 className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Academic Eligibility & Departments</h3>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {deptsList.map((d) => (
                    <span key={d} className="px-2.5 py-1 text-xs font-semibold bg-[#315C4A]/10 text-[#315C4A] rounded-lg">
                      {d}
                    </span>
                  ))}
                </div>
              </div>

              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <Briefcase className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Popular Job Roles</h3>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {jobRolesList.map((role) => (
                    <span key={role} className="px-2.5 py-1 text-xs font-semibold bg-gray-100 text-[#1E2923] rounded-lg">
                      {role}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Core Skills & Advanced Skills */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <Code className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Core Skills</h3>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {coreSkillsList.map((sk) => (
                    <span key={sk} className="px-2.5 py-1 text-xs font-semibold bg-emerald-50 text-emerald-800 border border-emerald-200 rounded-lg">
                      {sk}
                    </span>
                  ))}
                </div>
              </div>

              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <Layers className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Advanced Specializations</h3>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {advancedSkillsList.map((sk) => (
                    <span key={sk} className="px-2.5 py-1 text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200 rounded-lg">
                      {sk}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            {/* Recommended Projects & Certifications */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <BookOpen className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Recommended Practical Projects</h3>
                </div>
                <ul className="space-y-2 text-xs text-[#526B5C]">
                  {projectsList.map((proj, idx) => (
                    <li key={idx} className="flex items-start space-x-2">
                      <span className="font-bold text-[#315C4A]">•</span>
                      <span className="leading-snug">{proj}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm space-y-3">
                <div className="flex items-center space-x-2 border-b border-[#315C4A]/10 pb-2">
                  <Award className="w-4 h-4 text-[#315C4A]" />
                  <h3 className="text-sm font-bold text-[#1E2923]">Grounded Certifications</h3>
                </div>
                <ul className="space-y-2 text-xs text-[#526B5C]">
                  {certsList.map((cert, idx) => (
                    <li key={idx} className="flex items-center space-x-2">
                      <Award className="w-3.5 h-3.5 text-[#315C4A] shrink-0" />
                      <span>{cert}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        )}

        {/* Tab 2: Skills */}
        {activeTab === 'skills' && (
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-6">
            <div>
              <h3 className="text-sm font-bold text-[#1E2923] mb-3">Core Technical Skills</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {coreSkillsList.map((sk) => (
                  <div key={sk} className="p-3 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10 text-xs font-semibold text-[#1E2923]">
                    {sk}
                  </div>
                ))}
              </div>
            </div>

            <div className="border-t border-[#315C4A]/10 pt-4">
              <h3 className="text-sm font-bold text-[#1E2923] mb-3">Advanced Tools & Specializations</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                {advancedSkillsList.map((sk) => (
                  <div key={sk} className="p-3 bg-amber-50/50 rounded-xl border border-amber-200/60 text-xs font-semibold text-[#1E2923]">
                    {sk}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Tab 3: Job Roles */}
        {activeTab === 'roles' && (
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-[#1E2923]">Target Job Titles & Designations</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {jobRolesList.map((role) => (
                <div key={role} className="p-4 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10 flex items-center space-x-3">
                  <Briefcase className="w-4 h-4 text-[#315C4A]" />
                  <span className="text-xs font-bold text-[#1E2923]">{role}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 4: Projects */}
        {activeTab === 'projects' && (
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-[#1E2923]">Skill-Tailored Portfolio Projects</h3>
            <div className="space-y-3">
              {projectsList.map((proj, idx) => (
                <div key={idx} className="p-4 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10 flex items-start space-x-3">
                  <BookOpen className="w-4 h-4 text-[#315C4A] mt-0.5" />
                  <div className="text-xs">
                    <span className="font-bold text-[#1E2923] block">Project {idx + 1}</span>
                    <span className="text-[#526B5C] mt-0.5 block leading-relaxed">{proj}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 5: Certifications */}
        {activeTab === 'certifications' && (
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-4">
            <h3 className="text-sm font-bold text-[#1E2923]">Industry Recognized Certifications</h3>
            <div className="space-y-3">
              {certsList.map((cert, idx) => (
                <div key={idx} className="p-4 bg-emerald-50/50 rounded-xl border border-emerald-200/60 flex items-center space-x-3">
                  <Award className="w-4 h-4 text-emerald-700" />
                  <span className="text-xs font-bold text-emerald-900">{cert}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tab 6: Salary Insights (INR) */}
        {activeTab === 'salary' && (
          <div className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-6">
            <div>
              <span className="text-xs font-bold text-[#526B5C] uppercase block">Average Annual Salary in India</span>
              <h2 className="text-2xl font-extrabold text-[#315C4A] mt-1">{formattedSalary}</h2>
            </div>

            <div className="space-y-3 border-t border-[#315C4A]/10 pt-4">
              <h3 className="text-sm font-bold text-[#1E2923]">Salary Range by Experience Level (India)</h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {Object.keys(salaryBreakdown).length > 0 ? Object.entries(salaryBreakdown).map(([level, range]) => (
                  <div key={level} className="p-4 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10">
                    <span className="text-xs font-semibold text-[#526B5C] block">{level}</span>
                    <span className="text-base font-extrabold text-[#1E2923] mt-1 block">{range}</span>
                  </div>
                )) : <span className="text-[11px] text-[#526B5C]">Experience-level salary data is not available in the knowledge base.</span>}
              </div>
            </div>

            <div className="flex items-start space-x-2 text-[11px] text-[#526B5C] bg-[#F6F8F5] p-3 rounded-xl border border-[#315C4A]/10">
              <Info className="w-4 h-4 text-[#315C4A] shrink-0 mt-0.5" />
              <span>
                Salary figures are indicative for the Indian market and may vary based on location, tier of company, prior experience, and specific technical competencies.
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
