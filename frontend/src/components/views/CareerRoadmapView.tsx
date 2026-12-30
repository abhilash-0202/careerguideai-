import React, { useState, useEffect } from 'react';
import { InteractiveRoadmapResponse, Career } from '../../types';
import { updateRoadmapProgressApi, fetchCareers, fetchUserProfileApi } from '../../services/api';
import { GitFork, CheckCircle2, Code, BookOpen, Check, Lock } from 'lucide-react';

interface CareerRoadmapViewProps {
  initialCareerId?: string;
  userDept?: string;
}

export const CareerRoadmapView: React.FC<CareerRoadmapViewProps> = ({
  initialCareerId,
}) => {
  const [selectedCareerId, setSelectedCareerId] = useState<string>('');
  const [allCareers, setAllCareers] = useState<Career[]>([]);
  const [roadmap, setRoadmap] = useState<InteractiveRoadmapResponse | null>(null);
  const [completedStages, setCompletedStages] = useState<number[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);

  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true);
      try {
        const [careersData, profData] = await Promise.all([
          fetchCareers(),
          fetchUserProfileApi().catch(() => null)
        ]);
        setAllCareers(careersData);

        // Priority Order:
        // 1. Explicit initialCareerId passed from Generate Roadmap button
        // 2. Persisted user's target career
        // 3. No hidden career default; profile completion should provide a target
        const targetId = initialCareerId || profData?.target_career_id || '';
        if (!targetId) {
          setSelectedCareerId('');
          setRoadmap(null);
          return;
        }
        setSelectedCareerId(targetId);

        // Load milestones strictly for this target career
        const milestonesMap = profData?.completed_milestones_by_career || {};
        const savedMilestones = Array.isArray(milestonesMap[targetId]) ? milestonesMap[targetId] : [];
        setCompletedStages(savedMilestones);

        const res = await updateRoadmapProgressApi({
          target_career_id: targetId,
          completed_milestones: savedMilestones
        });
        setRoadmap(res);
        const validCompleted = res.stages.filter(s => s.is_completed).map(s => s.stage_number);
        setCompletedStages(validCompleted);
      } catch (err) {
        console.error('Failed to load roadmap:', err);
      } finally {
        setIsLoading(false);
      }
    };
    loadData();
  }, [initialCareerId]);

  const handleToggleStage = async (stageNum: number) => {
    const stageObj = roadmap?.stages.find(s => s.stage_number === stageNum);
    if (stageObj?.is_locked) {
      return; // Do not toggle locked stages
    }

    const updated = completedStages.includes(stageNum)
      ? completedStages.filter(s => s !== stageNum)
      : [...completedStages, stageNum];
    
    setCompletedStages(updated);

    try {
      const res = await updateRoadmapProgressApi({
        target_career_id: selectedCareerId,
        completed_milestones: updated
      });
      setRoadmap(res);
      const newlyCompleted = res.stages.filter(s => s.is_completed).map(s => s.stage_number);
      setCompletedStages(newlyCompleted);
    } catch (err) {
      console.error('Failed to update stage completion:', err);
    }
  };

  const handleCareerChange = async (newId: string) => {
    setSelectedCareerId(newId);
    setIsLoading(true);
    try {
      const profData = await fetchUserProfileApi().catch(() => null);
      const milestonesMap = profData?.completed_milestones_by_career || {};
      const savedMilestones = Array.isArray(milestonesMap[newId]) ? milestonesMap[newId] : [];
      setCompletedStages(savedMilestones);

      const res = await updateRoadmapProgressApi({
        target_career_id: newId,
        completed_milestones: savedMilestones
      });
      setRoadmap(res);
      const validCompleted = res.stages.filter(s => s.is_completed).map(s => s.stage_number);
      setCompletedStages(validCompleted);
    } catch (err) {
      console.error('Failed to update career roadmap:', err);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#F6F8F5]">
      <div className="max-w-4xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#315C4A]/10 pb-5">
          <div>
            <div className="flex items-center space-x-2 text-xs font-semibold uppercase tracking-wider text-[#315C4A] mb-1">
              <GitFork className="w-4 h-4" />
              <span>Personalized Career Roadmap</span>
            </div>
            <h1 className="text-2xl font-bold text-[#1E2923]">Learning Roadmap & Progress</h1>
            <p className="text-sm text-[#526B5C] mt-0.5">
              Multi-stage milestone roadmap tailored to your target role and verified profile skill gaps.
            </p>
          </div>

          {/* Career Selector Dropdown */}
          <div className="w-full md:w-64">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-[#315C4A] mb-1">
              Target Career Path
            </label>
            <select
              value={selectedCareerId}
              onChange={(e) => handleCareerChange(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs font-semibold text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
            >
              {allCareers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Loading State */}
        {isLoading ? (
          <div className="h-64 bg-white/60 rounded-2xl border border-[#315C4A]/10 animate-pulse flex items-center justify-center text-xs font-semibold text-[#315C4A]">
            Generating deterministic milestone roadmap...
          </div>
        ) : !selectedCareerId ? (
          <div className="h-64 bg-white rounded-2xl border border-[#315C4A]/10 flex flex-col items-center justify-center text-center p-8">
            <h3 className="text-base font-bold text-[#1E2923]">Complete your profile first</h3>
            <p className="text-xs text-[#526B5C] mt-2 max-w-md">Your roadmap will use your profile-based best career match. No default career is selected automatically.</p>
          </div>
        ) : !roadmap ? (
          <div className="h-64 bg-white/60 rounded-2xl border border-[#315C4A]/10 flex items-center justify-center text-xs font-semibold text-[#315C4A]">
            Roadmap could not be generated yet.
          </div>
        ) : (
          <div className="space-y-6">
            {/* Overview & Progress Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {/* Active Target Career */}
              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm">
                <span className="text-[10px] uppercase font-bold text-[#526B5C]">Target Career</span>
                <h3 className="text-base font-bold text-[#1E2923] mt-1">{roadmap.target_career_name}</h3>
                <span className="inline-block mt-2 text-[10px] px-2.5 py-0.5 rounded-full bg-[#315C4A]/10 text-[#315C4A] font-bold">
                  {roadmap.match_category} ({Math.round(roadmap.compatibility_score * 100)}%)
                </span>
              </div>

              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm">
                <span className="text-[10px] uppercase font-bold text-[#526B5C]">Skill Gap Readiness</span>
                <div className="flex items-baseline space-x-2 mt-1">
                  <span className="text-2xl font-extrabold text-[#315C4A]">{roadmap.readiness_percentage}%</span>
                  <span className="text-xs text-[#526B5C]">Target Core Skills</span>
                </div>
                <div className="w-full bg-[#F6F8F5] h-2 rounded-full overflow-hidden mt-3 border border-[#315C4A]/10">
                  <div className="bg-[#315C4A] h-full transition-all duration-300 rounded-full" style={{ width: `${roadmap.readiness_percentage}%` }} />
                </div>
              </div>

              <div className="bg-white rounded-2xl p-5 border border-[#315C4A]/15 shadow-sm">
                <span className="text-[10px] uppercase font-bold text-[#526B5C]">Overall Milestone Completion</span>
                <div className="flex items-baseline space-x-2 mt-1">
                  <span className="text-2xl font-extrabold text-emerald-700">{roadmap.overall_roadmap_progress}%</span>
                  <span className="text-xs text-[#526B5C]">Stages Completed</span>
                </div>
                <div className="w-full bg-[#F6F8F5] h-2 rounded-full overflow-hidden mt-3 border border-[#315C4A]/10">
                  <div className="bg-emerald-600 h-full transition-all duration-300 rounded-full" style={{ width: `${roadmap.overall_roadmap_progress}%` }} />
                </div>
              </div>
            </div>

            {/* Sequential Stages Timeline List */}
            <div className="space-y-4">
              {roadmap.stages.map((stage) => (
                <div
                  key={stage.stage_number}
                  className={`bg-white rounded-2xl p-6 border transition-all shadow-sm ${
                    stage.is_completed
                      ? 'border-emerald-300 bg-emerald-50/20'
                      : stage.is_locked
                      ? 'border-gray-200 bg-gray-50/60 opacity-80'
                      : 'border-[#315C4A]/15'
                  }`}
                >
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex items-start space-x-4">
                      <button
                        disabled={stage.is_locked}
                        onClick={() => handleToggleStage(stage.stage_number)}
                        className={`w-7 h-7 rounded-lg flex items-center justify-center border transition-all mt-0.5 ${
                          stage.is_completed
                            ? 'bg-emerald-600 border-emerald-600 text-white'
                            : stage.is_locked
                            ? 'bg-gray-100 border-gray-300 text-gray-400 cursor-not-allowed'
                            : 'border-[#315C4A]/30 hover:border-[#315C4A] bg-white text-[#315C4A]'
                        }`}
                        title={
                          stage.is_locked
                            ? stage.lock_reason || "Stage locked"
                            : stage.is_completed
                            ? "Mark incomplete"
                            : "Mark stage complete"
                        }
                      >
                        {stage.is_completed ? (
                          <Check className="w-4 h-4 stroke-[3]" />
                        ) : stage.is_locked ? (
                          <Lock className="w-3.5 h-3.5 text-gray-400" />
                        ) : null}
                      </button>

                      <div>
                        <div className="flex items-center space-x-2">
                          <span className="text-[10px] uppercase font-bold text-[#315C4A] px-2 py-0.5 rounded bg-[#315C4A]/10">
                            Stage {stage.stage_number}
                          </span>

                          {stage.is_completed && (
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 flex items-center space-x-1">
                              <CheckCircle2 className="w-3 h-3" />
                              <span>Completed</span>
                            </span>
                          )}

                          {stage.is_locked && (
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-gray-200 text-gray-700 flex items-center space-x-1">
                              <Lock className="w-3 h-3 text-gray-500" />
                              <span>{stage.lock_reason || "Locked"}</span>
                            </span>
                          )}
                        </div>

                        <h3 className="text-base font-bold text-[#1E2923] mt-1">{stage.title}</h3>
                        <p className="text-xs text-[#526B5C] mt-1 leading-relaxed">{stage.description}</p>
                      </div>
                    </div>
                  </div>

                  {/* Skills & Projects Grid */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-5 pt-4 border-t border-[#315C4A]/10">
                    <div>
                      <span className="text-[11px] font-bold text-[#1E2923] flex items-center space-x-1 mb-2">
                        <Code className="w-3.5 h-3.5 text-[#315C4A]" />
                        <span>Target Skills</span>
                      </span>
                      <div className="flex flex-wrap gap-1.5">
                        {stage.target_skills.map((sk) => (
                          <span key={sk} className="text-[11px] px-2.5 py-1 rounded-md bg-[#F6F8F5] text-[#315C4A] border border-[#315C4A]/10 font-medium">
                            {sk}
                          </span>
                        ))}
                      </div>
                    </div>

                    <div>
                      <span className="text-[11px] font-bold text-[#1E2923] flex items-center space-x-1 mb-2">
                        <BookOpen className="w-3.5 h-3.5 text-[#315C4A]" />
                        <span>Skill-Tailored Practical Projects</span>
                      </span>
                      <ul className="space-y-1.5 text-xs text-[#526B5C]">
                        {stage.suggested_projects.map((proj, idx) => (
                          <li key={idx} className="flex items-start space-x-2">
                            <span className="text-[#315C4A] font-bold">•</span>
                            <span className="leading-snug">{proj}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
