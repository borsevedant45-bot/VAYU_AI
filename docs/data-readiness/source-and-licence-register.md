# Source and Licence Register — Prompt 11C

**Date:** 2026-11-26 (IST)  
**Scope:** Source availability, provenance, and reuse terms for the Delhi pilot  
**Registry reviewed:** `data/source_registry.json` version `1.0.1` (16 sources)  
**Status:** Source and licence sign-off **BLOCKED** by dead/expired URLs and unresolved data licences

## Source status summary

| Source ID | What it supports | URL status at review | Issue / replacement | Review status |
| --- | --- | --- | --- | --- |
| `src_cpcb_aqi_2015` | National AQI methodology | TLS failure (expired certificate) | Use the verified `airquality.cpcb.gov.in` method PDF where applicable; do not cite the dead TLS endpoint as accessible | **Source-checked but URL defect** |
| `src_cpcb_aqi_about` | AQI pollutant table and averaging periods | TLS failure (expired certificate) | Same CPCB certificate problem; capture an accessible official copy | **Source-checked but URL defect** |
| `src_cpcb_aqi_completeness` | 16-hour and three-pollutant completeness rules | TLS failure (expired certificate) | Working alternate: `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` (200, application/pdf) | **Source-checked; replacement captured** |
| `src_cpcb_standards_2009` | NAAQS PM2.5/PM10 limits | TLS failure (expired certificate) | No verified replacement captured in this pass | **Source-checked but URL defect** |
| `src_ncdc_advisory_2025` | NCDC 2025 health advisory | 200, PDF | None observed | **Source-checked** |
| `src_caqm_grap_2026` | Revised GRAP schedule and Citizens Charter | 200, but Angular SPA shell | Legal content is not directly accessible as a document; use official order PDFs and the order list for current status | **Source-checked but extraction risk** |
| `src_caqm_advisory18_2026` | CAQM Advisory No. 18 | 200, SPA HTML, not PDF | Correct official PDF: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/Advisories%20and%20Direction/Advisories/a68ffad1-874d-4e7d-a366-e3ec9f97be0e.pdf` | **Source-checked but wrong URL** |
| `src_delhi_gazette_2026` | Delhi winter measures | TLS failure (`unable to get local issuer certificate`) | DPCC homepage returns 200; the notification PDF URL needs a verified replacement | **Unverified in practice** |
| `src_who_aqg_2021` | WHO air-quality guideline values | DOI landing page registered | Not re-probed in this pass; WHO terms are CC BY-NC-SA 3.0 IGO | **Source-checked** |
| `src_goyal_khare_2010` | Classroom indoor PM modelling | DOI registered | School setting; `indoor_factor_eligible: false` | **Source-checked; not factor-eligible** |
| `src_massey_2012` | Agra residential indoor/outdoor PM | DOI registered | Agra, not Delhi; `indoor_factor_eligible: false` | **Source-checked; not factor-eligible** |
| `src_pant_delhi_2017` | Delhi commuter exposure | DOI registered | Not re-probed in this pass; commuter values need extraction/applicability review | **Source-checked** |
| `src_epa_ozone_cleaners_2020` | Ozone-generator safety | US EPA page registered | Not re-probed in this pass | **Source-checked** |
| `src_cdc_co_hazards_2022` | CO/combustion safety | 404 at registered URL | Current CDC page: `https://www.cdc.gov/carbon-monoxide/about/` | **Source-checked but dead URL** |
| `src_caqm_grap_order_2026_11_17` | Current GRAP order evidence | 200, application/pdf | None observed | **Source-checked** |
| `src_open_meteo_data_license` | Open-Meteo data licence | 200 | Free API service is non-commercial; commercial/self-hosted terms unresolved | **Source-checked; licence conditional** |

## Defect register

### Dead or inaccessible URLs

| Source | Observed problem | Required action |
| --- | --- | --- |
| `src_cpcb_aqi_2015` | CPCB TLS certificate expired | Replace with an accessible official copy or record the exact access failure and use a verified alternate |
| `src_cpcb_aqi_about` | CPCB TLS certificate expired | Same |
| `src_cpcb_aqi_completeness` | CPCB TLS certificate expired | Use `https://airquality.cpcb.gov.in/ccr_docs/How_AQI_Calculated.pdf` |
| `src_cpcb_standards_2009` | CPCB TLS certificate expired | Obtain a verified official copy |
| `src_delhi_gazette_2026` | DPCC certificate chain failure | Obtain an accessible official notification copy |
| `src_cdc_co_hazards_2022` | 404 | Replace with `https://www.cdc.gov/carbon-monoxide/about/` |
| `src_caqm_advisory18_2026` | URL returns SPA HTML, not the advisory | Replace with the correct official PDF |
| `src_caqm_grap_2026` | Landing page returns SPA shell | Use the official GRAP orders/schedule PDFs; keep the landing page only as a navigation reference |

### Current CAQM verification source

The official order list used for the 2026-11-26 verification is:

`https://caqm.nic.in/website/api/Home/Getlatestdocumentpolicy?category=10&subcategory=18`

It returned 94 records and the 2026-11-17 Stage III revocation order. It is an **undocumented website API**, not a versioned public data contract. It has no documented availability guarantee, schema version, rate limit or licence. Treat it as a read-only verification aid, not a stable production integration.

