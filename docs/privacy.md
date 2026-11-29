# VAYU Privacy Notes

**Reviewed:** 2026-11-25  
**Scope:** Current guest web application and its local persistence/API boundary.

## Data handling

- No login or cloud household-profile persistence is implemented.
- Before adult confirmation, the editable routine remains in frontend memory. On confirmation, the structured profile is sent to the VAYU backend for validation/planning. Backend orchestration does not persist the profile.
- An adult may explicitly save the confirmed structured profile to IndexedDB on the current browser. Raw natural-language routine descriptions are not collected by the current UI and are not stored.
- The profile schema allowlists locality/station IDs, schedule/activity fields, persona preset and household action-condition booleans. It does not include names, contact details, exact address, GPS trail or child identity.
- Saved records are versioned, validated on read, migrated only from the supported legacy envelope, and discarded if malformed or from a future schema.
- Public locality context and eligible live non-fixture air context may be stored in a separate IndexedDB store. Air values preserve source/provenance timestamps and are presented as stale offline. Plans, abstentions, numerical claims, API responses, and receipts are not persisted/cached as successful results.
- Action completion notes are browser-session-only and explicitly `User-reported`; they are not evidence of pollution or health outcomes.
- Export contains the allowlisted structured profile and applicable session receipts. Clear-profile and delete-all remove the corresponding IndexedDB records; delete-all also clears in-memory session receipts.

## Limits and user controls

IndexedDB is not encrypted by VAYU. Same-origin script execution and other people with access to the unlocked browser profile may read the stored profile. Browser eviction is possible. Record deletion is not forensic erasure from storage media or backups managed by the browser/OS. The service worker stores only an allowlisted same-origin application shell, bypasses `/api`, and does not runtime-cache arbitrary API data.

The guest flow remains available if browser storage fails; it can continue in memory. The user can choose not to save. Do not put personal profile fields into URLs, logs, analytics or shareable air cards. Air-card sharing contains only coarse locality and eligible public air-source information and requires adult confirmation plus explicit action.

## Verification status

Controlled tests cover structured persistence/reload, migration and corrupt-record rejection, export, record deletion, stale cache labels, service-worker API bypass and shell fallback. Real-browser IndexedDB/offline/reconnection behavior has not been fully verified. See [`docs/quality/browser-and-pwa-report.md`](quality/browser-and-pwa-report.md) and [`docs/quality/security-assessment.md`](quality/security-assessment.md).
