import { useState } from 'react'
import { Bucket, api } from '../services/api'

interface BucketManagerProps {
  buckets: Bucket[]
  onClose: (hasChanges: boolean) => void
  onBucketsChange: () => void
}

export default function BucketManager({
  buckets,
  onClose,
  onBucketsChange,
}: BucketManagerProps) {
  const [isCreating, setIsCreating] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [hasChanges, setHasChanges] = useState(false)

  const resetForm = () => {
    setName('')
    setDescription('')
    setIsCreating(false)
    setEditingId(null)
    setError(null)
  }

  const startCreate = () => {
    resetForm()
    setIsCreating(true)
  }

  const startEdit = (bucket: Bucket) => {
    resetForm()
    setEditingId(bucket.id)
    setName(bucket.name)
    setDescription(bucket.description)
  }

  const handleCreate = async () => {
    if (!name.trim() || !description.trim()) {
      setError('Name and description are required')
      return
    }

    setIsLoading(true)
    setError(null)
    try {
      await api.createBucket(name.trim(), description.trim())
      onBucketsChange()
      setHasChanges(true)
      resetForm()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create bucket')
    } finally {
      setIsLoading(false)
    }
  }

  const handleUpdate = async () => {
    if (!editingId || !name.trim() || !description.trim()) {
      setError('Name and description are required')
      return
    }

    setIsLoading(true)
    setError(null)
    try {
      await api.updateBucket(editingId, name.trim(), description.trim())
      onBucketsChange()
      setHasChanges(true)
      resetForm()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update bucket')
    } finally {
      setIsLoading(false)
    }
  }

  const handleDelete = async (bucket: Bucket) => {
    if (!confirm(`Delete "${bucket.name}"? This cannot be undone.`)) {
      return
    }

    setIsLoading(true)
    setError(null)
    try {
      await api.deleteBucket(bucket.id)
      onBucketsChange()
      setHasChanges(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete bucket')
    } finally {
      setIsLoading(false)
    }
  }

  const handleToggle = async (bucket: Bucket) => {
    setError(null)
    try {
      await api.toggleBucket(bucket.id)
      onBucketsChange()
      setHasChanges(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to toggle bucket')
    }
  }

  const defaultBuckets = buckets.filter((b) => b.is_default)
  const customBuckets = buckets.filter((b) => !b.is_default)

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl max-w-lg w-full mx-4 max-h-[80vh] overflow-hidden flex flex-col">
        <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Manage Buckets</h2>
          <button
            onClick={() => onClose(hasChanges)}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700 text-sm">
              {error}
            </div>
          )}

          <div className="mb-6">
            <h3 className="text-sm font-medium text-gray-700 mb-3">Default Buckets</h3>
            <div className="space-y-2">
              {defaultBuckets.map((bucket) => (
                <div
                  key={bucket.id}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <div>
                    <p className="font-medium text-gray-900">{bucket.name}</p>
                    <p className="text-sm text-gray-500">{bucket.description}</p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      checked={bucket.is_enabled}
                      onChange={() => handleToggle(bucket)}
                      className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                  </label>
                </div>
              ))}
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-medium text-gray-700">Custom Buckets</h3>
              {!isCreating && !editingId && (
                <button
                  onClick={startCreate}
                  className="text-sm text-blue-600 hover:text-blue-700 font-medium"
                >
                  + Add Bucket
                </button>
              )}
            </div>

            {(isCreating || editingId) && (
              <div className="mb-4 p-4 border border-gray-200 rounded-lg">
                <div className="mb-3">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Name
                  </label>
                  <input
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g., Work Projects"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
                <div className="mb-3">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Description
                  </label>
                  <textarea
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe what emails should go into this bucket..."
                    rows={2}
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={isCreating ? handleCreate : handleUpdate}
                    disabled={isLoading}
                    className="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50"
                  >
                    {isLoading ? 'Saving...' : isCreating ? 'Create' : 'Update'}
                  </button>
                  <button
                    onClick={resetForm}
                    disabled={isLoading}
                    className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200"
                  >
                    Cancel
                  </button>
                </div>
              </div>
            )}

            <div className="space-y-2">
              {customBuckets.length === 0 && !isCreating ? (
                <p className="text-sm text-gray-500 py-4 text-center">
                  No custom buckets yet. Create one to organize your emails.
                </p>
              ) : (
                customBuckets.map((bucket) => (
                  <div
                    key={bucket.id}
                    className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                  >
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-gray-900">{bucket.name}</p>
                      <p className="text-sm text-gray-500 truncate">{bucket.description}</p>
                    </div>
                    <div className="flex items-center gap-2 ml-4">
                      <label className="relative inline-flex items-center cursor-pointer">
                        <input
                          type="checkbox"
                          checked={bucket.is_enabled}
                          onChange={() => handleToggle(bucket)}
                          className="sr-only peer"
                        />
                        <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-blue-300 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
                      </label>
                      <button
                        onClick={() => startEdit(bucket)}
                        disabled={isLoading || editingId !== null}
                        className="p-1 text-gray-400 hover:text-gray-600"
                      >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                        </svg>
                      </button>
                      <button
                        onClick={() => handleDelete(bucket)}
                        disabled={isLoading}
                        className="p-1 text-gray-400 hover:text-red-600"
                      >
                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                        </svg>
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
