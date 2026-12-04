import { apiClient, TIMEOUTS } from "@/lib/api";
import type { 
  BillingPlansResponse,
  BillingCancelRequest,
  BillingCancelResponse,
  BillingChangeCycleRequest,
  BillingChangeCycleResponse,
  BillingSubscribeRequest,
  BillingSubscribeResponse,
  CommissionSettingsData, 
  CommissionSettingsResponse, 
  FinancialSettingsData, 
  FinancialSettingsResponse, 
  MediaUploadResponse, 
  OperationalSettingsData, 
  OperationalSettingsResponse, 
  PaystackSubaccountResponse, 
  SettingsResponse, 
  TenantSettingsData 
} from "./types";

export const settingsApi = {
  get: () => apiClient.get<SettingsResponse>("/settings"),
  update: (payload: TenantSettingsData) => apiClient.put<SettingsResponse>("/settings", payload),
  reset: () => apiClient.post<SettingsResponse>("/settings/reset"),
  uploadMedia: (payload: { base64_data: string; media_type?: string; folder?: string }) =>
    apiClient.post<MediaUploadResponse>("/media/upload", payload, { timeout: TIMEOUTS.UPLOAD }),
  getCommission: () => apiClient.get<CommissionSettingsResponse>("/settings/commission"),
  updateCommission: (payload: CommissionSettingsData) => apiClient.put<CommissionSettingsResponse>("/settings/commission", payload),
  getFinancial: () => apiClient.get<FinancialSettingsResponse>("/settings/financial"),
  updateFinancial: (payload: FinancialSettingsData) => apiClient.put<FinancialSettingsResponse>("/settings/financial", payload),
  getOperational: () => apiClient.get<OperationalSettingsResponse>("/settings/operational"),
  updateOperational: (payload: OperationalSettingsData) => apiClient.put<OperationalSettingsResponse>("/settings/operational", payload),
  getPaystackSubaccount: () => apiClient.get<PaystackSubaccountResponse>("/paystack/subaccount"),
  registerPaystackSubaccount: (payload: { business_name: string; settlement_bank: string; account_number: string; percentage_charge: number }) =>
    apiClient.post<PaystackSubaccountResponse>("/paystack/subaccount", payload),
  resolveAccountNumber: (account_number: string, bank_code: string) =>
    apiClient.get<{ account_number: string; account_name: string; bank_code: string | null; bank_name: string | null }>(
      "/paystack/resolve-account",
      { params: { account_number, bank_code } },
    ),
  listPaystackBanks: () =>
    apiClient.get<Array<{ id: number; name: string; code: string; slug: string }>>("/paystack/banks"),
  getBillingPlans: () => apiClient.get<BillingPlansResponse>("/settings/billing/plans"),
  subscribeBilling: (payload: BillingSubscribeRequest) => apiClient.post<BillingSubscribeResponse>("/settings/billing/subscribe", payload),
  cancelSubscription: (payload: BillingCancelRequest) => apiClient.post<BillingCancelResponse>("/settings/billing/cancel", payload),
  changeBillingCycle: (payload: BillingChangeCycleRequest) => apiClient.post<BillingChangeCycleResponse>("/settings/billing/change-cycle", payload),
};
