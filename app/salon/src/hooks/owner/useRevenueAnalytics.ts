import { useQuery } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { RevenueAnalytics } from "@/features/auth/types"

export function useRevenueAnalytics() {
  return useQuery<RevenueAnalytics, Error>({
    queryKey: ["owner", "revenue-analytics"],
    queryFn: async () => {
      const res = await apiClient.get<{ data: RevenueAnalytics }>("/owner/dashboard/revenue")
      return res.data.data
    },
    staleTime: 60_000,
  })
}