export interface Tenant {
  id: string;
  name: string;
  subdomain: string;
  email?: string | null;
  description?: string | null;
  logo_url?: string | null;
  primary_color?: string | null;
  secondary_color?: string | null;
  subscription_tier: string;
  status: string;
  address?: string | null;
  region?: string;
  is_published?: boolean;
  created_at?: string;
  salon_name?: string;
  subdomain_url?: string | null;
  phone?: string | null;
}

export interface User {
  id: string;
  tenant_id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone?: string | null;
  country_code?: string | null;
  role: string;
  status: string;
  email_verified?: boolean;
  mfa_enabled?: boolean;
  last_login?: string | null;
  created_at?: string;
}

export interface AuthState {
  user: User | null;
  tenant: Tenant | null;
  isAuthenticated: boolean;
  initialized: boolean;
}

export interface MeResponse {
  user: User;
  tenant: Tenant;
}

export interface SettingsResponse {
  data: Tenant;
}

export interface DashboardMetrics {
  revenue: {
    current: number
    previous: number
    trend: "up" | "down" | "neutral"
    trendPercentage: number
  }
  appointments: {
    today: number
    thisWeek: number
    thisMonth: number
    trend: "up" | "down" | "neutral"
  }
  satisfaction: {
    score: number
    count: number
    trend: "up" | "down" | "neutral"
  }
  staffUtilization: {
    percentage: number
    bookedHours: number
    availableHours: number
  }
  pendingPayments: {
    count: number
    totalAmount: number
    oldestDate?: string | null
  }
  inventoryStatus: {
    lowStockCount: number
    expiringCount: number
  }
}

export interface DashboardPendingActions {
  data: { actions: PendingAction[]; total: number };
}

export interface PendingAction {
  id: string;
  type: "payment" | "staff" | "inventory" | "customer" | "system";
  description: string;
  priority: "high" | "medium" | "low";
  dueDate: string;
  actionUrl?: string;
}

export interface RevenueAnalytics {
  totalRevenue: number;
  averageDailyRevenue: number;
  growthPercentage: number;
  dailyRevenue: { date: string; revenue: number; label?: string }[];
  weeklyRevenue: { date: string; revenue: number; label?: string }[];
  monthlyRevenue: { date: string; revenue: number; label?: string }[];
  byService: { serviceName: string; revenue: number; percentage: number }[];
  byStaff: { staffName: string; revenue: number; percentage: number }[];
}

export interface StaffPerformanceData {
  topStaff: { staffId: string; staffName: string; revenueRank: number; revenue: number; revenueGrowth: number; utilizationRate: number; satisfactionScore: number | null; attendanceRate: number }[];
  averageUtilization: number;
  averageSatisfaction: number | null;
  averageAttendance: number;
}

export interface Appointment {
  id: string;
  customerName: string;
  serviceName: string;
  staffName: string;
  startTime: string;
  endTime: string;
  status: string;
}

export interface TenantSettingsUpdate {
  salon_name?: string;
  email?: string;
  phone?: string;
  address?: string;
  description?: string;
  logo_url?: string;
  primary_color?: string;
  secondary_color?: string;
}
