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