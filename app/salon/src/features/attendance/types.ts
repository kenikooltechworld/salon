export interface AttendanceRecord {
  id: string;
  staff_id: string;
  shift_id?: string | null;
  check_in_time: string;
  check_out_time?: string | null;
  date: string;
  hours_worked?: number | null;
  break_minutes?: number;
  is_late?: boolean;
  is_early_departure?: boolean;
  status: "checked_in" | "on_break" | "completed";
  notes?: string | null;
  created_at: string;
  updated_at?: string | null;
}

export interface AttendanceFilters {
  staff_id?: string;
  start_date?: string;
  end_date?: string;
  status?: string;
}

export interface ClockInRequest {
  staff_id?: string;
  notes?: string;
}

export interface ClockOutRequest {
  staff_id?: string;
  notes?: string;
}

export interface AttendanceSummary {
  total_hours: number;
  total_days: number;
  late_arrivals: number;
  early_departures: number;
  average_hours_per_day: number;
}

export interface CurrentAttendanceStatus {
  id: string;
  staff_id: string;
  check_in_time: string;
  status: "checked_in" | "on_break";
  is_late: boolean;
}