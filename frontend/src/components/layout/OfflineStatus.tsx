import { useEffect, useState } from 'react';

interface InstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: 'accepted' | 'dismissed'; platform: string }>;
}

interface OfflineStatusProps {
  online: boolean;
  lastAirUpdate: string | null;
}

function formatTimestamp(value: string): string {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'time unavailable'
    : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(date);
}

export function OfflineStatus({ online, lastAirUpdate }: OfflineStatusProps) {
  const [installPrompt, setInstallPrompt] = useState<InstallPromptEvent | null>(null);
  const [installMessage, setInstallMessage] = useState<string | null>(null);

  useEffect(() => {
    const onInstallPrompt = (event: Event) => {
      event.preventDefault();
      setInstallPrompt(event as InstallPromptEvent);
    };
    window.addEventListener('beforeinstallprompt', onInstallPrompt);
    return () => window.removeEventListener('beforeinstallprompt', onInstallPrompt);
  }, []);

  async function installApp() {
    if (!installPrompt) return;
    await installPrompt.prompt();
    const choice = await installPrompt.userChoice;
    setInstallMessage(choice.outcome === 'accepted' ? 'VAYU was added to this device.' : 'Installation was cancelled.');
    setInstallPrompt(null);
  }

  return (
    <div className={`connection-status ${online ? 'connection-online' : 'connection-offline'}`}>
      <div role="status" aria-live="polite">
        {online
          ? <p><strong>Online.</strong> {lastAirUpdate ? `Air context last updated ${formatTimestamp(lastAirUpdate)}.` : 'No cached air update is available yet.'}</p>
          : <p><strong>Offline.</strong> Any air context shown below is saved information and is labelled stale. {lastAirUpdate ? `Last cached ${formatTimestamp(lastAirUpdate)}.` : 'No saved air context is available.'}</p>}
        {installMessage && <p>{installMessage}</p>}
      </div>
      {installPrompt && <button className="button button-quiet button-small" type="button" onClick={() => void installApp()}>Install VAYU</button>}
    </div>
  );
}
