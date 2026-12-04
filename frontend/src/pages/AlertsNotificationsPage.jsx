import { useEffect, useState } from 'react'
import { Bell, Check, CheckCheck, ShieldAlert } from 'lucide-react'
import api, { getErrorMessage } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useSocket } from '../context/SocketContext'
import { EmptyState, LoadingSpinner, StatusBadge } from '../components/common/UI'

export default function AlertsNotificationsPage() {
  const { canWriteOperations } = useAuth()
  const { recentAlerts, setUnreadCount } = useSocket()
  const [tab, setTab] = useState('alerts')
  const [alerts, setAlerts] = useState([])
  const [notifications, setNotifications] = useState([])
  const [severityFilter, setSeverityFilter] = useState('')
  const [ackFilter, setAckFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadData = async () => {
    try {
      const [alRes, notifRes] = await Promise.all([
        api.get('/alerts', {
          params: {
            ...(severityFilter ? { severity: severityFilter } : {}),
            ...(ackFilter ? { acknowledged: ackFilter } : {}),
          },
        }),
        api.get('/notifications'),
      ])
      setAlerts(alRes.data.alerts || [])
      setNotifications(notifRes.data.notifications || [])
      setUnreadCount(notifRes.data.unread_count || 0)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [severityFilter, ackFilter, recentAlerts.length])

  const acknowledgeAlert = async (alertId) => {
    try {
      await api.post(`/alerts/${alertId}/acknowledge`)
      loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const markRead = async (notifId) => {
    try {
      await api.post(`/notifications/${notifId}/read`)
      loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  const markAllRead = async () => {
    try {
      await api.post('/notifications/read-all')
      loadData()
    } catch (err) {
      setError(getErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading alerts and notifications..." />

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Alerts & Notifications</h1>
          <p className="text-sm text-slate-500">
            Real-time operational warnings, failed inspection triggers, and acknowledgement log
          </p>
        </div>
        <div className="inline-flex rounded-lg border border-slate-200 p-1 bg-white">
          <button
            type="button"
            onClick={() => setTab('alerts')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-semibold ${
              tab === 'alerts' ? 'bg-navy-800 text-white' : 'text-slate-600'
            }`}
          >
            System Alerts ({alerts.length})
          </button>
          <button
            type="button"
            onClick={() => setTab('notifications')}
            className={`px-3.5 py-1.5 rounded-md text-xs font-semibold ${
              tab === 'notifications' ? 'bg-navy-800 text-white' : 'text-slate-600'
            }`}
          >
            My Notifications ({notifications.filter((n) => !n.is_read).length} unread)
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-red-700 text-xs">
          {error}
        </div>
      )}

      {tab === 'alerts' ? (
        <>
          <div className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap gap-3">
            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="px-3 py-2 rounded-lg border border-slate-300 text-xs"
            >
              <option value="">All Severities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>
            <select
              value={ackFilter}
              onChange={(e) => setAckFilter(e.target.value)}
              className="px-3 py-2 rounded-lg border border-slate-300 text-xs"
            >
              <option value="">All Acknowledgement States</option>
              <option value="false">Unacknowledged</option>
              <option value="true">Acknowledged</option>
            </select>
          </div>

          {alerts.length === 0 ? (
            <EmptyState title="No alerts found" icon={ShieldAlert} />
          ) : (
            <div className="space-y-3">
              {alerts.map((alert) => (
                <div
                  key={alert.id}
                  className={`bg-white rounded-xl border p-4 shadow-sm flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 ${
                    !alert.is_acknowledged && alert.severity === 'Critical'
                      ? 'border-red-300 bg-red-50/20'
                      : 'border-slate-200'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge label={alert.severity} />
                      <span className="text-[11px] font-mono text-slate-500">
                        {alert.alert_type}
                      </span>
                      {alert.is_simulated_source && (
                        <span className="px-1.5 py-0.5 rounded bg-amber-100 text-amber-800 text-[10px] font-bold">
                          DEMO / SIMULATED
                        </span>
                      )}
                    </div>
                    <h3 className="text-sm font-bold text-navy-900">{alert.title}</h3>
                    <p className="text-xs text-slate-600">{alert.description}</p>
                    <p className="text-[11px] text-slate-400">
                      {alert.location_name || 'System'} •{' '}
                      {alert.asset_name ? `${alert.asset_name} • ` : ''}
                      {new Date(alert.created_at).toLocaleString()}
                    </p>
                  </div>

                  <div className="shrink-0">
                    {alert.is_acknowledged ? (
                      <span className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-50 text-emerald-700 text-xs font-semibold border border-emerald-200">
                        <Check className="w-3.5 h-3.5" />
                        Acked by {alert.acknowledged_by_name}
                      </span>
                    ) : canWriteOperations ? (
                      <button
                        type="button"
                        onClick={() => acknowledgeAlert(alert.id)}
                        className="px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold"
                      >
                        Acknowledge
                      </button>
                    ) : (
                      <span className="text-xs font-semibold text-amber-700">Unacknowledged</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <div className="space-y-3">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={markAllRead}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold text-slate-700"
            >
              <CheckCheck className="w-4 h-4 text-blue-600" />
              Mark All Read
            </button>
          </div>
          {notifications.length === 0 ? (
            <EmptyState title="No notifications yet" icon={Bell} />
          ) : (
            notifications.map((n) => (
              <div
                key={n.id}
                className={`bg-white rounded-xl border p-4 flex items-center justify-between gap-4 ${
                  n.is_read ? 'border-slate-200 opacity-75' : 'border-blue-300 bg-blue-50/20'
                }`}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={n.severity} />
                    {!n.is_read && (
                      <span className="text-[10px] font-bold text-blue-700 uppercase">Unread</span>
                    )}
                  </div>
                  <p className="text-sm font-bold text-navy-900 mt-1">{n.title}</p>
                  <p className="text-xs text-slate-600 mt-0.5">{n.message}</p>
                  <p className="text-[11px] text-slate-400 mt-1">
                    {new Date(n.created_at).toLocaleString()}
                  </p>
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={() => markRead(n.id)}
                    className="px-3 py-1.5 rounded-lg bg-white border border-slate-300 hover:bg-slate-50 text-xs font-semibold shrink-0"
                  >
                    Mark Read
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}
