import { useQuery } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { StaffPerformanceData } from "@/features/auth/types"

export function useStaffPerformance() {
  return useQuery<StaffPerformanceData, Error>({
    queryKey: ["owner", "staff-performance"],
    queryFn: async () => {
      const res = await apiClient.get<{ data: StaffPerformanceData }>(
        "/owner/dashboard/staff-performance"
      )
      return res.data.data
    },
    staleTime: 60_000,
  })
}