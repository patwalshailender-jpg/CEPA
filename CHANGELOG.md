# Change log

## 15 December 2026 (round 6: chat, compatibility, labels and look)
- Chat assistant: answers basic conversation (hello, how are you, who are you, help, ok) in English, Hindi and Arabic, then offers three starting questions. Real questions still go to the prepared answers (`assistant_data.smalltalk`).
- A tab label can no longer show a raw key such as `tab_lib`: the Library tab always reads CEPA Library (`i18n.t` fallback).
- `st.link_button(key=...)` no longer fails on older Streamlit versions (`_link_btn` in `app.py`), which had blanked the Library, Compare and barrier-report sections.
- Add `?debug=1` to the address to see the real error under any "could not be loaded" note.
- Look and feel: shorter hero so the tabs show sooner, calmer chat bubbles, softer card and tab edges (`theme.py`).

## 15 December 2026 (round 5: feedback consolidated and fixed)
- Chat box (Noor, David, Sameer): the text box and Send button now sit directly under the messages, so they are visible on a phone without scrolling.
- Guides moved out of the working tabs into a new CEPA Library tab. Every explanation in every guide now has its own heading (`Heading:: text` in `data/guide_reviews.csv`, shown by `extras.split_heading` and `guide_card`). The old "Not covered" label is now "Beyond this guide: where to find it", each with a named official place.
- All 21 guides are now "Reviewed". New points read on official pages: GCC trade-remedy measures on Indian goods (G9); CDSCO fees under Drugs Rules 24 and 24A and the Oman Ministry of Health product fee page (G11); reverse charge in cash, credit under s.16/17 and exempt services under Notification 9/2017 (T4); Oman e-invoicing penalties and certificate rules (T6); FDI prohibited list and State stamp duty (B2); treaty Articles 11 to 15 and Oman Income Tax Law Arts 125 to 128 (B8); GI list date (B13); GI fees from G.S.R. 812(E) of 3 Nov 2025 (B17); e-visa for Omani nationals and Oman work visa (S5). Limits that remain (OTP sign-in pages, unreadable official text) are named in each guide.
- T4, T6 and T8 redesigned as boxes and flow lanes (`flowui.py`): five-condition decision panel for export of services, KPI tiles, numbered boxes, India and Oman lanes.
- Commercial invoice generator (`invoicing.py`, `invoiceui.py`): India Rule 46 export invoice (LUT or IGST, endorsements, GSTIN check, INV-01 e-invoice JSON checks), Oman VAT tax invoice (Art 144 checks, PINT OM data pack), session register with JSON save and load, and return feeds: India GSTR-1 (6A, 12, 13) and GSTR-3B 3.1(b); Oman VAT return boxes and due date; buyer-side feed. Invoices are held only in the session.
- Instant checkbox response (fragments) and error-proofing for every card.
- Look and feel: one-row swipeable tabs and one-row 4-step strip on phones, hover lift on cards, focus rings, rounded inputs and buttons, reduced-motion support; savings tile gets a hint when empty.
- Tests: 296 pass (16 invoicing, 5 heading tests added).

