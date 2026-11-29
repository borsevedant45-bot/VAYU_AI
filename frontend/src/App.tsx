import { useCallback, useEffect, useRef, useState } from 'react';
import { AirQualityPanel, type RemoteState } from './components/air/AirQualityPanel';
import { Header } from './components/layout/Header';
import { DataNotice } from './components/layout/DataNotice';
import { PlanReview } from './components/planner/PlanReview';
import { RoutineEditor, createPresetActivities, type PersonaPreset } from './components/planner/RoutineEditor';
import { IndoorActionPanel } from './components/planner/IndoorActionPanel';
import { CapabilityStatus } from './components/planner/CapabilityStatus';
import { PrivacyControls } from './components/privacy/PrivacyControls';
import { OfflineStatus } from './components/layout/OfflineStatus';
import { ApiErrorResponse, api } from './services/api';
import { createDataExport, createLocalDataStore, type OfflineAirContext, type SavedHouseholdProfile } from './services/localData';
import type { IndoorActionLibraryItem, IndoorActionLibraryResponse, SessionActionReport } from './types/actions';
import type { ForecastContext, LocalityContext, ObservationContext, PlanResponse } from './types/golden_path';
import type { ActivityInterval, HouseholdProfile } from './types/timeline';

function todayInKolkata(): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(new Date());
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? '';
  return `${part('year')}-${part('month')}-${part('day')}`;
}

function remoteFailure(error: unknown): RemoteState<never> {
  if (error instanceof ApiErrorResponse && ['STALE_OBSERVATION', 'STALE_FORECAST'].includes(String(error.details))) {
    return { status: 'stale', message: error.message };
  }
  if (error instanceof ApiErrorResponse && [
    'NOT_CONFIGURED', 'STATION_NOT_FOUND', 'PROVIDER_UNAVAILABLE', 'OBSERVATION_UNAVAILABLE', 'FORECAST_UNAVAILABLE',
  ].includes(error.code)) {
    return { status: 'unavailable', message: error.message };
  }
  return { status: 'error', message: error instanceof Error ? error.message : 'The request could not be completed.' };
}

function cachedObservationState(snapshot: OfflineAirContext | null): RemoteState<ObservationContext> {
  return snapshot?.observation && snapshot.observation_cached_at
    ? { status: 'cached', data: snapshot.observation, cachedAt: snapshot.observation_cached_at }
    : { status: 'unavailable', message: 'No successfully cached air observation is available on this device.' };
}

function cachedForecastState(snapshot: OfflineAirContext | null): RemoteState<ForecastContext> {
  return snapshot?.forecast && snapshot.forecast_cached_at
    ? { status: 'cached', data: snapshot.forecast, cachedAt: snapshot.forecast_cached_at }
    : { status: 'unavailable', message: 'No successfully cached forecast is available on this device.' };
}

