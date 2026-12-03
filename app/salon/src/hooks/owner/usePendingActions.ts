import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { PendingAction } from "@/features/auth/types"

export function usePendingActions() {
  const queryClient = useQueryClient()
  const query = useQuery<{ actions: PendingAction[]; total: number }, Error>({
    queryKey: ["owner", "pending-actions"],
    queryFn: async () => (await apiClient.get<{ data: { actions: PendingAction[]; total: number } }>(
      "/owner/dashboard/pending-actions?limit=50"
    )).data.data,
    staleTime: 30_000,
  })

  const resolveAction = useMutation({
    mutationFn: async ({ action, resolution }: { action: PendingAction; resolution: "complete" | "dismiss" }) => {
      await apiClient.post(
        `/owner/dashboard/pending-actions/${action.id}/${resolution}`,
        { action_type: action.type },
      )
    },
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["owner", "pending-actions"] }),
        queryClient.invalidateQueries({ queryKey: ["owner", "metrics"] }),
      ])
    },
  })

  return {
    ...query,
    data: query.data?.actions ?? [],
    total: query.data?.total ?? 0,
    markComplete: (action: PendingAction) => resolveAction.mutate({ action, resolution: "complete" }),
    dismiss: (action: PendingAction) => resolveAction.mutate({ action, resolution: "dismiss" }),
    isResolving: resolveAction.isPending,
    mutationError: resolveAction.error?.message,
  }
}

export function useMarkActionComplete() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (action: PendingAction) => {
      await apiClient.post(`/owner/dashboard/pending-actions/${action.id}/complete`, {
        action_type: action.type,
      })
    },
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["owner", "pending-actions"] }),
        queryClient.invalidateQueries({ queryKey: ["owner", "metrics"] }),
      ])
    },
  })
}