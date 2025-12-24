import { useState, useEffect, useCallback } from 'react'
import { api } from '../services/api'

interface User {
  id: number
  email: string
  name: string | null
}

interface AuthState {
  user: User | null
  isLoading: boolean
  isAuthenticated: boolean
}

export function useAuth() {
  const [state, setState] = useState<AuthState>({
    user: null,
    isLoading: true,
    isAuthenticated: false,
  })

  const checkAuth = useCallback(async () => {
    try {
      const user = await api.getCurrentUser()
      setState({ user, isLoading: false, isAuthenticated: true })
    } catch {
      setState({ user: null, isLoading: false, isAuthenticated: false })
    }
  }, [])

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  const login = () => {
    window.location.href = api.getAuthUrl()
  }

  const logout = async () => {
    await api.logout()
    setState({ user: null, isLoading: false, isAuthenticated: false })
    window.location.href = '/'
  }

  return {
    ...state,
    login,
    logout,
    refetch: checkAuth,
  }
}