export function App() {
  const [localStore] = useState(() => createLocalDataStore());
  const [localities, setLocalities] = useState<LocalityContext[]>([]);
  const [localityState, setLocalityState] = useState<'loading' | 'available' | 'error'>('loading');
  const [localityError, setLocalityError] = useState<string | null>(null);
  const [selectedLocalityId, setSelectedLocalityId] = useState('');
  const [savedProfile, setSavedProfile] = useState<SavedHouseholdProfile | null>(null);
  const [profileDirty, setProfileDirty] = useState(false);
  const [storageBusy, setStorageBusy] = useState(false);
  const [privacyMessage, setPrivacyMessage] = useState<string | null>(null);
  const [storageWarning, setStorageWarning] = useState<string | null>(null);
  const [online, setOnline] = useState(() => typeof navigator === 'undefined' || navigator.onLine);
  const [offlineContext, setOfflineContext] = useState<OfflineAirContext | null>(null);
  const [observation, setObservation] = useState<RemoteState<ObservationContext>>({ status: 'loading' });
  const [forecast, setForecast] = useState<RemoteState<ForecastContext>>({ status: 'loading' });
  const [indoorActions, setIndoorActions] = useState<RemoteState<IndoorActionLibraryResponse>>({ status: 'loading' });
  const [actionReports, setActionReports] = useState<SessionActionReport[]>([]);
  const [preset, setPreset] = useState<PersonaPreset>('workday');
  const [activities, setActivities] = useState<ActivityInterval[]>(() => createPresetActivities('workday'));
  const [adultConfirmed, setAdultConfirmed] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [plan, setPlan] = useState<PlanResponse | null>(null);
  const [planProfile, setPlanProfile] = useState<HouseholdProfile | null>(null);
  const [planError, setPlanError] = useState<string | null>(null);
  const lastAirUpdate = offlineContext?.cached_at ?? null;
  const deletingLocalData = useRef(false);
  const localDataGeneration = useRef(0);

  useEffect(() => {
    let active = true;
    void Promise.all([localStore.getLocalities(), localStore.getConfirmedProfile()])
      .then(([cachedLocalities, storedProfile]) => {
        if (!active) return;
        if (cachedLocalities?.length) {
          setLocalities(cachedLocalities);
          setLocalityState('available');
          setSelectedLocalityId((current) => current || storedProfile?.profile.locality_id || cachedLocalities[0].locality_id);
        } else if (!online) {
          setLocalityError('No supported locality has been cached on this device. Reconnect to load locality context.');
          setLocalityState('error');
        }
        if (storedProfile) {
          setSavedProfile(storedProfile);
          setSelectedLocalityId(storedProfile.profile.locality_id);
          setActivities(storedProfile.profile.baseline_schedule.intervals);
          if (storedProfile.profile.persona_preset === 'workday' || storedProfile.profile.persona_preset === 'home'
            || storedProfile.profile.persona_preset === 'school-household') setPreset(storedProfile.profile.persona_preset);
          // Reloaded routines must be reviewed and confirmed again before planning.
          setAdultConfirmed(false);
        }
      })
      .catch(() => {
        if (active) {
          setStorageWarning('On-device storage is unavailable. You can still use VAYU for this session.');
          if (!online) {
            setLocalityError('No supported locality could be loaded offline. Reconnect and reload locality context.');
            setLocalityState('error');
          }
        }
      });
    return () => { active = false; };
  }, [localStore]);

  useEffect(() => {
    const onOnline = () => setOnline(true);
    const onOffline = () => setOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  useEffect(() => {
    if (!online) return;
    let active = true;
    const generation = localDataGeneration.current;
    api.getLocalities().then((items) => {
      if (!active) return;
      setLocalities(items);
      setSelectedLocalityId((current) => current || items[0]?.locality_id || '');
      setLocalityState('available');
      if (generation !== localDataGeneration.current || deletingLocalData.current) return;
      void localStore.saveLocalities(items).catch(() => {
        if (active) setStorageWarning('Public locality context could not be cached for offline use.');
      });
    }).catch((error: unknown) => {
      if (!active) return;
      setLocalityError(error instanceof Error ? error.message : 'Locality context could not be loaded.');
      setLocalityState((current) => current === 'available' ? current : 'error');
    });
    return () => { active = false; };
  }, [localStore, online]);

  useEffect(() => {
    const controller = new AbortController();
    api.getIndoorActionLibrary(controller.signal)
      .then((data) => setIndoorActions({ status: 'available', data }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setIndoorActions(error instanceof ApiErrorResponse && error.code === 'ACTION_LIBRARY_UNAVAILABLE'
          ? { status: 'unavailable', message: error.message }
          : { status: 'error', message: error instanceof Error ? error.message : 'Reviewed actions could not be loaded.' });
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selectedLocalityId) return;
    const controller = new AbortController();
    const generation = localDataGeneration.current;
    setObservation({ status: 'loading' });
    setForecast({ status: 'loading' });
    setOfflineContext(null);

    void localStore.getOfflineAirContext(selectedLocalityId).catch(() => {
      setStorageWarning('On-device air context could not be read. Live requests will still be attempted.');
      return null;
    }).then((snapshot) => {
      if (controller.signal.aborted) return;
      if (snapshot) {
        setOfflineContext(snapshot);
        setObservation(cachedObservationState(snapshot));
        setForecast(cachedForecastState(snapshot));
      }
      if (!online) {
        if (!snapshot) {
          setObservation(cachedObservationState(null));
          setForecast(cachedForecastState(null));
        }
        return;
      }

      api.getObservation(selectedLocalityId, controller.signal)
        .then(async (data) => {
          if (controller.signal.aborted) return;
          setObservation({ status: 'available', data });
          if (!deletingLocalData.current && generation === localDataGeneration.current) {
            await localStore.saveObservation(selectedLocalityId, data).catch(() => false);
            const updated = await localStore.getOfflineAirContext(selectedLocalityId).catch(() => null);
            if (updated && !controller.signal.aborted) setOfflineContext(updated);
          }
        })
        .catch((error: unknown) => {
          if (!controller.signal.aborted && !snapshot) setObservation(remoteFailure(error));
        });
      api.getForecast(selectedLocalityId, controller.signal)
        .then(async (data) => {
          if (controller.signal.aborted) return;
          setForecast({ status: 'available', data });
          if (!deletingLocalData.current && generation === localDataGeneration.current) {
            await localStore.saveForecast(selectedLocalityId, data).catch(() => false);
            const updated = await localStore.getOfflineAirContext(selectedLocalityId).catch(() => null);
            if (updated && !controller.signal.aborted) setOfflineContext(updated);
          }
        })
        .catch((error: unknown) => {
          if (!controller.signal.aborted && !snapshot) setForecast(remoteFailure(error));
        });
    });
    return () => controller.abort();
  }, [localStore, online, selectedLocalityId]);

  const currentProfile = useCallback((): HouseholdProfile | null => {
    const locality = localities.find((item) => item.locality_id === selectedLocalityId);
    if (!locality) return null;
    const previous = savedProfile?.profile;
    return {
      profile_id: 'guest-session',
      locality_id: locality.locality_id,
      station_id: locality.station.station_id,
      persona_preset: preset,
      baseline_schedule: {
        timeline_id: 'guest-baseline', date: todayInKolkata(), timezone: 'Asia/Kolkata', intervals: activities,
      },
      has_indoor_purifier: previous?.has_indoor_purifier ?? false,
      has_combustion_cooking: previous?.has_combustion_cooking ?? false,
      has_combustion_heating: previous?.has_combustion_heating ?? false,
      smoking_in_home: previous?.smoking_in_home ?? false,
      incense_or_coils_used: previous?.incense_or_coils_used ?? false,
    };
  }, [activities, localities, preset, savedProfile, selectedLocalityId]);

  const changePreset = useCallback((next: PersonaPreset) => {
    setPreset(next);
    setActivities(createPresetActivities(next));
    setAdultConfirmed(false);
    setProfileDirty(true);
    setPlan(null);
    setPlanError(null);
  }, []);

  const submitRoutine = useCallback(async () => {
    const profile = currentProfile();
    if (!profile || !adultConfirmed || !online) return;
    setSubmitting(true);
    setPlan(null);
    setPlanProfile(null);
    setPlanError(null);
    try {
      await api.validateProfile({ schema_version: '1.0', profile });
      const result = await api.generatePlan({
        schema_version: '1.0', profile, profile_confirmed_by_adult: true,
        move_options: [], household_budget_inr: 0, jurisdiction: 'IN-DL', entity: 'household',
      });
      setPlan(result);
      setPlanProfile(profile);
      document.getElementById('plan-and-impact')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (error: unknown) {
      setPlanError(error instanceof Error ? error.message : 'The plan request could not be completed.');
    } finally {
      setSubmitting(false);
    }
  }, [adultConfirmed, currentProfile, online]);

  const saveProfile = useCallback(async () => {
    const profile = currentProfile();
    if (!profile || !adultConfirmed) return;
    setStorageBusy(true);
    setPrivacyMessage(null);
    try {
      const savedAt = new Date().toISOString();
      await localStore.saveConfirmedProfile(profile, savedAt);
      setSavedProfile({ key: 'confirmed', schema_version: 1, adult_confirmed: true, saved_at: savedAt, profile });
      setProfileDirty(false);
      setPrivacyMessage('Confirmed routine saved on this device. It is not stored by the VAYU backend.');
    } catch {
      setPrivacyMessage('This browser could not save the routine. It remains available for this session.');
    } finally {
      setStorageBusy(false);
    }
  }, [adultConfirmed, currentProfile, localStore]);

  const clearCurrentRoutine = useCallback(() => {
    setPreset('workday');
    setActivities(createPresetActivities('workday'));
    setAdultConfirmed(false);
    setProfileDirty(false);
    setPlan(null);
    setPlanProfile(null);
    setPlanError(null);
  }, []);

  const clearSavedProfile = useCallback(async () => {
    setStorageBusy(true);
    setPrivacyMessage(null);
    try {
      await localStore.clearConfirmedProfile();
      if (await localStore.getConfirmedProfile()) throw new Error('Profile deletion could not be verified.');
      setSavedProfile(null);
      clearCurrentRoutine();
      setPrivacyMessage('Saved household profile removed from this device.');
    } catch {
      setPrivacyMessage('The saved profile could not be removed. Try again from this device.');
    } finally {
      setStorageBusy(false);
    }
  }, [clearCurrentRoutine, localStore]);

  const deleteAllLocalData = useCallback(async () => {
    setStorageBusy(true);
    setPrivacyMessage(null);
    deletingLocalData.current = true;
    localDataGeneration.current += 1;
    try {
      await localStore.clearAllLocalData();
      const [remainingProfile, remainingLocalities, remainingAir] = await Promise.all([
        localStore.getConfirmedProfile(), localStore.getLocalities(),
        selectedLocalityId ? localStore.getOfflineAirContext(selectedLocalityId) : Promise.resolve(null),
      ]);
      if (remainingProfile || remainingLocalities || remainingAir) throw new Error('Local deletion verification failed.');
      setSavedProfile(null);
      setOfflineContext(null);
      setActionReports([]);
      clearCurrentRoutine();
      setPrivacyMessage('Saved profile, cached locality and air context, and session action receipts were cleared.');
    } catch {
      setPrivacyMessage('Some device data could not be deleted. Please retry while this page stays open.');
    } finally {
      deletingLocalData.current = false;
      setStorageBusy(false);
    }
  }, [clearCurrentRoutine, localStore, selectedLocalityId]);

  const confirmClearSavedProfile = useCallback(() => {
    if (!window.confirm('I confirm I am an adult and want to clear the saved household profile from this device. Continue?')) return;
    void clearSavedProfile();
  }, [clearSavedProfile]);

  const confirmDeleteAllLocalData = useCallback(() => {
    if (!window.confirm('I confirm I am an adult and want to delete VAYU data saved on this device. This removes the profile, cached public context, and session action reports. Continue?')) return;
    void deleteAllLocalData();
  }, [deleteAllLocalData]);

  const downloadMyData = useCallback(() => {
    const profile = adultConfirmed ? currentProfile() : savedProfile?.profile ?? null;
    const json = createDataExport(profile, actionReports);
    const url = URL.createObjectURL(new Blob([json], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = `vayu-data-export-${todayInKolkata()}.json`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 0);
    setPrivacyMessage('Your structured profile and current session action receipts were downloaded.');
  }, [actionReports, adultConfirmed, currentProfile, savedProfile]);

  const reportAction = useCallback((action: IndoorActionLibraryItem) => {
    setActionReports((existing) => {
      if (existing.some((report) => report.action_id === action.action_id)) return existing;
      return [...existing, { action_id: action.action_id, completion_status: 'User-reported', reported_at: new Date().toISOString() }];
    });
  }, []);

  return (
    <div id="top" className="app-shell">
      <Header />
      <main className="page-container">
        <OfflineStatus online={online} lastAirUpdate={lastAirUpdate} />
        <section className="welcome-panel" aria-labelledby="welcome-heading">
          <div className="welcome-copy">
            <p className="eyebrow">A CLEARER DAY, ONE DECISION AT A TIME</p>
            <h1 id="welcome-heading">Plan around the air your day meets.</h1>
            <p>Review local context, confirm a typical routine, and see a careful assessment when the evidence supports one.</p>
          </div>
          <div className="welcome-facts" aria-label="Service approach">
            <span>Adult-managed</span><span>No login</span><span>Evidence-led</span>
          </div>
        </section>

        {localityState === 'loading' && <DataNotice kind="loading" title="Loading supported localities" />}
        {localityState === 'error' && <DataNotice kind="error" title="Locality service unavailable">{localityError}</DataNotice>}
        {localityState === 'available' && (
          <AirQualityPanel localities={localities} selectedLocalityId={selectedLocalityId}
            onLocalityChange={(localityId) => {
              setSelectedLocalityId(localityId);
              setAdultConfirmed(false);
              setProfileDirty(true);
              setPlan(null);
              setPlanProfile(null);
              setPlanError(null);
            }} observation={observation} forecast={forecast} />
        )}

        <RoutineEditor activities={activities} selectedPreset={preset} canRequest={Boolean(selectedLocalityId) && online} adultConfirmed={adultConfirmed}
          submitting={submitting} feedback={planError} onPresetChange={changePreset} onActivitiesChange={(next) => {
            setActivities(next); setAdultConfirmed(false); setProfileDirty(true); setPlan(null); setPlanError(null);
          }} onAdultConfirmedChange={setAdultConfirmed} onSubmit={submitRoutine} />
        <PlanReview plan={plan} profile={planProfile} loading={submitting} error={planError} />
        <IndoorActionPanel catalog={indoorActions} reports={actionReports} onReport={reportAction}
          onRemoveReport={(actionId) => setActionReports((existing) => existing.filter((report) => report.action_id !== actionId))}
          onClearReports={() => setActionReports([])} />
        {storageWarning && <DataNotice kind="unavailable" title="Device storage notice">{storageWarning}</DataNotice>}
        <PrivacyControls canSave={Boolean(currentProfile()) && adultConfirmed && !storageBusy}
          hasExportData={Boolean((adultConfirmed && currentProfile()) || savedProfile || actionReports.length)}
          hasSavedProfile={Boolean(savedProfile)} hasUnsavedChanges={profileDirty} actionReceiptCount={actionReports.length}
          savedAt={savedProfile?.saved_at ?? null} busy={storageBusy} message={privacyMessage}
          onSave={() => void saveProfile()} onDownload={downloadMyData}
          onClearProfile={confirmClearSavedProfile} onDeleteAll={confirmDeleteAllLocalData}
          onClearActionReceipts={() => { setActionReports([]); setPrivacyMessage('Temporary session action receipts cleared.'); }} />
        <CapabilityStatus />
      </main>
      <footer className="site-footer">
        <p>VAYU · Adult household decision support</p>
        <p>The backend does not retain household routines. You can choose to save a confirmed structured routine on this device.</p>
      </footer>
    </div>
  );
}
