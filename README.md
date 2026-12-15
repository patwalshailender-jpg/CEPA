# CEPA Finder (India-Oman CEPA Simplifier)

Two-way tool for traders and service firms: what the India-Oman CEPA saves, whether a product qualifies, what to file. Built for the ICAI Muscat Chapter AI Hackathon. Facts date from **14 December 2026**. Demonstration only, not legal, tax or customs advice.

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

## Data (all in `data/`)

| File | Rows | Source |
| --- | --- | --- |
| `exports.csv` | 100 India-to-Oman lines, all read in full against the Oman Customs Tariff 2026 | Oman tariff IND column, trade data FY 2025-26 |
| `imports.csv` | 100 Oman-to-India lines | Annex 2A, Notification 20/2026-Customs |
| `services.csv` | 75 sectors of Oman's services schedule (Annex 8B), read in full | CEPA Annex 8B |
| `services_india.csv` | 80 sectors of India's services schedule (Annex 8A), read in full | CEPA Annex 8A |
| `petroleum_levy.csv` | India export levy on petrol, diesel, ATF | Notifications 59/2026 and 60/2026 |
| `guides.csv` | 89 official links behind 21 guide cards | Official sites |
| `guide_reviews.csv` | Reviewed summaries for those 21 guides (8 reviewed, 13 partly), read 14 Dec 2026 | Pages named in the file |
| `feature_registry.csv` | The 65 locked features: 40 live, 9 partial, 16 shells | n/a |

Rules the code enforces: the AI never sets a number; every result shows source and date; E and X letters never show a CEPA benefit; user-entered values (India base duty, INR rate, freight, IGST, Oman VAT and excise) are labelled; rejected sources never feed the tool.

## Run it

```
pip install -r requirements.txt
pytest -q          # 28 tests
streamlit run app.py
```

Optional secrets (Streamlit Cloud: App settings, Secrets):

```
GEMINI_API_KEY = "..."      # optional AI help; the app works without it
ADMIN_PASSWORD = "..."      # you choose it; needed for the hidden Admin tab
```

Never commit keys. `.streamlit/secrets.toml` is in `.gitignore`.

## Known limits

- Sample only: top 100 items each way (FY 2025-26).
- India's base MFN duty, INR per USD, surcharge, IGST, Oman excise and VAT are user-entered.
- Phasing steps for B and C lines are indicative; confirm in the CEPA annex.
- Petroleum export levy changes about every fortnight: re-read before relying on it.
- Arabic and Hindi text needs review by native speakers.
- 21 guide cards still show link lists; their reviewed text is in `guide_reviews.csv` and is not yet displayed.
- Not yet built: item-specific CEPA Passport checklist; draft purchase order (P8) and LC application (P9); invoice OCR; PDF download; "data last verified" badge.

See `CHANGELOG.md` for everything done so far.
