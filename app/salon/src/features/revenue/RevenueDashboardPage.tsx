import { useState } from "react";
import { Alert, Box, Card, Flex, Heading, NativeSelect, Spinner, Stack, Text } from "@chakra-ui/react";
import { useAuthStore } from "@/features/auth";
import { formatCurrency, useCurrency } from "@/components/ui/naira";
import { revenueApi, type RevenuePeriod, type RevenueOverview, type RevenueByServiceResponse, type RevenueByStaffResponse, type PaymentStatusBreakdown, type RefundBreakdown, type RevenueTimeSeries } from "@/features/revenue/api";
import { useQuery } from "@tanstack/react-query";

export default function RevenueDashboardPage() {
  const { user, tenant } = useAuthStore();
  const currency = useCurrency();

  const [period, setPeriod] = useState<RevenuePeriod>("month");

  const { data: overview, isLoading: overviewLoading, isError: overviewError } = useQuery<RevenueOverview>({
    queryKey: ["revenue-overview", period],
    queryFn: async () => revenueApi.overview({ period }),
    enabled: !!user && !!tenant,
  });

  const { data: timeSeries, isLoading: timeSeriesLoading, isError: timeSeriesError } = useQuery<RevenueTimeSeries>({
    queryKey: ["revenue-timeseries", period],
    queryFn: async () => revenueApi.timeSeries({ period }),
    enabled: !!user && !!tenant,
  });

  const { data: byService, isLoading: byServiceLoading, isError: byServiceError } = useQuery<RevenueByServiceResponse>({
    queryKey: ["revenue-byservice", period],
    queryFn: async () => revenueApi.byService({ period, limit: 8 }),
    enabled: !!user && !!tenant,
  });

  const { data: byStaff, isLoading: byStaffLoading, isError: byStaffError } = useQuery<RevenueByStaffResponse>({
    queryKey: ["revenue-bystaff", period],
    queryFn: async () => revenueApi.byStaff({ period, limit: 6 }),
    enabled: !!user && !!tenant,
  });

  const { data: paymentStatus, isLoading: paymentStatusLoading, isError: paymentStatusError } = useQuery<PaymentStatusBreakdown>({
    queryKey: ["revenue-paymentstatus", period],
    queryFn: async () => revenueApi.paymentStatusBreakdown({ period }),
    enabled: !!user && !!tenant,
  });

  const { data: refunds, isLoading: refundsLoading, isError: refundsError } = useQuery<RefundBreakdown>({
    queryKey: ["revenue-refunds", period],
    queryFn: async () => revenueApi.refunds({ period }),
    enabled: !!user && !!tenant,
  });

  if (!tenant || !user) {
    return (
      <Box textAlign="center" py={32}>
        <Text color="fg.muted">Please log in to view revenue dashboard</Text>
      </Box>
    );
  }

  const isLoading =
    overviewLoading ||
    timeSeriesLoading ||
    byServiceLoading ||
    byStaffLoading ||
    paymentStatusLoading ||
    refundsLoading;

  if (isLoading && !overview) {
    return (
      <Box py={32} textAlign="center">
        <Spinner size="lg" />
        <Text color="fg.muted" mt="4">Loading revenue data…</Text>
      </Box>
    );
  }

  const formatAmount = (value: number | string | null | undefined) =>
    value != null ? formatCurrency(Number(value), currency) : "—";

  return (
    <Box p={6} maxW="xl" mx="auto">
      <Card.Root p={4} mb={3} shadow="sm">
        <Flex justify="space-between" align="center" mb={3}>
          <Heading size="xl" mb={0}>
            {tenant.name || "Revenue Dashboard"}
          </Heading>
          <NativeSelect.Root disabled={isLoading}>
            <NativeSelect.Field value={period} onChange={(e) => setPeriod(e.target.value as RevenuePeriod)}>
              <option value="day">Daily</option>
              <option value="week">Weekly</option>
              <option value="month">Monthly</option>
              <option value="year">Yearly</option>
            </NativeSelect.Field>
            <NativeSelect.Indicator />
          </NativeSelect.Root>
        </Flex>

        <Flex justify="space-between" mt={3}>
          <Flex direction="column" gap={1}>
            <Text fontSize="sm" color="fg.muted">Current Period Revenue</Text>
            <Heading size="2xl" color="green.600">
              {overview ? formatAmount(overview.currentRevenue) : "—"}
            </Heading>
          </Flex>
          <Flex direction="column" gap={1} ml={3}>
            <Text fontSize="sm" color="fg.muted">Previous Period</Text>
            <Heading size="2xl" color="gray.400">
              {overview ? formatAmount(overview.previousRevenue) : "—"}
            </Heading>
          </Flex>
        </Flex>

        <Flex justify="space-between" mt={3}>
          <Flex direction="column" gap={1}>
            <Text fontSize="sm" color="fg.muted">Growth</Text>
            <Heading size="xl" color={overview?.trend === "up" ? "green.500" : overview?.trend === "down" ? "red.500" : "gray.500"}>
              {overview ? `${overview.growthPercentage}%` : "—"}
            </Heading>
          </Flex>
          <Flex direction="column" gap={1} ml={3}>
            <Text fontSize="sm" color="fg.muted">Net Revenue</Text>
            <Heading size="xl" color="blue.500">
              {overview ? formatAmount(overview.netRevenue) : "—"}
            </Heading>
          </Flex>
        </Flex>

        <Flex direction="row" align="center" gap={4} mt={3}>
          <Text color="fg.muted">Refunds:</Text>
          <Text color="red.500">
            {overview ? `${overview.refunds} refunds` : "—"}
          </Text>
        </Flex>
      </Card.Root>

      {[
        overviewError,
        timeSeriesError,
        byServiceError,
        byStaffError,
        paymentStatusError,
        refundsError,
      ].some(Boolean) && (
        <Alert.Root status="error" mb={3}>
          <Alert.Indicator />
          <Alert.Description>
            Some revenue data could not be loaded. Check your report access and try again later.
          </Alert.Description>
        </Alert.Root>
      )}

      {/* Time Series */}
      <Card.Root p={4} mb={3} shadow="sm">
        <Heading size="sm" mb={3}>Revenue Trend</Heading>
        <Stack direction="row" align="center" gap={2} overflowX="auto" px={2}>
          {timeSeries && timeSeries.data.length > 0 ? (
            timeSeries.data.map((point: { label: string }, index: number) => (
              <Box
                key={index}
                flex="0 0 auto"
                width={index === timeSeries.data.length - 1 ? "auto" : 35}
                height={20}
                bg="green.300"
                borderRadius="2px"
                color="white"
                fontSize="sm"
                fontWeight="medium"
              >
                <Text fontSize="xs">{point.label}</Text>
              </Box>
            ))
          ) : (
            <Text color="fg.muted" textAlign="center">
              {timeSeriesLoading ? "Loading chart data…" : "No data available"}
            </Text>
          )}
        </Stack>
      </Card.Root>

      {/* Breakdowns Section */}
      <Flex direction="column" gap={3} mt={3}>
        {/* By Service */}
        <Card.Root p={3} shadow="sm">
          <Heading size="sm" mb={3}>Revenue by Service</Heading>
          {byService && byService.services.length > 0 ? (
            <Stack direction="column" gap={1}>
              {byService.services.map((svc, i) => (
                <Flex
                  key={i}
                  justify="space-between"
                  align="center"
                  borderBottomWidth="1px"
                  borderColor="border.emphasized"
                  p={2}
                  mb={1}
                >
                  <Text fontSize="sm">{svc.serviceName}</Text>
                  <Flex direction="row" align="center" gap={2}>
                    <Text fontWeight="medium" color="green.600">
                      {formatAmount(svc.revenue)}
                    </Text>
                    <Text fontSize="xs" color="fg.muted">{svc.percentage}%</Text>
                  </Flex>
                </Flex>
              ))}
            </Stack>
          ) : (
            <Text color="fg.muted" textAlign="center">
              {byServiceLoading ? "Loading…" : "No services found"}
            </Text>
          )}
          <Text fontSize="xs" color="fg.muted">
            Total: {formatAmount(byService?.totalRevenue)} across{" "}
            {byService?.services.length ?? 0} services
          </Text>
        </Card.Root>

        {/* By Staff */}
        <Card.Root p={3} shadow="sm">
          <Heading size="sm" mb={3}>Revenue by Staff</Heading>
          {byStaff && byStaff.staff.length > 0 ? (
            <Stack direction="column" gap={1}>
              {byStaff.staff.map((staff, i) => (
                <Flex
                  key={i}
                  justify="space-between"
                  align="center"
                  borderBottomWidth="1px"
                  borderColor="border.emphasized"
                  p={2}
                  mb={1}
                >
                  <Text fontSize="sm">{staff.staffName}</Text>
                  <Flex direction="row" align="center" gap={2}>
                    <Text fontWeight="medium" color="green.600">
                      {formatAmount(staff.revenue)}
                    </Text>
                    <Text fontSize="xs" color="fg.muted">#{staff.rank}</Text>
                  </Flex>
                </Flex>
              ))}
            </Stack>
          ) : (
            <Text color="fg.muted" textAlign="center">
              {byStaffLoading ? "Loading…" : "No staff found"}
            </Text>
          )}
          <Text fontSize="xs" color="fg.muted">
            Total: {formatAmount(byStaff?.totalRevenue)} across{" "}
            {byStaff?.staff.length ?? 0} staff members
          </Text>
        </Card.Root>

        {/* Payment Status */}
        <Card.Root p={3} shadow="sm">
          <Heading size="sm" mb={3}>Payment Status</Heading>
          {paymentStatus && paymentStatus.breakdown.length > 0 ? (
            <Stack direction="column" gap={1}>
              {paymentStatus.breakdown.map((item, i) => (
                <Flex
                  key={i}
                  justify="space-between"
                  align="center"
                  borderBottomWidth="1px"
                  borderColor="border.emphasized"
                  p={2}
                  mb={1}
                >
                  <Text fontSize="sm">{item.status}</Text>
                  <Flex direction="row" align="center" gap={2}>
                    <Text fontWeight="medium">{item.count}</Text>
                    <Text fontSize="xs" color="fg.muted">{formatAmount(item.amount)}</Text>
                  </Flex>
                </Flex>
              ))}
            </Stack>
          ) : (
            <Text color="fg.muted" textAlign="center">
              {paymentStatusLoading ? "Loading…" : "No payment data"}
            </Text>
          )}
          <Text fontSize="xs" color="fg.muted">
            Total: {paymentStatus?.totalPayments ?? 0} payments{" · "}
            {formatAmount(paymentStatus?.totalAmount)}
          </Text>
        </Card.Root>

        {/* Refunds Summary */}
        <Card.Root p={3} shadow="sm">
          <Heading size="sm" mb={3}>Refund Summary</Heading>
          {refunds && refunds.breakdown.length > 0 ? (
            <Stack direction="column" gap={1}>
              {refunds.breakdown.map((item, i) => (
                <Flex
                  key={i}
                  justify="space-between"
                  align="center"
                  borderBottomWidth="1px"
                  borderColor="border.emphasized"
                  p={2}
                  mb={1}
                >
                  <Text fontSize="sm">{item.status}</Text>
                  <Flex direction="row" align="center" gap={2}>
                    <Text fontWeight="medium">{item.count}</Text>
                    <Text fontSize="xs" color="fg.muted">{formatAmount(item.amount)}</Text>
                  </Flex>
                </Flex>
              ))}
            </Stack>
          ) : (
            <Text color="fg.muted" textAlign="center">
              {refundsLoading ? "Loading…" : "No refund data"}
            </Text>
          )}
          <Text fontSize="xs" color="fg.muted">
            Total: {refunds?.totalRefunds ?? 0} refunds{" · "}
            {formatAmount(refunds?.totalAmount)}
          </Text>
        </Card.Root>
      </Flex>
    </Box>
  );
}