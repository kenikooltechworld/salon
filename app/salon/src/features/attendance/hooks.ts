import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { attendanceApi } from "./api";
import type { AttendanceRecord, AttendanceFilters, AttendanceSummary, CurrentAttendanceStatus } from "./types";

export const attendanceKeys = {
  all: ["attendance"] as const,
  list: (filters: AttendanceFilters) => [...attendanceKeys.all, "list", filters] as const,
  current: (staff_id?: string) => [...attendanceKeys.all, "current", staff_id] as const,
  summary: (staff_id: string, period: string) => [...attendanceKeys.all, "summary", staff_id, period] as const,
};

export function useAttendanceList(filters: AttendanceFilters = {}) {
  return useQuery({
    queryKey: attendanceKeys.list(filters),
    queryFn: async () => {
      const res = await attendanceApi.list(filters);
      return (Array.isArray(res.data) ? res.data : []) as AttendanceRecord[];
    },
    staleTime: 30_000,
  });
}

export function useCurrentAttendance(staff_id?: string) {
  return useQuery({
    queryKey: attendanceKeys.current(staff_id),
    queryFn: async () => {
      const res = await attendanceApi.current(staff_id);
      return res.data as CurrentAttendanceStatus | null;
    },
    staleTime: 10_000,
    refetchInterval: 30_000,
  });
}

export function useAttendanceSummary(staff_id: string, period = "month") {
  return useQuery({
    queryKey: attendanceKeys.summary(staff_id, period),
    queryFn: async () => {
      const res = await attendanceApi.summary(staff_id, period);
      return res.data as AttendanceSummary;
    },
    staleTime: 60_000,
  });
}

export function useClockIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload?: { staff_id?: string; notes?: string }) => {
      const res = await attendanceApi.clockIn(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: attendanceKeys.all });
    },
  });
}

export function useClockOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (payload?: { staff_id?: string; notes?: string }) => {
      const res = await attendanceApi.clockOut(payload);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: attendanceKeys.all });
    },
  });
}