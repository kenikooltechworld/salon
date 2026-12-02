import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Box,
  Button,
  Card,
  Flex,
  Grid,
  Heading,
  SimpleGrid,
  Stack,
  Text,
  Badge,
  Skeleton,
} from "@chakra-ui/react";
import { LuTriangle, LuTrendingUp, LuCalendar, LuClock, LuCheck, LuStar, LuUsers, LuBox } from "react-icons/lu";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api";
import type { ReactNode } from "react";

type Trend = "up" | "down" | "neutral";

interface DashboardMetrics {
  revenue: { current: number; previous: number; trend: Trend; trendPercentage: number };
  appointments: { today: number; thisWeek: number; thisMonth: number; trend: Trend };
  satisfaction: { score: number; count: number; trend: Trend };
  staffUtilization: { percentage: number; bookedHours: number; availableHours: number };
  pendingPayments: { count: number; totalAmount: number };
  inventoryStatus: { lowStockCount: number; expiringCount: number };
}

interface PendingAction {
  id: string;
  type: "payment" | "staff" | "inventory" | "customer" | "system";
  description: string;
  priority: "high" | "medium" | "low";
  dueDate: string;
}

interface RevenueAnalytics {
  totalRevenue: number;
  averageDailyRevenue: number;
  growthPercentage: number;
  dailyRevenue: { date: string; revenue: number; label?: string }[];
  weeklyRevenue: { date: string; revenue: number; label?: string }[];
  monthlyRevenue: { date: string; revenue: number; label?: string }[];
  byService: { serviceName: string; revenue: number; percentage: number }[];
  byStaff: { staffName: string; revenue: number; percentage: number }[];
}

interface StaffPerformanceData {
  topStaff: { staffId: string; staffName: string; revenueRank: number; revenue: number; revenueGrowth: number; utilizationRate: number; satisfactionScore: number | null; attendanceRate: number }[];
  averageUtilization: number;
  averageSatisfaction: number | null;
  averageAttendance: number;
}

interface UpcomingAppointment {
  id: string;
  customerName: string;
  serviceName: string;
  staffName: string;
  startTime: string;
  endTime: string;
  status: string;
}

const DASHBOARD_METRICS_KEY = ["dashboard-metrics"];
const DASHBOARD_PENDING_ACTIONS_KEY = ["dashboard-pending-actions"];
const DASHBOARD_REVENUE_KEY = ["dashboard-revenue"];
const DASHBOARD_STAFF_KEY = ["dashboard-staff"];
const DASHBOARD_APPOINTMENTS_KEY = ["dashboard-appointments"];

function formatCurrency(amount: number, currency: string): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(amount);
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

function getTrendColor(trend: Trend): string {
  if (trend === "up") return "green.500";
  if (trend === "down") return "red.500";
  return "fg.muted";
}

function getTrendIcon(trend: Trend | null) {
  if (trend === "up") return <LuTrendingUp size={16} />;
  if (trend === "down") return <LuTrendingUp size={16} color="red.500" />;
  return null;
}

