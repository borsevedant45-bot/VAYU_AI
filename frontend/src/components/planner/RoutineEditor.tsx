import { useEffect, useState } from 'react';
import type { ActivityCategory, ActivityInterval, EnvironmentType } from '../../types/timeline';

export type PersonaPreset = 'workday' | 'home' | 'school-household';

interface RoutineEditorProps {
  activities: ActivityInterval[];
  selectedPreset: PersonaPreset;
  canRequest: boolean;
  adultConfirmed: boolean;
  submitting: boolean;
  feedback: string | null;
  onPresetChange: (preset: PersonaPreset) => void;
  onActivitiesChange: (activities: ActivityInterval[]) => void;
  onAdultConfirmedChange: (confirmed: boolean) => void;
  onSubmit: () => void;
}

const PRESET_LABELS: Record<PersonaPreset, string> = {
  workday: 'Workday household',
  home: 'Mostly at home',
  'school-household': 'School-routine household',
};

const CATEGORY_OPTIONS: Array<{ value: ActivityCategory; label: string }> = [
  { value: 'sleep', label: 'Sleep' },
  { value: 'home_routine', label: 'Home routine' },
  { value: 'work_study', label: 'Work or study' },
  { value: 'exercise_leisure', label: 'Exercise or leisure' },
  { value: 'commute', label: 'Commute' },
  { value: 'essential_errands', label: 'Essential errand' },
];

const ENVIRONMENT_OPTIONS: Array<{ value: EnvironmentType; label: string }> = [
  { value: 'indoor', label: 'Indoors' },
  { value: 'outdoor', label: 'Outdoors' },
  { value: 'commute', label: 'Commute' },
];

interface PresetRow {
  start: number;
  end: number;
  category: ActivityCategory;
  environment: EnvironmentType;
}

const PRESETS: Record<PersonaPreset, PresetRow[]> = {
  workday: [
    { start: 0, end: 360, category: 'sleep', environment: 'indoor' },
    { start: 360, end: 480, category: 'home_routine', environment: 'indoor' },
    { start: 480, end: 540, category: 'commute', environment: 'commute' },
    { start: 540, end: 1020, category: 'work_study', environment: 'indoor' },
    { start: 1020, end: 1080, category: 'commute', environment: 'commute' },
    { start: 1080, end: 1440, category: 'home_routine', environment: 'indoor' },
  ],
  home: [
    { start: 0, end: 420, category: 'sleep', environment: 'indoor' },
    { start: 420, end: 720, category: 'home_routine', environment: 'indoor' },
    { start: 720, end: 780, category: 'exercise_leisure', environment: 'outdoor' },
    { start: 780, end: 1440, category: 'home_routine', environment: 'indoor' },
  ],
  'school-household': [
    { start: 0, end: 360, category: 'sleep', environment: 'indoor' },
    { start: 360, end: 450, category: 'home_routine', environment: 'indoor' },
    { start: 450, end: 480, category: 'commute', environment: 'commute' },
    { start: 480, end: 900, category: 'work_study', environment: 'indoor' },
    { start: 900, end: 930, category: 'commute', environment: 'commute' },
    { start: 930, end: 1440, category: 'home_routine', environment: 'indoor' },
  ],
};

export function createPresetActivities(preset: PersonaPreset): ActivityInterval[] {
  return PRESETS[preset].map((row, index) => ({
    interval_id: `activity-${index + 1}`,
    start_minute: row.start,
    end_minute: row.end,
    environment: row.environment,
    activity_category: row.category,
    title: CATEGORY_OPTIONS.find((option) => option.value === row.category)?.label ?? 'Activity',
    is_fixed: false,
  }));
}

function formatMinute(minute: number): string {
  if (minute === 1440) return '24:00';
  const hours = Math.floor(minute / 60).toString().padStart(2, '0');
  const minutes = (minute % 60).toString().padStart(2, '0');
  return `${hours}:${minutes}`;
}

