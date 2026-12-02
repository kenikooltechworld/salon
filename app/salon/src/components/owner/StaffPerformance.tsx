import { Box, Button, Card, Grid, Skeleton, Stack, Text } from "@chakra-ui/react"
import { UsersIcon } from "@/components/icons"
import { formatCurrency } from "@/lib/utils/format"
import type { StaffPerformanceData } from "@/features/auth/types"

interface StaffPerformanceProps {
  data?: StaffPerformanceData
  isLoading?: boolean
  error?: string
  onRetry?: () => void
  onViewAllStaff?: () => void
  onStaffClick?: (staffId: string) => void
  currency?: string
}

export function StaffPerformance({
  data,
  isLoading = false,
  error,
  onRetry,
  onViewAllStaff,
  onStaffClick,
  currency = "NGN",
}: StaffPerformanceProps) {
  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <UsersIcon size={20} /> Staff Performance
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <Skeleton key={i} className="h-12 w-full" />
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
            <UsersIcon size={20} /> Staff Performance
          </Card.Title>
        </Card.Header>
        <Card.Body className="space-y-2">
          <p className="text-sm text-red.500 font-medium">Unable to load staff performance</p>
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

  if (!data || data.topStaff.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Card.Title className="flex items-center gap-2">
            <UsersIcon size={20} /> Staff Performance
          </Card.Title>
        </Card.Header>
        <Card.Body>
          <p className="text-sm text.fg.muted text-center py-8">
            No staff performance data available
          </p>
        </Card.Body>
      </Card.Root>
    )
  }

  return (
    <Card.Root>
      <Card.Header>
        <Card.Title className="flex items-center gap-2">
          <UsersIcon size={20} /> Staff Performance
        </Card.Title>
      </Card.Header>
      <Card.Body className="space-y-4">
        <Grid columns={3} gap={3} p="3" bg="muted.100" rounded="lg">
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Avg Utilization</Text>
            <Text fontSize="lg" fontWeight="bold">{data.averageUtilization.toFixed(1)}%</Text>
          </Stack>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Avg Satisfaction</Text>
            <Text fontSize="lg" fontWeight="bold">
              {data.averageSatisfaction !== null && data.averageSatisfaction !== undefined
                ? data.averageSatisfaction.toFixed(1)
                : "N/A"}
              /5
            </Text>
          </Stack>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Avg Attendance</Text>
            <Text fontSize="lg" fontWeight="bold">{data.averageAttendance.toFixed(1)}%</Text>
          </Stack>
        </Grid>

        <Stack gap={2}>
          <Text fontSize="sm" fontWeight="medium">Top 5 Staff by Revenue</Text>
          <Stack gap={2}>
            {data.topStaff.map((staff) => (
              <Box
                key={staff.staffId}
                p="3"
                border="1px"
                borderColor="muted.200"
                rounded="lg"
                _hover={{ bg: "muted.50" }}
                transition="colors 0.2s"
                cursor="pointer"
                onClick={() => onStaffClick?.(staff.staffId)}
              >
                <Box flex="items-start justify-between" mb="2">
                  <Box>
                    <Text fontSize="sm" fontWeight="medium">{staff.staffName}</Text>
                    <Text fontSize="xs" color="fg.muted">Rank #{staff.revenueRank}</Text>
                  </Box>
                  <Box textAlign="right">
                    <Text fontSize="sm" fontWeight="bold">{formatCurrency(staff.revenue, currency)}</Text>
                    <Text fontSize="xs" color={staff.revenueGrowth >= 0 ? "green.500" : "red.500"}>
                      {staff.revenueGrowth >= 0 ? "+" : ""}{staff.revenueGrowth.toFixed(1)}%
                    </Text>
                  </Box>
                </Box>
                <Grid columns={3} gap={2} fontSize="xs">
                  <Stack gap={1}>
                    <Text color="fg.muted">Utilization</Text>
                    <Box w="full" h="1.5" mt="1" rounded="full" bg="muted.200">
                      <Box h="1.5" rounded="full" bg="primary.500" width={`${staff.utilizationRate}%`} />
                    </Box>
                    <Text mt="1" color="fg.muted">{staff.utilizationRate.toFixed(0)}%</Text>
                  </Stack>
                  <Stack gap={1}>
                    <Text color="fg.muted">Satisfaction</Text>
                    <Text fontWeight="bold">
                      {staff.satisfactionScore !== null && staff.satisfactionScore !== undefined
                        ? staff.satisfactionScore.toFixed(1)
                        : "N/A"}
                      /5
                    </Text>
                  </Stack>
                  <Stack gap={1}>
                    <Text color="fg.muted">Attendance</Text>
                    <Text fontWeight="bold">{staff.attendanceRate.toFixed(0)}%</Text>
                  </Stack>
                </Grid>
              </Box>
            ))}
          </Stack>

          <Button variant="outline" w="full" size="sm" onClick={onViewAllStaff}>
            View All Staff
          </Button>
        </Stack>
      </Card.Body>
    </Card.Root>
  )
}