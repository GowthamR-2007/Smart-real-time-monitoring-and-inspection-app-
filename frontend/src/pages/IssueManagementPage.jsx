import { useEffect, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { AlertOctagon, Camera, Clock, History, Plus, Wrench } from 'lucide-react'
import api, { getErrorMessage, getProtectedFileUrl } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { EmptyState, LoadingSpinner, Modal, StatusBadge } from '../components/common/UI'

export default function IssueManagementPage() {
  const { canWriteOperations } = useAuth()
  const routerLoc = useLocation()
  const [issues, setIssues] = useState([])
  const [locations, setLocations] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)

  const [statusFilter, setStatusFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [overdueOnly, setOverdueOnly] = useState(false)

  const [createOpen, setCreateOpen] = useState(false)
  const [selectedIssue, setSelectedIssue] = useState(null)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    title: '',
    description: '',
    category: 'Equipment Defect',
    severity: 'Medium',
    location_id: '',
    asset_id: '',
    inspection_id: '',
    assigned_to: '',
    due_date: '',
  })

  const [updateForm, setUpdateForm] = useState({
    status: '',
    severity: '',
    assigned_to: '',
    comment: '',
  })

  const loadAll = async () => {
    try {
      const [issRes, locRes, usrRes] = await Promise.all([
        api.get('/issues', {
          params: {
            ...(statusFilter ? { status: statusFilter } : {}),
            ...(severityFilter ? { severity: severityFilter } : {}),
            ...(overdueOnly ? { overdue_only: 'true' } : {}),
          },
        }),
        api.get('/locations?include_assets=true'),
        api.get('/users'),
      ])
      setIssues(issRes.data.issues || [])
      setLocations(locRes.data.locations || [])
      setUsers(usrRes.data.users || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [statusFilter, severityFilter, overdueOnly])

  useEffect(() => {
    if (routerLoc.state?.prefill && canWriteOperations) {
      setForm((prev) => ({ ...prev, ...routerLoc.state.prefill }))
      setCreateOpen(true)
    }
  }, [routerLoc.state])

  const openDetails = (issue) => {
    setSelectedIssue(issue)
    setUpdateForm({
      status: issue.status,
      severity: issue.severity,
      assigned_to: issue.assigned_to || '',
      comment: '',
    })
    setError('')
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/issues', {
        ...form,
        location_id: Number(form.location_id),
        asset_id: form.asset_id ? Number(form.asset_id) : null,
        inspection_id: form.inspection_id ? Number(form.inspection_id) : null,
        assigned_to: form.assigned_to ? Number(form.assigned_to) : null,
        due_date: form.due_date || null,
      })
      setCreateOpen(false)
      setForm({
        title: '',
        description: '',
        category: 'Equipment Defect',
        severity: 'Medium',
        location_id: '',
        asset_id: '',
        inspection_id: '',
        assigned_to: '',
        due_date: '',
      })
      loadAll()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const handleUpdate = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await api.put(`/issues/${selectedIssue.id}`, {
        status: updateForm.status,
        severity: updateForm.severity,
        assigned_to: updateForm.assigned_to ? Number(updateForm.assigned_to) : null,
        comment: updateForm.comment,
      })
      setSelectedIssue(res.data.issue)
      setUpdateForm((p) => ({ ...p, comment: '' }))
      loadAll()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const handlePhotoUpload = async (file) => {
    if (!file || !selectedIssue) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      const res = await api.post(`/issues/${selectedIssue.id}/upload`, fd)
      setSelectedIssue(res.data.issue)
      loadAll()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading issues..." />

  const criticalOpen = issues.filter(
    (i) => i.severity === 'Critical' && !['Resolved', 'Closed'].includes(i.status)
  )
  const overdueList = issues.filter((i) => i.is_overdue)

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Issue & Defect Management</h1>
          <p className="text-sm text-slate-500">
            Track defects, assign corrective actions, and audit full status history
          </p>
        </div>

        {canWriteOperations && (
          <button
            type="button"
            onClick={() => {
              setError('')
              setCreateOpen(true)
            }}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold self-start"
          >
            <Plus className="w-4 h-4" /> Report Issue
          </button>
        )}
      </div>

      {/* Prominent Critical & Overdue Banner */}
      {(criticalOpen.length > 0 || overdueList.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {criticalOpen.length > 0 && (
            <div className="p-4 rounded-xl bg-red-50 border border-red-200 flex items-center gap-3">
              <AlertOctagon className="w-6 h-6 text-red-600 shrink-0" />
              <div>
                <p className="text-xs font-bold uppercase text-red-800">
                  {criticalOpen.length} Active Critical Issue(s)
                </p>
                <p className="text-xs text-red-700 mt-0.5">
                  Immediate corrective engineering action required.
                </p>
              </div>
            </div>
          )}
          {overdueList.length > 0 && (
            <div className="p-4 rounded-xl bg-orange-50 border border-orange-200 flex items-center gap-3">
              <Clock className="w-6 h-6 text-orange-600 shrink-0" />
              <div>
                <p className="text-xs font-bold uppercase text-orange-800">
                  {overdueList.length} Overdue Issue(s)
                </p>
                <p className="text-xs text-orange-700 mt-0.5">
                  Target remediation due dates have passed.
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center gap-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
        >
          <option value="">All Statuses</option>
          {['Open', 'Assigned', 'In Progress', 'Resolved', 'Closed'].map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
        >
          <option value="">All Severities</option>
          {['Low', 'Medium', 'High', 'Critical'].map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => setOverdueOnly(e.target.checked)}
            className="rounded border-slate-300 text-blue-600"
          />
          Overdue Only
        </label>
      </div>

      {/* Table */}
      {issues.length === 0 ? (
        <EmptyState title="No issues found" description="All clear under current filters." icon={Wrench} />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-50 text-xs font-semibold text-slate-500 uppercase border-b border-slate-200">
                  <th className="px-5 py-3">Code</th>
                  <th className="px-5 py-3">Title & Category</th>
                  <th className="px-5 py-3">Location</th>
                  <th className="px-5 py-3">Assignee</th>
                  <th className="px-5 py-3">Due Date</th>
                  <th className="px-5 py-3">Severity</th>
                  <th className="px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {issues.map((iss) => (
                  <tr
                    key={iss.id}
                    onClick={() => openDetails(iss)}
                    className={`cursor-pointer transition-colors ${
                      iss.severity === 'Critical' && !['Resolved', 'Closed'].includes(iss.status)
                        ? 'bg-red-50/40 hover:bg-red-50/70'
                        : 'hover:bg-slate-50'
                    }`}
                  >
                    <td className="px-5 py-3.5 font-mono text-xs font-semibold text-blue-700">
                      {iss.issue_code}
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-navy-900">{iss.title}</p>
                      <p className="text-xs text-slate-500">{iss.category}</p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-700">{iss.location_name}</td>
                    <td className="px-5 py-3.5 text-slate-700">
                      {iss.assignee_name || 'Unassigned'}
                    </td>
                    <td className="px-5 py-3.5 text-xs">
                      <span className={iss.is_overdue ? 'text-red-600 font-bold' : 'text-slate-600'}>
                        {iss.due_date || '-'}
                        {iss.is_overdue && ' (OVERDUE)'}
                      </span>
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge label={iss.severity} />
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge label={iss.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Report Issue Modal */}
      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Report New Issue">
        {error && (
          <div className="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
            {error}
          </div>
        )}
        <form onSubmit={handleCreate} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Issue Title</label>
            <input
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Description</label>
            <textarea
              rows={3}
              required
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
              <input
                type="text"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Severity</label>
              <select
                value={form.severity}
                onChange={(e) => setForm({ ...form, severity: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
                <option value="Critical">Critical</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Location</label>
              <select
                required
                value={form.location_id}
                onChange={(e) => setForm({ ...form, location_id: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="">Select location...</option>
                {locations.map((l) => (
                  <option key={l.id} value={l.id}>
                    {l.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Assign Personnel
              </label>
              <select
                value={form.assigned_to}
                onChange={(e) => setForm({ ...form, assigned_to: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="">Unassigned</option>
                {users.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name} ({u.role})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Due Date</label>
            <input
              type="date"
              value={form.due_date}
              onChange={(e) => setForm({ ...form, due_date: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Submit Issue
            </button>
          </div>
        </form>
      </Modal>

      {/* Issue Details & Audit History Modal */}
      <Modal
        open={Boolean(selectedIssue)}
        onClose={() => setSelectedIssue(null)}
        title={selectedIssue ? `${selectedIssue.issue_code} — ${selectedIssue.title}` : ''}
        maxWidth="max-w-2xl"
      >
        {selectedIssue && (
          <div className="space-y-5">
            {error && (
              <div className="p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
                {error}
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <StatusBadge label={selectedIssue.severity} />
              <StatusBadge label={selectedIssue.status} />
              {selectedIssue.is_overdue && <StatusBadge label="Overdue" />}
            </div>

            <p className="text-sm text-slate-700 bg-slate-50 p-3.5 rounded-lg border border-slate-200">
              {selectedIssue.description}
            </p>

            {/* Photo attachment */}
            <div className="flex items-center gap-4">
              {canWriteOperations && (
                <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 hover:bg-slate-50 text-xs font-semibold cursor-pointer">
                  <Camera className="w-3.5 h-3.5 text-blue-600" />
                  {selectedIssue.attachment_path ? 'Replace Photo' : 'Attach Photo'}
                  <input
                    type="file"
                    accept="image/*"
                    className="hidden"
                    onChange={(e) => handlePhotoUpload(e.target.files?.[0])}
                  />
                </label>
              )}
              {selectedIssue.attachment_path && (
                <a
                  href={getProtectedFileUrl(selectedIssue.attachment_path)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 text-xs text-blue-600 hover:underline"
                >
                  <img
                    src={getProtectedFileUrl(selectedIssue.attachment_path)}
                    alt="Issue attachment"
                    className="w-14 h-14 rounded-lg object-cover border border-slate-200"
                  />
                  View Attachment
                </a>
              )}
            </div>

            {canWriteOperations && (
              <form onSubmit={handleUpdate} className="p-4 rounded-xl border border-slate-200 bg-slate-50 space-y-3">
                <p className="text-xs font-bold text-navy-900 uppercase">Update Issue</p>
                <div className="grid grid-cols-3 gap-3">
                  <select
                    value={updateForm.status}
                    onChange={(e) => setUpdateForm({ ...updateForm, status: e.target.value })}
                    className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
                  >
                    {['Open', 'Assigned', 'In Progress', 'Resolved', 'Closed'].map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  <select
                    value={updateForm.severity}
                    onChange={(e) => setUpdateForm({ ...updateForm, severity: e.target.value })}
                    className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
                  >
                    {['Low', 'Medium', 'High', 'Critical'].map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                  <select
                    value={updateForm.assigned_to}
                    onChange={(e) => setUpdateForm({ ...updateForm, assigned_to: e.target.value })}
                    className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
                  >
                    <option value="">Unassigned</option>
                    {users.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.full_name}
                      </option>
                    ))}
                  </select>
                </div>
                <input
                  type="text"
                  placeholder="Audit comment describing corrective action..."
                  value={updateForm.comment}
                  onChange={(e) => setUpdateForm({ ...updateForm, comment: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
                />
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
                >
                  Save Update
                </button>
              </form>
            )}

            <div>
              <h4 className="text-xs font-bold uppercase text-slate-600 mb-2 flex items-center gap-1.5">
                <History className="w-3.5 h-3.5" /> Issue Audit History
              </h4>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {(selectedIssue.history || []).map((h) => (
                  <div
                    key={h.id}
                    className="p-2.5 rounded-lg border border-slate-200 text-xs bg-white"
                  >
                    <div className="flex justify-between">
                      <span className="font-semibold text-navy-900">
                        {h.changed_by_name} changed {h.field_changed}
                      </span>
                      <span className="text-slate-400">
                        {new Date(h.changed_at).toLocaleString()}
                      </span>
                    </div>
                    <p className="text-slate-600 mt-0.5">
                      {h.old_value ? `${h.old_value} → ` : ''}
                      <strong>{h.new_value}</strong>
                      {h.comment ? ` — "${h.comment}"` : ''}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
