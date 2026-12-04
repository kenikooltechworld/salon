import { Badge, Button, Card, Skeleton } from "@chakra-ui/react"
import { LuCalendar, LuClock } from "react-icons/lu"
import { formatDate, formatTime } from "@/lib/utils/format"

interface UpcomingAppointment {
  id: string
  customerName: string
  serviceName: string
  staffName: string
  startTime: string
  endTime: string
  status: string
}

interface UpcomingAppointmentsProps {
  appointments: UpcomingAppointment[]
  isLoading?: boolean
  error?: string
  onRetry?: () => void
  onAppointmentClick?: (appointment: UpcomingAppointment) => void
}

const getStatusStyle = (status: string): React.CSSProperties => {
  const styles: Record<string, React.CSSProperties> = {
    confirmed: { backgroundColor: "green.100", color: "green.500" },
    pending: { backgroundColor: "yellow.100", color: "yellow.500" },
    completed: { backgroundColor: "blue.100", color: "blue.500" },
    cancelled: { backgroundColor: "red.100", color: "red.500" },
  }
  return styles[status] || {}
}

export function UpcomingAppointments({
  appointments,
  isLoading = false,
  error,
  onRetry,
  onAppointmentClick,
}: UpcomingAppointmentsProps) {
  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <LuCalendar size={20} /> Upcoming Appointments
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
            <LuCalendar size={20} /> Upcoming Appointments
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-2">
          <p className="text-sm text-red.500 font-medium">Unable to load appointments</p>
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

  if (appointments.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <LuCalendar size={20} /> Upcoming Appointments
          </Card.Title>
        </Card.Header>
        <Card.Body>
          <p className="text-sm text.fg.muted text-center py-8">No upcoming appointments</p>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <Card.Root>
      <Card.Header>
        <Card.Title className="flex items-center gap-2">
          <LuCalendar size={20} /> Upcoming Appointments
        </Card.Title>
      </Card.Header>
      <Card.Body>
        <div className="space-y-3">
          {appointments.map((appointment) => (
            <div
              key={appointment.id}
              className="flex items-start justify-between p-3 border rounded-lg hover:bg-muted/50 transition-colors cursor-pointer"
              onClick={() => onAppointmentClick?.(appointment)}
            >
              <div className="flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <p className="font-medium text-sm">{appointment.customerName}</p>
                  <Badge style={getStatusStyle(appointment.status)}>{appointment.status}</Badge>
                </div>
                <p className="text-xs text.fg.muted">
                  {appointment.serviceName} • {appointment.staffName}
                </p>
                <div className="flex items-center gap-4 text-xs text.fg.muted">
                  <span className="flex items-center gap-1">
                    <LuCalendar size={12} />
                    {formatDate(appointment.startTime)}
                  </span>
                  <span className="flex items-center gap-1">
                    <LuClock size={12} />
                    {formatTime(appointment.startTime)} - {formatTime(appointment.endTime)}
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card.Body>
    </Card.Root>
  )
}