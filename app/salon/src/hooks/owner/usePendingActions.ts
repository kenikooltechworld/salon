import { useQuery, useMutation } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { PendingAction } from "@/features/auth/types"

export function usePendingActions() {
  return useQuery<PendingAction[], Error>({
    queryKey: ["owner", "pending-actions"],
    queryFn: async () => {
      const res = await apiClient.get<{ data: { actions: PendingAction[]; total: number } }>(
        "/owner/dashboard/pending-actions"
      )
      return res.data.data.actions
    },
    staleTime: 30_000,
  })
}

export function useMarkActionComplete() {
  return useMutation({
    mutationFn: async (actionId: string) => {
      await apiClient.post(`/owner/pending-actions/${actionId}/complete`)
    },
  })
}