export default function DashboardPage() {
  const navigate = useNavigate();
  const [revenuePeriod, setRevenuePeriod] = useState<"daily" | "weekly" | "monthly">("daily");
  const currency = "NGN";

  const metricsQuery = useQuery<DashboardMetrics>({
    queryKey: DASHBOARD_METRICS_KEY,
    queryFn: async () => {
      const res = await apiClient.get<{ data: DashboardMetrics }>("/owner/dashboard/metrics");
      return res.data.data;
    },
    refetchInterval: 30 * 1000,
    staleTime: 30 * 1000,
  });

  const pendingActionsQuery = useQuery<PendingAction[]>({
    queryKey: DASHBOARD_PENDING_ACTIONS_KEY,
    queryFn: async () => {
      const res = await apiClient.get<{ data: PendingAction[] }>("/owner/dashboard/pending-actions");
      return res.data.data;
    },
  });

  const revenueQuery = useQuery<RevenueAnalytics>({
    queryKey: DASHBOARD_REVENUE_KEY,
    queryFn: async () => {
      const res = await apiClient.get<{ data: RevenueAnalytics }>("/owner/dashboard/revenue");
      return res.data.data;
    },
  });

  const staffQuery = useQuery<StaffPerformanceData>({
    queryKey: DASHBOARD_STAFF_KEY,
    queryFn: async () => {
      const res = await apiClient.get<{ data: StaffPerformanceData }>("/owner/dashboard/staff");
      return res.data.data;
    },
  });

  const appointmentsQuery = useQuery<UpcomingAppointment[]>({
    queryKey: DASHBOARD_APPOINTMENTS_KEY,
    queryFn: async () => {
      const res = await apiClient.get<{ data: UpcomingAppointment[] }>("/owner/dashboard/appointments");
      return res.data.data;
    },
  });

  const isLoading = metricsQuery.isLoading || pendingActionsQuery.isLoading || revenueQuery.isLoading || staffQuery.isLoading || appointmentsQuery.isLoading;
  const m = metricsQuery.data;
  const pendingActions = pendingActionsQuery.data ?? [];
  const revenue = revenueQuery.data;
  const staff = staffQuery.data;
  const appointments = appointmentsQuery.data ?? [];

  const handleMetricClick = (type: string) => {
    switch (type) {
      case "revenue": navigate("/payments"); break;
      case "appointments": navigate("/bookings"); break;
      case "satisfaction": navigate("/customers"); break;
      case "utilization": navigate("/staff"); break;
      case "payments": navigate("/payments"); break;
      case "inventory": navigate("/inventory"); break;
      default: break;
    }
  };

  const handleAppointmentClick = (appointment: UpcomingAppointment) => {
    navigate(`/bookings/${appointment.id}`);
  };

  if (isLoading) {
    return (
      <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap={6}>
        <Skeleton h="8" />
        <Skeleton h="40" />
        <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap={4}>
          {[1, 2, 3, 4].map((i) => (
            <Card.Root key={i}><Card.Body><Skeleton h="8" mt="2" /></Card.Body></Card.Root>
          ))}
        </SimpleGrid>
      </Stack>
    );
  }

  return (
    <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap={6}>
      <Flex align="start" justify="space-between" gap={4} wrap="wrap">
        <Box>
          <Heading size="xl">Dashboard</Heading>
          <Text color="fg.muted" mt="1">
            Welcome back! Here\u2019s your business overview.
          </Text>
        </Box>
        <Button variant="outline" onClick={() => navigate("/settings")} title="Settings">
          <LuTriangle size={20} />
        </Button>
      </Flex>

      <Grid columns={{ base: 1, md: 2, lg: 3 }} gap={4}>
        <MetricCard
          title="Total Revenue"
          value={formatCurrency(m?.revenue.current ?? 0, currency)}
          trend={m?.revenue.trend ?? "neutral"}
          trendPercentage={m?.revenue.trendPercentage ?? 0}
          comparison={`vs ${formatCurrency(m?.revenue.previous ?? 0, currency)} last month`}
          icon={<LuTrendingUp size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("revenue")}
        />
        <MetricCard
          title="Total Appointments"
          value={m?.appointments.thisMonth ?? 0}
          trend={m?.appointments.trend ?? "neutral"}
          comparison={`${m?.appointments.today ?? 0} today, ${m?.appointments.thisWeek ?? 0} this week`}
          icon={<LuCalendar size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("appointments")}
        />
        <MetricCard
          title="Customer Satisfaction"
          value={m?.satisfaction.score ?? 0}
          unit="/5"
          trend={m?.satisfaction.trend ?? "neutral"}
          comparison={`Based on ${m?.satisfaction.count ?? 0} reviews`}
          icon={<LuStar size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("satisfaction")}
        />
        <MetricCard
          title="Staff Utilization"
          value={m?.staffUtilization.percentage ?? 0}
          unit="%"
          comparison={`${m?.staffUtilization.bookedHours ?? 0} of ${m?.staffUtilization.availableHours ?? 0} hours booked`}
          icon={<LuTrendingUp size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("utilization")}
        />
        <MetricCard
          title="Pending Payments"
          value={m?.pendingPayments.count ?? 0}
          comparison={`${formatCurrency(m?.pendingPayments.totalAmount ?? 0, currency)} total`}
          icon={<LuTriangle size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("payments")}
        />
        <MetricCard
          title="Low Stock Items"
          value={m?.inventoryStatus.lowStockCount ?? 0}
          comparison={`${m?.inventoryStatus.expiringCount ?? 0} expiring soon`}
          icon={<LuBox size={20} />}
          isLoading={metricsQuery.isLoading}
          error={metricsQuery.error?.message}
          onRetry={() => metricsQuery.refetch()}
          onClick={() => handleMetricClick("inventory")}
        />
      </Grid>

      <UpcomingAppointmentsSection
        appointments={appointments}
        isLoading={appointmentsQuery.isLoading}
        error={appointmentsQuery.error?.message}
        onRetry={() => appointmentsQuery.refetch()}
        onAppointmentClick={handleAppointmentClick}
      />

      <PendingActionsSection
        actions={pendingActions}
        isLoading={pendingActionsQuery.isLoading}
        error={pendingActionsQuery.error?.message}
        onRetry={() => pendingActionsQuery.refetch()}
      />

      <Grid columns={{ base: 1, lg: 2 }} gap={6}>
        <RevenueChartSection
          data={revenue}
          period={revenuePeriod}
          setPeriod={setRevenuePeriod}
          currency={currency}
          isLoading={revenueQuery.isLoading}
          error={revenueQuery.error?.message}
          onRetry={() => revenueQuery.refetch()}
        />
        <StaffPerformanceSection
          data={staff}
          currency={currency}
          isLoading={staffQuery.isLoading}
          error={staffQuery.error?.message}
          onRetry={() => staffQuery.refetch()}
        />
      </Grid>
    </Stack>
  );
}

