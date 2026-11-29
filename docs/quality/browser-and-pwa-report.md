# Prompt 16C Browser and PWA Report

**Date:** 2026-11-25  
**Disposition:** PASS for the tested production-preview browser/PWA flow. Real-device, install-prompt, and screen-reader acceptance remain unverified.

## 16C browser check

The production build was served from `http://127.0.0.1:4173/` and exercised with Playwright against controlled `/api/v1` responses. The full 35-check flow passed in both bundled Chromium `156.0.8078.4` and Chrome channel `158.0.8127.38`.

Verified in the browser:

- The app loads with provider-shaped locality, observation and forecast context.
- The service worker registers, activates, controls the page after reload, and caches the generated shell manifest: `/`, `/index.html`, `/favicon.svg`, `/manifest.webmanifest`, and the hashed CSS/JS assets.
- `/api` responses are absent from all caches.
- IndexedDB version 1 creates `householdProfiles` and `publicContext`; a confirmed profile saves, reloads, migrates from schema `0`, and rejects malformed and future-schema (`99`) records.
- Export contains the documented envelope and the structured profile only; raw onboarding text is absent.
- Offline reload serves the shell, shows the stale offline banner, labels cached observation and forecast as stale, preserves original source timestamps, disables plan generation, and does not serve `/api` from cache.
- Reconnection restores live context. Activating the worker removes a stale `vayu-shell-old` cache.
- Deletion requires explicit adult confirmation; cancelling preserves data; confirming empties the profile and public-context stores and restores guest state.

## 16C offline defect and fix

The initial 16C browser attempt failed to load parser subresources offline. Navigation returned `200` from the service worker, and a direct `cache.match` on the asset URL found it in cache, but the browser reported `net::ERR_FAILED` for the hashed module and stylesheet.

Root cause: the preview/static host adds `Vary: Origin` to responses. The install-time `cache.addAll` request has no `Origin` header, while the page's `crossorigin` module and stylesheet requests include `Origin`. `cache.match(request)` therefore failed the `Vary` check. `cache.match(request, { ignoreVary: true })` matches correctly. The fix is limited to the allowlisted public shell cache; `/api` remains outside service-worker interception. The frontend worker test now requires the cached shell asset to match with `ignoreVary: true`, so the defect is covered by the suite.

The failure was reproduced before the fix in bundled Chromium and Chrome under network-offline emulation, and in bundled Chromium with the preview server actually stopped. The post-fix 35/35 runs used Playwright network-offline emulation.

## 16C limitations

Not verified: install-prompt acceptance, real phone/tablet storage and quota behavior, Safari/Firefox, screen-reader output, and long-term cache eviction. The browser checks use controlled API fixtures, not live provider accuracy. No successful plan or numerical claim was asserted.

## 16B historical report

### Prompt 16B Browser and PWA Report

**Date:** 2026-11-25

## Browser check

The production Vite preview at `http://127.0.0.1:4173/` was opened in a separate ChatGPT in-app browser, not the interrupted Windows Chrome automation session. At the available 1270×718 viewport, the page rendered without an observed layout/runtime error. Accessibility-tree review confirmed semantic headings/navigation and labeled locality, timeline and adult-confirmation controls. The page showed online/last-air-update status, current modelled context, distinct hourly forecast, source/timestamps/resolution, and explicit AQI/GRAP unavailability. Plan generation remained gated; indoor estimates, coordinator and transport were explicitly unavailable.

The actual preview had a backend reachable in the local environment and displayed provider-backed context. This is not a separate live-provider verification or authoritative accuracy check.

## PWA and offline status

Source and controlled tests confirm a generated same-origin shell manifest, a service worker allowlist, navigation fallback, `/api` bypass, and no runtime API caching. The browser preview confirmed the online status and update timestamp. The earlier Windows Chrome automation found a missing cache-eligibility mapping and that fix now has a regression test for actual validated provider quality labels.

Not verified in a real browser/device during this audit: service-worker install/activation, offline reload, actual stale cached-air rendering, reconnect recovery, install prompt, IndexedDB persistence/deletion, or a phone-sized viewport. These must not be represented as device-verified.

## Disposition

Production-preview inspection: partial pass. PWA offline/device acceptance: not verified. The separate in-app-browser preview was closed after inspection. Do not restart the previously interrupted Windows Chrome session for this report.
