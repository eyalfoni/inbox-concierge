import { memo } from 'react'
import { Email } from '../services/api'

interface EmailListProps {
  emails: Email[]
  isLoading: boolean
}

function formatDate(dateString: string | null): string {
  if (!dateString) return ''

  const date = new Date(dateString)
  const now = new Date()
  const diffDays = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60 * 24))

  if (diffDays === 0) {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  } else if (diffDays < 7) {
    return date.toLocaleDateString([], { weekday: 'short' })
  } else {
    return date.toLocaleDateString([], { month: 'short', day: 'numeric' })
  }
}

const EmailRow = memo(function EmailRow({ email }: { email: Email }) {
  const senderDisplay = email.sender_name || email.sender_email

  return (
    <div className="flex items-start gap-4 px-4 py-3 hover:bg-gray-50 border-b border-gray-100 cursor-pointer">
      {/* Sender */}
      <div className="w-48 flex-shrink-0">
        <p className="font-medium text-gray-900 truncate" title={email.sender_email}>
          {senderDisplay}
        </p>
      </div>

      {/* Subject + Snippet */}
      <div className="flex-1 min-w-0">
        <div className="flex items-baseline gap-2">
          <p className="font-medium text-gray-900 truncate">
            {email.subject}
          </p>
          <p className="text-gray-500 truncate text-sm">
            {email.snippet}
          </p>
        </div>
      </div>

      {/* Date */}
      <div className="w-20 flex-shrink-0 text-right">
        <p className="text-sm text-gray-500">
          {formatDate(email.received_at)}
        </p>
      </div>
    </div>
  )
})

export default function EmailList({ emails, isLoading }: EmailListProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="text-gray-500">Loading emails...</div>
      </div>
    )
  }

  if (emails.length === 0) {
    return (
      <div className="flex items-center justify-center py-12">
        <div className="text-gray-500">No emails found</div>
      </div>
    )
  }

  return (
    <div className="divide-y divide-gray-100">
      {emails.map((email) => (
        <EmailRow key={email.thread_id} email={email} />
      ))}
    </div>
  )
}
