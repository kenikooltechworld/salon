import { useQuery } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"

export interface OwnerMetrics {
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
  }
  inventoryStatus: {
    lowStockCount: number | null
    expiringCount: number | null
  }
}

export function useOwnerMetrics() {
  return useQuery<OwnerMetrics, Error>({
    queryKey: ["owner", "metrics"],
    queryFn: async () => {
      const res = await apiClient.get<{ data: OwnerMetrics }>("/owner/dashboard/metrics")
      return res.data.data
    },
    staleTime: 30_000,
  })
}