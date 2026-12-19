import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';

import LandingPage from './pages/LandingPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import DashboardPage from './pages/DashboardPage';
import DiscoveryPage from './pages/DiscoveryPage';
import SkillsPage from './pages/SkillsPage';
import AssessmentPage from './pages/AssessmentPage';
import SkillVerificationTestPage from './pages/SkillVerificationTestPage';
import CodingAssessmentPage from './pages/CodingAssessmentPage';
import CommunicationAssessmentPage from './pages/CommunicationAssessmentPage';
import VoiceAssessmentPage from './pages/VoiceAssessmentPage';
import AssessmentResultsPage from './pages/AssessmentResultsPage';
import CareerRolesPage from './pages/CareerRolesPage';
import RoadmapPage from './pages/RoadmapPage';
import ProjectsPage from './pages/ProjectsPage';
import ProgressPage from './pages/ProgressPage';
import OpportunitiesPage from './pages/OpportunitiesPage';
import AdminPage from './pages/AdminPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Student-Only Routes */}
          <Route
            path="/dashboard"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/discovery"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <DiscoveryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/skills"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <SkillsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <AssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/skill-test"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <SkillVerificationTestPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/coding"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <CodingAssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/communication"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <CommunicationAssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/voice"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <VoiceAssessmentPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/assessment/results"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <AssessmentResultsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/career-roles"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <CareerRolesPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/roadmap"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <RoadmapPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/projects"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <ProjectsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/progress"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <ProgressPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/opportunities"
            element={
              <ProtectedRoute allowedRoles={['student']}>
                <OpportunitiesPage />
              </ProtectedRoute>
            }
          />

          {/* Admin-Only Routes */}
          <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
          <Route
            path="/admin/dashboard"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="dashboard" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/students"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="students" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/skills"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="skills" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/coding-questions"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="coding-questions" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/communication-questions"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="communication-questions" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/voice-questions"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="voice-questions" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/analytics"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="analytics" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/roles"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="roles" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/resources"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="resources" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/projects"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="projects" />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/opportunities"
            element={
              <ProtectedRoute allowedRoles={['admin']}>
                <AdminPage section="opportunities" />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