function parseMinute(value: string, allowEndOfDay: boolean): number | null {
  if (allowEndOfDay && value === '24:00') return 1440;
  const match = /^(\d{2}):(\d{2})$/.exec(value);
  if (!match) return null;
  const hour = Number(match[1]);
  const minute = Number(match[2]);
  if (hour > 23 || minute > 59) return null;
  return hour * 60 + minute;
}

function splitActivity(activities: ActivityInterval[], index: number): ActivityInterval[] {
  const selected = activities[index];
  if (!selected || selected.end_minute - selected.start_minute < 2) return activities;
  const midpoint = Math.floor((selected.start_minute + selected.end_minute) / 2);
  const nextPartId = `${selected.interval_id}-part`;
  const first = { ...selected, end_minute: midpoint };
  const second = { ...selected, interval_id: nextPartId, start_minute: midpoint, is_fixed: false };
  return [...activities.slice(0, index), first, second, ...activities.slice(index + 1)];
}

export function RoutineEditor({
  activities,
  selectedPreset,
  canRequest,
  adultConfirmed,
  submitting,
  feedback,
  onPresetChange,
  onActivitiesChange,
  onAdultConfirmedChange,
  onSubmit,
}: RoutineEditorProps) {
  return (
    <section className="section-block" id="your-routine" aria-labelledby="routine-heading">
      <div className="section-intro">
        <p className="eyebrow">02 · ADULT-MANAGED SETUP</p>
        <h2 id="routine-heading">Your 24-hour routine</h2>
        <p>Start from a generic template, then correct the activities and times. The template is not a household measurement.</p>
      </div>

      <div className="routine-card">
        <fieldset className="preset-fieldset">
          <legend>Choose an editable starting template</legend>
          <div className="preset-options">
            {(Object.keys(PRESET_LABELS) as PersonaPreset[]).map((preset) => (
              <label className={`preset-option ${selectedPreset === preset ? 'is-selected' : ''}`} key={preset}>
                <input
                  type="radio"
                  name="persona-preset"
                  value={preset}
                  checked={selectedPreset === preset}
                  onChange={() => onPresetChange(preset)}
                />
                <span>{PRESET_LABELS[preset]}</span>
              </label>
            ))}
          </div>
          <p className="microcopy">No names or free-text routine descriptions are requested or sent to an AI provider.</p>
        </fieldset>

        <div className="timeline-legend" aria-label="Timeline legend">
          <span><i className="legend-dot fixed-dot" aria-hidden="true" /> Fixed commitment</span>
          <span><i className="legend-dot adjustable-dot" aria-hidden="true" /> Adjustable activity</span>
        </div>

        <div className="timeline-visual" aria-label="Routine timeline across 24 hours">
          {activities.map((activity) => {
            const width = Math.max(0, ((activity.end_minute - activity.start_minute) / 1440) * 100);
            return (
              <div
                key={activity.interval_id}
                className={`timeline-segment environment-${activity.environment} ${activity.is_fixed ? 'segment-fixed' : 'segment-adjustable'}`}
                style={{ width: `${width}%` }}
                title={`${formatMinute(activity.start_minute)}–${formatMinute(activity.end_minute)} ${activity.title}`}
              />
            );
          })}
        </div>
        <div className="timeline-hours" aria-hidden="true"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div>

        <div className="table-scroll">
          <table className="routine-table">
            <caption>Editable activities in the 24-hour routine</caption>
            <thead>
              <tr><th scope="col">Activity</th><th scope="col">Environment</th><th scope="col">Start</th><th scope="col">End</th><th scope="col">Commitment</th><th scope="col"><span className="sr-only">Activity tools</span></th></tr>
            </thead>
            <tbody>
              {activities.map((activity, index) => (
                <RoutineRow
                  key={activity.interval_id}
                  activity={activity}
                  index={index}
                  onChange={(updated) => onActivitiesChange(activities.map((current, currentIndex) => currentIndex === index ? updated : current))}
                  onSplit={() => onActivitiesChange(splitActivity(activities, index))}
                />
              ))}
            </tbody>
          </table>
        </div>

        <label className="adult-confirm">
          <input type="checkbox" checked={adultConfirmed} onChange={(event) => onAdultConfirmedChange(event.target.checked)} />
          <span>I am an adult and have reviewed these times and activities for this household.</span>
        </label>
        <div className="routine-submit">
          {feedback && <p className="feedback-error" role="alert">{feedback}</p>}
          <button className="button button-primary" type="button" disabled={!canRequest || !adultConfirmed || submitting || activities.length === 0} onClick={onSubmit}>
            {submitting ? 'Checking routine…' : 'Confirm routine and request assessment'}
          </button>
        </div>
        <p className="microcopy">Your confirmed schedule is sent only to the VAYU backend for validation and evidence checks. It is not sent to an external AI model or saved as a household profile by the backend.</p>
      </div>
    </section>
  );
}

