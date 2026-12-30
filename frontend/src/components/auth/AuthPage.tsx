import React, { useState } from 'react';
import { User } from '../../types';
import { loginUser, signupUser } from '../../services/api';
import { ArrowRight, Lock, Mail, User as UserIcon, AlertCircle } from 'lucide-react';

interface AuthPageProps {
  onLoginSuccess: (user: User, token: string, isNewUser?: boolean) => void;
}

export const AuthPage: React.FC<AuthPageProps> = ({ onLoginSuccess }) => {
  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [errorMsg, setErrorMsg] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg('');

    if (!email.trim() || !password.trim()) {
      setErrorMsg('Please enter both email and password.');
      return;
    }

    if (mode === 'signup') {
      if (!name.trim()) {
        setErrorMsg('Please enter your full name.');
        return;
      }
      if (password.length < 6) {
        setErrorMsg('Password must be at least 6 characters.');
        return;
      }
      if (password !== confirmPassword) {
        setErrorMsg('Passwords do not match.');
        return;
      }
    }

    setIsLoading(true);

    try {
      if (mode === 'login') {
        const resp = await loginUser({ email: email.trim(), password });
        localStorage.setItem('careerguide_auth_token', resp.access_token);
        localStorage.setItem('careerguide_user_profile', JSON.stringify(resp.user));
        onLoginSuccess(resp.user, resp.access_token, false);
      } else {
        const resp = await signupUser({
          name: name.trim(),
          email: email.trim(),
          password,
        });
        localStorage.setItem('careerguide_auth_token', resp.access_token);
        localStorage.setItem('careerguide_user_profile', JSON.stringify(resp.user));
        onLoginSuccess(resp.user, resp.access_token, true);
      }
    } catch (err: any) {
      console.error('Auth error:', err);
      const msg = err?.response?.data?.detail || err?.message || 'Authentication failed. Please check your credentials.';
      setErrorMsg(msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-screen flex items-center justify-center bg-[#F6F8F5] p-4 font-sans">
      <div className="max-w-4xl w-full grid grid-cols-1 md:grid-cols-2 rounded-2xl bg-white border border-[#315C4A]/20 shadow-xl overflow-hidden">
        {/* Left Panel: Simple Branding */}
        <div className="p-8 bg-[#315C4A] text-white flex flex-col justify-between relative overflow-hidden">
          <div className="relative z-10 flex flex-col justify-center h-full">
            <div className="flex items-center space-x-2.5 mb-8">
              <div className="w-10 h-10 rounded-xl bg-white/20 backdrop-blur-md flex items-center justify-center font-bold text-lg text-white">
                CG
              </div>
              <span className="text-xl font-bold tracking-tight">CareerGuide AI</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight mb-3">
              Your Career, Guided.
            </h1>
            <p className="text-sm text-white/80 leading-relaxed max-w-sm">
              Personalized career guidance, skill analysis, roadmaps, and resume-based recommendations in one place.
            </p>
          </div>
        </div>

        {/* Right Panel: Auth Form */}
        <div className="p-8 flex flex-col justify-center bg-white">
          <div className="flex items-center justify-between mb-6 border-b border-[#315C4A]/10 pb-3">
            <button
              onClick={() => { setMode('login'); setErrorMsg(''); }}
              className={`text-sm font-semibold pb-1 transition-colors relative ${
                mode === 'login' ? 'text-[#315C4A]' : 'text-[#526B5C] hover:text-[#1E2923]'
              }`}
            >
              Log In
              {mode === 'login' && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-[#315C4A]" />}
            </button>

            <button
              onClick={() => { setMode('signup'); setErrorMsg(''); }}
              className={`text-sm font-semibold pb-1 transition-colors relative ${
                mode === 'signup' ? 'text-[#315C4A]' : 'text-[#526B5C] hover:text-[#1E2923]'
              }`}
            >
              Sign Up
              {mode === 'signup' && <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-[#315C4A]" />}
            </button>
          </div>

          {errorMsg && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 flex items-start space-x-2 text-xs text-red-700">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <div>
                <label className="block text-xs font-semibold text-[#1E2923] mb-1">Full Name</label>
                <div className="relative">
                  <UserIcon className="w-4 h-4 text-[#526B5C] absolute left-3 top-2.5" />
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Alex Johnson"
                    className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-[#315C4A]/30 bg-[#F6F8F5] text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-[#1E2923] mb-1">Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-[#526B5C] absolute left-3 top-2.5" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@university.edu"
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-[#315C4A]/30 bg-[#F6F8F5] text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#1E2923] mb-1">Password</label>
              <div className="relative">
                <Lock className="w-4 h-4 text-[#526B5C] absolute left-3 top-2.5" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-[#315C4A]/30 bg-[#F6F8F5] text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
                />
              </div>
            </div>

            {mode === 'signup' && (
              <>
                <div>
                  <label className="block text-xs font-semibold text-[#1E2923] mb-1">Confirm Password</label>
                  <div className="relative">
                    <Lock className="w-4 h-4 text-[#526B5C] absolute left-3 top-2.5" />
                    <input
                      type="password"
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      placeholder="••••••••"
                      className="w-full pl-9 pr-3 py-2 text-xs rounded-lg border border-[#315C4A]/30 bg-[#F6F8F5] text-[#1E2923] focus:outline-none focus:ring-2 focus:ring-[#315C4A]"
                    />
                  </div>
                </div>
              </>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full mt-2 py-2.5 px-4 bg-[#315C4A] hover:bg-[#25483a] text-white text-xs font-semibold rounded-lg shadow-sm transition-colors flex items-center justify-center space-x-2 disabled:opacity-50"
            >
              {isLoading ? (
                <span>Processing...</span>
              ) : (
                <>
                  <span>{mode === 'login' ? 'Sign In to Account' : 'Create Free Account'}</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          <p className="text-[11px] text-[#526B5C] text-center mt-6">
            By signing in, you accept CareerGuide's privacy-first session guidelines.
          </p>
        </div>
      </div>
    </div>
  );
};
