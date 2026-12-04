import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Link as RouterLink, useNavigate } from "react-router-dom";
import { Alert, AlertIcon, Badge, Box, Button, Card, Container, Grid, Heading, HStack, Spinner, Text, VStack } from "@chakra-ui/react";
import { CheckCircleIcon } from "@/components/icons";
import { formatNaira } from "@/components/ui/naira";
import { apiClient } from "@/lib/api";
import type { BillingPlan } from "@/features/settings/types";
import { useTenantSettings } from "@/features/settings";

export const PricingQueryKey = "billing/plans";

export function useBillingPlans() {
  return useQuery({
    queryKey: [PricingQueryKey],
    queryFn: async () => {
      const res = await apiClient.get("/settings/billing/plans");
      return res.data.data.plans;
    },
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: false,
  });
}

export default function Pricing() {
  const navigate = useNavigate();
  const { data: plans, isLoading, isError } = useBillingPlans();
  const { data: tenantSettings } = useTenantSettings();
  const [isAnnual, setIsAnnual] = useState(false);

  // Determine if user is on trial or has active subscription
  const isTrial = tenantSettings?.is_trial === true;
  const isSubscribed = tenantSettings?.subscription_status === "active" || tenantSettings?.status === "active";
  const currentPlanId = tenantSettings?.pricing_plan_id || tenantSettings?.plan_id;

  if (isLoading) {
    return (
      <Container maxW="7xl" py={16}>
        <VStack textAlign="center" mb={12} gap={4}>
          <Heading size="2xl">Simple, Transparent Pricing</Heading>
          <Text fontSize="lg" color="fg.muted" maxW="2xl">Choose the perfect plan for your salon business</Text>
          <VStack gap={4}>
            <Spinner size="lg" />
            <Text color="fg.muted">Loading plans...</Text>
          </VStack>
        </VStack>
      </Container>
    );
  }

  if (isError || !plans || plans.length === 0) {
    return (
      <Container maxW="7xl" py={16}>
        <VStack textAlign="center" mb={12} gap={4}>
          <Heading size="2xl">Simple, Transparent Pricing</Heading>
          <Text fontSize="lg" color="fg.muted" maxW="2xl">Choose the perfect plan for your salon business</Text>
          <VStack gap={4}>
            <Spinner size="lg" color="red" />
            <Text color="red">Failed to load plans. Please try again.</Text>
          </VStack>
        </VStack>
      </Container>
    );
  }

  // Show trial notice if user is on trial
  const trialEndDate = tenantSettings?.trial_end ? new Date(tenantSettings.trial_end) : null;
  const daysLeft = trialEndDate ? Math.ceil((trialEndDate.getTime() - Date.now()) / (1000 * 60 * 60 * 24)) : 0;

  return (
    <Container maxW="7xl" py={16}>
      <VStack textAlign="center" mb={12} gap={4}>
        <Heading size="2xl">Simple, Transparent Pricing</Heading>
        <Text fontSize="lg" color="fg.muted" maxW="2xl">Choose the perfect plan for your salon business</Text>
        <HStack gap={4} justify="center">
          <Text fontSize="sm" fontWeight="medium" color={!isAnnual ? "fg" : "fg.muted"}>Monthly</Text>
          <Box as="button" onClick={() => setIsAnnual(!isAnnual)} w="14" h="8" bg="bg.muted" rounded="full" position="relative">
            <Box position="absolute" top="1" left={isAnnual ? "7" : "1"} w="6" h="6" bg="purple.500" rounded="full" transition="all 0.2s" />
          </Box>
          <Text fontSize="sm" fontWeight="medium" color={isAnnual ? "fg" : "fg.muted"}>Annual</Text>
          {isAnnual && <Badge colorPalette="purple">Save 20%</Badge>}
        </HStack>
        
        {isTrial && trialEndDate && (
          <Alert status="info" variant="subtle" w="full" maxW="600">
            <AlertIcon />
            <Alert.Title>Free Trial Active</Alert.Title>
            <Text>Your {daysLeft > 0 ? `${daysLeft} day${daysLeft !== 1 ? "s" : ""} left` : "trial has expired"} in trial. Choose a plan to continue uninterrupted.</Text>
          </Alert>
        )}
        
        {isSubscribed && !isTrial && (
          <Alert status="success" variant="subtle" w="full" maxW="600">
            <AlertIcon />
            <Alert.Title>Active Subscription</Alert.Title>
            <Text>You're on the {tenantSettings?.plan_name || "current"} plan ({tenantSettings?.billing_cycle || "monthly"}).</Text>
          </Alert>
        )}
      </VStack>
      <Grid templateColumns={{ base: "1fr", md: "repeat(2, 1fr)", lg: "repeat(3, 1fr)" }} gap={6}>
        {plans.map((plan: BillingPlan) => {
          const displayPrice = isAnnual ? plan.yearly_price : plan.monthly_price;
          const savings = isAnnual
            ? Math.round((plan.monthly_price * 12 - plan.yearly_price) / 12)
            : 0;
          const isCurrentPlan = currentPlanId === plan.id;
          
          return (
            <Card.Root
              key={plan.id}
              h="full"
              borderWidth={plan.is_featured || isCurrentPlan ? "2px" : "1px"}
              borderColor={plan.is_featured ? "purple.500" : isCurrentPlan ? "green.500" : "border"}
            >
              <Card.Body>
                <HStack justify="between">
                  {plan.is_featured && (
                    <Badge colorPalette="purple" mb={4} w="fit-content">
                      Most Popular
                    </Badge>
                  )}
                  {isCurrentPlan && (
                    <Badge colorPalette="green" mb={4} w="fit-content">
                      Current Plan
                    </Badge>
                  )}
                </HStack>
                
                <Heading size="lg" mb={2}>{plan.name}</Heading>
                <Text color="fg.muted" fontSize="sm" mb={6}>{plan.description}</Text>
                <Box mb={6}>
                  <Text fontSize="4xl" fontWeight="bold">
                    {displayPrice === 0
                      ? "Free"
                      : formatNaira(displayPrice)}
                  </Text>
                  {displayPrice > 0 && (
                    <Text as="span" color="fg.muted" fontSize="sm">
                      {isAnnual ? "/year" : "/month"}
                    </Text>
                  )}
                  {savings > 0 && (
                    <Text color="purple.500" fontSize="xs" fontWeight="semibold" mt={2}>
                      Save {formatNaira(savings)} / month
                    </Text>
                  )}
                </Box>
                <Button 
                  asChild 
                  w="full" 
                  mb={6} 
                  variant={plan.is_featured || isCurrentPlan ? "solid" : "outline"}
                  isDisabled={isCurrentPlan && isSubscribed && !isTrial}
                >
                  <RouterLink 
                    to={isSubscribed && !isTrial ? "/settings/billing" : "/auth/register"}
                    onClick={(e) => {
                      if (isSubscribed && !isTrial) {
                        e.preventDefault();
                        navigate("/settings/billing");
                      }
                    }}
                  >
                    {isCurrentPlan && isSubscribed && !isTrial 
                      ? "Current Plan" 
                      : isTrial 
                        ? "Upgrade Now" 
                        : plan.monthly_price === 0 
                          ? "Get Started" 
                          : "Start Free Trial"}
                  </RouterLink>
                </Button>
                <VStack align="stretch" gap={3}>
                  {plan.features.map((feature: string) => (
                    <HStack key={feature} align="start" gap={3}>
                      <Box color="purple.500" mt={0.5}>
                        <CheckCircleIcon className="w-5 h-5" />
                      </Box>
                      <Text fontSize="sm">{feature}</Text>
                    </HStack>
                  ))}
                </VStack>
              </Card.Body>
            </Card.Root>
          );
        })}
      </Grid>
    </Container>
  );
}