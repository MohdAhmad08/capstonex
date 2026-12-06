import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { AppLayout } from '@/components/Layout';
import { AboutPage, FeaturesPage, LandingPage } from '@/pages/LandingPage';
import { AnimatedAuthPage, LoginPage, RegisterPage } from '@/pages/AuthPages';
import { DashboardPage } from '@/pages/DashboardPage';
import { ProfilePage } from '@/pages/ProfilePage';
import { DiscoveryPage } from '@/pages/DiscoveryPage';
import { ComparisonPage } from '@/pages/ComparisonPage';
import { ProjectDetailsPage } from '@/pages/ProjectDetailsPage';
import { EvidencePage } from '@/pages/EvidencePage';
import { ArchitecturePage } from '@/pages/ArchitecturePage';
import { MVPPage } from '@/pages/MVPPage';
import { RoadmapPage } from '@/pages/RoadmapPage';
import { MentorLabPage } from '@/pages/MentorLabPage';
import { TeamPage } from '@/pages/TeamPage';
import { KanbanPage } from '@/pages/KanbanPage';
import { GitHubPage } from '@/pages/GitHubPage';
import { SecurityPage } from '@/pages/SecurityPage';
import { RisksPage } from '@/pages/RisksPage';
import { FacultyPortalPage } from '@/pages/FacultyPortalPage';
import { AdminPage, NotificationsPage, SettingsPage } from '@/pages/PortalAdminPages';
import { LoadingSkeleton } from '@/components/ui/primitives';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 10000,
    },
  },
});

function ProtectedRoute({ children, roles }: { children: React.ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen bg-[#2A2A2A] p-8">
        <LoadingSkeleton rows={4} />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to="/dashboard" replace />;
  return <AppLayout>{children}</AppLayout>;
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="/features" element={<FeaturesPage />} />
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/auth" element={<AnimatedAuthPage />} />

            <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><ProfilePage /></ProtectedRoute>} />
            <Route path="/discovery" element={<ProtectedRoute><DiscoveryPage /></ProtectedRoute>} />
            <Route path="/comparison" element={<ProtectedRoute><ComparisonPage /></ProtectedRoute>} />
            <Route path="/projects/:projectId" element={<ProtectedRoute><ProjectDetailsPage /></ProtectedRoute>} />
            <Route path="/evidence" element={<ProtectedRoute><EvidencePage /></ProtectedRoute>} />
            <Route path="/architecture" element={<ProtectedRoute><ArchitecturePage /></ProtectedRoute>} />
            <Route path="/mvp" element={<ProtectedRoute><MVPPage /></ProtectedRoute>} />
            <Route path="/roadmap" element={<ProtectedRoute><RoadmapPage /></ProtectedRoute>} />
            <Route path="/mentor-lab" element={<ProtectedRoute><MentorLabPage /></ProtectedRoute>} />
            <Route path="/ai-mentor" element={<Navigate to="/mentor-lab" replace />} />
            <Route path="/team" element={<ProtectedRoute><TeamPage /></ProtectedRoute>} />
            <Route path="/kanban" element={<ProtectedRoute><KanbanPage /></ProtectedRoute>} />
            <Route path="/github" element={<ProtectedRoute><GitHubPage /></ProtectedRoute>} />
            <Route path="/security" element={<ProtectedRoute><SecurityPage /></ProtectedRoute>} />
            <Route path="/risks" element={<ProtectedRoute><RisksPage /></ProtectedRoute>} />
            <Route path="/faculty" element={<ProtectedRoute><FacultyPortalPage /></ProtectedRoute>} />
            <Route path="/admin" element={<ProtectedRoute roles={['ADMIN']}><AdminPage /></ProtectedRoute>} />
            <Route path="/notifications" element={<ProtectedRoute><NotificationsPage /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute><SettingsPage /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
