import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { CameraAnalysisPage } from "./pages/CameraAnalysisPage";
import { CompaniesPage } from "./pages/CompaniesPage";
import { CsvManagementPage } from "./pages/CsvManagementPage";
import { DailyPerformancePage } from "./pages/DailyPerformancePage";
import { DashboardPage } from "./pages/DashboardPage";
import { DepartmentsPage } from "./pages/DepartmentsPage";
import { DiversityPage } from "./pages/DiversityPage";
import { EmployeesPage } from "./pages/EmployeesPage";
import { HrReviewsPage } from "./pages/HrReviewsPage";
import { LoginPage } from "./pages/LoginPage";
import { ProjectsPage } from "./pages/ProjectsPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ResumeAnalysisPage } from "./pages/ResumeAnalysisPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TrainingPage } from "./pages/TrainingPage";

function ProtectedRoutes() {
  const { user, loading } = useAuth();
  if (loading) return <div style={{ padding: 40 }}>Loading session...</div>;
  if (!user) return <LoginPage />;

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/companies" element={<CompaniesPage />} />
        <Route path="/employees" element={<EmployeesPage />} />
        <Route path="/departments" element={<DepartmentsPage />} />
        <Route path="/projects" element={<ProjectsPage />} />
        <Route path="/daily-performance" element={<DailyPerformancePage />} />
        <Route path="/camera-analysis" element={<CameraAnalysisPage />} />
        <Route path="/csv-management" element={<CsvManagementPage />} />
        <Route path="/resume-analysis" element={<ResumeAnalysisPage />} />
        <Route path="/recommendations" element={<RecommendationsPage />} />
        <Route path="/diversity" element={<DiversityPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/training" element={<TrainingPage />} />
        <Route path="/hr-reviews" element={<HrReviewsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <ProtectedRoutes />
      </BrowserRouter>
    </AuthProvider>
  );
}
