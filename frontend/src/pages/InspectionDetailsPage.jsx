import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import {
  ArrowLeft,
  Camera,
  CheckCircle2,
  Play,
  Save,
  Wrench,
} from 'lucide-react'
import api, { getErrorMessage, getProtectedFileUrl } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { LoadingSpinner, StatusBadge } from '../components/common/UI'

export default function InspectionDetailsPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user, isAdmin, isInspector } = useAuth()

  const [inspection, setInspection] = useState(null)
  const [results, setResults] = useState([])
  const [overallRemarks, setOverallRemarks] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const loadInspection = async () => {
    try {
      const res = await api.get(`/inspections/${id}`)
      const insp = res.data.inspection
      setInspection(insp)
      setResults(insp.results || [])
      setOverallRemarks(insp.overall_remarks || '')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadInspection()
  }, [id])

  const canEdit =
    inspection &&
    inspection.status !== 'Completed' &&
    (isAdmin || (isInspector && inspection.inspector_id === user?.id))

  const updateItem = (resId, patch) => {
    setResults((prev) =>
      prev.map((r) => (r.id === resId ? { ...r, ...patch } : r))
    )
  }

  const handleStart = async () => {
    setError('')
    try {
      const res = await api.post(`/inspections/${id}/start`)
      setInspection(res.data.inspection)
      setResults(res.data.inspection.results || [])
      setNotice('Inspection started.')
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const handleSaveProgress = async () => {
    setError('')
    setNotice('')
    setSaving(true)
    try {
      const res = await api.put(`/inspections/${id}/save`, {
        overall_remarks: overallRemarks,
        results: results.map((r) => ({
          id: r.id,
          result: r.result,
          remarks: r.remarks || '',
        })),
      })
      setInspection(res.data.inspection)
      setResults(res.data.inspection.results || [])
      setNotice('Inspection progress saved to database.')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleComplete = async () => {
    setError('')
    setNotice('')
    for (const r of results) {
      if (r.is_required && !r.result) {
        setError(`Please select Pass, Fail, or Not Applicable for "${r.item_title}".`)
        return
      }
      if (r.result === 'Fail' && !(r.remarks && r.remarks.trim())) {
        setError(`A remark is required when marking "${r.item_title}" as Fail.`)
        return
      }
    }

    setSaving(true)
    try {
      const res = await api.post(`/inspections/${id}/complete`, {
        overall_remarks: overallRemarks,
        results: results.map((r) => ({
          id: r.id,
          result: r.result,
          remarks: r.remarks || '',
        })),
      })
      setInspection(res.data.inspection)
      setResults(res.data.inspection.results || [])
      setNotice('Inspection completed and recorded.')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleUploadEvidence = async (resultId, file) => {
    if (!file) return
    setError('')
    const formData = new FormData()
    formData.append('file', file)
    try {
      const res = await api.post(
        `/inspections/${id}/results/${resultId}/upload`,
        formData
      )
      updateItem(resultId, { evidence_path: res.data.evidence_path })
      setNotice('Photographic evidence uploaded.')
    } catch (err) {
      setError(getErrorMessage(err, 'Image upload failed'))
    }
  }

  if (loading) return <LoadingSpinner label="Loading inspection details..." />
  if (!inspection) return <div className="p-6 text-red-600">{error || 'Inspection not found'}</div>

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => navigate('/inspections')}
            className="p-2 rounded-lg bg-white border border-slate-200 hover:bg-slate-50"
          >
            <ArrowLeft className="w-4 h-4" />
          </button>
          <div>
            <div className="flex items-center gap-2.5">
              <span className="font-mono text-xs font-bold text-blue-700">
                {inspection.inspection_code}
              </span>
              <StatusBadge label={inspection.status} />
              <StatusBadge label={inspection.priority} />
            </div>
            <h1 className="text-xl font-bold text-navy-900 mt-1">{inspection.title}</h1>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {canEdit && inspection.status === 'Scheduled' && (
            <button
              type="button"
              onClick={handleStart}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              <Play className="w-3.5 h-3.5" /> Start Inspection
            </button>
          )}
          {canEdit && (
            <>
              <button
                type="button"
                disabled={saving}
                onClick={handleSaveProgress}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700"
              >
                <Save className="w-3.5 h-3.5" /> Save Progress
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={handleComplete}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
              >
                <CheckCircle2 className="w-3.5 h-3.5" /> Complete Inspection
              </button>
            </>
          )}
          {(isAdmin || isInspector) && (
            <button
              type="button"
              onClick={() =>
                navigate('/issues', {
                  state: {
                    prefill: {
                      location_id: inspection.location_id,
                      asset_id: inspection.asset_id || '',
                      inspection_id: inspection.id,
                    },
                  },
                })
              }
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-800 hover:bg-navy-900 text-white text-xs font-semibold"
            >
              <Wrench className="w-3.5 h-3.5" /> Report Issue
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs font-medium">
          {error}
        </div>
      )}
      {notice && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs font-medium">
          {notice}
        </div>
      )}

      {/* Metadata Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 grid grid-cols-2 md:grid-cols-4 gap-4 text-xs">
        <div>
          <p className="text-slate-400 uppercase font-semibold">Location</p>
          <p className="mt-1 font-semibold text-navy-900">{inspection.location_name}</p>
        </div>
        <div>
          <p className="text-slate-400 uppercase font-semibold">Asset</p>
          <p className="mt-1 font-semibold text-navy-900">
            {inspection.asset_name || 'Facility-wide'}
          </p>
        </div>
        <div>
          <p className="text-slate-400 uppercase font-semibold">Assigned Inspector</p>
          <p className="mt-1 font-semibold text-navy-900">{inspection.inspector_name}</p>
        </div>
        <div>
          <p className="text-slate-400 uppercase font-semibold">Scheduled / Completed</p>
          <p className="mt-1 font-semibold text-navy-900">
            {inspection.scheduled_date}
            {inspection.completed_at &&
              ` • Done ${new Date(inspection.completed_at).toLocaleString()}`}
          </p>
        </div>
      </div>

      {/* Checklist Items */}
      <div className="space-y-4">
        {results.map((item) => {
          const isFail = item.result === 'Fail'
          return (
            <div
              key={item.id}
              className={`bg-white rounded-xl border p-5 shadow-sm ${
                isFail ? 'border-red-300 bg-red-50/20' : 'border-slate-200'
              }`}
            >
              <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
                <div>
                  <p className="text-sm font-bold text-navy-900">
                    {item.item_order}. {item.item_title}
                  </p>
                  {item.item_description && (
                    <p className="text-xs text-slate-500 mt-1">{item.item_description}</p>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {['Pass', 'Fail', 'Not Applicable'].map((opt) => {
                    const selected = item.result === opt
                    const activeClass =
                      opt === 'Pass'
                        ? 'bg-emerald-600 text-white border-emerald-600'
                        : opt === 'Fail'
                        ? 'bg-red-600 text-white border-red-600'
                        : 'bg-slate-700 text-white border-slate-700'
                    return (
                      <button
                        key={opt}
                        type="button"
                        disabled={!canEdit}
                        onClick={() => updateItem(item.id, { result: opt })}
                        className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                          selected
                            ? activeClass
                            : 'bg-white text-slate-700 border-slate-300 hover:bg-slate-50'
                        } disabled:opacity-70`}
                      >
                        {opt}
                      </button>
                    )
                  })}
                </div>
              </div>

              <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 items-start">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Remarks {isFail && <span className="text-red-600">* (Required on Fail)</span>}
                  </label>
                  <textarea
                    rows={2}
                    disabled={!canEdit}
                    value={item.remarks || ''}
                    onChange={(e) => updateItem(item.id, { remarks: e.target.value })}
                    placeholder={
                      isFail
                        ? 'Describe the defect or failure reason...'
                        : 'Optional observation notes...'
                    }
                    className={`w-full px-3 py-2 rounded-lg border text-xs ${
                      isFail && !(item.remarks && item.remarks.trim())
                        ? 'border-red-400 bg-white'
                        : 'border-slate-300 bg-slate-50'
                    }`}
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">
                    Photographic Evidence
                  </label>
                  <div className="flex items-center gap-3">
                    {canEdit && (
                      <label className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 cursor-pointer">
                        <Camera className="w-3.5 h-3.5 text-blue-600" />
                        Upload Photo
                        <input
                          type="file"
                          accept="image/png,image/jpeg,image/webp,image/gif"
                          className="hidden"
                          onChange={(e) =>
                            handleUploadEvidence(item.id, e.target.files?.[0])
                          }
                        />
                      </label>
                    )}
                    {item.evidence_path ? (
                      <a
                        href={getProtectedFileUrl(item.evidence_path)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-2 text-xs text-blue-600 hover:underline"
                      >
                        <img
                          src={getProtectedFileUrl(item.evidence_path)}
                          alt="Evidence"
                          className="w-12 h-12 rounded-lg object-cover border border-slate-200"
                        />
                        <span>View Photo</span>
                      </a>
                    ) : (
                      <span className="text-xs text-slate-400">No photo attached</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Overall Remarks */}
      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <label className="block text-xs font-semibold text-slate-700 mb-2">
          Overall Inspection Remarks
        </label>
        <textarea
          rows={3}
          disabled={!canEdit}
          value={overallRemarks}
          onChange={(e) => setOverallRemarks(e.target.value)}
          placeholder="Summary notes, sign-off comments..."
          className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm bg-slate-50"
        />
      </div>
    </div>
  )
}
