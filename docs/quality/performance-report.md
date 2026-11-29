# Prompt 16B Performance Report

**Date:** 2026-11-25

## Production build assets

`cd frontend; npm run build` passed. Vite reported:

| Asset | Raw size | Gzip size |
| --- | ---: | ---: |
| JavaScript entry bundle | 215.98 kB | 66.12 kB |
| CSS | 15.94 kB | 4.49 kB |
| HTML | 0.67 kB | 0.38 kB |
| Precache manifest | 0.15 kB | 0.13 kB |

The manifest, worker, favicon and hashed assets are generated/allowlisted by the existing build. No new dependencies were added during this audit.

## Limits

No Lighthouse/Web Vitals run, cold/warm network timing, low-bandwidth simulation, CPU profile, or memory measurement was performed. Bundle size alone does not establish page speed or offline reliability. The shell is lightweight in transfer size, but browser/device performance remains unverified.
