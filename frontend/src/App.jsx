import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { SocketProvider } from './context/SocketContext'
import AppLayout from './layouts/AppLayout'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import DashboardPage from './pages/DashboardPage'
import LiveMonitoringPage from './pages/LiveMonitoringPage'
import InspectionManagementPage from './pages/InspectionManagementPage'
import InspectionDetailsPage from './pages/InspectionDetailsPage'
import IssueManagementPage from './pages/IssueManagementPage'
import AlertsNotificationsPage from './pages/AlertsNotificationsPage'
import ReportsAnalyticsPage from './pages/ReportsAnalyticsPage'
import LocationManagementPage from './pages/LocationManagementPage'
import UserManagementPage from './pages/UserManagementPage'
import ProfileSettingsPage from './pages/ProfileSettingsPage'
import { LoadingSpinner } from './components/common/UI'

function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth()
  if (loading) return <LoadingSpinner label="Verifying session..." />
  if (!user) return <Navigate to="/login" replace />
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />
  }
  return children
}

export function AppRoutes() {
  const { user, loading } = useAuth()
  if (loading) return <LoadingSpinner label="Starting application..." />

  return (
    <Routes>
      <Route
        path="/login"
        element={
          user ? (
            <Navigate to={user.role === 'INSPECTOR' ? '/inspections' : '/dashboard'} replace />
          ) : (
            <LoginPage />
          )
        }
      />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="monitoring" element={<LiveMonitoringPage />} />
        <Route path="inspections" element={<InspectionManagementPage />} />
        <Route path="inspections/:id" element={<InspectionDetailsPage />} />
        <Route path="issues" element={<IssueManagementPage />} />
        <Route path="alerts" element={<AlertsNotificationsPage />} />
        <Route path="reports" element={<ReportsAnalyticsPage />} />
        <Route path="locations" element={<LocationManagementPage />} />
        <Route
          path="users"
          element={
            <ProtectedRoute allowedRoles={['ADMIN']}>
              <UserManagementPage />
            </ProtectedRoute>
          }
        />
        <Route path="settings" element={<ProfileSettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <AuthProvider>
        <SocketProvider>
          <AppRoutes />
        </SocketProvider>
      </AuthProvider>
    </BrowserRouter>
  )
}
