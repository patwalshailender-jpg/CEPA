# Change log (everything done up to 14 December 2026)

## Product
- Rebuilt interface: navy and teal design system, hero, pill tabs, KPI tiles, status chips, designed empty and error states, phone layout.
- Three languages (English, Hindi, Arabic with right-to-left) with a button on the top bar; glossary keeps English legal terms beside translations.
- Hidden Admin tab: not shown to visitors; needs the secret `ADMIN_PASSWORD` and `?admin=1`.
- One pick list for goods and services; basket of up to 5 items; Compare tab for up to 5 items; every tab follows the chosen items.
- Both directions end to end (India to Oman, Oman to India), including services.

## Data
- 200 goods lines (100 each way). All 100 export lines read in full against the Oman Customs Tariff 2026 (10 partly-read lines completed).
- Services: Oman Annex 8B read in full (75 sectors, modes 1 and 2 filled); India Annex 8A read in full (80 sectors) in a separate file and wired for Oman to India. Foreign ownership check understands "No limit", "Unbound" and Omani-only text.
- 21 guide cards reviewed from official pages: `guide_reviews.csv` (8 reviewed, 13 partly, each with what was not covered).
- Feature registry corrected: services features S1 to S5 are live (40 live, 9 partial, 16 shells).

## Fixes
- Literal "None" in the services schedules was being read as missing; loader now keeps it.
- Service picker keyed per direction; selection bar shows "Foreign ownership in {country}".

## Tests
- 28 tests pass (data checks, calculations, origin test, AI number guard, app smoke tests, services in both directions, guide reviews).

## Not built yet (feedback batch, waiting for the rest of the feedback)
1. CEPA Passport checklist made specific to the selected HS code or service, with ticks remembered and a download.
2. P8 Draft Purchase Order and P9 Draft LC Application (English only, Word and PDF, watermarked DRAFT).
3. Show guide cards only when they have reviewed text; list the rest as plain official links.
