import { useQuery, useMutation } from "@tanstack/react-query"
import { apiClient } from "@/lib/api"
import type { Appointment } from "@/features/auth/types"

export function useUpcomingAppointments() {
  return useQuery<Appointment[], Error>({
    queryKey: ["owner", "upcoming-appointments"],
    queryFn: async () => {
      const res = await apiClient.get<{ data: Appointment[] }>(
        "/owner/dashboard/appointments?status=upcoming"
      )
      return res.data.data
    },
    staleTime: 30_000,
  })
}

export function useCancelAppointment() {
  return useMutation({
    mutationFn: async (appointmentId: string) => {
      await apiClient.delete(`/owner/appointments/${appointmentId}`)
    },
  })
}