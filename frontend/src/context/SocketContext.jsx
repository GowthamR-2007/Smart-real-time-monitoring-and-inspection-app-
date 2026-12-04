import { createContext, useContext, useEffect, useRef, useState } from 'react'
import { io } from 'socket.io-client'
import api from '../services/api'
import { useAuth } from './AuthContext'

const SocketContext = createContext(null)

export function SocketProvider({ children }) {
  const { user } = useAuth()
  const socketRef = useRef(null)
  const seenAlertIdsRef = useRef(new Set())
  const [connected, setConnected] = useState(false)
  const [transportMode, setTransportMode] = useState('connecting')
  const [latestReadings, setLatestReadings] = useState({})
  const [recentAlerts, setRecentAlerts] = useState([])
  const [activityEvents, setActivityEvents] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [toastAlert, setToastAlert] = useState(null)

  const refreshUnreadCount = async () => {
    if (!user) return
    try {
      const res = await api.get('/notifications?unread_only=true')
      setUnreadCount(res.data.unread_count || 0)
    } catch {
      // ignore
    }
  }

  useEffect(() => {
    if (!user) {
      if (socketRef.current) {
        socketRef.current.disconnect()
        socketRef.current = null
      }
      setConnected(false)
      setTransportMode('disconnected')
      return
    }

    refreshUnreadCount()

    const explicitSocketUrl = import.meta.env.VITE_SOCKET_URL
    const usePollingOnly =
      import.meta.env.VITE_REALTIME_MODE === 'polling' ||
      (!import.meta.env.DEV && !explicitSocketUrl)

    let pollTimer = null

    const runHttpPoll = async (initial = false) => {
      try {
        const [liveRes, notifRes, alertRes] = await Promise.all([
          api.get('/monitoring/live'),
          api.get('/notifications?unread_only=true'),
          api.get('/alerts?acknowledged=false'),
        ])
        const nextReadings = {}
        ;(liveRes.data.points || []).forEach((pt) => {
          nextReadings[pt.asset_id] = pt
        })
        setLatestReadings(nextReadings)
        setUnreadCount(notifRes.data.unread_count || 0)

        const alerts = alertRes.data.alerts || []
        if (initial) {
          alerts.forEach((a) => seenAlertIdsRef.current.add(a.id))
          setRecentAlerts(alerts.slice(0, 20))
        } else {
          const newAlerts = alerts.filter((a) => !seenAlertIdsRef.current.has(a.id))
          if (newAlerts.length > 0) {
            newAlerts.forEach((a) => seenAlertIdsRef.current.add(a.id))
            setRecentAlerts((prev) => [...newAlerts, ...prev].slice(0, 20))
            const top = newAlerts[0]
            setToastAlert(top)
            setTimeout(() => {
              setToastAlert((cur) => (cur?.id === top.id ? null : cur))
            }, 6500)
          }
        }
        setConnected(true)
        setTransportMode('polling')
      } catch {
        // ignore transient poll errors
      }
    }

    if (usePollingOnly) {
      runHttpPoll(true)
      pollTimer = setInterval(() => runHttpPoll(false), 5000)
      return () => {
        if (pollTimer) clearInterval(pollTimer)
      }
    }

    const token = localStorage.getItem('sm_access_token')
    let socketUrl = explicitSocketUrl
    if (!socketUrl) {
      const apiBase = import.meta.env.VITE_API_BASE_URL || ''
      if (/^https?:\/\//i.test(apiBase)) {
        socketUrl = new URL(apiBase).origin
      } else if (import.meta.env.DEV) {
        socketUrl = 'http://127.0.0.1:5000'
      }
    }

    const sock = io(socketUrl, {
      auth: { token },
      transports: ['polling', 'websocket'],
      reconnectionAttempts: 3,
    })
    socketRef.current = sock

    sock.on('connect', () => {
      setConnected(true)
      setTransportMode('socketio')
    })
    sock.on('disconnect', () => {
      setConnected(false)
    })
    sock.on('connect_error', () => {
      // Automatic fallback to HTTP polling if Socket.IO unavailable (e.g., serverless)
      if (!pollTimer) {
        runHttpPoll(true)
        pollTimer = setInterval(() => runHttpPoll(false), 5000)
      }
    })

    sock.on('monitoring:reading', (reading) => {
      setLatestReadings((prev) => ({
        ...prev,
        [reading.asset_id]: reading,
      }))
    })

    sock.on('alert:created', (alert) => {
      seenAlertIdsRef.current.add(alert.id)
      setRecentAlerts((prev) => [alert, ...prev].slice(0, 20))
      setUnreadCount((c) => c + 1)
      setToastAlert(alert)
      setTimeout(() => {
        setToastAlert((cur) => (cur?.id === alert.id ? null : cur))
      }, 6500)
    })

    sock.on('alert:acknowledged', (alert) => {
      setRecentAlerts((prev) =>
        prev.map((a) => (a.id === alert.id ? alert : a))
      )
    })

    sock.on('dashboard:activity', (evt) => {
      setActivityEvents((prev) => [evt, ...prev].slice(0, 15))
    })

    return () => {
      if (pollTimer) clearInterval(pollTimer)
      sock.disconnect()
      socketRef.current = null
    }
  }, [user])

  return (
    <SocketContext.Provider
      value={{
        socket: socketRef.current,
        connected,
        transportMode,
        latestReadings,
        recentAlerts,
        activityEvents,
        unreadCount,
        setUnreadCount,
        refreshUnreadCount,
        toastAlert,
        dismissToast: () => setToastAlert(null),
      }}
    >
      {children}
    </SocketContext.Provider>
  )
}

export function useSocket() {
  return useContext(SocketContext)
}
