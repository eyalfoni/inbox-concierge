import { useEffect, useState, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { api, Email, Bucket, getErrorMessage } from '../services/api'
import EmailList from '../components/EmailList'
import BucketTabs from '../components/BucketTabs'
import BucketManager from '../components/BucketManager'
import StatusIcon from '../components/StatusIcon'

// Consolidated state types
type PageStatus = 'loading' | 'setup' | 'ready'
type ActionState = 'idle' | 'loading' | 'refreshing' | 'classifying'

export default function InboxPage() {
  const { user, isAuthenticated, isLoading: authLoading, logout } = useAuth()
  const navigate = useNavigate()

  // Data state
  const [emails, setEmails] = useState<Email[]>([])
  const [buckets, setBuckets] = useState<Bucket[]>([])
  const [selectedBucketId, setSelectedBucketId] = useState<number | null>(null)
  const [showBucketManager, setShowBucketManager] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [pageStatus, setPageStatus] = useState<PageStatus>('loading')
  const [actionState, setActionState] = useState<ActionState>('idle')

  // Guard against React StrictMode double-execution
  const initializingRef = useRef(false)

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/')
    }
  }, [authLoading, isAuthenticated, navigate])

  useEffect(() => {
    if (isAuthenticated && !initializingRef.current) {
      initializingRef.current = true
      initializeInbox()
    }
  }, [isAuthenticated])

  const initializeInbox = async () => {
    try {
      setError(null)

      // Load buckets first
      await loadBuckets()

      // Check if user has any cached emails
      const response = await api.getEmails()

      if (response.emails.length === 0) {
        // First time user - fetch and classify
        setPageStatus('setup')

        const refreshResponse = await api.refreshEmails()
        setEmails(refreshResponse.emails)
      } else {
        setEmails(response.emails)
      }

      setPageStatus('ready')
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load inbox'))
      setPageStatus('ready')
    }
  }

  useEffect(() => {
    if (isAuthenticated) {
      loadEmails(selectedBucketId ?? undefined)
    }
  }, [selectedBucketId])

  const loadEmails = async (bucketId?: number) => {
    try {
      setActionState('loading')
      setError(null)
      const response = await api.getEmails(bucketId)
      setEmails(response.emails)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load emails'))
    } finally {
      setActionState('idle')
    }
  }

  const loadBuckets = async () => {
    try {
      const response = await api.getBuckets()
      setBuckets(response.buckets)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to load buckets'))
    }
  }

  const handleRefresh = useCallback(async () => {
    try {
      setActionState('refreshing')
      setError(null)
      // Reset to "All" bucket since refresh returns all emails
      setSelectedBucketId(null)
      const response = await api.refreshEmails()
      setEmails(response.emails)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to refresh emails'))
    } finally {
      setActionState('idle')
    }
  }, [])

  const handleClassify = useCallback(async () => {
    try {
      setActionState('classifying')
      setError(null)
      await api.classifyEmails()
      // Reload emails to show updated classifications
      const response = await api.getEmails(selectedBucketId ?? undefined)
      setEmails(response.emails)
    } catch (err) {
      setError(getErrorMessage(err, 'Failed to classify emails'))
    } finally {
      setActionState('idle')
    }
  }, [selectedBucketId])

  if (authLoading || pageStatus !== 'ready') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <div className="text-gray-700 font-medium">
            {pageStatus === 'setup' ? 'Fetching and classifying emails...' : 'Loading...'}
          </div>
          {pageStatus === 'setup' && (
            <div className="text-gray-500 text-sm mt-2">
              This may take a moment on first login
            </div>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between max-w-7xl mx-auto">
          <h1 className="text-xl font-semibold text-gray-900">
            Inbox Concierge
          </h1>
          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">
              {user?.name || user?.email}
            </span>
            <button
              onClick={logout}
              className="text-sm text-gray-600 hover:text-gray-900"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Bucket tabs */}
        <BucketTabs
          buckets={buckets}
          selectedBucketId={selectedBucketId}
          onSelectBucket={setSelectedBucketId}
          onManageBuckets={() => setShowBucketManager(true)}
        />

        {/* Classifying banner */}
        {actionState === 'classifying' && (
          <div className="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-lg flex items-center gap-3">
            <StatusIcon status="loading" size="sm" />
            <span className="text-blue-700 font-medium">Re-classifying emails with updated buckets...</span>
          </div>
        )}

        {/* Actions bar */}
        <div className="flex items-center justify-between mb-4">
          <div className="text-sm text-gray-500">
            {emails.length} emails
          </div>
          <button
            onClick={handleRefresh}
            disabled={actionState !== 'idle'}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {actionState === 'refreshing' ? 'Fetching...' : 'Refresh from Gmail'}
          </button>
        </div>

        {/* Error message */}
        {error && (
          <div className="mb-4 p-4 bg-red-50 border border-red-200 rounded-lg text-red-700">
            {error}
          </div>
        )}

        {/* Email list */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 overflow-hidden">
          <EmailList emails={emails} isLoading={actionState === 'loading'} />
        </div>
      </main>

      {/* Bucket manager modal */}
      {showBucketManager && (
        <BucketManager
          buckets={buckets}
          onClose={async (hasChanges) => {
            setShowBucketManager(false)
            if (hasChanges) {
              await handleClassify()
            }
          }}
          onBucketsChange={loadBuckets}
        />
      )}
    </div>
  )
}
