import { Alert, AlertIcon, Box, Button, Card, Container, Flex, Grid, Heading, Skeleton, Stack, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { LuArrowLeft, LuCreditCard, LuRotateCcw, LuXCircle } from "react-icons/lu";
import { useTenantSettings, useCancelMutation, useChangeCycleMutation, useSubscribeMutation } from "@/features/settings";
import { toaster } from "@/components/ui/toaster";

function fmt(v?: string | null) {
  if (!v) return "—";
  const d = new Date(v);
  return Number.isNaN(d.getTime()) ? v : d.toLocaleString();
}

export default function BillingSettings() {
  const navigate = useNavigate();
  const { data, isLoading, isError } = useTenantSettings();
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
  const currentPlanId = data.pricing_plan_id || data.plan_id;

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
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Plan</Text><Text fontWeight="medium">{data.plan_name || data.subscription_tier || "—"}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Billing Cycle</Text><Text fontWeight="medium">{data.billing_cycle || "—"}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Subscription Status</Text><Text fontWeight="medium">{status}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Trial</Text><Text fontWeight="medium">{trialLabel}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Trial Ends</Text><Text fontWeight="medium">{fmt(data.trial_end)}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Current Period Ends</Text><Text fontWeight="medium">{fmt(data.current_period_end)}</Text></Box>
                <Box><Text fontSize="sm" color="fg.muted" mb="1">Next Billing Date</Text><Text fontWeight="medium">{fmt(data.next_billing_date)}</Text></Box>
              </Grid>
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
                  <Button 
                    leftIcon={<LuCreditCard />}
                    colorScheme="purple" 
                    size="lg"
                    isLoading={subscribeMutation.isPending}
                    onClick={() => {
                      if (!currentPlanId) {
                        toaster.create({
                          title: "No plan selected",
                          description: "Please view available plans first",
                          type: "warning",
                        });
                        return;
                      }
                      subscribeMutation.mutate({ 
                        pricing_plan_id: currentPlanId,
                        billing_cycle: currentCycle 
                      });
                    }}
                  >
                    Subscribe Now
                  </Button>
                  <Text color="fg.muted" fontSize="sm" alignSelf="center">
                    Your trial ends {fmt(data.trial_end)}. Choose a plan to continue.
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
                      if (!currentPlanId) {
                        toaster.create({
                          title: "No plan selected",
                          description: "Please view available plans first",
                          type: "warning",
                        });
                        return;
                      }
                      changeCycleMutation.mutate({ 
                        billing_cycle: currentCycle === "monthly" ? "yearly" : "monthly",
                        pricing_plan_id: currentPlanId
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
                  <Button 
                    leftIcon={<LuCreditCard />}
                    colorScheme="purple" 
                    size="lg"
                    isLoading={subscribeMutation.isPending}
                    onClick={() => {
                      if (!currentPlanId) {
                        toaster.create({
                          title: "No plan selected",
                          description: "Please view available plans first",
                          type: "warning",
                        });
                        return;
                      }
                      subscribeMutation.mutate({ 
                        pricing_plan_id: currentPlanId || "pro",
                        billing_cycle: currentCycle 
                      });
                    }}
                  >
                    Subscribe to a Plan
                  </Button>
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