function MetricCard({
  title,
  value,
  unit = "",
  trend,
  trendPercentage,
  comparison,
  icon,
  onClick,
  isLoading,
  error,
  onRetry,
}: {
  title: string;
  value: string | number;
  unit?: string;
  trend?: Trend;
  trendPercentage?: number;
  comparison?: string;
  icon: ReactNode;
  onClick?: () => void;
  isLoading?: boolean;
  error?: string;
  onRetry?: () => void;
}) {
  if (isLoading) {
    return (
      <Card.Root _hover={{ boxShadow: "md", transition: "box-shadow 0.2s" }} cursor="pointer" onClick={onClick}>
        <Card.Header pb="3">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
        </Card.Header>
        <Card.Body gap={3}>
          <Skeleton h="8" w="24" />
          <Skeleton h="4" w="32" />
        </Card.Body>
      </Card.Root>
    );
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header pb="3">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
        </Card.Header>
        <Card.Body gap={2}>
          <Text fontSize="xs" fontWeight="medium" color="red.500">Unable to load metric</Text>
          <Text fontSize="xs" color="fg.muted">{error || "Network error. Please try again."}</Text>
          {onRetry && (
              <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} w="full">
                <LuCheck size={14} /> Retry
              </Button>
          )}
        </Card.Body>
      </Card.Root>
    );
  }

  const trendColor = getTrendColor(trend ?? "neutral");

  return (
    <Card.Root _hover={{ boxShadow: "md", transition: "box-shadow 0.2s" }} cursor="pointer" onClick={onClick}>
      <Card.Header pb="3">
        <Flex align="center" justify="space-between">
          <Text fontSize="sm" fontWeight="medium" color="fg.muted">{title}</Text>
          {icon && <Box color="primary">{icon}</Box>}
        </Flex>
      </Card.Header>
      <Card.Body gap={3}>
        <Flex align="baseline" gap="1">
          <Text fontSize="3xl" fontWeight="bold">{value}</Text>
          {unit && <Text fontSize="sm" color="fg.muted">{unit}</Text>}
        </Flex>
        {(trend || comparison) && (
          <Stack gap={1}>
            {trend && trendPercentage !== undefined && (
              <Flex align="center" gap="1" fontSize="sm" fontWeight="medium" color={trendColor}>
                {getTrendIcon(trend)}
                <Text>{Math.abs(trendPercentage)}%</Text>
              </Flex>
            )}
            {comparison && <Text fontSize="xs" color="fg.muted">{comparison}</Text>}
          </Stack>
        )}
        {onRetry && (
          <Button variant="ghost" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} title="Refresh this metric" px="2">
            <LuCheck size={14} />
          </Button>
        )}
      </Card.Body>
    </Card.Root>
  );
}

