import { useNavigate } from "react-router-dom"
import {
  Grid,
  SimpleGrid,
  Stack,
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
import { useCurrency } from "@/components/ui/naira"
import type { Appointment, PendingAction } from "@/features/auth/types"

export default function DashboardPage() {
  const navigate = useNavigate()
  const currency = useCurrency()

  const { data: metrics, isLoading: metricsLoading, error: metricsError, refetch: refetchMetrics } = useOwnerMetrics()
  const { data: appointments, isLoading: appointmentsLoading, error: appointmentsError, refetch: refetchAppointments } = useUpcomingAppointments()
  const { data: pendingActions, isLoading: pendingActionsLoading, error: pendingActionsError, refetch: refetchPendingActions } = usePendingActions()
  const { data: revenue, isLoading: revenueLoading, error: revenueError, refetch: refetchRevenue } = useRevenueAnalytics()
  const { data: staff, isLoading: staffLoading, error: staffError, refetch: refetchStaff } = useStaffPerformance()

  const handleMetricClick = (type: string) => {
    switch (type) {
      case "revenue": navigate("/revenue"); break
      case "appointments": navigate("/bookings"); break
      case "satisfaction": navigate("/customers"); break
      case "utilization": navigate("/staff"); break
      case "payments": navigate("/revenue"); break
      default: break
    }
  }

  const handleAppointmentClick = (appointment: Appointment) => {
    navigate(`/bookings/${appointment.id}`)
  }

  return (
    <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap={6}>
      <DashboardHeader onSettingsClick={() => navigate("/settings")} />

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
          value={metrics?.satisfaction.count ? metrics.satisfaction.score : "N/A"}
          unit={metrics?.satisfaction.count ? "/5" : ""}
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
          value={metrics?.staffUtilization.availableHours ? metrics.staffUtilization.percentage : "N/A"}
          unit={metrics?.staffUtilization.availableHours ? "%" : ""}
          comparison={metrics?.staffUtilization.availableHours
            ? `${metrics.staffUtilization.bookedHours} of ${metrics.staffUtilization.availableHours} hours booked`
            : "No active staff capacity available"}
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
          value={metrics?.inventoryStatus.lowStockCount ?? "N/A"}
          comparison={metrics?.inventoryStatus.lowStockCount == null
            ? "Inventory tracking is not available"
            : `${metrics.inventoryStatus.expiringCount ?? 0} expiring soon`}
          icon={<LuBox size={20} />}
          isLoading={metricsLoading}
          error={metricsError?.message}
          onRetry={refetchMetrics}
        />
      </Grid>

      <UpcomingAppointments
        appointments={appointments ?? []}
        isLoading={appointmentsLoading}
        error={appointmentsError?.message}
        onRetry={refetchAppointments}
        onAppointmentClick={handleAppointmentClick}
      />

      <PendingActions
        actions={pendingActions ?? []}
        isLoading={pendingActionsLoading}
        error={pendingActionsError?.message}
        onRetry={refetchPendingActions}
        onReview={(action: PendingAction) => {
          if (action.actionUrl) navigate(action.actionUrl)
        }}
      />

      <SimpleGrid columns={{ base: 1, lg: 2 }} gap={6} alignItems="start">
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
          onViewAllStaff={() => navigate("/staff")}
          onStaffClick={() => navigate("/staff")}
        />
      </SimpleGrid>
    </Stack>
  )
}
