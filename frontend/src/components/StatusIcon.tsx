type Status = 'pending' | 'loading' | 'done'

interface StatusIconProps {
  status: Status
  size?: 'sm' | 'md'
}

export default function StatusIcon({ status, size = 'md' }: StatusIconProps) {
  const sizeClasses = size === 'sm' ? 'w-5 h-5' : 'w-6 h-6'
  const checkSizeClasses = size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'

  if (status === 'done') {
    return (
      <div className={`${sizeClasses} rounded-full bg-green-500 flex items-center justify-center`}>
        <svg className={`${checkSizeClasses} text-white`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
        </svg>
      </div>
    )
  }

  if (status === 'loading') {
    return (
      <div className={`${sizeClasses} rounded-full border-2 border-blue-600 border-t-transparent animate-spin`} />
    )
  }

  return (
    <div className={`${sizeClasses} rounded-full border-2 border-gray-300`} />
  )
}
