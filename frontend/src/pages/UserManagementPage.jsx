import { useEffect, useState } from 'react'
import { Edit2, Plus, UserCheck, UserX } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { LoadingSpinner, Modal, StatusBadge } from '../components/common/UI'

export default function UserManagementPage() {
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    full_name: '',
    username: '',
    email: '',
    department: '',
    phone: '',
    role: 'INSPECTOR',
    password: '',
    is_active: true,
  })

  const loadUsers = async () => {
    try {
      const res = await api.get('/users')
      setUsers(res.data.users || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadUsers()
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm({
      full_name: '',
      username: '',
      email: '',
      department: '',
      phone: '',
      role: 'INSPECTOR',
      password: '',
      is_active: true,
    })
    setError('')
    setModalOpen(true)
  }

  const openEdit = (u) => {
    setEditing(u)
    setForm({
      full_name: u.full_name,
      username: u.username,
      email: u.email,
      department: u.department || '',
      phone: u.phone || '',
      role: u.role,
      password: '',
      is_active: u.is_active,
    })
    setError('')
    setModalOpen(true)
  }

  const saveUser = async (e) => {
    e.preventDefault()
    setError('')
    try {
      if (editing) {
        await api.put(`/users/${editing.id}`, {
          full_name: form.full_name,
          department: form.department,
          phone: form.phone,
          role: form.role,
          is_active: form.is_active,
          ...(form.password ? { password: form.password } : {}),
        })
      } else {
        await api.post('/users', form)
      }
      setModalOpen(false)
      loadUsers()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const toggleActive = async (u) => {
    setError('')
    try {
      await api.put(`/users/${u.id}`, { is_active: !u.is_active })
      loadUsers()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading user directory..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">User & Role Management</h1>
          <p className="text-sm text-slate-500">
            Manage ADMIN, INSPECTOR, and VIEWER accounts and permissions
          </p>
        </div>
        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold self-start"
        >
          <Plus className="w-4 h-4" /> Create User
        </button>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {error}
        </div>
      )}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 text-xs font-semibold text-slate-500 uppercase border-b border-slate-200">
                <th className="px-5 py-3">User</th>
                <th className="px-5 py-3">Username</th>
                <th className="px-5 py-3">Department</th>
                <th className="px-5 py-3">Role</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3.5">
                    <p className="font-semibold text-navy-900">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="px-5 py-3.5 font-mono text-xs text-slate-600">{u.username}</td>
                  <td className="px-5 py-3.5 text-slate-600">{u.department || '-'}</td>
                  <td className="px-5 py-3.5">
                    <StatusBadge label={u.role} />
                  </td>
                  <td className="px-5 py-3.5">
                    <StatusBadge label={u.is_active ? 'Active' : 'Inactive'} />
                  </td>
                  <td className="px-5 py-3.5 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => openEdit(u)}
                      className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600"
                      title="Edit user"
                    >
                      <Edit2 className="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => toggleActive(u)}
                      className="p-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-slate-600"
                      title={u.is_active ? 'Deactivate' : 'Activate'}
                    >
                      {u.is_active ? (
                        <UserX className="w-3.5 h-3.5 text-red-600" />
                      ) : (
                        <UserCheck className="w-3.5 h-3.5 text-emerald-600" />
                      )}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit ${editing.full_name}` : 'Create New User'}
      >
        {error && (
          <div className="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
            {error}
          </div>
        )}
        <form onSubmit={saveUser} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Role</label>
              <select
                value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="ADMIN">ADMIN</option>
                <option value="INSPECTOR">INSPECTOR</option>
                <option value="VIEWER">VIEWER</option>
              </select>
            </div>
          </div>

          {!editing && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Username</label>
                <input
                  type="text"
                  required
                  value={form.username}
                  onChange={(e) => setForm({ ...form, username: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
                <input
                  type="email"
                  required
                  value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <input
                type="text"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Phone</label>
              <input
                type="text"
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              {editing ? 'Reset Password (leave blank to keep current)' : 'Password (min 8 chars)'}
            </label>
            <input
              type="password"
              required={!editing}
              minLength={editing ? 0 : 8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              {editing ? 'Save Changes' : 'Create User'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
