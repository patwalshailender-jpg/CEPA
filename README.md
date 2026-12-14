# CEPA Finder: starter code (hackathon prototype)

Two-way India-Oman CEPA tool. Facts date from 14 December 2026. Demonstration only, not legal, tax or customs advice.

## What is here

| Path | Purpose |
| --- | --- |
| `app.py` | Streamlit interface: nine tabs, three languages, direction switch |
| `core.py` | Data loading, search, rate views, savings, origin test, landed cost, validation (pure Python) |
| `ai.py` | Optional Gemini layer with number guard and offline fallback |
| `i18n.py` | English, Arabic and Hindi interface strings (first draft; native review needed) |
| `data/` | `exports.csv`, `imports.csv` (100 lines each), `petroleum_levy.csv`, `feature_registry.csv` (65 features) |
| `tools/` | Data builders (`build_data.py`, `features_howto.py`) |
| `tests/` | 20 tests: data checks, calculations, origin test, AI guard, app smoke tests |
| `MASTER_PROMPT.md` | The long prompt for an AI builder |
| `CEPA_Finder_Feature_List.xlsx` | All 65 features, how to use each, prototype status |

## Run it

```
pip install -r requirements.txt
pytest -q
streamlit run app.py
```

Optional AI: `export GEMINI_API_KEY=...` (key from Google AI Studio) or put it in `.streamlit/secrets.toml`. Without a key the app still works and answers from the stored record.

## Deploy free (Streamlit Community Cloud)

1. Put this folder in a GitHub repository (do not commit `secrets.toml`).
2. On share.streamlit.io choose the repository and `app.py`.
3. Paste `GEMINI_API_KEY = "..."` in the app's Secrets box (optional).
4. Share the `streamlit.app` link as the demo link.

## What is live and what is a shell

Of the 65 features, 35 run in full on verified data or user inputs, 9 run in part and 21 are screens that wait for verified content (services annexes, GI guides, several tax guides). The status of each is in `data/feature_registry.csv`. Do not fill the shells with invented content: load verified rows, then switch them on.

## Known limits

- Sample only: top 100 items each way. Ten export lines are partial.
- India's base MFN duty, INR per USD, surcharge, IGST, Oman excise and VAT are user-entered.
- Phasing steps for B and C lines are indicative (annual steps); confirm in the CEPA annex.
- Value addition follows the certificate template; confirm the Rule 4 wording.
- The petroleum export levy changes about every fortnight: re-read it before the demo and before submitting.
- Arabic and Hindi strings need review by native speakers.
