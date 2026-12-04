import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  Clock,
  MapPin,
  Radio,
  Wrench,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import api from '../services/api'
import { useSocket } from '../context/SocketContext'
import { LoadingSpinner, StatCard, StatusBadge } from '../components/common/UI'

const CHART_COLORS = ['#2563EB', '#16A34A', '#D97706', '#DC2626', '#64748B']

export default function DashboardPage() {
  const navigate = useNavigate()
  const { activityEvents, recentAlerts } = useSocket()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [perfRange, setPerfRange] = useState('weekly')

  const fetchSummary = async () => {
    try {
      const res = await api.get('/dashboard/summary')
      setData(res.data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchSummary()
  }, [recentAlerts.length])

  if (loading) return <LoadingSpinner label="Loading dashboard metrics..." />

  const stats = data?.stats || {}
  const charts = data?.charts || {}
  const feed = [...activityEvents, ...(data?.activity_feed || [])].slice(0, 10)
  const perfData =
    perfRange === 'weekly'
      ? charts.weekly_performance || []
      : charts.monthly_performance || []

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Operations Dashboard</h1>
          <p className="text-sm text-slate-500">
            Real-time facility health, inspection progress, and corrective action overview
          </p>
        </div>
        <button
          type="button"
          onClick={fetchSummary}
          className="px-4 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50 self-start"
        >
          Refresh Metrics
        </button>
      </div>

      {/* 7 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7 gap-4">
        <StatCard title="Locations" value={stats.total_locations ?? 0} icon={MapPin} accent="navy" />
        <StatCard title="Active Sensors" value={stats.active_monitoring_points ?? 0} icon={Activity} accent="blue" />
        <StatCard title="Total Inspections" value={stats.total_inspections ?? 0} icon={ClipboardList} accent="navy" />
        <StatCard title="Completed" value={stats.completed_inspections ?? 0} icon={CheckCircle2} accent="green" />
        <StatCard title="Pending" value={stats.pending_inspections ?? 0} icon={Clock} accent="orange" />
        <StatCard title="Open Issues" value={stats.open_issues ?? 0} icon={Wrench} accent="orange" />
        <StatCard title="Critical Alerts" value={stats.critical_alerts ?? 0} icon={AlertTriangle} accent="red" />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-bold text-navy-900 mb-4">Inspection Completion Breakdown</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.inspection_completion || []}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label
                >
                  {(charts.inspection_completion || []).map((entry, idx) => (
                    <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <h2 className="text-sm font-bold text-navy-900 mb-4">Issue Status Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.issue_status || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="value" name="Issues" fill="#2563EB" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy-900">Performance Trend</h2>
            <div className="inline-flex rounded-lg border border-slate-200 p-0.5 bg-slate-100">
              {['weekly', 'monthly'].map((mode) => (
                <button
                  key={mode}
                  type="button"
                  onClick={() => setPerfRange(mode)}
                  className={`px-2.5 py-1 rounded-md text-xs font-semibold capitalize ${
                    perfRange === mode
                      ? 'bg-white text-navy-900 shadow-xs'
                      : 'text-slate-600'
                  }`}
                >
                  {mode}
                </button>
              ))}
            </div>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={perfData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="completed" stroke="#16A34A" strokeWidth={2} name="Completed" />
                <Line type="monotone" dataKey="pending" stroke="#D97706" strokeWidth={2} name="Pending" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Bottom Row: Critical Alerts + Real-Time Activity Feed */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-600" /> Critical & High Alerts
            </h2>
            <button
              type="button"
              onClick={() => navigate('/alerts')}
              className="text-xs font-semibold text-blue-600 hover:underline"
            >
              Manage All
            </button>
          </div>
          <div className="space-y-3">
            {(data?.critical_alerts || []).length === 0 ? (
              <p className="text-xs text-slate-500 py-6 text-center">No active critical alerts.</p>
            ) : (
              data.critical_alerts.map((alert) => (
                <div
                  key={alert.id}
                  className="p-3 rounded-lg border border-slate-200 bg-slate-50 flex items-start justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <StatusBadge label={alert.severity} />
                      {alert.is_simulated_source && (
                        <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">
                          DEMO/SIMULATED
                        </span>
                      )}
                    </div>
                    <p className="text-xs font-bold text-navy-900 mt-1.5">{alert.title}</p>
                    <p className="text-xs text-slate-600 mt-0.5">{alert.description}</p>
                  </div>
                  <span className="text-[11px] text-slate-400 shrink-0">
                    {alert.is_acknowledged ? 'Acked' : 'Active'}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
              <Radio className="w-4 h-4 text-blue-600 animate-live-dot" /> Real-Time Activity Feed
            </h2>
            <span className="text-[11px] text-slate-400">Live Socket.IO Stream</span>
          </div>
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {feed.map((evt) => (
              <div
                key={evt.id}
                className="flex items-start gap-3 p-2.5 rounded-lg border border-slate-100 hover:bg-slate-50"
              >
                <div
                  className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${
                    evt.severity === 'Critical'
                      ? 'bg-red-600'
                      : evt.severity === 'High'
                      ? 'bg-orange-500'
                      : 'bg-blue-600'
                  }`}
                />
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-semibold text-navy-900 truncate">{evt.title}</p>
                  <p className="text-xs text-slate-500 truncate">{evt.message}</p>
                </div>
                <span className="text-[10px] text-slate-400 shrink-0">
                  {evt.timestamp ? new Date(evt.timestamp).toLocaleTimeString() : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Inspection Records */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h2 className="text-sm font-bold text-navy-900">Recent Inspection Records</h2>
          <button
            type="button"
            onClick={() => navigate('/inspections')}
            className="text-xs font-semibold text-blue-600 hover:underline"
          >
            View All Inspections
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 text-xs font-semibold text-slate-500 uppercase border-b border-slate-200">
                <th className="px-5 py-3">Code</th>
                <th className="px-5 py-3">Title</th>
                <th className="px-5 py-3">Location</th>
                <th className="px-5 py-3">Inspector</th>
                <th className="px-5 py-3">Date</th>
                <th className="px-5 py-3">Priority</th>
                <th className="px-5 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.recent_inspections || []).map((insp) => (
                <tr
                  key={insp.id}
                  onClick={() => navigate(`/inspections/${insp.id}`)}
                  className="hover:bg-slate-50 cursor-pointer"
                >
                  <td className="px-5 py-3 font-mono text-xs font-semibold text-blue-700">
                    {insp.inspection_code}
                  </td>
                  <td className="px-5 py-3 font-medium text-navy-900">{insp.title}</td>
                  <td className="px-5 py-3 text-slate-600">{insp.location_name}</td>
                  <td className="px-5 py-3 text-slate-600">{insp.inspector_name}</td>
                  <td className="px-5 py-3 text-slate-600">{insp.scheduled_date}</td>
                  <td className="px-5 py-3"><StatusBadge label={insp.priority} /></td>
                  <td className="px-5 py-3"><StatusBadge label={insp.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
