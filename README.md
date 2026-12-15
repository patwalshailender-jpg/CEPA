# CEPA Finder (India-Oman CEPA Simplifier)

Two-way tool for traders and service firms: what the India-Oman CEPA saves, whether a product qualifies, what to file. Built for the ICAI Muscat Chapter AI Hackathon. Facts date from **14 to 15 December 2026**. Demonstration only, not legal, tax or customs advice.

## What is in the app

| Tab | What it does |
| --- | --- |
| Overview | Concept, steps, how to use |
| Product or service | Pick up to 5 items (goods and services mixed). Goods: duty before and under CEPA, phasing, quota text, origin rule, savings, invoice lines. Services: market access, foreign ownership limit, staff mobility, from the host country's schedule |
| Compare | Side by side view of up to 5 items |
| Check eligibility | Origin test (wholly obtained, change of classification, value addition, de minimis, direct transport); services check |
| CEPA Passport | Checklists, draft certificate details, validity tracker, one-page report |
| Tax and invoicing | Import duties and taxes, landed cost, export levy, invoice generator, guides |
| Business hub | Guides and tools (treaty, RBI, GI, start-up, advance rulings) |
| Sources and help | Sources, FAQ, glossary |
| Admin (hidden) | Rate upload with validation. Needs `ADMIN_PASSWORD` and the address ending `?admin=1` |

Languages: English, Hindi, Arabic (right to left). Direction: India to Oman and Oman to India. Currency: USD, OMR, INR.

## New on 15 Dec 2026

`hubtools.py` and `hubui.py` (G11 pharma approval, T8 EPCG calculator, B2 closed-activity checker, B8 customs valuation alerts, B13 to B17 GI directory, checker and guides; data in `data/india_gi.csv` and `data/oman_closed_activities.csv`; `tests/test_hubtools.py`), `compliance.py` (place of supply, Oman e-invoicing dates, B-READY status, CBIC circular note, draft PO, LC application checks), `tests/test_compliance.py`, `tests/test_translation.py`, `tests/test_data_integrity.py`, `tests/test_app_new.py`, `tools/make_translation_review.py`.

## Data (all in `data/`)

| File | Rows | Source |
| --- | --- | --- |
| `exports.csv` | 100 India-to-Oman lines, all read in full against the Oman Customs Tariff 2026 | Oman tariff IND column, trade data FY 2025-26 |
| `imports.csv` | 100 Oman-to-India lines | Annex 2A, Notification 20/2026-Customs |
| `services.csv` | 75 sectors of Oman's services schedule (Annex 8B), read in full | CEPA Annex 8B |
| `services_india.csv` | 80 sectors of India's services schedule (Annex 8A), read in full | CEPA Annex 8A |
| `petroleum_levy.csv` | India export levy on petrol, diesel, ATF | Notifications 59/2026 and 60/2026 |
| `guides.csv` | 134 official links behind 21 guide cards | Official sites |
| `guide_reviews.csv` | Reviewed summaries for those 21 guides (8 reviewed, 13 partly), read 14 and 15 Dec 2026 (T4, T6 and B6 updated on 15 Dec) | Pages named in the file |
| `india_gi.csv` | 724 geographical indications (684 Indian, 40 foreign registered in India) | IP India list dated 7 Jan 2026 |
| `oman_closed_activities.csv` | 123 activities closed to foreign investors in Oman (Arabic text, code, English gloss) | Ministerial Decisions 209/2020, 364/2023, 435/2024 (checked against the Arabic text on Qanoon.om) |
| `feature_registry.csv` | The 65 locked features plus P8 and P9 (added on request): 53 live, 14 partial, 0 guide cards only | n/a |

Rules the code enforces: the AI never sets a number; every result shows source and date; E and X letters never show a CEPA benefit; user-entered values (India base duty, INR rate, freight, IGST, Oman VAT and excise) are labelled; rejected sources never feed the tool.

## Run it

```
pip install -r requirements.txt
pytest -q          # 269 tests (python-docx is needed for the Word downloads)
streamlit run app.py
```

Optional secrets (Streamlit Cloud: App settings, Secrets):

```
GEMINI_API_KEY = "..."      # optional AI help; the app works without it
ADMIN_PASSWORD = "..."      # you choose it; needed for the hidden Admin tab
# optional: NVIDIA_API_KEY, AI_PROVIDER
```

Never commit keys. `.streamlit/secrets.toml` is in `.gitignore`.

## What is new on 15 December 2026

