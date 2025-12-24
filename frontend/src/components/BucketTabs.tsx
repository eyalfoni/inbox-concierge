import { Bucket } from '../services/api'

interface BucketTabsProps {
  buckets: Bucket[]
  selectedBucketId: number | null
  onSelectBucket: (bucketId: number | null) => void
  onManageBuckets: () => void
}

export default function BucketTabs({
  buckets,
  selectedBucketId,
  onSelectBucket,
  onManageBuckets,
}: BucketTabsProps) {
  const enabledBuckets = buckets.filter((b) => b.is_enabled)

  return (
    <div className="flex items-center gap-2 mb-4 overflow-x-auto pb-2">
      <button
        onClick={() => onSelectBucket(null)}
        className={`px-4 py-2 text-sm font-medium rounded-lg whitespace-nowrap transition-colors ${
          selectedBucketId === null
            ? 'bg-blue-600 text-white'
            : 'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50'
        }`}
      >
        All
      </button>

      {enabledBuckets.map((bucket) => (
        <button
          key={bucket.id}
          onClick={() => onSelectBucket(bucket.id)}
          className={`px-4 py-2 text-sm font-medium rounded-lg whitespace-nowrap transition-colors ${
            selectedBucketId === bucket.id
              ? 'bg-blue-600 text-white'
              : 'bg-white text-gray-700 border border-gray-300 hover:bg-gray-50'
          }`}
        >
          {bucket.name}
        </button>
      ))}

      <button
        onClick={onManageBuckets}
        className="px-4 py-2 text-sm font-medium text-gray-500 hover:text-gray-700 whitespace-nowrap"
      >
        Manage Buckets
      </button>
    </div>
  )
}
