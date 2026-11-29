/**
 * VAYU Timeline Domain Types matching backend/app/schemas/timeline.py
 *
 * Invariants:
 * - Exactly 1,440 minutes in a full day (24 hours * 60 minutes)
 * - Zero-gap, zero-overlap, and positive duration
 * - Coarse locality association, privacy-minimizing generic activities
 */

export type EnvironmentType = 'indoor' | 'outdoor' | 'commute';

export type ActivityCategory =
  | 'sleep'
  | 'home_routine'
  | 'work_study'
  | 'exercise_leisure'
  | 'commute'
  | 'essential_errands';

export type CommuteMode =
  | 'walk'
  | 'bicycle'
  | 'two_wheeler'
  | 'auto_rickshaw'
  | 'bus'
  | 'metro'
  | 'car_ac'
  | 'car_non_ac';

export interface TimeWindow {
  start_minute: number; // [0, 1439]
  end_minute: number;   // [1, 1440]
}

export interface ActivityInterval {
  interval_id: string;
  start_minute: number; // [0, 1439]
  end_minute: number;   // [1, 1440]
  environment: EnvironmentType;
  activity_category: ActivityCategory;
  title: string;
  is_fixed: boolean;
  feasible_window?: TimeWindow | null;
  commute_mode?: CommuteMode | null;
  indoor_scenario_id?: string | null;
}

export interface DailyTimeline {
  timeline_id: string;
  date: string; // ISO 8601 YYYY-MM-DD
  timezone: string; // Default: 'Asia/Kolkata'
  intervals: ActivityInterval[];
}

export interface HouseholdProfile {
  profile_id: string;
  locality_id: string;
  station_id?: string | null;
  persona_preset?: string | null;
  baseline_schedule: DailyTimeline;
  has_indoor_purifier: boolean;
  has_combustion_cooking: boolean;
  has_combustion_heating: boolean;
  smoking_in_home: boolean;
  incense_or_coils_used: boolean;
}
