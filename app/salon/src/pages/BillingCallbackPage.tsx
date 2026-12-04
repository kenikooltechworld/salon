import { useEffect } from "react";
import { Button, Container, Heading, Spinner, Stack, Text } from "@chakra-ui/react";
import { useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { BILLING_SUBSCRIPTION_KEY } from "@/features/billing";

export default function BillingCallbackPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const reference = new URLSearchParams(window.location.search).get("reference")
    || new URLSearchParams(window.location.search).get("trxref");

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void queryClient.invalidateQueries({ queryKey: BILLING_SUBSCRIPTION_KEY });
    }, 2500);
    return () => window.clearTimeout(timer);
  }, [queryClient]);

  return (
    <Container maxW="md" py="12">
      <Stack gap="4" align="center" textAlign="center">
        <Spinner />
        <Heading size="md">Confirming your subscription</Heading>
        <Text color="fg.muted">
          Paystack has returned you to Kenikool. We’ll update your subscription when the payment confirmation arrives.
        </Text>
        {reference && <Text fontSize="sm" fontFamily="mono">Reference: {reference}</Text>}
        <Button onClick={() => navigate("/billing", { replace: true })}>Return to billing</Button>
      </Stack>
    </Container>
  );
}
