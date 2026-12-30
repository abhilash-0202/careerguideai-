import React, { useState, useEffect, useRef } from 'react';
import { UserProfile } from '../../types';
import { 
  fetchUserProfileApi, 
  updateUserProfileApi, 
  fetchCurrentUser, 
  updateCurrentUserApi 
} from '../../services/api';
import { User as UserIcon, X, Save, CheckCircle2, Lock, Mail, Building2, Code, Heart } from 'lucide-react';

interface ProfileViewProps { onProfileSaved?: () => void; }

export const ProfileView: React.FC<ProfileViewProps> = ({ onProfileSaved }) => {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string>('');

  // Editable Form State
  const [fullName, setFullName] = useState<string>('');
  const [email, setEmail] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const [department, setDepartment] = useState<string>('');
  const [skills, setSkills] = useState<string[]>([]);
  const [interests, setInterests] = useState<string[]>([]);

  // Input fields for adding tags
  const [newSkill, setNewSkill] = useState<string>('');
  const [newInterest, setNewInterest] = useState<string>('');

  // Keep the latest draft values available to the save handler. This avoids a
  // first-click save race when a user adds a skill/interest immediately before
  // pressing Save.
  const draftRef = useRef({
    fullName: '',
    email: '',
    department: '',
    skills: [] as string[],
    interests: [] as string[],
  });

  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true);
      try {
        const [userProf, authUser] = await Promise.all([
          fetchUserProfileApi(),
          fetchCurrentUser().catch(() => null)
        ]);
        setProfile(userProf);

        setFullName(authUser?.name || 'Student');
        setEmail(authUser?.email || '');
        setDepartment(userProf.department || '');
        
        // Merge confirmed and developing skills into one single skills list if present
        const mergedSkills = [...new Set([...(userProf.skills || []), ...(userProf.developing_skills || [])])];
        setSkills(mergedSkills);
        setInterests(userProf.interests || []);
        draftRef.current = {
          fullName: authUser?.name || 'Student',
          email: authUser?.email || '',
          department: userProf.department || '',
          skills: mergedSkills,
          interests: userProf.interests || [],
        };
      } catch (err) {
        console.error('Failed to load profile data:', err);
      } finally {
        setIsLoading(false);
      }
    };
    loadData();
  }, []);

  const handleSaveAll = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (isSaving) return;

    // Read from the ref so the exact latest draft is sent even when Save is
    // clicked immediately after Add Skill/Add Interest.
    const draft = { ...draftRef.current };
    setIsSaving(true);
    setSuccessMessage('');

    try {
      if (!draft.department.trim()) {
        throw new Error('Please enter your department / branch.');
      }
      if (!draft.skills.length) {
        throw new Error('Please add at least one skill before saving your profile.');
      }
      if (!draft.interests.length) {
        throw new Error('Please add at least one area of interest before saving your profile.');
      }

      // Save the career-profile data first. This is the data used by matching,
      // recommendations, chat context, and the roadmap.
      const updatedProf = await updateUserProfileApi({
        department: draft.department.trim(),
        skills: [...draft.skills],
        interests: [...draft.interests],
      });

      // The backend returns the canonical, persisted skill labels (for example
      // "html" -> "HTML5"). Do not compare raw user text with canonical labels
      // and issue a false second save request.

      // Update account credentials after the profile has been persisted.
      const authUpdates: { name?: string; email?: string; password?: string } = {
        name: draft.fullName.trim(),
        email: draft.email.trim(),
      };
      if (password.trim().length > 0) authUpdates.password = password.trim();
      const updatedUser = await updateCurrentUserApi(authUpdates);
      localStorage.setItem('careerguide_user_profile', JSON.stringify(updatedUser));

      setProfile(updatedProf);
      const mergedSavedSkills = [...new Set([...(updatedProf.skills || []), ...(updatedProf.developing_skills || [])])];
      setSkills(mergedSavedSkills);
      setInterests(updatedProf.interests || []);
      draftRef.current = { ...draft, skills: mergedSavedSkills, interests: updatedProf.interests || [] };
      setPassword('');
      setSuccessMessage('Profile saved successfully! Your career recommendations are ready.');
      onProfileSaved?.();
      setTimeout(() => setSuccessMessage(''), 4000);
    } catch (err: any) {
      alert(`Save Failed: ${err?.response?.data?.detail || err?.message || 'Unable to save profile.'}`);
    } finally {
      setIsSaving(false);
    }
  };

  const handleAddSkill = () => {
    const skillVal = newSkill.replace(/\s+/g, ' ').trim();
    if (!skillVal) return;

    const exists = draftRef.current.skills.some(
      s => s.trim().toLocaleLowerCase() === skillVal.toLocaleLowerCase()
    );
    if (!exists) {
      const nextSkills = [...draftRef.current.skills, skillVal];
      draftRef.current.skills = nextSkills;
      setSkills(nextSkills);
    }
    setNewSkill('');
  };

  const handleRemoveSkill = (skillToRemove: string) => {
    const nextSkills = draftRef.current.skills.filter(
      s => s.trim().toLocaleLowerCase() !== skillToRemove.trim().toLocaleLowerCase()
    );
    draftRef.current.skills = nextSkills;
    setSkills(nextSkills);
  };

  const handleAddInterest = () => {
    const intVal = newInterest.replace(/\s+/g, ' ').trim();
    if (!intVal) return;

    const exists = draftRef.current.interests.some(
      i => i.trim().toLocaleLowerCase() === intVal.toLocaleLowerCase()
    );
    if (!exists) {
      const nextInterests = [...draftRef.current.interests, intVal];
      draftRef.current.interests = nextInterests;
      setInterests(nextInterests);
    }
    setNewInterest('');
  };

  const handleRemoveInterest = (intToRemove: string) => {
    const nextInterests = draftRef.current.interests.filter(
      i => i.trim().toLocaleLowerCase() !== intToRemove.trim().toLocaleLowerCase()
    );
    draftRef.current.interests = nextInterests;
    setInterests(nextInterests);
  };


  if (isLoading || !profile) {
    return (
      <div className="flex-1 flex items-center justify-center bg-[#F6F8F5]">
        <div className="text-xs font-semibold text-[#315C4A] animate-pulse">
          Loading My Profile...
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-6 bg-[#F6F8F5]">
      <div className="max-w-3xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[#315C4A]/10 pb-5">
          <div>
            <div className="flex items-center space-x-2 text-xs font-semibold uppercase tracking-wider text-[#315C4A] mb-1">
              <UserIcon className="w-4 h-4" />
              <span>Account & Profile Settings</span>
            </div>
            <h1 className="text-2xl font-bold text-[#1E2923]">My Profile</h1>
            <p className="text-sm text-[#526B5C] mt-0.5">
              Update your account credentials, department/branch, skills, and areas of interest.
            </p>
          </div>

          <button
            onClick={() => handleSaveAll()}
            disabled={isSaving}
            className="px-5 py-2 bg-[#315C4A] hover:bg-[#254739] text-white text-xs font-semibold rounded-xl shadow-sm transition-all flex items-center space-x-2 shrink-0 self-start md:self-center disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            <span>{isSaving ? 'Saving Changes...' : 'Save Profile'}</span>
          </button>
        </div>

        {/* Success Toast / Notification */}
        {successMessage && (
          <div className="p-4 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs font-semibold flex items-center space-x-2 animate-fadeIn">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>{successMessage}</span>
          </div>
        )}

        {/* Main Editable Profile Form */}
        <form onSubmit={handleSaveAll} className="bg-white rounded-2xl p-6 border border-[#315C4A]/15 shadow-sm space-y-6">
          {/* Section 1: Account Information */}
          <div className="space-y-4 border-b border-[#315C4A]/10 pb-6">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] flex items-center space-x-2">
              <UserIcon className="w-4 h-4" />
              <span>Account Credentials</span>
            </h2>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Full Name */}
              <div>
                <label className="block text-xs font-semibold text-[#1E2923] mb-1">
                  Full Name
                </label>
                <div className="relative">
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => { setFullName(e.target.value); draftRef.current.fullName = e.target.value; }}
                    placeholder="e.g. Chinmai Sharma"
                    className="w-full pl-3.5 pr-4 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs font-medium text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
                  />
                </div>
              </div>

              {/* Email Address */}
              <div>
                <label className="block text-xs font-semibold text-[#1E2923] mb-1">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="w-3.5 h-3.5 absolute right-3 top-1/2 -translate-y-1/2 text-[#526B5C]/60" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => { setEmail(e.target.value); draftRef.current.email = e.target.value; }}
                    placeholder="user@example.com"
                    className="w-full pl-3.5 pr-9 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs font-medium text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
                  />
                </div>
              </div>

              {/* Password */}
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-[#1E2923] mb-1">
                  Password <span className="text-[#526B5C] font-normal">(Leave blank to keep unchanged)</span>
                </label>
                <div className="relative max-w-md">
                  <Lock className="w-3.5 h-3.5 absolute right-3 top-1/2 -translate-y-1/2 text-[#526B5C]/60" />
                  <input
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••••"
                    className="w-full pl-3.5 pr-9 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs font-medium text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Section 2: Academic Background */}
          <div className="space-y-4 border-b border-[#315C4A]/10 pb-6">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] flex items-center space-x-2">
              <Building2 className="w-4 h-4" />
              <span>Department / Branch</span>
            </h2>

            <div>
              <input
                type="text"
                required
                value={department}
                onChange={(e) => { setDepartment(e.target.value); draftRef.current.department = e.target.value; }}
                placeholder="e.g. Computer Science Engineering, Information Technology"
                className="w-full max-w-md px-3.5 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs font-medium text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
              />
            </div>
          </div>

          {/* Section 3: Skills List */}
          <div className="space-y-3 border-b border-[#315C4A]/10 pb-6">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] flex items-center space-x-2">
              <Code className="w-4 h-4" />
              <span>Skills ({skills.length})</span>
            </h2>

            <div className="flex flex-wrap gap-2 p-3 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10 min-h-[52px] items-center">
              {skills.length === 0 ? (
                <span className="text-xs text-[#526B5C] italic">No skills added yet.</span>
              ) : (
                skills.map((s) => (
                  <span key={s} className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-lg bg-[#315C4A]/10 text-[#315C4A] text-xs font-semibold border border-[#315C4A]/20">
                    <span>{s}</span>
                    <button type="button" onClick={() => handleRemoveSkill(s)} className="hover:text-red-700">
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))
              )}
            </div>

            <div className="flex space-x-2 max-w-md">
              <input
                type="text"
                placeholder="Add your skill e.g. Java, React, Communication..."
                value={newSkill}
                onChange={(e) => setNewSkill(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    handleAddSkill();
                  }
                }}
                className="flex-1 px-3.5 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
              />
              <button
                type="button"
                onClick={handleAddSkill}
                className="px-4 py-2 bg-[#315C4A] text-white rounded-xl text-xs font-semibold hover:bg-[#254739] transition-colors shrink-0"
              >
                Add Skill
              </button>
            </div>
          </div>

          {/* Section 4: Areas of Interest List */}
          <div className="space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#315C4A] flex items-center space-x-2">
              <Heart className="w-4 h-4" />
              <span>Areas of Interest ({interests.length})</span>
            </h2>

            <div className="flex flex-wrap gap-2 p-3 bg-[#F6F8F5] rounded-xl border border-[#315C4A]/10 min-h-[52px] items-center">
              {interests.length === 0 ? (
                <span className="text-xs text-[#526B5C] italic">No areas of interest added yet.</span>
              ) : (
                interests.map((i) => (
                  <span key={i} className="inline-flex items-center space-x-1.5 px-3 py-1 rounded-lg bg-emerald-100 text-emerald-900 text-xs font-semibold border border-emerald-200">
                    <span>{i}</span>
                    <button type="button" onClick={() => handleRemoveInterest(i)} className="hover:text-red-700">
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))
              )}
            </div>

            <div className="flex space-x-2 max-w-md">
              <input
                type="text"
                placeholder="Add your interest e.g. Web Development, Design, Healthcare..."
                value={newInterest}
                onChange={(e) => setNewInterest(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    handleAddInterest();
                  }
                }}
                className="flex-1 px-3.5 py-2 bg-white border border-[#315C4A]/20 rounded-xl text-xs text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]/30"
              />
              <button
                type="button"
                onClick={handleAddInterest}
                className="px-4 py-2 bg-[#315C4A] text-white rounded-xl text-xs font-semibold hover:bg-[#254739] transition-colors shrink-0"
              >
                Add Interest
              </button>
            </div>
          </div>


          {/* Form Actions */}
          <div className="pt-4 border-t border-[#315C4A]/10 flex justify-end">
            <button
              type="submit"
              disabled={isSaving}
              className="px-6 py-2.5 bg-[#315C4A] hover:bg-[#254739] text-white text-xs font-semibold rounded-xl shadow-sm transition-all flex items-center space-x-2 disabled:opacity-50"
            >
              <Save className="w-4 h-4" />
              <span>{isSaving ? 'Saving Changes...' : 'Save Profile & Update Matches'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
