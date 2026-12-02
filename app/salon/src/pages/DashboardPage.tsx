import { useQuery } from "@tanstack/react-query";
import { Alert, Box, Button, Card, Flex, Heading, Link, SimpleGrid, Skeleton, Stack, Text } from "@chakra-ui/react";
import { Link as RouterLink } from "react-router-dom";
import { authApi, authService, useAuthStore } from "@/features/auth";
import { formatCurrency, useCurrency } from "@/components/ui/naira";

export default function DashboardPage() {
  const { user, tenant } = useAuthStore();
  const currency = useCurrency();
  const isOwner = user?.role === "owner" || user?.role === "admin";
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["owner-dashboard"],
    queryFn: async () => {
      const [metricsResponse, pendingResponse] = await Promise.all([
        authApi.dashboardMetrics(),
        authApi.dashboardPendingActions(),
      ]);
      return {
        metrics: metricsResponse.data.data,
        pendingActions: pendingResponse.data.data.total,
      };
    },
    enabled: isOwner,
  });

  return (
    <Stack maxW="6xl" mx="auto" p={{ base: 4, md: 6 }} gap="6">
      <Flex justify="space-between" align="start" gap="4" wrap="wrap">
        <Box>
          <Heading size="xl">Dashboard</Heading>
          <Text color="fg.muted" mt="1">
            Welcome, {user?.first_name ?? "guest"}{tenant?.name ? ` · ${tenant.name}` : ""}
          </Text>
        </Box>
        <Button variant="outline" onClick={() => void authService.logout()}>
          Logout
        </Button>
      </Flex>

      {isOwner && (
        <>
          {isError && (
            <Alert.Root status="error">
              <Alert.Indicator />
              <Alert.Description>
                Dashboard metrics could not be loaded.
                <Button size="xs" variant="plain" onClick={() => void refetch()} ml="2">
                  Try again
                </Button>
              </Alert.Description>
            </Alert.Root>
          )}

          <SimpleGrid columns={{ base: 1, md: 2, lg: 4 }} gap="4">
            <Card.Root><Card.Body>
              <Text color="fg.muted" fontSize="sm">Appointments this month</Text>
              {isLoading ? <Skeleton h="8" mt="2" /> : <Heading size="2xl" mt="2">{data?.metrics.appointments.thisMonth ?? "—"}</Heading>}
            </Card.Body></Card.Root>
            <Card.Root><Card.Body>
              <Text color="fg.muted" fontSize="sm">Revenue this month</Text>
              {isLoading ? <Skeleton h="8" mt="2" /> : <Heading size="2xl" mt="2">{data ? formatCurrency(data.metrics.revenue.current, currency) : "—"}</Heading>}
            </Card.Body></Card.Root>
            <Card.Root><Card.Body>
              <Text color="fg.muted" fontSize="sm">Customers</Text>
              {isLoading ? <Skeleton h="8" mt="2" /> : <Heading size="2xl" mt="2">{data?.metrics.customers?.total ?? "—"}</Heading>}
            </Card.Body></Card.Root>
            <Card.Root><Card.Body>
              <Text color="fg.muted" fontSize="sm">Pending actions</Text>
              {isLoading ? <Skeleton h="8" mt="2" /> : <Heading size="2xl" mt="2">{data?.pendingActions ?? "—"}</Heading>}
            </Card.Body></Card.Root>
          </SimpleGrid>
        </>
      )}

      <SimpleGrid columns={{ base: 1, md: 3 }} gap="4">
        <Card.Root>
          <Card.Body>
            <Heading size="md" mb="2">Bookings</Heading>
            <Text color="fg.muted" mb="4">View and manage upcoming appointments.</Text>
            <Link asChild><RouterLink to="/bookings">Open bookings</RouterLink></Link>
          </Card.Body>
        </Card.Root>
        <Card.Root>
          <Card.Body>
            <Heading size="md" mb="2">Customers</Heading>
            <Text color="fg.muted" mb="4">Manage your customer records and history.</Text>
            <Link asChild><RouterLink to="/customers">Open customers</RouterLink></Link>
          </Card.Body>
        </Card.Root>
        {isOwner && (
          <Card.Root>
            <Card.Body>
              <Heading size="md" mb="2">Revenue</Heading>
              <Text color="fg.muted" mb="4">Review revenue and payment performance.</Text>
              <Link asChild><RouterLink to="/revenue">Open revenue report</RouterLink></Link>
            </Card.Body>
          </Card.Root>
        )}
      </SimpleGrid>
    </Stack>
  );
}