function UpcomingAppointmentsSection({
  appointments,
  isLoading,
  error,
  onRetry,
  onAppointmentClick,
}: {
  appointments: UpcomingAppointment[];
  isLoading?: boolean;
  error?: string;
  onRetry?: () => void;
  onAppointmentClick?: (appointment: UpcomingAppointment) => void;
}) {
  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuCalendar size={20} />
            <Card.Title>Upcoming Appointments</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={3}>
          {[1, 2, 3].map((i) => <Skeleton key={i} h="16" w="full" />)}
        </Card.Body>
      </Card.Root>
    );
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header>
          <Flex align="center" gap="2">
            <LuCalendar size={20} />
            <Card.Title>Upcoming Appointments</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={2}>
          <Text fontSize="sm" fontWeight="medium" color="red.500">Unable to load appointments</Text>
          <Text fontSize="sm" color="fg.muted">{error}</Text>
          {onRetry && (
            <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} w="full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    );
  }

  if (appointments.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuCalendar size={20} />
            <Card.Title>Upcoming Appointments</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body>
          <Text fontSize="sm" color="fg.muted" textAlign="center" py="8">No upcoming appointments</Text>
        </Card.Body>
      </Card.Root>
    );
  }

  return (
    <Card.Root>
      <Card.Header>
        <Flex align="center" gap="2">
          <LuCalendar size={20} />
          <Card.Title>Upcoming Appointments</Card.Title>
        </Flex>
      </Card.Header>
      <Card.Body>
        <Stack gap={3}>
          {appointments.map((appointment) => (
            <Box key={appointment.id} flex="items-start justify-between" p="3" border="1px" borderColor="muted.200" rounded="lg" _hover={{ bg: "muted.50" }} transition="colors 0.2s" cursor="pointer" onClick={() => onAppointmentClick?.(appointment)}>
              <Box flex="1" gap={1}>
                <Flex align="center" gap="2">
                  <Text fontSize="sm" fontWeight="medium">{appointment.customerName}</Text>
                  <Badge colorScheme={appointment.status === "confirmed" ? "green" : appointment.status === "pending" ? "yellow" : appointment.status === "completed" ? "blue" : "red"}>
                    {appointment.status}
                  </Badge>
                </Flex>
                <Text fontSize="xs" color="fg.muted">{appointment.serviceName} \u2022 {appointment.staffName}</Text>
                <Flex align="center" gap="4" fontSize="xs" color="fg.muted">
                  <Flex align="center" gap="1">
                    <LuCalendar size={12} />
                    {formatDate(appointment.startTime)}
                  </Flex>
                  <Flex align="center" gap="1">
                    <LuClock size={12} />
                    {formatTime(appointment.startTime)} - {formatTime(appointment.endTime)}
                  </Flex>
                </Flex>
              </Box>
            </Box>
          ))}
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}

