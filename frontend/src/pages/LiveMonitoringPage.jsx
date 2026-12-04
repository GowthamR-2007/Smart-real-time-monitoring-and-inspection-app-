import { useEffect, useState } from 'react'
import {
  Activity,
  Droplets,
  Gauge,
  Play,
  Sliders,
  Thermometer,
  Zap,
} from 'lucide-react'
import {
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
import { useAuth } from '../context/AuthContext'
import { useSocket } from '../context/SocketContext'
import {
  LoadingSpinner,
  Modal,
  SimulatedDataBanner,
  StatusBadge,
} from '../components/common/UI'

export default function LiveMonitoringPage() {
  const { isAdmin, canWriteOperations } = useAuth()
  const { latestReadings } = useSocket()
  const [points, setPoints] = useState([])
  const [locations, setLocations] = useState([])
  const [thresholds, setThresholds] = useState([])
  const [history, setHistory] = useState([])
  const [selectedAssetId, setSelectedAssetId] = useState(null)
  const [locationFilter, setLocationFilter] = useState('')
  const [simEnabled, setSimEnabled] = useState(true)
  const [loading, setLoading] = useState(true)
  const [thresholdModal, setThresholdModal] = useState(false)
  const [thForm, setThForm] = useState({
    asset_id: '',
    temp_min: 10,
    temp_max: 34,
    temp_critical_max: 40,
    humidity_min: 20,
    humidity_max: 72,
    humidity_critical_max: 84,
    pressure_min: 95,
    pressure_max: 110,
    pressure_critical_max: 118,
  })
  const [feedback, setFeedback] = useState('')

  const loadData = async () => {
    try {
      const [liveRes, locRes, thRes] = await Promise.all([
        api.get('/monitoring/live', {
          params: locationFilter ? { location_id: locationFilter } : {},
        }),
        api.get('/locations?include_assets=false'),
        api.get('/thresholds'),
      ])
      setPoints(liveRes.data.points || [])
      setSimEnabled(liveRes.data.simulator_enabled)
      setLocations(locRes.data.locations || [])
      setThresholds(thRes.data.thresholds || [])
      if (!selectedAssetId && liveRes.data.points?.length > 0) {
        setSelectedAssetId(liveRes.data.points[0].asset_id)
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [locationFilter])

  useEffect(() => {
    if (!selectedAssetId) return
    api
      .get('/monitoring/history', { params: { asset_id: selectedAssetId, limit: 30 } })
      .then((res) => setHistory(res.data.readings || []))
      .catch(() => {})
  }, [selectedAssetId, latestReadings[selectedAssetId]?.id])

  const mergedPoints = points.map((pt) => {
    const live = latestReadings[pt.asset_id]
    return live ? { ...pt, ...live } : pt
  })

  const triggerSimulatedCycle = async (forceSpike = false) => {
    setFeedback('')
    try {
      await api.post('/monitoring/simulate-cycle', { force_spike: forceSpike })
      setFeedback(
        forceSpike
          ? 'Simulated threshold spike triggered (DEMO/SIMULATED DATA) — alert emitted!'
          : 'Simulated telemetry cycle generated.'
      )
      loadData()
    } catch (err) {
      setFeedback(getErrorMessage(err))
    }
  }

  const saveThreshold = async (e) => {
    e.preventDefault()
    try {
      await api.post('/thresholds', {
        ...thForm,
        asset_id: thForm.asset_id ? Number(thForm.asset_id) : null,
      })
      setThresholdModal(false)
      setFeedback('Monitoring threshold configuration saved.')
      loadData()
    } catch (err) {
      setFeedback(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Connecting to live telemetry..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Live Facility Monitoring</h1>
          <p className="text-sm text-slate-500">
            Real-time operational telemetry streamed via Flask-SocketIO
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={locationFilter}
            onChange={(e) => setLocationFilter(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs font-medium"
          >
            <option value="">All Locations</option>
            {locations.map((loc) => (
              <option key={loc.id} value={loc.id}>
                {loc.name}
              </option>
            ))}
          </select>

          {canWriteOperations && (
            <>
              <button
                type="button"
                onClick={() => triggerSimulatedCycle(false)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-white border border-slate-300 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                <Play className="w-3.5 h-3.5 text-blue-600" />
                Run Sim Cycle
              </button>
              <button
                type="button"
                onClick={() => triggerSimulatedCycle(true)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-orange-600 hover:bg-orange-700 text-xs font-semibold text-white"
              >
                <Zap className="w-3.5 h-3.5" />
                Simulate Threshold Breach
              </button>
            </>
          )}

          {isAdmin && (
            <button
              type="button"
              onClick={() => setThresholdModal(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-navy-800 hover:bg-navy-900 text-xs font-semibold text-white"
            >
              <Sliders className="w-3.5 h-3.5" />
              Thresholds
            </button>
          )}
        </div>
      </div>

      <SimulatedDataBanner enabled={simEnabled} />

      {feedback && (
        <div className="px-4 py-2.5 rounded-lg bg-blue-50 border border-blue-200 text-blue-800 text-xs font-medium">
          {feedback}
        </div>
      )}

      {/* Sensor Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {mergedPoints.map((pt) => {
          const isCrit = pt.operational_status === 'Critical'
          const isWarn = pt.operational_status === 'Warning'
          return (
            <div
              key={pt.asset_id}
              onClick={() => setSelectedAssetId(pt.asset_id)}
              className={`bg-white rounded-xl border p-5 shadow-sm cursor-pointer transition-all ${
                selectedAssetId === pt.asset_id ? 'ring-2 ring-blue-600' : ''
              } ${
                isCrit
                  ? 'border-red-400 bg-red-50/30'
                  : isWarn
                  ? 'border-amber-400'
                  : 'border-slate-200'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-xs font-medium text-slate-500">{pt.location_name}</p>
                  <h3 className="text-base font-bold text-navy-900 mt-0.5">{pt.asset_name}</h3>
                  <p className="text-[11px] font-mono text-slate-400">{pt.asset_tag}</p>
                </div>
                <div className="flex flex-col items-end gap-1">
                  <StatusBadge label={pt.operational_status} />
                  {pt.is_simulated && (
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800 border border-amber-200">
                      DEMO / SIMULATED
                    </span>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3 mt-4">
                <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                  <div className="flex items-center gap-1 text-[11px] text-slate-500">
                    <Thermometer className="w-3.5 h-3.5 text-red-500" /> Temp
                  </div>
                  <p className="mt-1 text-base font-bold text-navy-900">
                    {pt.temperature != null ? `${pt.temperature}°C` : '--'}
                  </p>
                </div>
                <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                  <div className="flex items-center gap-1 text-[11px] text-slate-500">
                    <Droplets className="w-3.5 h-3.5 text-blue-500" /> Humidity
                  </div>
                  <p className="mt-1 text-base font-bold text-navy-900">
                    {pt.humidity != null ? `${pt.humidity}%` : '--'}
                  </p>
                </div>
                <div className="p-2.5 rounded-lg bg-slate-50 border border-slate-100">
                  <div className="flex items-center gap-1 text-[11px] text-slate-500">
                    <Gauge className="w-3.5 h-3.5 text-indigo-500" /> Pressure
                  </div>
                  <p className="mt-1 text-base font-bold text-navy-900">
                    {pt.pressure != null ? `${pt.pressure} kPa` : 'N/A'}
                  </p>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-500">
                <span>
                  Alert: <strong className={isCrit ? 'text-red-600' : isWarn ? 'text-amber-600' : 'text-emerald-600'}>{pt.alert_status}</strong>
                </span>
                <span>
                  Updated: {pt.recorded_at ? new Date(pt.recorded_at).toLocaleTimeString() : 'Never'}
                </span>
              </div>
            </div>
          )
        })}
      </div>

      {/* Selected Asset Live Trend Chart */}
      <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-bold text-navy-900 flex items-center gap-2">
            <Activity className="w-4 h-4 text-blue-600" />
            Telemetry Trend —{' '}
            {mergedPoints.find((p) => p.asset_id === selectedAssetId)?.asset_name || 'Select an Asset'}
          </h2>
          <span className="text-xs text-slate-500">Last 30 readings</span>
        </div>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart
              data={history.map((h) => ({
                ...h,
                time: new Date(h.recorded_at).toLocaleTimeString(),
              }))}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
              <XAxis dataKey="time" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="temperature" stroke="#DC2626" strokeWidth={2} name="Temp (°C)" dot={false} />
              <Line type="monotone" dataKey="humidity" stroke="#2563EB" strokeWidth={2} name="Humidity (%)" dot={false} />
              <Line type="monotone" dataKey="pressure" stroke="#16A34A" strokeWidth={2} name="Pressure (kPa)" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Configured Thresholds Modal */}
      <Modal
        open={thresholdModal}
        onClose={() => setThresholdModal(false)}
        title="Configure Monitoring Thresholds"
      >
        <form onSubmit={saveThreshold} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">
              Target Asset (leave blank for Global Default)
            </label>
            <select
              value={thForm.asset_id}
              onChange={(e) => setThForm({ ...thForm, asset_id: e.target.value })}
              className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
            >
              <option value="">Global Default Threshold</option>
              {mergedPoints.map((p) => (
                <option key={p.asset_id} value={p.asset_id}>
                  {p.asset_name} ({p.asset_tag})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Temp Min (°C)</label>
              <input
                type="number"
                step="0.5"
                value={thForm.temp_min}
                onChange={(e) => setThForm({ ...thForm, temp_min: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Temp Warn (°C)</label>
              <input
                type="number"
                step="0.5"
                value={thForm.temp_max}
                onChange={(e) => setThForm({ ...thForm, temp_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Temp Critical (°C)</label>
              <input
                type="number"
                step="0.5"
                value={thForm.temp_critical_max}
                onChange={(e) => setThForm({ ...thForm, temp_critical_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Humidity Min (%)</label>
              <input
                type="number"
                step="1"
                value={thForm.humidity_min}
                onChange={(e) => setThForm({ ...thForm, humidity_min: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Humidity Warn (%)</label>
              <input
                type="number"
                step="1"
                value={thForm.humidity_max}
                onChange={(e) => setThForm({ ...thForm, humidity_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Humidity Crit (%)</label>
              <input
                type="number"
                step="1"
                value={thForm.humidity_critical_max}
                onChange={(e) => setThForm({ ...thForm, humidity_critical_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Pressure Min</label>
              <input
                type="number"
                step="0.5"
                value={thForm.pressure_min}
                onChange={(e) => setThForm({ ...thForm, pressure_min: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Pressure Warn</label>
              <input
                type="number"
                step="0.5"
                value={thForm.pressure_max}
                onChange={(e) => setThForm({ ...thForm, pressure_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Pressure Crit</label>
              <input
                type="number"
                step="0.5"
                value={thForm.pressure_critical_max}
                onChange={(e) => setThForm({ ...thForm, pressure_critical_max: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
            </div>
          </div>

          <div className="pt-2 border-t border-slate-200 flex justify-between items-center">
            <span className="text-xs text-slate-500">
              Active rules: {thresholds.length}
            </span>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
            >
              Save Threshold
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