Official PDFs confirmed:

- 17.11.2026 revocation: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/GRAP/GRAP%20Orders/b91570de-8cc1-4735-8879-28f2bc1550f2.pdf`
- 02.11.2026 Stage II: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/GRAP/GRAP%20Orders/011a2816-839f-43e5-99df-e5a4019b6bb2.pdf`
- 30.10.2026 order: `https://caqm.nic.in/FileUploadDomain/WebsiteDocument/GRAP/GRAP%20Orders/22e7a559-e78f-49b0-b3f6-3f4e93cfa80f.pdf`

## Licence register

| Source family | Stated or observed terms | Reuse implication | Status |
| --- | --- | --- | --- |
| CPCB / Government of India publications | Public information / statutory documents; no uniform open-data licence captured | Cite and link; do not assume redistribution rights; capture the exact Government Open Data licence before API use | **CONDITIONAL** |
| data.gov.in CAAQMS resource | NDSAP / Government Open Data; exact licence text not captured | API use requires a key and explicit terms/attribution review | **BLOCKED** |
| NCDC / MoHFW advisory | Government public-health advisory | Cite the advisory; do not present it as a legal order | **CONDITIONAL** |
| CAQM orders and schedule | Official statutory orders/directives | Cite the order and date; do not treat a website label as an order; no dataset licence | **CONDITIONAL** |
| DPCC / Delhi Gazette | Official gazette/notification | Cite; verify the document; do not assume open redistribution | **CONDITIONAL** |
| WHO guidelines | `CC BY-NC-SA 3.0 IGO` | Attribution, non-commercial, share-alike; do not imply WHO endorsement | **CONDITIONAL** |
| Peer-reviewed journal articles | Publisher copyright; some open-access exceptions | Cite facts and quotations within fair-use/publisher terms; do not redistribute PDFs | **CONDITIONAL** |
| US EPA ozone page | US federal public-domain guidance, subject to third-party exceptions | Cite; verify third-party content | **CONDITIONAL** |
| CDC CO page | US federal public-health guidance, subject to third-party exceptions | Cite; verify third-party content | **CONDITIONAL** |
| Open-Meteo data | `CC BY 4.0`; attribution, licence link, notice of modifications | Attribute Open-Meteo and any required model source; free API is non-commercial; commercial/self-hosted terms unresolved | **CONDITIONAL** |
| OpenAQ | Per-source/per-station licences; attribution; API key | Do not assume a single licence; capture station metadata and terms | **BLOCKED** |
| IITM EWS | Public label; no dataset licence captured | Do not use the label as a GRAP source; no reuse decision | **UNREGISTERED** |

## Open-Meteo licence detail

The licence page states that API data are offered under **CC BY 4.0** and that attribution, a link to the licence, and notice of modifications are required. The free API service is separately restricted to **non-commercial use**.

Unresolved:

- commercial or self-hosted use terms;
- the required attribution for the underlying CAMS/Copernicus model data;
- whether the API’s interpolated hourly values carry additional terms;
- whether cached values may be redistributed;
- the exact attribution string and placement in the UI.

Do not describe Open-Meteo as “open data with no conditions.” Do not use it commercially without a written licence decision.

## Access and security notes

- Source checks are read-only and bounded.
- No credentials, API keys or household data were placed in URLs, logs or artifacts.
- The CAQM website API is undocumented and unversioned; do not build a production dependency on it without a fallback and revalidation.
- A 200 response is not proof of content correctness. Several CAQM/DPCC pages return the application shell with HTTP 200.
- TLS verification must remain enabled in production. The probe scripts that disabled verification are diagnostic only and must not be reused as evidence or production clients.
- Do not copy source PDFs into the repository unless the licence clearly permits redistribution.

## Required registry corrections

Do not silently overwrite the registry without a review. Proposed corrections:

1. Replace `src_cdc_co_hazards_2022` with `https://www.cdc.gov/carbon-monoxide/about/`.
2. Replace `src_caqm_advisory18_2026` with the verified official PDF.
3. Replace the CPCB completeness URL with the working `airquality.cpcb.gov.in` copy where it covers the same rule.
4. Record the CPCB/DPCC TLS failures and the exact retrieval date.
5. Mark `src_caqm_grap_2026` as an SPA/navigation source, not a stable document URL.
6. Add the official CAQM order PDFs to the source register if they are used for legal claims.
7. Keep `src_massey_2012` and `src_goyal_khare_2010` as `indoor_factor_eligible: false`.
8. Add any future indoor study only after full bibliographic, methodology and applicability review.
9. Record the Open-Meteo licence version/retrieval date and the unresolved commercial-use decision.
10. Do not add the CAQM API as a production source until its availability, schema and terms are reviewed.

## Decision

**Source and licence readiness: BLOCKED.** The project can cite the verified official method/advisory/order documents it has captured, but it cannot claim a clean source register while multiple official URLs fail TLS, a CDC URL is dead, the CAQM advisory URL is wrong, the CAQM schedule is an SPA, and the data/OpenAQ licences remain unresolved.

No source in this register authorizes a validated household exposure claim. Source availability is a necessary but insufficient condition; scientific applicability and provenance remain separate gates.
