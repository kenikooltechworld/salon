import { Badge, Button, Card, Skeleton } from "@chakra-ui/react"
import { AlertCircleIcon, CheckIcon, XIcon } from "@/components/icons"
import type { PendingAction } from "@/features/auth/types"
import { useState } from "react"
import { formatDate } from "@/lib/utils/date"

interface PendingActionsProps {
  actions: PendingAction[]
  isLoading?: boolean
  error?: string
  onRetry?: () => void
  onReview?: (action: PendingAction) => void
  onMarkComplete?: (action: PendingAction) => void
  onDismiss?: (action: PendingAction) => void
  totalCount?: number
  isResolving?: boolean
}

const typeIcons: Record<string, React.ReactNode> = {
  payment: <CheckIcon size={20} />,
  staff: <AlertCircleIcon size={20} />,
  inventory: <XIcon size={20} />,
  customer: <AlertCircleIcon size={20} />,
  system: <AlertCircleIcon size={20} />,
}

export function PendingActions({
  actions,
  isLoading = false,
  error,
  onRetry,
  onReview,
  onMarkComplete,
  onDismiss,
  totalCount = actions.length,
  isResolving = false,
}: PendingActionsProps) {
  const [showAll, setShowAll] = useState(false)
  const safeActions = Array.isArray(actions) ? actions : []

  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <AlertCircleIcon size={20} /> Pending Actions
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-full" />
          ))}
        </Card.Body>
      </Card.Root>
    )
  }

  if (error) {
    return (
      <Card.Root className="border-red.200 bg-red.50">
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <AlertCircleIcon size={20} /> Pending Actions
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-2">
          <p className="text-sm text-red.500 font-medium">Unable to load pending actions</p>
          <p className="text-sm text.fg.muted">{error}</p>
          {onRetry && (
            <Button variant="outline" size="sm" onClick={onRetry} className="w-full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    )
  }

  if (safeActions.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <AlertCircleIcon size={20} /> Pending Actions
          </Card.Title>
        </Card.Header>
        <Card.Body>
          <p className="text-sm text.fg.muted text-center py-8">No pending actions</p>
        </Card.Body>
      </Card.Root>
    )
  }

  const displayedActions = showAll ? safeActions : safeActions.slice(0, 10)
  const hasMore = safeActions.length > 10

  return (
    <Card.Root>
      <Card.Header>
        <Card.Title className="flex items-center gap-2">
          <AlertCircleIcon size={20} /> Pending Actions
        </Card.Title>
      </Card.Header>
      <Card.Body>
        <div className="space-y-3">
          {displayedActions.map((action) => (
            <div
              key={action.id}
              className="flex items-start justify-between p-3 border rounded-lg hover:bg-muted/50 transition-colors"
            >
              <div className="flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-lg">{typeIcons[action.type] ?? <AlertCircleIcon size={20} />}</span>
                  <p className="font-medium text-sm">{action.description}</p>
                  <Badge style={getPriorityStyle(action.priority)}>
                    {action.priority}
                  </Badge>
                </div>
                <p className="text-xs text.fg.muted">Due: {formatDate(action.dueDate)}</p>
              </div>
              <div className="flex items-center gap-1 ml-2">
                {action.actionUrl && onReview && (
                  <Button type="button" variant="outline" size="sm" onClick={() => onReview(action)}>
                    Review
                  </Button>
                )}
                {onMarkComplete && (
                  <Button type="button" variant="ghost" size="sm" aria-label="Mark as complete" title="Mark as complete" disabled={isResolving} onClick={() => onMarkComplete(action)}>
                    <CheckIcon size={16} />
                  </Button>
                )}
                {onDismiss && (
                  <Button type="button" variant="ghost" size="sm" aria-label="Dismiss action" title="Dismiss" disabled={isResolving} onClick={() => onDismiss(action)}>
                    <XIcon size={16} />
                  </Button>
                )}
              </div>
            </div>
          ))}
          {(hasMore || totalCount > safeActions.length) && (
            <Button variant="outline" className="w-full" size="sm" onClick={() => setShowAll((value) => !value)}>
              {showAll ? "Show fewer" : `View All (${totalCount} total)`}
            </Button>
          )}
        </div>
      </Card.Body>
    </Card.Root>
  )
}

const getPriorityStyle = (priority: string): React.CSSProperties => {
  const styles: Record<string, React.CSSProperties> = {
    high: { backgroundColor: "red.100", color: "red.500" },
    medium: { backgroundColor: "yellow.100", color: "yellow.500" },
    low: { backgroundColor: "blue.100", color: "blue.500" },
  }
  return styles[priority] || {}
}