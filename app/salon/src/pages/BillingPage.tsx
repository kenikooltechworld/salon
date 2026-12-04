import { useState } from "react";
import {
  Alert,
  Badge,
  Box,
  Button,
  Card,
  Container,
  Dialog,
  Flex,
  Grid,
  Heading,
  HStack,
  Portal,
  Skeleton,
  Stack,
  Text,
} from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft, LuCheck, LuCreditCard, LuSparkles } from "react-icons/lu";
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

function formatFeatureLabel(key: string) {
  return key
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

const BOOLEAN_FEATURE_LABELS: Record<string, string> = {
  includes_booking_management: "Booking management",
  includes_client_management: "Client management",
  includes_mobile_access: "Mobile access",
  includes_basic_analytics: "Basic analytics",
};

function planFeatures(plan: BillingPlan) {
  if (Array.isArray(plan.features)) {
    return plan.features.filter((feature) => feature.trim().length > 0);
  }

  const features: string[] = [];
  for (const [key, value] of Object.entries(plan.features || {})) {
    if (value === false || value === undefined) continue;

    if (key === "max_staff_count" && typeof value === "number") {
      features.push(`Up to ${value} staff member${value === 1 ? "" : "s"}`);
    } else if (key === "max_clients" && (typeof value === "number" || value === null)) {
      features.push(value === null ? "Unlimited clients" : `${value.toLocaleString()} clients`);
    } else if (key === "max_locations" && typeof value === "number") {
      features.push(`${value} location${value === 1 ? "" : "s"}`);
    } else if (key === "sms_monthly_limit" && typeof value === "number" && value > 0) {
      features.push(`${value.toLocaleString()} SMS notifications/month`);
    } else if (key === "support_level" && typeof value === "string") {
      features.push(`${formatFeatureLabel(value)} support`);
    } else if (typeof value === "boolean" && value) {
      if (BOOLEAN_FEATURE_LABELS[key]) features.push(BOOLEAN_FEATURE_LABELS[key]);
      else if (key.startsWith("has_")) features.push(formatFeatureLabel(key.slice(4)));
    } else if (typeof value === "string" && value.trim()) {
      features.push(`${formatFeatureLabel(key)}: ${value}`);
    }
  }
  return features;
}

function formatStatus(status: string) {
  return status.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

export default function BillingPage() {
  const navigate = useNavigate();
  const [cycle, setCycle] = useState<BillingCycle>("monthly");
  const [expandedPlanIds, setExpandedPlanIds] = useState<string[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<BillingPlan | null>(null);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);
  const subscriptionQuery = useBillingSubscription();
  const plansQuery = useBillingPlans();
  const subscribeMutation = useSubscribeMutation();
  const cancelMutation = useCancelMutation();
  const changeCycleMutation = useChangeCycleMutation();

  if (subscriptionQuery.isLoading) {
    return (
      <Container maxW="7xl" py={{ base: "6", md: "10" }}>
        <Stack gap="6">
          <Skeleton h="28" rounded="2xl" />
          <Skeleton h="48" rounded="2xl" />
          <Skeleton h="72" rounded="2xl" />
        </Stack>
      </Container>
    );
  }

  const billing = subscriptionQuery.data;
  const subscription = billing?.subscription;
  const isActive = subscription?.status === "active" && !subscription.is_trial;
  const isCancelled = subscription?.subscription_status === "cancelled" ||
    subscription?.subscription_status === "non_renewing";
  const checkoutPending = subscribeMutation.isPending || changeCycleMutation.isPending;
  const selectedPlanPrice = selectedPlan ? formatPrice(selectedPlan, cycle) : "";

  return (
    <Container maxW="7xl" py={{ base: "6", md: "10" }}>
      <Stack gap={{ base: "6", md: "8" }}>
        <Box
          p={{ base: "5", md: "8" }}
          rounded="2xl"
          borderWidth="1px"
          borderColor="purple.200"
          bg="purple.50"
          _dark={{ bg: "purple.950", borderColor: "purple.800" }}
        >
          <Flex justify="space-between" align={{ base: "stretch", md: "center" }} gap="5" direction={{ base: "column", md: "row" }}>
            <Stack gap="3">
              <HStack color="purple.700" _dark={{ color: "purple.200" }} gap="2">
                <LuCreditCard />
                <Text fontSize="sm" fontWeight="semibold" letterSpacing="wide" textTransform="uppercase">
                  Account billing
                </Text>
              </HStack>
              <Box>
                <Heading size={{ base: "xl", md: "2xl" }}>Plans & billing</Heading>
                <Text mt="2" color="fg.muted" maxW="2xl">
                  Review your subscription and choose the right plan for your salon.
                </Text>
              </Box>
            </Stack>
            <Button variant="outline" alignSelf={{ base: "flex-start", md: "center" }} onClick={() => navigate("/dashboard")}>
              <LuArrowLeft />
              Back to dashboard
            </Button>
          </Flex>
        </Box>

        {subscriptionQuery.isError && (
          <Alert.Root status="error" rounded="xl">
            <Alert.Indicator />
            <Alert.Title>Unable to load subscription details. Refresh the page or try again later.</Alert.Title>
          </Alert.Root>
        )}

        {subscriptionQuery.isSuccess && (
          <Card.Root rounded="2xl" variant="outline">
            <Card.Body p={{ base: "5", md: "7" }}>
              <Stack gap="5">
                <Flex justify="space-between" align="center" gap="4" wrap="wrap">
                  <Box>
                    <Heading size="md">Current subscription</Heading>
                    <Text color="fg.muted" fontSize="sm" mt="1">
                      Your plan and renewal details.
                    </Text>
                  </Box>
                  {subscription && (
                    <Badge colorPalette={isCancelled ? "orange" : subscription.is_trial ? "blue" : "green"} px="3" py="1" rounded="full">
                      {subscription.is_trial ? "Free trial" : formatStatus(subscription.subscription_status)}
                    </Badge>
                  )}
                </Flex>

                {subscription ? (
                  <>
                    <Grid templateColumns={{ base: "1fr", sm: "repeat(2, 1fr)", lg: "repeat(3, 1fr)" }} gap="4">
                      <Box p="4" rounded="xl" bg="bg.subtle">
                        <Text color="fg.muted" fontSize="sm">Plan</Text>
                        <Text fontWeight="semibold" mt="1">{subscription.plan.name}</Text>
                      </Box>
                      <Box p="4" rounded="xl" bg="bg.subtle">
                        <Text color="fg.muted" fontSize="sm">Price</Text>
                        <Text fontWeight="semibold" mt="1">
                          {subscription.is_trial
                            ? "No charge during trial"
                            : `${formatPrice(subscription.plan, subscription.billing_cycle)} / ${subscription.billing_cycle === "yearly" ? "year" : "month"}`}
                        </Text>
                      </Box>
                      <Box p="4" rounded="xl" bg="bg.subtle">
                        <Text color="fg.muted" fontSize="sm">{subscription.is_trial ? "Trial ends" : isCancelled ? "Access until" : "Next payment"}</Text>
                        <Text fontWeight="semibold" mt="1">
                          {formatDate(subscription.is_trial ? subscription.trial_end : isCancelled ? subscription.current_period_end : subscription.next_billing_date)}
                        </Text>
                      </Box>
                    </Grid>
                    {subscription.pending_checkout && (
                      <Alert.Root status="info" rounded="xl">
                        <Alert.Indicator />
                        <Alert.Title>Checkout started. Your subscription will update once payment is confirmed.</Alert.Title>
                      </Alert.Root>
                    )}
                    {isCancelled && (
                      <Alert.Root status="info" rounded="xl">
                        <Alert.Indicator />
                        <Alert.Title>
                          Renewal is disabled. Your access remains available until {formatDate(subscription.current_period_end)}.
                        </Alert.Title>
                      </Alert.Root>
                    )}
                    {subscription.failed_payment_count > 0 && !isCancelled && (
                      <Alert.Root status="warning" rounded="xl">
                        <Alert.Indicator />
                        <Alert.Title>
                          We couldn’t confirm your latest payment. Review your payment details to avoid an interruption.
                        </Alert.Title>
                      </Alert.Root>
                    )}
                    {isActive && !isCancelled && (
                      <Button
                        alignSelf="flex-start"
                        variant="outline"
                        colorPalette="red"
                        loading={cancelMutation.isPending}
                        onClick={() => setCancelDialogOpen(true)}
                      >
                        Cancel at period end
                      </Button>
                    )}
                  </>
                ) : (
                  <Flex
                    p={{ base: "4", md: "5" }}
                    rounded="xl"
                    bg="bg.subtle"
                    align={{ base: "stretch", sm: "center" }}
                    justify="space-between"
                    gap="3"
                    direction={{ base: "column", sm: "row" }}
                  >
                    <Box>
                      <Text fontWeight="semibold">No active subscription</Text>
                      <Text color="fg.muted" fontSize="sm" mt="1">
                        Choose a plan below to set up billing for your salon.
                      </Text>
                    </Box>
                    <Badge colorPalette="gray" alignSelf={{ base: "flex-start", sm: "center" }} px="3" py="1" rounded="full">
                      Not subscribed
                    </Badge>
                  </Flex>
                )}
              </Stack>
            </Card.Body>
          </Card.Root>
        )}

        <Stack gap="5">
          <Flex justify="space-between" align={{ base: "stretch", md: "end" }} gap="4" direction={{ base: "column", md: "row" }}>
            <Box>
              <Heading size="lg">Choose a plan</Heading>
              <Text color="fg.muted" mt="1">Choose a billing period. Payment is securely completed at checkout.</Text>
            </Box>
            <HStack
              p="1"
              bg="bg.subtle"
              rounded="xl"
              alignSelf={{ base: "flex-start", md: "auto" }}
              role="group"
              aria-label="Billing period"
            >
              <Button
                size="sm"
                rounded="lg"
                variant={cycle === "monthly" ? "solid" : "ghost"}
                aria-pressed={cycle === "monthly"}
                onClick={() => setCycle("monthly")}
              >
                Monthly
              </Button>
              <Button
                size="sm"
                rounded="lg"
                variant={cycle === "yearly" ? "solid" : "ghost"}
                aria-pressed={cycle === "yearly"}
                onClick={() => setCycle("yearly")}
              >
                Yearly
              </Button>
            </HStack>
          </Flex>

          {plansQuery.isLoading && (
            <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)", xl: "repeat(3, 1fr)" }} gap="5">
              <Skeleton h="96" rounded="2xl" />
              <Skeleton h="96" rounded="2xl" />
              <Skeleton h="96" rounded="2xl" />
            </Grid>
          )}
          {plansQuery.isError && (
            <Alert.Root status="error" rounded="xl">
              <Alert.Indicator />
              <Alert.Title>We couldn’t load plans. Please refresh the page to try again.</Alert.Title>
            </Alert.Root>
          )}
          {plansQuery.isSuccess && plansQuery.data.length === 0 && (
            <Card.Root rounded="2xl" variant="outline">
              <Card.Body py="10" textAlign="center">
                <Text color="fg.muted">There are no active plans available right now.</Text>
              </Card.Body>
            </Card.Root>
          )}
          {plansQuery.isSuccess && plansQuery.data.length > 0 && (
            <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)", xl: "repeat(3, 1fr)" }} gap="5" alignItems="stretch">
              {plansQuery.data.map((plan) => {
                const available = cycle === "yearly" ? plan.yearly_available : plan.monthly_available;
                const isCurrent = subscription?.plan.id === plan.id && subscription.billing_cycle === cycle;
                const features = planFeatures(plan);
                const isExpanded = expandedPlanIds.includes(plan.id);
                const displayedFeatures = isExpanded ? features : features.slice(0, 6);
                const savingsPercent = plan.monthly_price > 0 && plan.yearly_price > 0
                  ? Math.round((1 - plan.yearly_price / (plan.monthly_price * 12)) * 100)
                  : 0;
                const buttonLabel = isCurrent
                  ? "Current plan"
                  : !available
                    ? "Unavailable"
                    : isActive
                      ? "Change plan"
                      : "Continue to checkout";

                return (
                  <Card.Root
                    key={plan.id}
                    rounded="2xl"
                    variant="outline"
                    borderWidth={plan.is_featured ? "2px" : "1px"}
                    borderColor={plan.is_featured ? "purple.500" : "border"}
                    bg={plan.is_featured ? { base: "purple.50", _dark: "purple.950" } : "bg"}
                    position="relative"
                    overflow="hidden"
                  >
                    <Card.Body p={{ base: "5", md: "6" }}>
                      <Stack gap="5" h="full">
                        <Flex justify="space-between" align="center" minH="7">
                          <Heading size="md">{plan.name}</Heading>
                          {plan.is_featured && (
                            <Badge colorPalette="purple" rounded="full" px="3" py="1">
                              <LuSparkles />
                              Popular
                            </Badge>
                          )}
                        </Flex>

                        {plan.description && (
                          <Text color="fg.muted" fontSize="sm" minH={{ md: "10" }}>
                            {plan.description}
                          </Text>
                        )}

                        <Box>
                          <HStack align="baseline" gap="2">
                            <Heading size="xl">{plan.monthly_price === 0 ? "Free" : formatPrice(plan, cycle)}</Heading>
                            {plan.monthly_price > 0 && (
                              <Text color="fg.muted" fontSize="sm">/ {cycle === "yearly" ? "year" : "month"}</Text>
                            )}
                          </HStack>
                          {cycle === "yearly" && plan.monthly_price > 0 && (
                            <Flex justify="space-between" align="center" mt="2" gap="2" wrap="wrap">
                              <Text color="fg.muted" fontSize="sm">
                                About {new Intl.NumberFormat("en-NG", {
                                  style: "currency",
                                  currency: plan.currency || "NGN",
                                  maximumFractionDigits: 0,
                                }).format(plan.yearly_price / 12)} / month, billed yearly
                              </Text>
                              {savingsPercent > 0 && (
                                <Badge colorPalette="green" rounded="full">Save {savingsPercent}%</Badge>
                              )}
                            </Flex>
                          )}
                        </Box>

                        <Box borderTopWidth="1px" borderColor="border" />

                        <Stack gap="3" flex="1">
                          {displayedFeatures.map((feature) => (
                            <HStack key={feature} align="start" gap="3">
                              <Box color="purple.500" mt="0.5" flexShrink="0"><LuCheck /></Box>
                              <Text fontSize="sm" lineHeight="1.5">{feature}</Text>
                            </HStack>
                          ))}
                          {features.length > 6 && (
                            <Button
                              variant="ghost"
                              size="sm"
                              alignSelf="flex-start"
                              px="0"
                              onClick={() => setExpandedPlanIds((current) =>
                                isExpanded ? current.filter((id) => id !== plan.id) : [...current, plan.id]
                              )}
                            >
                              {isExpanded ? "Show fewer features" : `See all ${features.length} features`}
                            </Button>
                          )}
                        </Stack>

                        {!available && (
                          <Text color="fg.muted" fontSize="xs">
                            Online checkout is not available for this plan yet.
                          </Text>
                        )}
                        <Button
                          size="lg"
                          colorPalette={plan.is_featured ? "purple" : "gray"}
                          variant={plan.is_featured ? "solid" : "outline"}
                          disabled={!available || isCurrent || checkoutPending}
                          onClick={() => setSelectedPlan(plan)}
                        >
                          {buttonLabel}
                        </Button>
                      </Stack>
                    </Card.Body>
                  </Card.Root>
                );
              })}
            </Grid>
          )}
        </Stack>
      </Stack>
      <Dialog.Root
        open={selectedPlan !== null}
        onOpenChange={(event) => {
          if (!event.open && !checkoutPending) setSelectedPlan(null);
        }}
        size="md"
      >
        <Portal>
          <Dialog.Backdrop />
          <Dialog.Positioner>
            <Dialog.Content>
              <Dialog.Header>
                <Dialog.Title>Continue to checkout?</Dialog.Title>
              </Dialog.Header>
              <Dialog.Body>
                <Stack gap="4">
                  <Text color="fg.muted">
                    You’re selecting the {selectedPlan?.name} plan with {cycle} billing.
                  </Text>
                  {selectedPlan && (
                    <Box p="4" rounded="xl" bg="bg.subtle">
                      <Flex justify="space-between" align="center" gap="4">
                        <Box>
                          <Text fontWeight="semibold">{selectedPlan.name}</Text>
                          <Text color="fg.muted" fontSize="sm">
                            Billed {cycle === "yearly" ? "yearly" : "monthly"}
                          </Text>
                        </Box>
                        <Text fontWeight="bold" fontSize="lg">{selectedPlanPrice}</Text>
                      </Flex>
                    </Box>
                  )}
                  <Text fontSize="sm" color="fg.muted">
                    You’ll be redirected to securely authorize payment. Your subscription changes only after payment is confirmed.
                  </Text>
                </Stack>
              </Dialog.Body>
              <Dialog.Footer>
                <Button variant="outline" disabled={checkoutPending} onClick={() => setSelectedPlan(null)}>
                  Go back
                </Button>
                <Button
                  colorPalette="purple"
                  loading={checkoutPending}
                  disabled={!selectedPlan}
                  onClick={() => {
                    if (!selectedPlan) return;
                    const payload = { pricing_plan_id: selectedPlan.id, billing_cycle: cycle };
                    if (isActive) changeCycleMutation.mutate(payload);
                    else subscribeMutation.mutate(payload);
                  }}
                >
                  Continue to checkout
                </Button>
              </Dialog.Footer>
            </Dialog.Content>
          </Dialog.Positioner>
        </Portal>
      </Dialog.Root>
      <Dialog.Root open={cancelDialogOpen} onOpenChange={(event) => setCancelDialogOpen(event.open)} size="md">
        <Portal>
          <Dialog.Backdrop />
          <Dialog.Positioner>
            <Dialog.Content>
              <Dialog.Header>
                <Dialog.Title>Cancel subscription renewal?</Dialog.Title>
              </Dialog.Header>
              <Dialog.Body>
                <Stack gap="3">
                  <Text>
                    Your subscription will not renew. You’ll keep access to your current plan through{" "}
                    <Text as="span" fontWeight="semibold">{formatDate(subscription?.current_period_end)}</Text>.
                  </Text>
                  <Text color="fg.muted" fontSize="sm">
                    Future recurring charges will be disabled. You can continue using your plan until the date above.
                  </Text>
                </Stack>
              </Dialog.Body>
              <Dialog.Footer>
                <Button variant="outline" disabled={cancelMutation.isPending} onClick={() => setCancelDialogOpen(false)}>
                  Keep my plan
                </Button>
                <Button
                  colorPalette="red"
                  variant="outline"
                  loading={cancelMutation.isPending}
                  onClick={() => cancelMutation.mutate(false, { onSuccess: () => setCancelDialogOpen(false) })}
                >
                  Cancel renewal
                </Button>
              </Dialog.Footer>
            </Dialog.Content>
          </Dialog.Positioner>
        </Portal>
      </Dialog.Root>
    </Container>
  );
}
