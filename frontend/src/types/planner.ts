export type PlannerActivityCategory =
  | 'sleep'
  | 'home_routine'
  | 'work_study'
  | 'exercise_leisure'
  | 'commute'
  | 'essential_errands';

export type PlannerEnvironment = 'indoor' | 'outdoor' | 'commute';

export interface RoutineSegment {
  start_minute: number;
  end_minute: number;
  environment: PlannerEnvironment;
  activity_category: PlannerActivityCategory;
  is_fixed: boolean;
}

export interface RoutineInterpretationResult {
  schema_version: '1.0';
  status: 'needs_adult_confirmation' | 'needs_clarification';
  segments: RoutineSegment[];
  reasons: string[];
  raw_text_persisted: false;
}

export interface PlannerRuntimeStatus {
  schema_version: '1.0';
  mode: 'template' | 'external_disabled' | 'external_enabled';
  provider: string;
  external_calls_enabled: boolean;
}
