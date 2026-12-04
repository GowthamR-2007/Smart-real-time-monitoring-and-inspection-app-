import { createContext, useContext, useEffect, useState } from 'react'
import api from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('sm_user')
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('sm_access_token')
    if (!token) {
      setLoading(false)
      return
    }
    api
      .get('/auth/me')
      .then((res) => {
        setUser(res.data.user)
        localStorage.setItem('sm_user', JSON.stringify(res.data.user))
      })
      .catch(() => {
        localStorage.removeItem('sm_access_token')
        localStorage.removeItem('sm_user')
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = async (identifier, password) => {
    const res = await api.post('/auth/login', { email: identifier, password })
    const { access_token, user: loggedUser } = res.data
    localStorage.setItem('sm_access_token', access_token)
    localStorage.setItem('sm_user', JSON.stringify(loggedUser))
    setUser(loggedUser)
    return loggedUser
  }

  const logout = async () => {
    try {
      await api.post('/auth/logout')
    } catch {
      // Ignore if token already expired
    }
    localStorage.removeItem('sm_access_token')
    localStorage.removeItem('sm_user')
    setUser(null)
  }

  const refreshProfile = async () => {
    const res = await api.get('/auth/me')
    setUser(res.data.user)
    localStorage.setItem('sm_user', JSON.stringify(res.data.user))
    return res.data.user
  }

  const role = user?.role || null
  const isAdmin = role === 'ADMIN'
  const isInspector = role === 'INSPECTOR'
  const isViewer = role === 'VIEWER'
  const canWriteOperations = role === 'ADMIN' || role === 'INSPECTOR'

  return (
    <AuthContext.Provider
      value={{
        user,
        role,
        loading,
        isAdmin,
        isInspector,
        isViewer,
        canWriteOperations,
        login,
        logout,
        refreshProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