## 15 December 2026 (round 4: the six open items)
- T4: import of services now read to IGST ss.2(11), 5, 7(4) and Notification 10/2017-Integrated Tax (Rate) serial 1; row renamed "Who pays the IGST (import of services)". Remaining unread parts are named.
- T6: Oman e-invoicing schedule reconciled to Decision 189/2026 (Gazette 1660, 9 Aug 2026), Article 143 (15 days), Article 143 bis 2 and the current FAQ; the older page and the one-line conflict in the 31 Aug FAQ PDF are explained in the app.
- B6: Circular 43/2026 re-read from the CBIC PDF and the Mundra Customs notice; general paragraphs separated from India-UK paragraphs. 5 new official links (108 in total).
- Hindi: terms aligned to official wording (CEPA = सीईपीए, invoice = बीजक, certificate of origin = मूल प्रमाण पत्र, reverse charge = प्रतिलोम प्रभार). New `glossary_data.py` with the source link for every term, shown in the Sources and help tab; "Official terms" sheet in the reviewer workbook; tests on term use; `docs/REVIEWER_REQUEST.txt`.
- G11, T8, B2, B8, B13, B15, B16, B17: eight former guide-card-only features built as tools (`hubtools.py`, `hubui.py`). New data: `india_gi.csv` (724 GIs, IP India list of 7 Jan 2026) and `oman_closed_activities.csv` (123 activities, checked against the Arabic decisions). 26 new official links (134 in total).
- Feature registry: 53 live, 14 partial, 0 guide cards only. Statuses state each gap (Oman GI regulations, fee conflict, valuation text in force).
- How-to PDF rebuilt with screenshots of every new screen (36 pages). `tests/test_hubtools.py` added. Tests: 269 pass.
- Errors: no card can show a traceback any more. Each hub card, each tab block and the big sections are wrapped so a failure shows a short note and the rest of the app keeps working. The GI list and the closed-activity list also have a built-in copy (`embedded_data.py`) used if the CSV files were not uploaded. Tested with the CSVs removed (tools work) and with `hubui.py` and `hubtools.py` removed (short notes, no errors).

## 15 December 2026 (round 3: no "not covered" left without a solution)
- B10: Oman complaint channels added to every barrier guide (Ministry of Commerce, Industry and Investment Promotion: +968 80000070, info@tejarah.gov.om; Tajawob platform). `BARRIER_NOTE` rewritten.
- T4: India GST place of supply, zero-rating and export route (IGST Act ss.2, 10 to 13, 16; CGST rule 96A; LUT; Circular 203/15/2023-GST) with the Oman VAT side, both directions, goods and services.
- T6: Oman e-invoicing start date calculator (Decision 189/2026; OMR 5 million threshold) and India Rs 5 crore check.
- B12: B-READY coverage row; Doing Business 2020 kept as the last comparable rank.
- B6: CBIC Circular 43/2026-Customs note (India-UK Form-I points are not applied to Oman).
- P8 draft purchase order and P9 LC application details with UCP 600 date and cover checks (English only; text and Word).
- Feature registry: P8 and P9 added (67 in total); T4, T6 updated; stale "Shell" labels replaced by honest guide-card labels.
- Translation review sheet and tests; python-docx added to requirements.
- Petroleum levy re-checked: Notifications 59 and 60/2026 (from 1 Dec 2026) are the latest; next revision due about 16 Dec.
- Tests: 252 pass (83 before).

## 15 December 2026 (feedback round 2)
- New look (`theme.py`): powder-blue background, flags of India and Oman (inline SVG), beam-balance logo, tricolour INDIA and Oman-colour OMAN in the header and banner (English, Hindi, Arabic), tag line, tab icons.
- Assistant chat (`assistant_data.py`, `render_noor` in `app.py`): David, समीर, نور by language; 30 prepared questions with answers in 3 languages; "Take me there" opens the right tab; closing line "Thank you for reaching out. Have a good day!"; optional AI only picks a prepared question.
- Guide cards never blank (`extras.guide_content`); item-specific note; official links as fallback. `embedded_data.py` holds a built-in copy of guides, reviews and both services schedules.
- Browse and select: goods top 100 and services grid in both directions; honest note that there is no official top-100 services list.
- CEPA Passport action pack (P1, P5, P6): ticks, readiness, key dates, next action, Excel download.
- Business hub: B7 removed; B10 barrier dropdown (11 choices); B12 five-country comparison (Oman, UAE, Saudi Arabia, India, China).
- Sources and help: legend as tables with in-app buttons, 65-feature finder, glossary (24 terms), sources register with counts computed by code, limits and guardrails; Data health moved to Admin.
- How-to guide PDF with screenshots (`docs/`), generator `tools/make_howto.py`.
- Tests: 83 pass (new `tests/test_extras.py`).

## Up to 14 December 2026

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
