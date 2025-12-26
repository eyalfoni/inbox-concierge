const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export function getErrorMessage(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback
}

const TOKEN_KEY = 'session_token'

function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

function getAuthHeaders(): HeadersInit {
  const token = getToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

interface ApiError {
  detail: string
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error: ApiError = await response.json().catch(() => ({ detail: 'An error occurred' }))
    throw new Error(error.detail)
  }
  return response.json()
}

export interface Email {
  thread_id: string
  subject: string
  snippet: string
  sender_email: string
  sender_name: string
  received_at: string | null
  bucket_id: number | null
}

export interface EmailsResponse {
  emails: Email[]
  total: number
}

export interface Bucket {
  id: number
  name: string
  description: string
  is_default: boolean
  is_enabled: boolean
}

export const api = {
  // Auth
  getAuthUrl: () => `${API_URL}/auth/google`,

  getCurrentUser: async () => {
    const response = await fetch(`${API_URL}/auth/me`, {
      headers: getAuthHeaders(),
    })
    return handleResponse<{ id: number; email: string; name: string | null }>(response)
  },

  logout: () => {
    clearToken()
  },

  // Emails
  getEmails: async (bucketId?: number): Promise<EmailsResponse> => {
    const url = bucketId ? `${API_URL}/emails?bucket_id=${bucketId}` : `${API_URL}/emails`
    const response = await fetch(url, { headers: getAuthHeaders() })
    return handleResponse<EmailsResponse>(response)
  },

  refreshEmails: async (): Promise<EmailsResponse> => {
    const response = await fetch(`${API_URL}/emails/refresh`, {
      method: 'POST',
      headers: getAuthHeaders(),
    })
    return handleResponse<EmailsResponse>(response)
  },

  classifyEmails: async (): Promise<{ message: string }> => {
    const response = await fetch(`${API_URL}/emails/classify`, {
      method: 'POST',
      headers: getAuthHeaders(),
    })
    return handleResponse(response)
  },

  // Buckets
  getBuckets: async (): Promise<{ buckets: Bucket[] }> => {
    const response = await fetch(`${API_URL}/buckets`, { headers: getAuthHeaders() })
    return handleResponse(response)
  },

  createBucket: async (name: string, description: string): Promise<Bucket> => {
    const response = await fetch(`${API_URL}/buckets`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ name, description }),
    })
    return handleResponse(response)
  },

  updateBucket: async (id: number, name?: string, description?: string): Promise<Bucket> => {
    const response = await fetch(`${API_URL}/buckets/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ name, description }),
    })
    return handleResponse(response)
  },

  deleteBucket: async (id: number): Promise<void> => {
    const response = await fetch(`${API_URL}/buckets/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders(),
    })
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'An error occurred' }))
      throw new Error(error.detail)
    }
  },

  toggleBucket: async (id: number): Promise<{ id: number; is_enabled: boolean }> => {
    const response = await fetch(`${API_URL}/buckets/${id}/toggle`, {
      method: 'PATCH',
      headers: getAuthHeaders(),
    })
    return handleResponse(response)
  },
}
