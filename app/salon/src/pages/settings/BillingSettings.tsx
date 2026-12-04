import { Alert, AlertIcon, Box, Button, Card, Container, Flex, Grid, Heading, Skeleton, Stack, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft, LuCheck, LuCreditCard, LuRotateCcw, LuXCircle } from "react-icons/lu";
import { useBillingPlans, useCancelMutation, useChangeCycleMutation, useSubscribeMutation, useTenantSettings } from "@/features/settings";
import { toaster } from "@/components/ui/toaster";

function fmt(v?: string | null) {
  if (!v) return "—";
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? v : d.toLocaleString();
}

export default function BillingSettings() {
  const navigate = useNavigate();
  const { data, isLoading, isError } = useTenantSettings();
  const { data: plans, isLoading: plansLoading } = useBillingPlans();
  const subscribeMutation = useSubscribeMutation();
  const cancelMutation = useCancelMutation();
  const changeCycleMutation = useChangeCycleMutation();

  if (isLoading) {
    return (
      <Container maxW="6xl" py="6">
        <Stack gap="4">
          <Skeleton h="10" />
          <Skeleton h="40" />
        </Stack>
      </Container>
    );
  }

  if (isError || !data) {
    return (
      <Container maxW="6xl" py="6">
        <Card.Root>
          <Card.Body>
            <Stack gap="3">
              <Text color="fg.error">Failed to load billing settings.</Text>
              <Button variant="outline" onClick={() => navigate("/settings")}>Back to Settings</Button>
            </Stack>
          </Card.Body>
        </Card.Root>
      </Container>
    );
  }

  const status = data.subscription_status || data.status || "—";
  const trialLabel = data.is_trial ? "Active trial" : "No";
  const isTrial = data.is_trial === true;
  const isActive = data.subscription_status === "active" || data.status === "active";
  const isCancelled = data.subscription_status === "cancelled" || data.subscription_status === "non_renewing";
  const currentCycle = data.billing_cycle || "monthly";

  const currentPlan = plans?.find((p) => p.name === data.plan_name || p.id === (data as any).pricing_plan_id || p.id === (data as any).plan_id);

  return (
    <Container maxW="6xl" py="6">
      <Stack gap="6">
        <Flex gap="4" align="center">
          <Button variant="ghost" onClick={() => navigate("/settings")}><LuArrowLeft /> Back</Button>
          <Box>
            <Heading size="xl">Billing & Subscription</Heading>
            <Text color="fg.muted">View your current plan and subscription status.</Text>
          </Box>
        </Flex>

        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Heading size="md">Current Subscription</Heading>
              <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)" }} gap="4">
                <Box>
                  <Text fontSize="sm" color="fg.muted" mb="1">Plan</Text>
                  <Text fontWeight="medium">
                    {currentPlan ? (
                      <>
                        {currentPlan.name}
                        <Text as="span" fontSize="sm" color="fg.muted" ml="2">
                          (₦{currentPlan.monthly_price.toLocaleString()}/mo)
                        </Text>
                      </>
                    ) : (
                      data.plan_name || data.subscription_tier || "—"
                    )}
                  </Text>
                </Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Billing Cycle</Text><Text fontWeight="medium">{data.billing_cycle || currentCycle}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Subscription Status</Text><Text fontWeight="medium">{status}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Trial</Text><Text fontWeight="medium">{trialLabel}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Trial Ends</Text><Text fontWeight="medium">{fmt(data.trial_end)}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Current Period Ends</Text><Text fontWeight="medium">{fmt(data.current_period_end)}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Next Billing Date</Text><Text fontWeight="medium">{fmt(data.next_billing_date)}</Text></Box>
              </Grid>
            </Stack>
          </Card.Body>
        </Card.Root>

        {/* Available Plans */}
        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Flex justify="space-between" align="center">
                <Heading size="md">Available Plans</Heading>
                <Text fontSize="sm" color="fg.muted">All prices in NGN</Text>
              </Flex>
              {plansLoading ? (
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="4">
                  <Skeleton h="120" />
                  <Skeleton h="120" />
                  <Skeleton h="120" />
                </Grid>
              ) : plans && plans.length > 0 ? (
                <Grid templateColumns={{ base: "1fr", md: "repeat(3, 1fr)" }} gap="4">
                  {plans.map((plan) => (
                    <Card.Root
                      key={plan.id}
                      variant={plan.is_featured ? "elevated" : "outline"}
                      borderColor={plan.is_featured ? "purple.500" : undefined}
                    >
                      <Card.Body>
                        <Stack gap="2">
                          <Flex justify="space-between" align="center">
                            <Heading size="sm">{plan.name}</Heading>
                            {plan.is_featured && (
                              <Text fontSize="xs" color="purple.500" fontWeight="bold">Popular</Text>
                            )}
                          </Flex>
                          <Box>
                            <Text fontSize="2xl" fontWeight="bold">₦{plan.monthly_price.toLocaleString()}</Text>
                            <Text fontSize="sm" color="fg.muted">/month</Text>
                          </Box>
                          {plan.yearly_price > 0 && (
                            <Text fontSize="xs" color="fg.muted">
                              or ₦{plan.yearly_price.toLocaleString()}/year
                            </Text>
                          )}
                          {plan.description && (
                            <Text fontSize="sm" color="fg.muted">{plan.description}</Text>
                          )}
                          {plan.trial_days > 0 && (
                            <Text fontSize="xs" color="green.500">
                              {plan.trial_days}-day free trial
                            </Text>
                          )}
                          <Button
                            size="sm"
                            variant={plan.is_featured ? "solid" : "outline"}
                            colorScheme={plan.is_featured ? "purple" : "gray"}
                            isLoading={subscribeMutation.isPending}
                            onClick={() => {
                              subscribeMutation.mutate({
                                pricing_plan_id: plan.id,
                                billing_cycle: currentCycle as "monthly" | "yearly",
                              });
                            }}
                          >
                            Select Plan
                          </Button>
                        </Stack>
                      </Card.Body>
                    </Card.Root>
                  ))}
                </Grid>
              ) : (
                <Text color="fg.muted">No plans available. Contact support.</Text>
              )}
            </Stack>
          </Card.Body>
        </Card.Root>

        {/* Actions */}
        <Card.Root>
          <Card.Body>
            <Stack gap="4">
              <Heading size="md">Actions</Heading>

              {isTrial && (
                <Stack direction={{ base: "column", md: "row" }} gap="3" spacing="3">
                  <Text color="fg.muted" fontSize="sm" alignSelf="center">
                    Your trial ends {fmt(data.trial_end)}. Choose a plan above to continue.
                  </Text>
                </Stack>
              )}

              {!isTrial && isActive && (
                <Stack direction={{ base: "column", md: "row" }} gap="3" spacing="3">
                  <Button
                    leftIcon={<LuRotateCcw />}
                    variant="outline"
                    size="lg"
                    isLoading={changeCycleMutation.isPending}
                    onClick={() => {
                      const targetCycle = currentCycle === "monthly" ? "yearly" : "monthly";
                      changeCycleMutation.mutate({
                        billing_cycle: targetCycle,
                        pricing_plan_id: currentPlan?.id,
                      });
                    }}
                  >
                    Change to {currentCycle === "monthly" ? "Yearly" : "Monthly"}
                  </Button>

                  <Button
                    leftIcon={<LuXCircle />}
                    variant="outline"
                    colorScheme="red"
                    size="lg"
                    isLoading={cancelMutation.isPending}
                    onClick={() => {
                      cancelMutation.mutate({ immediate: false });
                    }}
                  >
                    Cancel Subscription
                  </Button>
                  <Text color="fg.muted" fontSize="sm" alignSelf="center">
                    Access continues until {fmt(data.current_period_end)}
                  </Text>
                </Stack>
              )}

              {isCancelled && (
                <Alert status="info">
                  <AlertIcon />
                  This subscription is cancelled. Access continues until {fmt(data.current_period_end)}.
                </Alert>
              )}

              {!isTrial && !isActive && !isCancelled && (
                <Stack direction={{ base: "column", md: "row" }} gap="3" spacing="3">
                  <Text color="fg.muted" fontSize="sm" alignSelf="center">
                    Select a plan above to subscribe.
                  </Text>
                  <Button variant="outline" onClick={() => navigate("/pricing")}>
                    View Plans
                  </Button>
                </Stack>
              )}
            </Stack>
          </Card.Body>
        </Card.Root>
      </Stack>
    </Container>
  );
}