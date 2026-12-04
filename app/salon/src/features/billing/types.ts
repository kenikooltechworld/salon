export type BillingCycle = "monthly" | "yearly";

export interface BillingPlan {
  id: string;
  name: string;
  tier_level: number;
  description?: string | null;
  monthly_price: number;
  yearly_price: number;
  currency: string;
  features: string[] | Record<string, unknown>;
  trial_days: number;
  is_trial_plan: boolean;
  is_featured: boolean;
  monthly_available: boolean;
  yearly_available: boolean;
}

export interface BillingSubscription {
  id: string;
  plan: BillingPlan;
  billing_cycle: BillingCycle;
  status: string;
  subscription_status: string;
  is_trial: boolean;
  trial_end: string | null;
  current_period_start: string;
  current_period_end: string;
  next_billing_date: string;
  last_payment_date: string | null;
  last_payment_amount: number | null;
  failed_payment_count: number;
  auto_renew: boolean;
  pending_checkout: {
    reference: string;
    pricing_plan_id: string;
    billing_cycle: BillingCycle;
    created_at: string;
  } | null;
}

export interface BillingSubscriptionResponse {
  data: {
    subscription: BillingSubscription | null;
    tenant_tier: string;
    status: string;
  };
}

export interface BillingPlansResponse {
  data: { plans: BillingPlan[] };
}

export interface BillingCheckoutRequest {
  pricing_plan_id: string;
  billing_cycle: BillingCycle;
}

export interface BillingCheckoutResponse {
  data: {
    authorization_url: string;
    reference: string;
    plan_code: string;
    status?: string;
    new_cycle?: BillingCycle;
  };
}

export interface BillingCancelResponse {
  data: {
    status: string;
    access_until: string;
    message: string;
  };
}
