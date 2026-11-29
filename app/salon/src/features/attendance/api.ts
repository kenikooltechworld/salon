import { apiClient } from "@/lib/api";
import type { AttendanceRecord, AttendanceFilters, AttendanceSummary, CurrentAttendanceStatus } from "./types";

const asParams = (obj: Record<string, unknown>) => {
  const p: Record<string, string | number | boolean> = {};
  for (const [k, v] of Object.entries(obj)) {
    if (v === undefined || v === null || v === "") continue;
    p[k] = v as any;
  }
  return p;
};

export const attendanceApi = {
  list: (params: AttendanceFilters = {}) =>
    apiClient.get<AttendanceRecord[]>("/attendance", { params: asParams(params as unknown as Record<string, unknown>) }),
  current: (staff_id?: string) =>
    apiClient.get<CurrentAttendanceStatus | null>("/attendance/current", {
      params: staff_id ? { staff_id } : {},
    }),
  clockIn: (payload?: { staff_id?: string; notes?: string }) => apiClient.post("/attendance/clock-in", payload),
  clockOut: (payload?: { staff_id?: string; notes?: string }) => apiClient.post("/attendance/clock-out", payload),
  summary: (staff_id: string, period = "month") =>
    apiClient.get<AttendanceSummary>("/attendance/summary", { params: { staff_id, period } }),
};