function PendingActionsSection({
  actions,
  isLoading,
  error,
  onRetry,
}: {
  actions: PendingAction[];
  isLoading?: boolean;
  error?: string;
  onRetry?: () => void;
}) {
  const safeActions = Array.isArray(actions) ? actions : [];

  const typeIcons: Record<string, ReactNode> = {
    payment: <LuCheck size={20} />,
    staff: <LuUsers size={20} />,
    inventory: <LuBox size={20} />,
    customer: <LuUsers size={20} />,
    system: <LuTriangle size={20} />,
  };

  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuTriangle size={20} />
            <Card.Title>Pending Actions</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={3}>
          {[1, 2, 3].map((i) => <Skeleton key={i} h="16" w="full" />)}
        </Card.Body>
      </Card.Root>
    );
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header>
          <Flex align="center" gap="2">
            <LuTriangle size={20} />
            <Card.Title>Pending Actions</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={2}>
          <Text fontSize="sm" fontWeight="medium" color="red.500">Unable to load pending actions</Text>
          <Text fontSize="sm" color="fg.muted">{error}</Text>
          {onRetry && (
            <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} w="full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    );
  }

  if (safeActions.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuTriangle size={20} />
            <Card.Title>Pending Actions</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body>
          <Text fontSize="sm" color="fg.muted" textAlign="center" py="8">No pending actions</Text>
        </Card.Body>
      </Card.Root>
    );
  }

  const displayedActions = safeActions.slice(0, 10);
  const hasMore = safeActions.length > 10;

  return (
    <Card.Root>
      <Card.Header>
        <Flex align="center" gap="2">
          <LuTriangle size={20} />
          <Card.Title>Pending Actions</Card.Title>
        </Flex>
      </Card.Header>
      <Card.Body>
        <Stack gap={3}>
          {displayedActions.map((action) => (
            <Box key={action.id} flex="items-start justify-between" p="3" border="1px" borderColor="muted.200" rounded="lg" _hover={{ bg: "muted.50" }} transition="colors 0.2s">
              <Box flex="1" gap={1}>
                <Flex align="center" gap="2">
                  <Box as="span">{typeIcons[action.type] ?? <LuTriangle size={20} />}</Box>
                  <Text fontSize="sm" fontWeight="medium">{action.description}</Text>
                  <Badge colorScheme={action.priority === "high" ? "red" : action.priority === "medium" ? "yellow" : "blue"}>
                    {action.priority}
                  </Badge>
                </Flex>
                <Text fontSize="xs" color="fg.muted">Due: {formatDate(action.dueDate)}</Text>
              </Box>
              <Flex gap="2" ml="2">
                <Button type="button" variant="ghost" size="xs" title="Mark as complete">
                  <LuCheck size={16} />
                </Button>
                <Button type="button" variant="ghost" size="xs" title="Dismiss">
                  <LuTriangle size={16} />
                </Button>
              </Flex>
            </Box>
          ))}
          {hasMore && (
            <Button variant="outline" w="full" size="xs">View All ({safeActions.length} total)</Button>
          )}
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}

