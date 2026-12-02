import { apiClient } from "@/lib/api";

const asParams = (obj: Record<string, unknown>) => {
  const p: Record<string, string | number | boolean> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null || v === "") continue;
    p[k] = v as any;
  }
  return p;
};

export type RevenuePeriod = "day" | "week" | "month" | "year";

export interface RevenueOverview {
  period: RevenuePeriod;
  currentRevenue: number;
  previousRevenue: number;
  refunds: number;
  netRevenue: number;
  growthPercentage: number;
  trend: "up" | "down" | "neutral";
  startDate: string;
  endDate: string;
}

export interface RevenueTimeSeriesPoint {
  date: string;
  revenue: number;
  label: string;
}

export interface RevenueTimeSeries {
  period: RevenuePeriod;
  data: RevenueTimeSeriesPoint[];
  totalRevenue: number;
}

export interface RevenueByService {
  serviceName: string;
  revenue: number;
  count: number;
  percentage: number;
}

export interface RevenueByServiceResponse {
  period: RevenuePeriod;
  totalRevenue: number;
  services: RevenueByService[];
}

export interface RevenueByStaff {
  rank: number;
  staffId: string;
  staffName: string;
  revenue: number;
  count: number;
  percentage: number;
}

export interface RevenueByStaffResponse {
  period: RevenuePeriod;
  totalRevenue: number;
  staff: RevenueByStaff[];
}

export interface PaymentStatusBreakdownItem {
  status: string;
  count: number;
  amount: number;
  countPercentage: number;
  amountPercentage: number;
}

export interface PaymentStatusBreakdown {
  period: RevenuePeriod;
  totalPayments: number;
  totalAmount: number;
  breakdown: PaymentStatusBreakdownItem[];
}

export interface RefundBreakdownItem {
  status: string;
  count: number;
  amount: number;
  countPercentage: number;
  amountPercentage: number;
}

export interface RefundBreakdown {
  period: RevenuePeriod;
  totalRefunds: number;
  totalAmount: number;
  breakdown: RefundBreakdownItem[];
}

export interface ComprehensiveReport {
  overview: RevenueOverview;
  timeSeries: RevenueTimeSeries;
  byService: RevenueByServiceResponse;
  byStaff: RevenueByStaffResponse;
  payments: PaymentStatusBreakdown;
  refunds: RefundBreakdown;
}

export const revenueApi = {
  overview: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
  }) => {
    const res = await apiClient.get<RevenueOverview>("/revenue/overview", { params: asParams(params) });
    return res.data;
  },

  timeSeries: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
  }) => {
    const res = await apiClient.get<RevenueTimeSeries>("/revenue/time-series", { params: asParams(params) });
    return res.data;
  },

  byService: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
    limit?: number;
  }) => {
    const res = await apiClient.get<RevenueByServiceResponse>(
      "/revenue/by-service",
      { params: asParams(params) },
    );
    return res.data;
  },

  byStaff: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
    limit?: number;
  }) => {
    const res = await apiClient.get<RevenueByStaffResponse>(
      "/revenue/by-staff",
      { params: asParams(params) },
    );
    return res.data;
  },

  paymentStatusBreakdown: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
  }) => {
    const res = await apiClient.get<PaymentStatusBreakdown>(
      "/revenue/status-breakdown",
      { params: asParams(params) },
    );
    return res.data;
  },

  refunds: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
  }) => {
    const res = await apiClient.get<RefundBreakdown>(
      "/revenue/refunds",
      { params: asParams(params) },
    );
    return res.data;
  },

  comprehensive: async (params: {
    period?: RevenuePeriod;
    start_date?: string;
    end_date?: string;
  }) => {
    const res = await apiClient.get<ComprehensiveReport>(
      "/revenue/comprehensive",
      { params: asParams(params) },
    );
    return res.data;
  },
};