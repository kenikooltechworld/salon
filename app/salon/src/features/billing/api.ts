import { apiClient } from "@/lib/api";
import type {
  BillingCancelResponse,
  BillingCheckoutRequest,
  BillingCheckoutResponse,
  BillingPlansResponse,
  BillingSubscriptionResponse,
} from "./types";

export const billingApi = {
  getPlans: () => apiClient.get<BillingPlansResponse>("/billing/plans"),
  getSubscription: () => apiClient.get<BillingSubscriptionResponse>("/billing/subscription"),
  subscribe: (payload: BillingCheckoutRequest) =>
    apiClient.post<BillingCheckoutResponse>("/billing/subscribe", payload),
  changeCycle: (payload: BillingCheckoutRequest) =>
    apiClient.post<BillingCheckoutResponse>("/billing/change-cycle", payload),
  cancel: (immediate: boolean) =>
    apiClient.post<BillingCancelResponse>("/billing/cancel", { immediate }),
};
