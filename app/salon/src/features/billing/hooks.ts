import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toaster } from "@/components/ui/toaster";
import { billingApi } from "./api";
import type { BillingCheckoutRequest } from "./types";

export const BILLING_PLANS_KEY = ["billing", "plans"] as const;
export const BILLING_SUBSCRIPTION_KEY = ["billing", "subscription"] as const;

export function useBillingPlans() {
  return useQuery({
    queryKey: BILLING_PLANS_KEY,
    queryFn: async () => (await billingApi.getPlans()).data.data.plans,
    staleTime: 5 * 60 * 1000,
  });
}

export function useBillingSubscription() {
  return useQuery({
    queryKey: BILLING_SUBSCRIPTION_KEY,
    queryFn: async () => (await billingApi.getSubscription()).data.data,
    staleTime: 60 * 1000,
  });
}

function useCheckoutMutation(mutate: (payload: BillingCheckoutRequest) => Promise<{ data: { authorization_url: string } }>) {
  return useMutation({
    mutationFn: mutate,
    onSuccess: ({ data }) => {
      window.location.assign(data.authorization_url);
    },
    onError: (error) => {
      toaster.create({
        title: "Unable to start checkout",
        description: error instanceof Error ? error.message : "Please try again.",
        type: "error",
      });
    },
  });
}

export function useSubscribeMutation() {
  return useCheckoutMutation(async (payload) => (await billingApi.subscribe(payload)).data);
}

export function useChangeCycleMutation() {
  return useCheckoutMutation(async (payload) => (await billingApi.changeCycle(payload)).data);
}

export function useCancelMutation() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (immediate: boolean) => (await billingApi.cancel(immediate)).data.data,
    onSuccess: async (data) => {
      toaster.create({ title: "Cancellation updated", description: data.message, type: "success" });
      await queryClient.invalidateQueries({ queryKey: BILLING_SUBSCRIPTION_KEY });
    },
    onError: (error) => {
      toaster.create({
        title: "Cancellation failed",
        description: error instanceof Error ? error.message : "Please try again.",
        type: "error",
      });
    },
  });
}
