import { useEffect, useState } from 'react'
import { Download, FileSpreadsheet, FileText } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import api, { getErrorMessage } from '../services/api'
import { LoadingSpinner } from '../components/common/UI'

const REPORT_TYPES = [
  { id: 'daily', label: 'Daily Inspection Report' },
  { id: 'weekly', label: 'Weekly Inspection Report' },
  { id: 'monthly', label: 'Monthly Inspection Report' },
  { id: 'failed', label: 'Failed Inspection Report' },
  { id: 'issues', label: 'Issue Summary Report' },
  { id: 'monitoring', label: 'Monitoring History Report' },
  { id: 'inspector_performance', label: 'Inspector Performance Report' },
]

export default function ReportsAnalyticsPage() {
  const [reportType, setReportType] = useState('daily')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [locationId, setLocationId] = useState('')
  const [status, setStatus] = useState('')
  const [locations, setLocations] = useState([])
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/locations?include_assets=false')
      .then((res) => setLocations(res.data.locations || []))
      .catch(() => {})
  }, [])

  const fetchReport = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await api.get(`/reports/${reportType}`, {
        params: {
          ...(dateFrom ? { date_from: dateFrom } : {}),
          ...(dateTo ? { date_to: dateTo } : {}),
          ...(locationId ? { location_id: locationId } : {}),
          ...(status ? { status } : {}),
        },
      })
      setReport(res.data)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchReport()
  }, [reportType])

  const handleExport = async (format) => {
    try {
      const res = await api.get(`/reports/${reportType}/export`, {
        params: {
          format,
          ...(dateFrom ? { date_from: dateFrom } : {}),
          ...(dateTo ? { date_to: dateTo } : {}),
          ...(locationId ? { location_id: locationId } : {}),
          ...(status ? { status } : {}),
        },
        responseType: 'blob',
      })
      const blob = new Blob([res.data], {
        type: format === 'pdf' ? 'application/pdf' : 'text/csv',
      })
      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${reportType}_report.${format}`
      a.click()
      window.URL.revokeObjectURL(url)
    } catch (err) {
      setError(getErrorMessage(err, 'Export failed'))
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Reports & Analytics</h1>
          <p className="text-sm text-slate-500">
            Generate database-backed operational reports and export to PDF or CSV
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => handleExport('csv')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700"
          >
            <FileSpreadsheet className="w-4 h-4 text-emerald-600" />
            Export CSV
          </button>
          <button
            type="button"
            onClick={() => handleExport('pdf')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-800 hover:bg-navy-900 text-xs font-semibold text-white"
          >
            <FileText className="w-4 h-4" />
            Export PDF
          </button>
        </div>
      </div>

      {/* Report Selector & Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 space-y-4">
        <div className="flex flex-wrap gap-2">
          {REPORT_TYPES.map((rt) => (
            <button
              key={rt.id}
              type="button"
              onClick={() => setReportType(rt.id)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                reportType === rt.id
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
              }`}
            >
              {rt.label}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 pt-2 border-t border-slate-100">
          <div>
            <label className="block text-[11px] font-semibold text-slate-500 mb-1">From Date</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-500 mb-1">To Date</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 text-xs"
            />
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-500 mb-1">Location</label>
            <select
              value={locationId}
              onChange={(e) => setLocationId(e.target.value)}
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 text-xs bg-white"
            >
              <option value="">All Locations</option>
              {locations.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-semibold text-slate-500 mb-1">Status</label>
            <input
              type="text"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
              placeholder="e.g. Completed, Open"
              className="w-full px-3 py-1.5 rounded-lg border border-slate-300 text-xs"
            />
          </div>
          <div className="flex items-end">
            <button
              type="button"
              onClick={fetchReport}
              className="w-full px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold h-[30px]"
            >
              Generate Report
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {error}
        </div>
      )}

      {loading ? (
        <LoadingSpinner label="Generating analytics..." />
      ) : (
        report && (
          <>
            {/* Summary Strip */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              {Object.entries(report.summary || {}).map(([k, v]) => (
                <div key={k} className="bg-white rounded-xl border border-slate-200 p-4">
                  <p className="text-[11px] font-semibold uppercase text-slate-500">
                    {k.replace(/_/g, ' ')}
                  </p>
                  <p className="text-xl font-bold text-navy-900 mt-1">{v}</p>
                </div>
              ))}
            </div>

            {/* Chart */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-sm font-bold text-navy-900 mb-4">
                {report.title} — Visual Analytics
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  {reportType === 'monitoring' ? (
                    <LineChart data={report.chart_data || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="time" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="temperature" stroke="#DC2626" name="Temp (°C)" />
                      <Line type="monotone" dataKey="humidity" stroke="#2563EB" name="Humidity (%)" />
                    </LineChart>
                  ) : reportType in { daily: 1, weekly: 1, monthly: 1 } ? (
                    <BarChart data={report.chart_data || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="completed" fill="#16A34A" name="Completed" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="pending" fill="#D97706" name="Pending" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  ) : reportType === 'inspector_performance' ? (
                    <BarChart data={report.chart_data || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="assigned" fill="#2563EB" name="Assigned" />
                      <Bar dataKey="completed" fill="#16A34A" name="Completed" />
                    </BarChart>
                  ) : (
                    <BarChart data={report.chart_data || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#2563EB" name="Count" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  )}
                </ResponsiveContainer>
              </div>
            </div>

            {/* Data Table */}
            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-5 py-3 border-b border-slate-200 flex items-center justify-between">
                <span className="text-xs font-bold text-navy-900">
                  Records ({report.rows?.length || 0})
                </span>
                <Download className="w-4 h-4 text-slate-400" />
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="bg-slate-50 font-semibold text-slate-500 uppercase border-b border-slate-200">
                      {(report.columns || []).map((col) => (
                        <th key={col} className="px-4 py-3 whitespace-nowrap">
                          {col.replace(/_/g, ' ')}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {(report.rows || []).length === 0 ? (
                      <tr>
                        <td
                          colSpan={(report.columns || []).length || 1}
                          className="px-4 py-8 text-center text-slate-500"
                        >
                          No records match these filters.
                        </td>
                      </tr>
                    ) : (
                      report.rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-slate-50">
                          {(report.columns || []).map((col) => (
                            <td key={col} className="px-4 py-2.5 text-slate-700 whitespace-nowrap">
                              {String(row[col] ?? '-')}
                            </td>
                          ))}
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )
      )}
    </div>
  )
}
