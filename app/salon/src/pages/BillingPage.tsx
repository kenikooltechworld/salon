import { useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card,
  Container,
  Flex,
  Grid,
  Heading,
  Skeleton,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft } from "react-icons/lu";
import {
  useBillingPlans,
  useBillingSubscription,
  useCancelMutation,
  useChangeCycleMutation,
  useSubscribeMutation,
  type BillingCycle,
  type BillingPlan,
} from "@/features/billing";

function formatDate(value?: string | null) {
  if (!value) return "Not available";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

function formatPrice(plan: BillingPlan, cycle: BillingCycle) {
  const price = cycle === "yearly" ? plan.yearly_price : plan.monthly_price;
  return new Intl.NumberFormat("en-NG", {
    style: "currency",
    currency: plan.currency || "NGN",
    maximumFractionDigits: 0,
  }).format(price);
}

function planFeatures(plan: BillingPlan) {
  if (Array.isArray(plan.features)) return plan.features;
  return Object.entries(plan.features || {}).map(([key, value]) => `${key.replaceAll("_", " ")}: ${String(value)}`);
}

export default function BillingSettings() {
  const navigate = useNavigate();
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  const subscriptionQuery = useBillingSubscription();
  const plansQuery = useBillingPlans();
  const subscribeMutation = useSubscribeMutation();
  const cancelMutation = useCancelMutation();
  const changeCycleMutation = useChangeCycleMutation();

  if (subscriptionQuery.isLoading) {
    return (
      <Container maxW="6xl" py="6">
        <Stack gap="4"><Skeleton h="10" /><Skeleton h="40" /><Skeleton h="56" /></Stack>
      </Container>
    );
  }

  const billing = subscriptionQuery.data;
  const subscription = billing?.subscription;
  const isActive = subscription?.status === "active" && !subscription.is_trial;
  const isCancelled = subscription?.subscription_status === "cancelled" ||
    subscription?.subscription_status === "non_renewing";

  return (
    <Container maxW="6xl" py="6">
      <Stack gap="6">
        <Flex gap="4" align="center">
          <Button variant="ghost" onClick={() => navigate("/dashboard")}><LuArrowLeft /> Back</Button>
          <Box>
            <Heading size="xl">Billing & Subscription</Heading>
            <Text color="fg.muted">Manage your plan, payment cycle, and subscription.</Text>
          </Box>
        </Flex>

        {subscriptionQuery.isError && (
          <Alert.Root status="error">
            <Alert.Indicator />
            <Alert.Title>Unable to load subscription details. Refresh the page or try again later.</Alert.Title>
          </Alert.Root>
        )}

        {subscriptionQuery.isSuccess && (
          <Card.Root>
            <Card.Body>
              <Stack gap="4">
                <Heading size="md">Current subscription</Heading>
                {subscription ? (
                  <>
                    <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="4">
                      <Box><Text color="fg.muted" fontSize="sm">Plan</Text><Text fontWeight="semibold">{subscription.plan.name}</Text></Box>
                      <Box><Text color="fg.muted" fontSize="sm">Status</Text><Text fontWeight="semibold">{subscription.subscription_status}</Text></Box>
                      <Box><Text color="fg.muted" fontSize="sm">Billing cycle</Text><Text fontWeight="semibold">{subscription.billing_cycle}</Text></Box>
                      <Box><Text color="fg.muted" fontSize="sm">Trial ends</Text><Text>{formatDate(subscription.trial_end)}</Text></Box>
                      <Box><Text color="fg.muted" fontSize="sm">Current period ends</Text><Text>{formatDate(subscription.current_period_end)}</Text></Box>
                      <Box><Text color="fg.muted" fontSize="sm">Next billing date</Text><Text>{formatDate(subscription.next_billing_date)}</Text></Box>
                    </Grid>
                    {subscription.pending_checkout && (
                      <Alert.Root status="info">
                        <Alert.Indicator />
                        <Alert.Title>Checkout started. Your subscription updates after Paystack confirms payment.</Alert.Title>
                      </Alert.Root>
                    )}
                    {isCancelled && (
                      <Alert.Root status="info">
                        <Alert.Indicator />
                        <Alert.Title>
                          Renewal is disabled. Access remains available until {formatDate(subscription.current_period_end)}.
                        </Alert.Title>
                      </Alert.Root>
                    )}
                    {isActive && !isCancelled && (
                      <Button
                        alignSelf="flex-start"
                        variant="outline"
                        colorPalette="red"
                        loading={cancelMutation.isPending}
                        onClick={() => {
                          if (window.confirm("Cancel renewal? Your access will continue through the current billing period.")) {
                            cancelMutation.mutate(false);
                          }
                        }}
                      >
                        Cancel renewal
                      </Button>
                    )}
                  </>
                ) : (
                  <Text color="fg.muted">No subscription record is available for this account yet.</Text>
                )}
              </Stack>
            </Card.Body>
          </Card.Root>
        )}

        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Flex justify="space-between" align={{ base: "stretch", sm: "center" }} direction={{ base: "column", sm: "row" }} gap="3">
                <Box>
                  <Heading size="md">Available plans</Heading>
                  <Text color="fg.muted" fontSize="sm">Choose a plan and billing cycle.</Text>
                </Box>
                <Flex gap="2">
                  <Button variant={cycle === "monthly" ? "solid" : "outline"} onClick={() => setCycle("monthly")}>Monthly</Button>
                  <Button variant={cycle === "yearly" ? "solid" : "outline"} onClick={() => setCycle("yearly")}>Yearly</Button>
                </Flex>
              </Flex>

              {plansQuery.isLoading && (
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="4">
                  <Skeleton h="64" /><Skeleton h="64" /><Skeleton h="64" />
                </Grid>
              )}
              {plansQuery.isError && (
                <Alert.Root status="error">
                  <Alert.Indicator />
                  <Alert.Title>We couldn’t load plans. Please refresh the page to try again.</Alert.Title>
                </Alert.Root>
              )}
              {plansQuery.isSuccess && plansQuery.data.length === 0 && (
                <Text color="fg.muted">There are no active plans available right now.</Text>
              )}
              {plansQuery.isSuccess && plansQuery.data.length > 0 && (
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="4">
                  {plansQuery.data.map((plan) => {
                    const available = cycle === "yearly" ? plan.yearly_available : plan.monthly_available;
                    const isCurrent = subscription?.plan.id === plan.id && subscription.billing_cycle === cycle;
                    return (
                      <Card.Root key={plan.id} variant={plan.is_featured ? "elevated" : "outline"} borderColor={plan.is_featured ? "purple.500" : undefined}>
                        <Card.Body>
                          <Stack gap="3" h="full">
                            <Flex justify="space-between" align="center">
                              <Heading size="sm">{plan.name}</Heading>
                              {plan.is_featured && <Text color="purple.500" fontSize="xs" fontWeight="bold">Popular</Text>}
                            </Flex>
                            <Box>
                              <Text fontSize="2xl" fontWeight="bold">{formatPrice(plan, cycle)}</Text>
                              <Text color="fg.muted" fontSize="sm">per {cycle === "yearly" ? "year" : "month"}</Text>
                            </Box>
                            {plan.description && <Text color="fg.muted" fontSize="sm">{plan.description}</Text>}
                            <Stack gap="1" flex="1">
                              {planFeatures(plan).map((feature) => <Text key={feature} fontSize="sm">• {feature}</Text>)}
                            </Stack>
                            {!available && (
                              <Text color="fg.muted" fontSize="sm">Online {cycle} checkout is not configured for this plan yet.</Text>
                            )}
                            <Button
                              disabled={!available || isCurrent || subscribeMutation.isPending || changeCycleMutation.isPending}
                              loading={subscribeMutation.isPending || changeCycleMutation.isPending}
                              onClick={() => {
                                const payload = { pricing_plan_id: plan.id, billing_cycle: cycle };
                                if (isActive) changeCycleMutation.mutate(payload);
                                else subscribeMutation.mutate(payload);
                              }}
                            >
                              {isCurrent ? "Current plan" : "Choose plan"}
                            </Button>
                          </Stack>
                        </Card.Body>
                      </Card.Root>
                    );
                  })}
                </Grid>
              )}
            </Stack>
          </Card.Body>
        </Card.Root>
      </Stack>
    </Container>
  );
}