interface RoutineRowProps {
  activity: ActivityInterval;
  index: number;
  onChange: (activity: ActivityInterval) => void;
  onSplit: () => void;
}

function RoutineRow({ activity, index, onChange, onSplit }: RoutineRowProps) {
  const id = activity.interval_id.replaceAll(/[^a-zA-Z0-9_-]/g, '-');
  return (
    <tr>
      <th scope="row">
        <label className="sr-only" htmlFor={`category-${id}`}>Activity for block {index + 1}</label>
        <select id={`category-${id}`} value={activity.activity_category} onChange={(event) => {
          const category = event.target.value as ActivityCategory;
          onChange({ ...activity, activity_category: category, title: CATEGORY_OPTIONS.find((option) => option.value === category)?.label ?? 'Activity' });
        }}>
          {CATEGORY_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      </th>
      <td>
        <label className="sr-only" htmlFor={`environment-${id}`}>Environment for block {index + 1}</label>
        <select id={`environment-${id}`} value={activity.environment} onChange={(event) => onChange({ ...activity, environment: event.target.value as EnvironmentType })}>
          {ENVIRONMENT_OPTIONS.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
        </select>
      </td>
      <td><MinuteInput id={`start-${id}`} label={`Start time for block ${index + 1}`} value={activity.start_minute} onValidChange={(minute) => onChange({ ...activity, start_minute: minute })} /></td>
      <td><MinuteInput id={`end-${id}`} label={`End time for block ${index + 1}`} value={activity.end_minute} allowEndOfDay onValidChange={(minute) => onChange({ ...activity, end_minute: minute })} /></td>
      <td>
        <label className="commitment-toggle">
          <input type="checkbox" checked={activity.is_fixed} onChange={(event) => onChange({ ...activity, is_fixed: event.target.checked })} />
          <span>{activity.is_fixed ? 'Fixed' : 'Adjustable'}</span>
        </label>
      </td>
      <td><button className="button button-quiet button-small" type="button" onClick={onSplit} aria-label={`Split block ${index + 1} into two editable activities`}>Split</button></td>
    </tr>
  );
}

interface MinuteInputProps {
  id: string;
  label: string;
  value: number;
  allowEndOfDay?: boolean;
  onValidChange: (minute: number) => void;
}

function MinuteInput({ id, label, value, allowEndOfDay = false, onValidChange }: MinuteInputProps) {
  const [draft, setDraft] = useState(formatMinute(value));
  useEffect(() => setDraft(formatMinute(value)), [value]);

  return (
    <>
      <label className="sr-only" htmlFor={id}>{label}</label>
      <input
        id={id}
        className="time-input"
        type="text"
        inputMode="numeric"
        pattern="(?:[01][0-9]|2[0-3]):[0-5][0-9]|24:00"
        maxLength={5}
        value={draft}
        aria-label={label}
        onChange={(event) => {
          setDraft(event.target.value);
          const minute = parseMinute(event.target.value, allowEndOfDay);
          if (minute !== null) onValidChange(minute);
        }}
        onBlur={() => {
          const minute = parseMinute(draft, allowEndOfDay);
          if (minute === null) setDraft(formatMinute(value));
        }}
      />
    </>
  );
}
