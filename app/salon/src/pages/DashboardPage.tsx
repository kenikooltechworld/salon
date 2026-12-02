import { useNavigate } from "react-router-dom"
import {
  Box,
  Button,
  Flex,
  Grid,
  SimpleGrid,
  Stack,
  Skeleton,
} from "@chakra-ui/react"
import { LuTriangle, LuTrendingUp, LuCalendar, LuStar, LuBox } from "react-icons/lu"
import { useOwnerMetrics, useUpcomingAppointments, usePendingActions, useRevenueAnalytics, useStaffPerformance } from "@/hooks/owner"
import { DashboardHeader } from "@/components/owner/DashboardHeader"
import { MetricCard } from "@/components/owner/MetricCard"
import { UpcomingAppointments } from "@/components/owner/UpcomingAppointments"
import { PendingActions } from "@/components/owner/PendingActions"
import { RevenueChart } from "@/components/owner/RevenueChart"
import { StaffPerformance } from "@/components/owner/StaffPerformance"
import { formatCurrency } from "@/lib/utils/format"

const currency = "NGN"

export default function DashboardPage() {
  const navigate = useNavigate()

  const { data: metrics, isLoading: metricsLoading, error: metricsError, refetch: refetchMetrics } = useOwnerMetrics()
  const { data: appointments, isLoading: appointmentsLoading, error: appointmentsError } = useUpcomingAppointments()
  const { data: pendingActions, isLoading: pendingActionsLoading, error: pendingActionsError, refetch: refetchPendingActions } = usePendingActions()
  const { data: revenue, isLoading: revenueLoading, error: revenueError, refetch: refetchRevenue } = useRevenueAnalytics()
  const { data: staff, isLoading: staffLoading, error: staffError, refetch: refetchStaff } = useStaffPerformance()

  const isLoading = metricsLoading || pendingActionsLoading || revenueLoading || staffLoading || appointmentsLoading

  const handleMetricClick = (type: string) => {
    switch (type) {
      case "revenue": navigate("/payments"); break
      case "appointments": navigate("/bookings"); break
      case "satisfaction": navigate("/customers"); break
      case "utilization": navigate("/staff"); break
      case "payments": navigate("/payments"); break
      case "inventory": navigate("/inventory"); break
      default: break
    }
  }

  const handleAppointmentClick = (appointment: any) => {
    navigate(`/bookings/${appointment.id}`)
  }

  if (isLoading) {
    return (
      <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap={6}>
        <Skeleton h="8" />
        <Skeleton h="40" />
        <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap={4}>
          {[1, 2, 3, 4].map((i) => (
            <Box key={i}><Skeleton h="8" mt="2" /></Box>
          ))}
        </SimpleGrid>
      </Stack>
    )
  }

  return (
    <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap={6}>
      <Flex align="start" justify="space-between" gap={4} wrap="wrap">
        <DashboardHeader onSettingsClick={() => navigate("/settings")} />
        <Button variant="outline" onClick={() => navigate("/settings")} title="Settings">
          <LuTriangle size={20} />
        </Button>
      </Flex>

      <Grid columns={{ base: 1, md: 2, lg: 3 }} gap={4}>
        <MetricCard
          title="Total Revenue"
          value={formatCurrency(metrics?.revenue.current ?? 0, currency)}
          trend={metrics?.revenue.trend ?? "neutral"}
          trendPercentage={metrics?.revenue.trendPercentage ?? 0}
          comparison={`vs ${formatCurrency(metrics?.revenue.previous ?? 0, currency)} last month`}
          icon={<LuTrendingUp size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("revenue")}
        />
        <MetricCard
          title="Total Appointments"
          value={metrics?.appointments.thisMonth ?? 0}
          trend={metrics?.appointments.trend ?? "neutral"}
          comparison={`${metrics?.appointments.today ?? 0} today, ${metrics?.appointments.thisWeek ?? 0} this week`}
          icon={<LuCalendar size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("appointments")}
        />
        <MetricCard
          title="Customer Satisfaction"
          value={metrics?.satisfaction.score ?? 0}
          unit="/5"
          trend={metrics?.satisfaction.trend ?? "neutral"}
          comparison={`Based on ${metrics?.satisfaction.count ?? 0} reviews`}
          icon={<LuStar size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("satisfaction")}
        />
        <MetricCard
          title="Staff Utilization"
          value={metrics?.staffUtilization.percentage ?? 0}
          unit="%"
          comparison={`${metrics?.staffUtilization.bookedHours ?? 0} of ${metrics?.staffUtilization.availableHours ?? 0} hours booked`}
          icon={<LuTrendingUp size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("utilization")}
        />
        <MetricCard
          title="Pending Payments"
          value={metrics?.pendingPayments.count ?? 0}
          comparison={`${formatCurrency(metrics?.pendingPayments.totalAmount ?? 0, currency)} total`}
          icon={<LuTriangle size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("payments")}
        />
        <MetricCard
          title="Low Stock Items"
          value={metrics?.inventoryStatus.lowStockCount ?? 0}
          comparison={`${metrics?.inventoryStatus.expiringCount ?? 0} expiring soon`}
          icon={<LuBox size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
          onClick={() => handleMetricClick("inventory")}
        />
      </Grid>

      <UpcomingAppointments
        appointments={appointments ?? []}
        isLoading={appointmentsLoading}
        error={appointmentsError?.message}
        onAppointmentClick={handleAppointmentClick}
      />

      <PendingActions
        actions={pendingActions ?? []}
        isLoading={pendingActionsLoading}
        error={pendingActionsError?.message}
        onRetry={refetchPendingActions}
        onMarkComplete={() => {}}
        onDismiss={() => {}}
        isMarkingComplete={false}
        isDismissing={false}
      />

      <RevenueChart
        data={revenue}
        isLoading={revenueLoading}
        error={revenueError?.message}
        onRetry={refetchRevenue}
        currency={currency}
      />
      <StaffPerformance
        data={staff}
        currency={currency}
        isLoading={staffLoading}
        error={staffError?.message}
        onRetry={refetchStaff}
        onStaffClick={() => navigate("/staff")}
      />
    </Stack>
  )
}
