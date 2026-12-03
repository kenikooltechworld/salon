import { useQuery } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { RevenueAnalytics } from "@/features/auth/types"

export type RevenuePeriod = "daily" | "weekly" | "monthly"

export function useRevenueAnalytics(period: RevenuePeriod = "daily", days = 30) {
  return useQuery<RevenueAnalytics, Error>({
    queryKey: ["owner", "revenue-analytics", period, days],
    queryFn: async () => {
      const res = await apiClient.get<{ data: RevenueAnalytics }>("/owner/dashboard/revenue-analytics", {
        params: { period, days },
      })
      return res.data.data
    },
    staleTime: 60_000,
  })
}