function RevenueChartSection({
  data,
  period,
  setPeriod,
  currency,
  isLoading,
  error,
  onRetry,
}: {
  data?: RevenueAnalytics;
  period: "daily" | "weekly" | "monthly";
  setPeriod: (p: "daily" | "weekly" | "monthly") => void;
  currency: string;
  isLoading?: boolean;
  error?: string;
  onRetry?: () => void;
}) {
  const chartData = period === "daily" ? data?.dailyRevenue : period === "weekly" ? data?.weeklyRevenue : data?.monthlyRevenue;

  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuTrendingUp size={20} />
            <Card.Title>Revenue Analytics</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={4}>
          <Skeleton h="64" w="full" />
          <Skeleton h="10" w="full" />
        </Card.Body>
      </Card.Root>
    );
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header>
          <Flex align="center" gap="2">
            <LuTrendingUp size={20} />
            <Card.Title>Revenue Analytics</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={2}>
          <Text fontSize="sm" fontWeight="medium" color="red.500">Unable to load revenue data</Text>
          <Text fontSize="sm" color="fg.muted">{error}</Text>
          {onRetry && (
            <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} w="full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    );
  }

  if (!chartData || chartData.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" justify="space-between" gap={3} sm={{ flexDirection: "row", alignItems: "center" }}>
            <Flex align="center" gap="2">
              <LuTrendingUp size={20} />
              <Card.Title>Revenue Analytics</Card.Title>
            </Flex>
            <Flex gap="2" flexWrap="wrap">
              <Button variant={period === "daily" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("daily")}>Daily</Button>
              <Button variant={period === "weekly" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("weekly")}>Weekly</Button>
              <Button variant={period === "monthly" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("monthly")}>Monthly</Button>
            </Flex>
          </Flex>
        </Card.Header>
        <Card.Body>
          <Text fontSize="lg" fontWeight="medium" textAlign="center" py="12" color="fg.muted">No revenue data available yet</Text>
          <Text fontSize="sm" textAlign="center" color="fg.muted">Revenue data will appear here once you have completed appointments</Text>
        </Card.Body>
      </Card.Root>
    );
  }

  return (
    <Card.Root>
      <Card.Header>
        <Flex align="center" justify="space-between" gap={3} sm={{ flexDirection: "row", alignItems: "center" }}>
          <Flex align="center" gap="2">
            <LuTrendingUp size={20} />
            <Card.Title>Revenue Analytics</Card.Title>
          </Flex>
          <Flex gap="2" flexWrap="wrap">
            <Button variant={period === "daily" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("daily")}>Daily</Button>
            <Button variant={period === "weekly" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("weekly")}>Weekly</Button>
            <Button variant={period === "monthly" ? "solid" : "outline"} size="xs" onClick={() => setPeriod("monthly")}>Monthly</Button>
          </Flex>
        </Flex>
      </Card.Header>
      <Card.Body gap={6}>
        <Box w="full" h="380" bg="white" rounded="lg" position="relative" />
        <Grid columns={{ base: 1, sm: 3 }} gap={4}>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Total Revenue</Text>
            <Text fontSize="2xl" fontWeight="bold">{formatCurrency(data?.totalRevenue ?? 0, currency)}</Text>
          </Stack>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Average Daily</Text>
            <Text fontSize="2xl" fontWeight="bold">{formatCurrency(data?.averageDailyRevenue ?? 0, currency)}</Text>
          </Stack>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Growth</Text>
            <Text fontSize="2xl" fontWeight="bold" color={(data?.growthPercentage ?? 0) >= 0 ? "green.500" : "red.500"}>
              {(data?.growthPercentage ?? 0) >= 0 ? "+" : ""}{(data?.growthPercentage ?? 0).toFixed(1)}%
            </Text>
          </Stack>
        </Grid>

        <Stack gap={2}>
          <Text fontSize="sm" fontWeight="medium">Revenue by Service</Text>
          <Stack gap={2}>
            {data?.byService?.slice(0, 5).map((service) => (
              <Box key={service.serviceName} flex="items-center justify-between" fontSize="sm">
                <Text color="fg.muted">{service.serviceName}</Text>
                <Flex align="center" gap="2">
                  <Box h="2" w="24" rounded="full" bg="muted.200">
                    <Box h="2" rounded="full" bg="primary.500" width={`${service.percentage}%`} />
                  </Box>
                  <Text fontWeight="medium" w="16" textAlign="right">{formatCurrency(service.revenue, currency)}</Text>
                </Flex>
              </Box>
            ))}
          </Stack>
        </Stack>

        <Stack gap={2}>
          <Text fontSize="sm" fontWeight="medium">Top Staff by Revenue</Text>
          <Stack gap={2}>
            {data?.byStaff?.slice(0, 5).map((staff) => (
              <Box key={staff.staffName} flex="items-center justify-between" fontSize="sm">
                <Text color="fg.muted">{staff.staffName}</Text>
                <Flex align="center" gap="2">
                  <Box h="2" w="24" rounded="full" bg="muted.200">
                    <Box h="2" rounded="full" bg="primary.500" width={`${staff.percentage}%`} />
                  </Box>
                  <Text fontWeight="medium" w="16" textAlign="right">{formatCurrency(staff.revenue, currency)}</Text>
                </Flex>
              </Box>
            ))}
          </Stack>
        </Stack>

        <Flex flexDirection={{ base: "column", sm: "row" }} gap="2">
          <Button variant="outline" size="xs" flex="1">Export PDF</Button>
          <Button variant="outline" size="xs" flex="1">Export CSV</Button>
        </Flex>
      </Card.Body>
    </Card.Root>
  );
}

