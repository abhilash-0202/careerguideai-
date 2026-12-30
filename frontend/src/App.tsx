import React, { useState, useEffect } from 'react';
import { AppShell } from './components/layout/AppShell';
import { AuthPage } from './components/auth/AuthPage';
import { User } from './types';
import { fetchCurrentUser, logoutUser } from './services/api';

export const App: React.FC = () => {
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [isLoadingAuth, setIsLoadingAuth] = useState<boolean>(true);

  useEffect(() => {
    const checkSession = async () => {
      const token = localStorage.getItem('careerguide_auth_token');
      if (!token) {
        setIsLoadingAuth(false);
        setIsAuthenticated(false);
        return;
      }
      try {
        const user = await fetchCurrentUser();
        setCurrentUser(user);
        setIsAuthenticated(true);
      } catch (err) {
        console.warn('Session verification failed, logging out:', err);
        localStorage.removeItem('careerguide_auth_token');
        localStorage.removeItem('careerguide_user_profile');
        setIsAuthenticated(false);
        setCurrentUser(null);
      } finally {
        setIsLoadingAuth(false);
      }
    };
    checkSession();
  }, []);

  const handleLoginSuccess = (user: User, _token: string, isNewUser = false) => {
    setCurrentUser(user);
    // A newly created account starts at Profile once. Existing accounts go
    // directly to the chatbot; profile completion is never required for access.
    localStorage.setItem('careerguide_new_user', isNewUser ? 'true' : 'false');
    setIsAuthenticated(true);
  };

  const handleLogout = async () => {
    try {
      await logoutUser();
    } catch {
      // Ignore network failure on logout
    }
    localStorage.removeItem('careerguide_auth_token');
    localStorage.removeItem('careerguide_user_profile');
    setIsAuthenticated(false);
    setCurrentUser(null);
  };

  if (isLoadingAuth) {
    return (
      <div className="h-screen w-screen flex items-center justify-center bg-[#F6F8F5]">
        <div className="text-xs font-semibold text-[#315C4A]">Initializing CareerGuide Shell...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <AuthPage onLoginSuccess={handleLoginSuccess} />;
  }

  const isNewUser = localStorage.getItem('careerguide_new_user') === 'true';
  return <AppShell currentUser={currentUser} onLogout={handleLogout} startAtProfile={isNewUser} />;
};

export default App;
