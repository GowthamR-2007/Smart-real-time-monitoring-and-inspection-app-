import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ClipboardCheck, ListPlus, Plus, Search } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { EmptyState, LoadingSpinner, Modal, StatusBadge } from '../components/common/UI'

export default function InspectionManagementPage() {
  const { isAdmin, isInspector } = useAuth()
  const navigate = useNavigate()

  const [inspections, setInspections] = useState([])
  const [templates, setTemplates] = useState([])
  const [locations, setLocations] = useState([])
  const [inspectors, setInspectors] = useState([])
  const [loading, setLoading] = useState(true)

  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [locationFilter, setLocationFilter] = useState('')
  const [onlyMine, setOnlyMine] = useState(false)

  const [createModal, setCreateModal] = useState(false)
  const [templateModal, setTemplateModal] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    title: '',
    location_id: '',
    asset_id: '',
    template_id: '',
    inspector_id: '',
    scheduled_date: new Date().toISOString().slice(0, 10),
    priority: 'Medium',
    overall_remarks: '',
  })

  const [tmplForm, setTmplForm] = useState({
    name: '',
    category: 'Safety & Operations',
    description: '',
    items: [{ title: '', description: '' }],
  })

  const loadAll = async () => {
    try {
      const [inspRes, tmplRes, locRes, usrRes] = await Promise.all([
        api.get('/inspections', {
          params: {
            ...(statusFilter ? { status: statusFilter } : {}),
            ...(locationFilter ? { location_id: locationFilter } : {}),
            ...(search ? { search } : {}),
            ...(onlyMine ? { assigned_to_me: 'true' } : {}),
          },
        }),
        api.get('/templates'),
        api.get('/locations?include_assets=true'),
        api.get('/users?role=INSPECTOR'),
      ])
      setInspections(inspRes.data.inspections || [])
      setTemplates(tmplRes.data.templates || [])
      setLocations(locRes.data.locations || [])
      setInspectors(usrRes.data.users || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [statusFilter, locationFilter, onlyMine])

  const selectedLocAssets =
    locations.find((l) => String(l.id) === String(form.location_id))?.assets || []

  const handleCreateInspection = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const res = await api.post('/inspections', {
        ...form,
        location_id: Number(form.location_id),
        asset_id: form.asset_id ? Number(form.asset_id) : null,
        template_id: Number(form.template_id),
        inspector_id: Number(form.inspector_id),
      })
      setCreateModal(false)
      navigate(`/inspections/${res.data.inspection.id}`)
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const handleCreateTemplate = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/templates', tmplForm)
      setTemplateModal(false)
      setTmplForm({
        name: '',
        category: 'Safety & Operations',
        description: '',
        items: [{ title: '', description: '' }],
      })
      loadAll()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading inspections..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Inspection Management</h1>
          <p className="text-sm text-slate-500">
            Schedule digital inspections, manage reusable checklists, and track completion
          </p>
        </div>

        {isAdmin && (
          <div className="flex flex-wrap gap-2.5">
            <button
              type="button"
              onClick={() => {
                setError('')
                setTemplateModal(true)
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <ListPlus className="w-4 h-4 text-blue-600" />
              New Checklist Template
            </button>
            <button
              type="button"
              onClick={() => {
                setError('')
                setCreateModal(true)
              }}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-xs font-semibold text-white"
            >
              <Plus className="w-4 h-4" />
              Assign Inspection
            </button>
          </div>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadAll()}
            placeholder="Search by code or title..."
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 text-xs"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
        >
          <option value="">All Statuses</option>
          <option value="Scheduled">Scheduled</option>
          <option value="In Progress">In Progress</option>
          <option value="Completed">Completed</option>
          <option value="Overdue">Overdue</option>
        </select>
        <select
          value={locationFilter}
          onChange={(e) => setLocationFilter(e.target.value)}
          className="px-3 py-2 rounded-lg border border-slate-300 text-xs bg-white"
        >
          <option value="">All Locations</option>
          {locations.map((l) => (
            <option key={l.id} value={l.id}>
              {l.name}
            </option>
          ))}
        </select>
        {isInspector && (
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={onlyMine}
              onChange={(e) => setOnlyMine(e.target.checked)}
              className="rounded border-slate-300 text-blue-600"
            />
            Assigned to Me Only
          </label>
        )}
        <button
          type="button"
          onClick={loadAll}
          className="px-3 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700"
        >
          Apply
        </button>
      </div>

      {/* Table */}
      {inspections.length === 0 ? (
        <EmptyState
          title="No inspections match the selected filters"
          description="Try clearing filters or assign a new inspection."
          icon={ClipboardCheck}
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-sm">
              <thead>
                <tr className="bg-slate-50 text-xs font-semibold text-slate-500 uppercase border-b border-slate-200">
                  <th className="px-5 py-3">ID</th>
                  <th className="px-5 py-3">Inspection</th>
                  <th className="px-5 py-3">Location / Asset</th>
                  <th className="px-5 py-3">Inspector</th>
                  <th className="px-5 py-3">Scheduled</th>
                  <th className="px-5 py-3">Checklist</th>
                  <th className="px-5 py-3">Priority</th>
                  <th className="px-5 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {inspections.map((insp) => (
                  <tr
                    key={insp.id}
                    onClick={() => navigate(`/inspections/${insp.id}`)}
                    className="hover:bg-blue-50/40 cursor-pointer transition-colors"
                  >
                    <td className="px-5 py-3.5 font-mono text-xs font-semibold text-blue-700">
                      {insp.inspection_code}
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="font-semibold text-navy-900">{insp.title}</p>
                      <p className="text-xs text-slate-500">{insp.template_name}</p>
                    </td>
                    <td className="px-5 py-3.5">
                      <p className="text-slate-800">{insp.location_name}</p>
                      <p className="text-xs text-slate-500">{insp.asset_name || 'Facility-wide'}</p>
                    </td>
                    <td className="px-5 py-3.5 text-slate-700">{insp.inspector_name}</td>
                    <td className="px-5 py-3.5 text-slate-600">{insp.scheduled_date}</td>
                    <td className="px-5 py-3.5 text-xs">
                      <span className="font-semibold text-slate-700">
                        {insp.summary.answered}/{insp.summary.total}
                      </span>
                      {insp.summary.fail > 0 && (
                        <span className="ml-2 text-red-600 font-bold">
                          ({insp.summary.fail} Fail)
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge label={insp.priority} />
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge label={insp.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Assign Inspection Modal */}
      <Modal
        open={createModal}
        onClose={() => setCreateModal(false)}
        title="Schedule & Assign Inspection"
      >
        {error && (
          <div className="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
            {error}
          </div>
        )}
        <form onSubmit={handleCreateInspection} className="space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Title</label>
            <input
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Monthly Safety & Thermal Audit"
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Location</label>
              <select
                required
                value={form.location_id}
                onChange={(e) => setForm({ ...form, location_id: e.target.value, asset_id: '' })}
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
                Asset (Optional)
              </label>
              <select
                value={form.asset_id}
                onChange={(e) => setForm({ ...form, asset_id: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="">Facility-wide</option>
                {selectedLocAssets.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.asset_tag})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Checklist Template
              </label>
              <select
                required
                value={form.template_id}
                onChange={(e) => setForm({ ...form, template_id: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="">Select template...</option>
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name} ({t.item_count} items)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Assign Inspector
              </label>
              <select
                required
                value={form.inspector_id}
                onChange={(e) => setForm({ ...form, inspector_id: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="">Select inspector...</option>
                {inspectors.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">
                Scheduled Date
              </label>
              <input
                type="date"
                required
                value={form.scheduled_date}
                onChange={(e) => setForm({ ...form, scheduled_date: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Priority</label>
              <select
                value={form.priority}
                onChange={(e) => setForm({ ...form, priority: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              >
                <option value="Low">Low</option>
                <option value="Medium">Medium</option>
                <option value="High">High</option>
                <option value="Critical">Critical</option>
              </select>
            </div>
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateModal(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Create Inspection
            </button>
          </div>
        </form>
      </Modal>

      {/* New Template Modal */}
      <Modal
        open={templateModal}
        onClose={() => setTemplateModal(false)}
        title="Create Reusable Inspection Template"
      >
        {error && (
          <div className="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
            {error}
          </div>
        )}
        <form onSubmit={handleCreateTemplate} className="space-y-3.5">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Template Name</label>
              <input
                type="text"
                required
                value={tmplForm.name}
                onChange={(e) => setTmplForm({ ...tmplForm, name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Category</label>
              <input
                type="text"
                value={tmplForm.category}
                onChange={(e) => setTmplForm({ ...tmplForm, category: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs font-semibold text-slate-700">Checklist Items</label>
              <button
                type="button"
                onClick={() =>
                  setTmplForm({
                    ...tmplForm,
                    items: [...tmplForm.items, { title: '', description: '' }],
                  })
                }
                className="text-xs font-semibold text-blue-600 hover:underline"
              >
                + Add Item
              </button>
            </div>
            <div className="space-y-2.5">
              {tmplForm.items.map((item, idx) => (
                <div key={idx} className="p-3 rounded-lg bg-slate-50 border border-slate-200 space-y-2">
                  <input
                    type="text"
                    required
                    placeholder={`Item #${idx + 1} title`}
                    value={item.title}
                    onChange={(e) => {
                      const next = [...tmplForm.items]
                      next[idx].title = e.target.value
                      setTmplForm({ ...tmplForm, items: next })
                    }}
                    className="w-full px-3 py-1.5 rounded border border-slate-300 text-xs bg-white"
                  />
                  <input
                    type="text"
                    placeholder="Instructions / acceptance criteria (optional)"
                    value={item.description}
                    onChange={(e) => {
                      const next = [...tmplForm.items]
                      next[idx].description = e.target.value
                      setTmplForm({ ...tmplForm, items: next })
                    }}
                    className="w-full px-3 py-1.5 rounded border border-slate-300 text-xs bg-white"
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setTemplateModal(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Save Template
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
