import { useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bell,
  ClipboardCheck,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Settings,
  ShieldCheck,
  Users,
  Wrench,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useSocket } from '../context/SocketContext'
import { StatusBadge } from '../components/common/UI'

export default function AppLayout() {
  const { user, isAdmin, logout } = useAuth()
  const { connected, transportMode, unreadCount, toastAlert, dismissToast } = useSocket()
  const [mobileOpen, setMobileOpen] = useState(false)
  const navigate = useNavigate()

  const navItems = [
    { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/monitoring', label: 'Live Monitoring', icon: Activity },
    { to: '/inspections', label: 'Inspections', icon: ClipboardCheck },
    { to: '/issues', label: 'Issue Tracking', icon: Wrench },
    { to: '/alerts', label: 'Alerts & Notifications', icon: Bell, badge: unreadCount },
    { to: '/reports', label: 'Reports & Analytics', icon: BarChart3 },
    { to: '/locations', label: 'Locations & Assets', icon: MapPin },
    ...(isAdmin ? [{ to: '/users', label: 'User Management', icon: Users }] : []),
    { to: '/settings', label: 'Profile & Settings', icon: Settings },
  ]

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const sidebarContent = (
    <div className="flex flex-col h-full bg-navy-800 text-slate-200 w-64">
      <div className="flex items-center gap-3 px-5 py-5 border-b border-slate-700/70">
        <div className="p-2 rounded-xl bg-blue-600 text-white shadow">
          <ShieldCheck className="w-6 h-6" />
        </div>
        <div>
          <p className="text-sm font-bold text-white leading-tight">SmartMonitor</p>
          <p className="text-[11px] text-slate-400">Inspection & Telemetry</p>
        </div>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-navy-700 hover:text-white'
                }`
              }
            >
              <span className="flex items-center gap-3">
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </span>
              {item.badge > 0 && (
                <span className="px-2 py-0.5 text-[11px] font-bold rounded-full bg-red-600 text-white">
                  {item.badge > 99 ? '99+' : item.badge}
                </span>
              )}
            </NavLink>
          )
        })}
      </nav>

      <div className="p-4 border-t border-slate-700/70 bg-navy-900/50">
        <div className="flex items-center justify-between mb-3">
          <div className="min-w-0">
            <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
          </div>
          <StatusBadge label={user?.role || 'VIEWER'} />
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-red-600 text-slate-200 hover:text-white transition-colors"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen flex bg-slate-100">
      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:block fixed inset-y-0 left-0 z-30">
        {sidebarContent}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/60"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative z-50 flex">
            {sidebarContent}
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="m-3 p-2 h-9 w-9 rounded-lg bg-white text-slate-800 shadow"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 bg-white border-b border-slate-200 px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="flex items-center gap-2">
              <span
                className={`w-2.5 h-2.5 rounded-full ${
                  connected ? 'bg-emerald-500 animate-live-dot' : 'bg-slate-400'
                }`}
              />
              <span className="text-xs font-medium text-slate-600">
                {connected
                  ? transportMode === 'polling'
                    ? 'Live Auto-Sync Active'
                    : 'Live Socket.IO Connected'
                  : 'Connecting Stream...'}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              type="button"
              onClick={() => navigate('/alerts')}
              className="relative p-2 rounded-lg text-slate-600 hover:bg-slate-100 transition-colors"
              aria-label="Alerts and notifications"
            >
              <Bell className="w-5 h-5" />
              {unreadCount > 0 && (
                <span className="absolute -top-0.5 -right-0.5 px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-red-600 text-white">
                  {unreadCount}
                </span>
              )}
            </button>
            <button
              type="button"
              onClick={() => navigate('/settings')}
              className="hidden sm:flex items-center gap-2.5 pl-3 border-l border-slate-200 text-left"
            >
              <div className="w-8 h-8 rounded-full bg-navy-800 text-white flex items-center justify-center text-xs font-bold">
                {(user?.full_name || 'U').slice(0, 2).toUpperCase()}
              </div>
              <div>
                <p className="text-xs font-semibold text-navy-900">{user?.full_name}</p>
                <p className="text-[11px] text-slate-500">{user?.role}</p>
              </div>
            </button>
          </div>
        </header>

        {/* Live Toast Alert */}
        {toastAlert && (
          <div className="fixed bottom-5 right-5 z-50 max-w-sm bg-navy-900 text-white rounded-xl shadow-2xl border border-red-500/60 p-4 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-red-400 shrink-0 mt-0.5" />
            <div className="flex-1 min-w-0">
              <p className="text-xs font-bold text-red-300 uppercase">
                Live {toastAlert.severity} Alert
              </p>
              <p className="text-sm font-semibold mt-0.5">{toastAlert.title}</p>
              <p className="text-xs text-slate-300 mt-1 line-clamp-2">{toastAlert.description}</p>
            </div>
            <button
              type="button"
              onClick={dismissToast}
              className="text-slate-400 hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