- Look and feel: light powder-blue page, India and Oman flags, beam-balance logo, big tricolour INDIA and Oman-colour OMAN, tag line, tab icons (`theme.py`; delete one line in `app.py` to revert).
- Assistant chat (David in English, समीर in Hindi, نور in Arabic): 30 prepared questions in 3 languages, each with a button that opens the right tab (`assistant_data.py`).
- Guide cards are never blank: reviewed text, an item-specific note, and official links (`extras.py`). A built-in copy of the data (`embedded_data.py`) is used if a CSV is missing.
- Browse and select: top-100 goods list and a services grid (all scheduled sectors) in both directions.
- CEPA Passport: tick steps, see readiness, key dates, next action, Excel action pack (goods and services, both directions).
- Business hub: B7 Insights removed; B10 barrier dropdown with steps and links; B12 compares Oman, UAE, Saudi Arabia, India and China on public facts plus your own judgment scores.
- Help: legends with in-app links, 67-feature finder, glossary, sources register (counted by code), limits and guardrails. Data health moved to Admin.
- `docs/CEPA_Finder_How_to_use.pdf`: steps and screenshots for every feature (rebuild with `python tools/make_howto.py`).

## Known limits

- Sample only: top 100 goods items each way (FY 2025-26). There is no official top-100 services list; all scheduled sectors are shown.
- India's base MFN duty, INR per USD, surcharge, IGST, Oman excise and VAT are user-entered.
- Phasing steps for B and C lines are indicative; confirm in the CEPA annex.
- Petroleum export levy changes about every fortnight: re-read before relying on it.
- Arabic and Hindi text needs review by native speakers.
- B10 Oman side: two official general channels are listed (Ministry of Commerce, Industry and Investment Promotion; Tajawob). No office that handles India-Oman CEPA barriers only was found.
- T4: India place-of-supply, zero-rating and export route are built from the CBIC tax portal (IGST Act sections 2, 10 to 13, 16; rule 96A). Import of services is read to IGST sections 2(11), 5 and 7(4) and Notification 10/2017-Integrated Tax (Rate) serial 1 (recipient pays IGST under reverse charge). Exemption notifications for imported services and input tax credit on that IGST were not read.
- T6: Oman e-invoicing dates follow Tax Authority Decision 189/2026 (published in the Official Gazette on 9 Aug 2026): 1 April 2027 above OMR 5 million of annual supplies, otherwise 1 October 2027. The current Tax Authority FAQ (updated 24 Nov 2026) gives the same dates. An older introduction page and one sentence in the 31 Aug 2026 FAQ PDF show other schedules; the app explains why the Decision governs. No Oman e-invoicing penalty schedule was found.
- B12: Doing Business 2020 ranks stay as the last comparable figure. B-READY has no published score for the five countries yet; the app shows which edition covers each.
- B6: CBIC Circular 43/2026-Customs was read from the CBIC PDF (scanned, text layer checked) and the Mundra Customs public notice of 29 Sep 2026. Paras 2.1.1, 2.1.4 and 2.1.5 are specific to India-UK CETA; the circular does not mention India-Oman CEPA.
- P8 Draft purchase order and P9 LC application details are built (English only, text and Word). They are drafts; the bank's form and a lawyer decide.
- Hindi and Arabic: first drafts until a native speaker confirms them. Key terms are fixed to wording found on Indian and Omani government pages (`glossary_data.py`, shown in the Sources and help tab and in the sheet "Official terms" of `docs/Translation_review_sheet.xlsx`); tests stop discouraged terms (for example the everyday Hindi word for invoice) from coming back. Tests check structure, script, placeholders and glossary use, not wording. `docs/REVIEWER_REQUEST.txt` is a draft message for reviewers; nothing is sent by the tool.
- The eight former guide-card-only features now have tools: G11 (pharma and device approval steps), T8 (EPCG obligation on a user-entered duty figure; Oman zone benefits from Royal Decree 38/2025), B2 (Oman closed-activity checker; India SPICe+ steps), B8 (customs valuation alerts; transfer pricing and treaty notes), B13 (GI directory), B15 (GI tag checker), B16 and B17 (GI export and registration guides). Their limits are stated in each card: the GI list is dated 7 Jan 2026; no Oman GI register or GI Regulations were found; the India GI fee differs between two official sources (Rs 5,000 and Rs 1,000); the Oman product registration fee has no currency on the page; the Oman customs valuation text in force was not read (a 2015 draft filed with the WTO is cited); Oman transfer pricing methods were not found; Qanoon.om is not an official source (the Official Gazette is). The new tools' labels appear in English in the Hindi and Arabic views. Invoice OCR is not built.
- IGST section 5, the Oman e-invoicing schedule and Circular 43/2026 were read from official pages (see the T4, T6 and B6 lines above); the older Oman FAQ page that shows a different date is flagged in the app.
- The how-to PDF (`docs/CEPA_Finder_How_to_use.pdf`, 36 pages) has screenshots of every new screen.

See `CHANGELOG.md` for everything done so far.
