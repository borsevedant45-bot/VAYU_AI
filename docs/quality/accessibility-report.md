# Prompt 16C Accessibility Report

**Date:** 2026-11-25  
**Disposition:** PASS for the automated and keyboard checks performed. No WCAG conformance claim; screen-reader and full zoom/reflow testing remain outstanding.

## 16C automated checks

`axe-core 4.11.0` was run against the production preview with WCAG 2.0/2.1 A and AA tags at desktop `1440x900` and mobile `390x844`.

- **No violations** were reported at either viewport.
- Two **incomplete** color-contrast groups remain because axe could not resolve gradient, translucent, or scroll-container backgrounds. The flagged welcome-panel and routine-table color pairs were manually checked against their declared backgrounds: section eyebrow `#4c7288` on `#f4f8f7` = **4.82:1**; welcome eyebrow `#d8efeb` on the worst-case gradient stop `#356f77` = **4.73:1**; welcome body text `#e0efed` = **4.81:1**; white welcome heading = **5.69:1**; table header `#52696b` on white = **5.85:1**.
- The welcome gradient endpoint was darkened from `#7096a5` to `#356f77`, the welcome eyebrow was brightened from `#c4e1dd` to `#d8efeb`, and the section eyebrow token was darkened from `#547b91` to `#4c7288`.

## 16C keyboard and focus

Keyboard-only traversal reached 38 unique interactive stops across 45 Tab presses. Every stop reported `:focus-visible`, a non-zero outline, and no focus stop landed on a non-interactive body element. The existing `:focus-visible { outline: 3px solid #3c91a0; outline-offset: 3px; }` rule is visible on links, buttons, inputs, selects, summaries, and checkboxes.

## 16C Hindi, motion, and reflow

- `act_in_001` was opened from the actual reviewed Action Library. Its `<p lang="hi">` contained the exact Hindi string, had non-zero rendered width/height, and contained no Unicode replacement character. The computed family is the system UI stack with browser fallback.
- With `prefers-reduced-motion: reduce`, the probe's animation and transition durations were `0.01ms` and `scroll-behavior` was `auto`.
- Desktop had no horizontal overflow. The mobile page had `scrollWidth: 654` against `innerWidth: 390` before the fix; the cause was the absolutely positioned `.sr-only` header label escaping the routine table's scroll container. Adding `position: relative` to `.table-scroll` contained it, and the mobile page now reports `scrollWidth: 390` against `innerWidth: 390`.

## 16C not verified

No manual screen-reader session, 200% zoom/reflow audit, forced-colors/high-contrast check, or real-device touch review was run. Automated axe results are not a WCAG 2.1 AA conformance certification. The Hindi text relies on platform fallback fonts rather than a bundled Devanagari font.

## 16B historical report

### Prompt 16B Accessibility Report

**Date:** 2026-11-25  
**Disposition:** Partial manual/source review; no WCAG conformance claim.

## Verified

- Desktop production preview accessibility tree exposes a named main navigation, hierarchical section headings, native form controls, activity table, and meaningful labels for locality, times, adult confirmation, sharing and data controls.
- Status information uses text labels such as Online, Modelled, Forecast, unavailable and unverified; meaning is not represented by color alone.
- UI uses semantic React text output for API strings, avoiding unsafe HTML rendering.
- Existing CSS declares reduced-motion handling; responsive styles are present in source and the production preview was visually inspected at desktop size.

## Not verified

No automated axe/WCAG scan, full keyboard-only traversal, visible focus audit, screen-reader test, contrast ratio measurement, zoom/reflow audit, or phone viewport check was run. The browser interruption in the earlier Windows Chrome session remains a limitation and was not retried. Do not claim WCAG 2.1 AA conformance.

## Next check

Use a stable supported browser profile to run keyboard/focus and screen-reader checks, test at narrow and zoomed viewports, measure text/control contrast, and record any failures before release.
