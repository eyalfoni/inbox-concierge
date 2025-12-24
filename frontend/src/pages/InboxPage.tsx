import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { api, Email, Bucket } from '../services/api'
import EmailList from '../components/EmailList'
import BucketTabs from '../components/BucketTabs'
import BucketManager from '../components/BucketManager'

export default function InboxPage() {
  const { user, isAuthenticated, isLoading: authLoading, logout } = useAuth()
  const navigate = useNavigate()

  const [emails, setEmails] = useState<Email[]>([])
  const [buckets, setBuckets] = useState<Bucket[]>([])
  const [selectedBucketId, setSelectedBucketId] = useState<number | null>(null)
  const [showBucketManager, setShowBucketManager] = useState(false)
  const [isLoading, setIsLoading] = useState(true)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const [isClassifying, setIsClassifying] = useState(false)
  const [isInitialSetup, setIsInitialSetup] = useState(false)
  const [setupSteps, setSetupSteps] = useState<{ fetch: 'pending' | 'loading' | 'done'; classify: 'pending' | 'loading' | 'done' }>({ fetch: 'pending', classify: 'pending' })
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      navigate('/')
    }
  }, [authLoading, isAuthenticated, navigate])

  useEffect(() => {
    if (isAuthenticated) {
      initializeInbox()
    }
  }, [isAuthenticated])

  const initializeInbox = async () => {
    try {
      setIsLoading(true)
      setError(null)

      // Load buckets first
      await loadBuckets()

      // Check if user has any cached emails
      const response = await api.getEmails()

      if (response.emails.length === 0) {
        // First time user - auto fetch and classify
        setIsInitialSetup(true)
        setSetupSteps({ fetch: 'loading', classify: 'pending' })

        const refreshResponse = await api.refreshEmails()
        setEmails(refreshResponse.emails)
        setSetupSteps({ fetch: 'done', classify: 'loading' })

        if (refreshResponse.emails.length > 0) {
          await api.classifyEmails()

          // Reload to get classifications
          const classified = await api.getEmails()
          setEmails(classified.emails)
        }

        setSetupSteps({ fetch: 'done', classify: 'done' })
        setIsInitialSetup(false)
      } else {
        setEmails(response.emails)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load inbox')
      setIsInitialSetup(false)
      setSetupSteps({ fetch: 'pending', classify: 'pending' })
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    if (isAuthenticated) {
      loadEmails(selectedBucketId ?? undefined)
    }
  }, [selectedBucketId])

  const loadEmails = async (bucketId?: number) => {
    try {
      setIsLoading(true)
      setError(null)
      const response = await api.getEmails(bucketId)
      setEmails(response.emails)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load emails')
    } finally {
      setIsLoading(false)
    }
  }

  const loadBuckets = async () => {
    try {
      const response = await api.getBuckets()
      setBuckets(response.buckets)
    } catch (err) {
      console.error('Failed to load buckets:', err)
    }
  }

  const handleRefresh = async () => {
    try {
      setIsRefreshing(true)
      setError(null)
      const response = await api.refreshEmails()
      setEmails(response.emails)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to refresh emails')
    } finally {
      setIsRefreshing(false)
    }
  }

  const handleClassify = async () => {
    try {
      setIsClassifying(true)
      setError(null)
      await api.classifyEmails()
      // Reload emails to show updated classifications
      await loadEmails(selectedBucketId ?? undefined)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to classify emails')
    } finally {
      setIsClassifying(false)
    }
  }

  if (authLoading || isInitialSetup) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          {!isInitialSetup ? (
            <>
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
              <div className="text-gray-700 font-medium">Loading...</div>
            </>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                {setupSteps.fetch === 'done' ? (
                  <div className="w-6 h-6 rounded-full bg-green-500 flex items-center justify-center">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                ) : setupSteps.fetch === 'loading' ? (
                  <div className="w-6 h-6 rounded-full border-2 border-blue-600 border-t-transparent animate-spin"></div>
                ) : (
                  <div className="w-6 h-6 rounded-full border-2 border-gray-300"></div>
                )}
                <span className={setupSteps.fetch === 'done' ? 'text-green-600 font-medium' : setupSteps.fetch === 'loading' ? 'text-gray-900 font-medium' : 'text-gray-400'}>
                  Fetching emails from Gmail
                </span>
              </div>
              <div className="flex items-center gap-3">
                {setupSteps.classify === 'done' ? (
                  <div className="w-6 h-6 rounded-full bg-green-500 flex items-center justify-center">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                ) : setupSteps.classify === 'loading' ? (
                  <div className="w-6 h-6 rounded-full border-2 border-blue-600 border-t-transparent animate-spin"></div>
                ) : (
                  <div className="w-6 h-6 rounded-full border-2 border-gray-300"></div>
                )}
                <span className={setupSteps.classify === 'done' ? 'text-green-600 font-medium' : setupSteps.classify === 'loading' ? 'text-gray-900 font-medium' : 'text-gray-400'}>
                  Classifying your emails
                </span>
              </div>
              <div className="text-gray-500 text-sm mt-4">
                This may take a minute on first login
              </div>
            </div>
          )}
        </div>
      </div>
    )
  }

  if (!isAuthenticated || !user) {
    return null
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
              {user.name || user.email}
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
        {isClassifying && (
          <div className="mb-4 p-4 bg-blue-50 border border-blue-200 rounded-lg flex items-center gap-3">
            <div className="w-5 h-5 rounded-full border-2 border-blue-600 border-t-transparent animate-spin"></div>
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
            disabled={isRefreshing || isClassifying}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isRefreshing ? 'Fetching...' : 'Refresh from Gmail'}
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
          <EmailList emails={emails} isLoading={isLoading} />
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
