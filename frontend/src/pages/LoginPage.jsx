import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Lock, Mail, ShieldCheck, ArrowRight, KeyRound } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { getErrorMessage } from '../services/api'

const DEMO_ACCOUNTS = [
  { label: 'Admin Demo', email: 'admin@smartmonitor.io', password: 'Admin@123', role: 'ADMIN' },
  { label: 'Inspector Demo', email: 'inspector1@smartmonitor.io', password: 'Inspector@123', role: 'INSPECTOR' },
  { label: 'Viewer Demo', email: 'viewer@smartmonitor.io', password: 'Viewer@123', role: 'VIEWER' },
]

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const loggedUser = await login(identifier, password)
      if (loggedUser.role === 'INSPECTOR') {
        navigate('/inspections')
      } else {
        navigate('/dashboard')
      }
    } catch (err) {
      setError(getErrorMessage(err, 'Login failed'))
    } finally {
      setSubmitting(false)
    }
  }

  const fillDemo = (acc) => {
    setIdentifier(acc.email)
    setPassword(acc.password)
    setError('')
  }

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-slate-100">
      <div className="lg:w-1/2 bg-navy-800 text-white p-8 sm:p-12 flex flex-col justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-blue-600 shadow-lg">
              <ShieldCheck className="w-7 h-7 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">SmartMonitor</h1>
              <p className="text-xs text-slate-400">Real-Time Monitoring & Inspection Platform</p>
            </div>
          </div>

          <div className="mt-12 max-w-md">
            <h2 className="text-3xl font-bold leading-tight">
              Centralized Facility Telemetry & Digital Inspections
            </h2>
            <p className="mt-4 text-sm text-slate-300 leading-relaxed">
              Monitor live operational conditions, execute digital safety checklists with photographic evidence, track corrective actions, and export audit-ready reports.
            </p>
          </div>
        </div>

        <div className="mt-10 bg-navy-900/70 border border-slate-700 rounded-xl p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-blue-400 mb-3 flex items-center gap-1.5">
            <KeyRound className="w-3.5 h-3.5" /> Quick Demo Credentials (Click to Autofill)
          </p>
          <div className="grid sm:grid-cols-3 gap-2.5">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.role}
                type="button"
                onClick={() => fillDemo(acc)}
                className="text-left p-2.5 rounded-lg bg-navy-800 hover:bg-blue-600/30 border border-slate-700 hover:border-blue-400 transition-colors"
              >
                <p className="text-xs font-bold text-white">{acc.role}</p>
                <p className="text-[11px] text-slate-300 truncate">{acc.email}</p>
                <p className="text-[11px] text-slate-400">{acc.password}</p>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-lg border border-slate-200 p-8">
          <h2 className="text-2xl font-bold text-navy-900">Sign in to your account</h2>
          <p className="mt-1 text-sm text-slate-500">
            Enter your email or username to access the monitoring console.
          </p>

          {error && (
            <div className="mt-4 p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                Email or Username
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="text"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="admin@smartmonitor.io"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="block text-xs font-semibold text-slate-700">
                  Password
                </label>
                <Link
                  to="/forgot-password"
                  className="text-xs font-medium text-blue-600 hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold text-sm transition-colors"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500">
            Need a Viewer account?{' '}
            <Link to="/register" className="text-blue-600 font-semibold hover:underline">
              Register here
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
