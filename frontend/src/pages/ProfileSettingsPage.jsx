import { useEffect, useState } from 'react'
import { KeyRound, Save, Settings as SettingsIcon, User } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { StatusBadge } from '../components/common/UI'

export default function ProfileSettingsPage() {
  const { user, isAdmin, refreshProfile } = useAuth()

  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    department: user?.department || '',
    phone: user?.phone || '',
    email_notifications: user?.email_notifications ?? true,
  })
  const [pwForm, setPwForm] = useState({
    current_password: '',
    new_password: '',
  })
  const [sysSettings, setSysSettings] = useState({
    simulator_enabled: 'true',
    simulator_interval_seconds: '5',
    allow_public_registration: 'true',
  })
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/settings')
      .then((res) => {
        const map = {}
        ;(res.data.settings || []).forEach((s) => {
          map[s.key] = s.value
        })
        setSysSettings((prev) => ({ ...prev, ...map }))
      })
      .catch(() => {})
  }, [])

  const saveProfile = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    try {
      await api.put('/auth/me', profileForm)
      await refreshProfile()
      setNotice('Profile updated successfully.')
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const changePassword = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    try {
      await api.post('/auth/change-password', pwForm)
      setPwForm({ current_password: '', new_password: '' })
      setNotice('Password changed successfully.')
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const saveSystemSettings = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    try {
      await api.put('/settings', { settings: sysSettings })
      setNotice('System settings saved.')
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900">Profile & System Settings</h1>
        <p className="text-sm text-slate-500">
          Manage your account details, security credentials, and simulation controls
        </p>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {error}
        </div>
      )}
      {notice && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs">
          {notice}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Profile Card */}
        <form
          onSubmit={saveProfile}
          className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
              <User className="w-4 h-4 text-blue-600" /> User Profile
            </h2>
            <StatusBadge label={user?.role || 'VIEWER'} />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1">Email</label>
            <input
              type="text"
              disabled
              value={user?.email || ''}
              className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-100 text-sm text-slate-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
            <input
              type="text"
              required
              value={profileForm.full_name}
              onChange={(e) =>
                setProfileForm({ ...profileForm, full_name: e.target.value })
              }
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <input
                type="text"
                value={profileForm.department}
                onChange={(e) =>
                  setProfileForm({ ...profileForm, department: e.target.value })
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
              <input
                type="text"
                value={profileForm.phone}
                onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={profileForm.email_notifications}
              onChange={(e) =>
                setProfileForm({ ...profileForm, email_notifications: e.target.checked })
              }
            />
            Receive critical alert notifications
          </label>

          <button
            type="submit"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
          >
            <Save className="w-3.5 h-3.5" /> Update Profile
          </button>
        </form>

        {/* Change Password */}
        <form
          onSubmit={changePassword}
          className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4"
        >
          <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-blue-600" /> Security & Password
          </h2>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Current Password
            </label>
            <input
              type="password"
              required
              value={pwForm.current_password}
              onChange={(e) =>
                setPwForm({ ...pwForm, current_password: e.target.value })
              }
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              New Password (min 8 chars)
            </label>
            <input
              type="password"
              required
              minLength={8}
              value={pwForm.new_password}
              onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold"
          >
            Change Password
          </button>
        </form>
      </div>

      {/* Admin System Settings */}
      {isAdmin && (
        <form
          onSubmit={saveSystemSettings}
          className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm space-y-4"
        >
          <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
            <SettingsIcon className="w-4 h-4 text-blue-600" /> Administrator System Settings
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                DEMO Sensor Simulator
              </label>
              <select
                value={sysSettings.simulator_enabled}
                onChange={(e) =>
                  setSysSettings({ ...sysSettings, simulator_enabled: e.target.value })
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="true">Enabled (DEMO/SIMULATED)</option>
                <option value="false">Disabled (Real IoT Only)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Simulator Interval (seconds)
              </label>
              <input
                type="number"
                min={2}
                value={sysSettings.simulator_interval_seconds}
                onChange={(e) =>
                  setSysSettings({
                    ...sysSettings,
                    simulator_interval_seconds: e.target.value,
                  })
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Public Registration (Viewer Role)
              </label>
              <select
                value={sysSettings.allow_public_registration}
                onChange={(e) =>
                  setSysSettings({
                    ...sysSettings,
                    allow_public_registration: e.target.value,
                  })
                }
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="true">Allowed (VIEWER only)</option>
                <option value="false">Admin-Only User Creation</option>
              </select>
            </div>
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
          >
            Save System Settings
          </button>
        </form>
      )}
    </div>
  )
}