function StaffPerformanceSection({
  data,
  currency,
  isLoading,
  error,
  onRetry,
}: {
  data?: StaffPerformanceData;
  currency: string;
  isLoading?: boolean;
  error?: string;
  onRetry?: () => void;
}) {
  if (isLoading) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuUsers size={20} />
            <Card.Title>Staff Performance</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={3}>
          {[1, 2, 3, 4, 5].map((i) => <Skeleton key={i} h="12" w="full" />)}
        </Card.Body>
      </Card.Root>
    );
  }

  if (error) {
    return (
      <Card.Root borderColor="red.200" bg="red.50">
        <Card.Header>
          <Flex align="center" gap="2">
            <LuUsers size={20} />
            <Card.Title>Staff Performance</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body gap={2}>
          <Text fontSize="sm" fontWeight="medium" color="red.500">Unable to load staff performance</Text>
          <Text fontSize="sm" color="fg.muted">{error}</Text>
          {onRetry && (
            <Button variant="outline" size="xs" onClick={(e) => { e.stopPropagation(); onRetry(); }} w="full">
              Retry
            </Button>
          )}
        </Card.Body>
      </Card.Root>
    );
  }

  if (!data || data.topStaff.length === 0) {
    return (
      <Card.Root>
        <Card.Header>
          <Flex align="center" gap="2">
            <LuUsers size={20} />
            <Card.Title>Staff Performance</Card.Title>
          </Flex>
        </Card.Header>
        <Card.Body>
          <Text fontSize="sm" color="fg.muted" textAlign="center" py="8">No staff performance data available</Text>
        </Card.Body>
      </Card.Root>
    );
  }

  return (
    <Card.Root>
      <Card.Header>
        <Flex align="center" gap="2">
          <LuUsers size={20} />
          <Card.Title>Staff Performance</Card.Title>
        </Flex>
      </Card.Header>
      <Card.Body gap={4}>
        <Grid columns={3} gap={3} p="3" bg="muted.100" rounded="lg">
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Avg Utilization</Text>
            <Text fontSize="lg" fontWeight="bold">{data.averageUtilization.toFixed(1)}%</Text>
          </Stack>
          <Stack gap={1}>
            <Text fontSize="xs" color="fg.muted">Avg Satisfaction</Text>
            <Text fontSize="lg" fontWeight="bold">{data.averageSatisfaction !== null && data.averageSatisfaction !== undefined ? data.averageSatisfaction.toFixed(1) : "N/A"} /5</Text>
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
              <Box key={staff.staffId} p="3" border="1px" borderColor="muted.200" rounded="lg" _hover={{ bg: "muted.50" }} transition="colors 0.2s" cursor="pointer">
                <Flex justify="space-between" mb="2">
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
                </Flex>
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
                      {staff.satisfactionScore !== null && staff.satisfactionScore !== undefined ? staff.satisfactionScore.toFixed(1) : "N/A"} /5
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

          <Button variant="outline" w="full" size="xs">View All Staff</Button>
        </Stack>
      </Card.Body>
    </Card.Root>
  );
}