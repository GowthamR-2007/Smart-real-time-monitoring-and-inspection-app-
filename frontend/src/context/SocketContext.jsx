import { createContext, useContext, useEffect, useRef, useState } from 'react'
import { io } from 'socket.io-client'
import api from '../services/api'
import { useAuth } from './AuthContext'

const SocketContext = createContext(null)

export function SocketProvider({ children }) {
  const { user } = useAuth()
  const socketRef = useRef(null)
  const [connected, setConnected] = useState(false)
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
      return
    }

    refreshUnreadCount()
    const token = localStorage.getItem('sm_access_token')
    let socketUrl = import.meta.env.VITE_SOCKET_URL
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
    })
    socketRef.current = sock

    sock.on('connect', () => setConnected(true))
    sock.on('disconnect', () => setConnected(false))

    sock.on('monitoring:reading', (reading) => {
      setLatestReadings((prev) => ({
        ...prev,
        [reading.asset_id]: reading,
      }))
    })

    sock.on('alert:created', (alert) => {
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
      sock.disconnect()
      socketRef.current = null
    }
  }, [user])

  return (
    <SocketContext.Provider
      value={{
        socket: socketRef.current,
        connected,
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
