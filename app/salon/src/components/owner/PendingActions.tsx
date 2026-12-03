import { Badge, Button, Card, Skeleton } from "@chakra-ui/react"
import { AlertCircleIcon, CheckIcon, XIcon } from "@/components/icons"
import type { PendingAction } from "@/features/auth/types"

interface PendingActionsProps {
  actions: PendingAction[]
  isLoading?: boolean
  error?: string
  onRetry?: () => void
  onMarkComplete?: (actionId: string) => void
  onDismiss?: (actionId: string) => void
  isMarkingComplete?: boolean
  isDismissing?: boolean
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
  onMarkComplete,
  onDismiss,
  isMarkingComplete = false,
  isDismissing = false,
}: PendingActionsProps) {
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

  const displayedActions = safeActions.slice(0, 10)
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
                <p className="text-xs text.fg.muted">Due: {action.dueDate}</p>
              </div>
              <div className="flex gap-2 ml-2">
                <Button type="button" variant="ghost" size="sm" onClick={() => onMarkComplete?.(action.id)} disabled={isMarkingComplete} title="Mark as complete">
                  <CheckIcon size={16} />
                </Button>
                <Button type="button" variant="ghost" size="sm" onClick={() => onDismiss?.(action.id)} disabled={isDismissing} title="Dismiss">
                  <XIcon size={16} />
                </Button>
              </div>
            </div>
          ))}
          {hasMore && (
            <Button variant="outline" className="w-full" size="sm">
              View All ({safeActions.length} total)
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
