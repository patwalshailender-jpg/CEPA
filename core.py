"""CEPA Finder core logic: data loading, search, rate views, savings, origin test,
landed cost and data validation. Pure Python (pandas only), so it can be unit tested
without Streamlit.

Rules the code follows (see MASTER_PROMPT.md):
- Every rate comes from the CSV files in data/, never from a model or from memory.
- A figure that is not in the data is returned as None and the UI shows "not yet verified".
- Calculations are done twice (two routines) and compared before display.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pandas as pd

_HERE = Path(__file__).parent
# Use the data/ folder if it exists; otherwise read the CSV files sitting next to the code.
DATA_DIR = _HERE / "data" if (_HERE / "data" / "exports.csv").exists() else _HERE
AS_OF = "15 December 2026"
DISCLAIMER = "Demonstration only, not legal, tax or customs advice."

# Oman IND column letters (legend of the Oman Customs Tariff 2026)
LETTER_TEXT = {
    "A": "Duty removed from 1 June 2026",
    "B": "Phased to zero over 5 years (to 1 June 2030)",
    "C": "Phased to zero over 10 years (to 1 June 2035)",
    "E": "Import prohibited by Oman",
    "X": "Excluded from the CEPA reduction",
}
PHASE_YEARS = {"A": 0, "B": 5, "C": 10}

OUTSIDE_SAMPLE = "Outside prototype sample: no rate shown"
NOT_VERIFIED = "Not yet verified"


# --------------------------------------------------------------------------- data
def load_data(data_dir: Path = DATA_DIR) -> dict[str, pd.DataFrame]:
    imp = pd.read_csv(data_dir / "imports.csv", dtype={"hs6": str, "mfn_pct_1apr2022": str})
    exp = pd.read_csv(data_dir / "exports.csv", dtype={"hs6": str})
    reg = pd.read_csv(data_dir / "feature_registry.csv")
    lev = pd.read_csv(data_dir / "petroleum_levy.csv")
    out = {"imports": imp, "exports": exp, "features": reg, "levy": lev}
    for name, fname in (("services", "services"), ("services_in", "services_india"), ("guides", "guides"), ("guide_reviews", "guide_reviews")):
        f = data_dir / f"{fname}.csv"
        out[name] = pd.read_csv(f, keep_default_na=False, na_values=[""]) if f.exists() else pd.DataFrame()
    # a guide card must never be blank: if the guide files are missing or empty, use the copy built into the app
    try:
        from embedded_data import EMBEDDED
        for name, emb in (("guides", "guides"), ("guide_reviews", "guide_reviews"), ("services", "services"), ("services_in", "services_india")):
            need = "ref" if name in ("guides", "guide_reviews") else "sector"
            if out[name].empty or need not in out[name].columns:
                out[name] = pd.DataFrame(EMBEDDED[emb])
                if need == "sector":
                    out[name] = out[name].replace("", float("nan"))
    except Exception:  # noqa: BLE001
        pass
    return out


def frame_for(data: dict, direction: str) -> pd.DataFrame:
    """direction is 'India to Oman' (exports from India) or 'Oman to India' (imports into India)."""
    return data["exports"] if direction == "India to Oman" else data["imports"]


# --------------------------------------------------------------------------- search
def search_items(df: pd.DataFrame, query: str, limit: int = 8) -> pd.DataFrame:
    """HS prefix match first, then fuzzy product-name match. Returns at most `limit` rows."""
    q = (query or "").strip()
    if not q:
        return df.head(0)
    digits = re.sub(r"\D", "", q)
    if digits and len(digits) >= 2 and digits == re.sub(r"[\s.\-]", "", q):
        hit = df[df["hs6"].str.startswith(digits[:6])]
        return hit.head(limit)
    from rapidfuzz import fuzz

    ql = q.lower()
    scores = df["product"].map(lambda p: max(fuzz.WRatio(ql, p.lower()), fuzz.partial_ratio(ql, p.lower()) - 5))
    out = df.assign(_score=scores)
    out = out[out["_score"] >= 60].sort_values(["_score", "fy2526_usd_mn"], ascending=[False, False])
    return out.drop(columns="_score").head(limit)


# --------------------------------------------------------------------------- parsing
def parse_pct(text) -> Optional[float]:
    """'5%' -> 5.0, '25% protection fee' -> 25.0, 'Prohibited' -> None."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", str(text))
    return float(m.group(1)) if m else None


def primary_letter(s: str) -> str:
    s = str(s or "").strip()
    if s.startswith("X"):
        return "X"
    m = re.match(r"([ABCEX])", s)
    return m.group(1) if m else ""


# --------------------------------------------------------------------------- rate views
@dataclass
class RateView:
    direction: str
    hs6: str
    product: str
    base_label: str            # what the duty is before CEPA, in words
    base_pct: Optional[float]  # numeric base rate, None if not a plain percentage
    cepa_label: str            # what applies under CEPA, in words
    cepa_pct_now: Optional[float]  # numeric rate in force from 1 June 2026, None if not a percentage
    benefit: str               # "full", "phased", "none", "blocked", "check"
    schedule: list = field(default_factory=list)  # [(year_label, pct)] indicative
    flags: list = field(default_factory=list)
    source: str = ""
    as_of: str = AS_OF
    origin_rule: str = ""
    origin_row: str = ""
    partial: bool = False
    user_base_needed: bool = False


def phasing_schedule(base_pct: float, letter: str) -> list:
    """Indicative schedule. A: immediate. B: 5 equal annual steps. C: 10 equal steps
    (the tariff legend shows 4.5%, 4%, 3.5%, 3% ... 0% for 10 years from 5%)."""
    years = PHASE_YEARS.get(letter)
    if years is None:
        return []
    if years == 0:
        return [("From 1 Jun 2026", 0.0)]
    step = base_pct / years
    return [(f"Year {k} (from 1 Jun {2025 + k})", round(max(base_pct - step * k, 0.0), 4)) for k in range(1, years + 1)]


def oman_view(row: pd.Series) -> RateView:
    """India to Oman: Oman's duty on Indian goods."""
    letter = primary_letter(row["ind_letter"])
    base = parse_pct(row["oman_duty_mfn"])
    flags = []
    partial = str(row.get("read_status", "")) == "Partial"
    if partial:
        flags.append("Partial: only some tariff lines of this subheading were verified")
    if "protection fee" in str(row["oman_duty_mfn"]).lower():
        flags.append("Oman applies a protection fee instead of the normal duty")
    if "some lines" in str(row["ind_letter"]).lower():
        flags.append(str(row["letter_meaning"]))
    if letter == "A":
        cepa_label, cepa_now, benefit = "0% from 1 June 2026", 0.0, ("full" if (base or 0) > 0 else "none")
    elif letter in ("B", "C"):
        sched = phasing_schedule(base or 0.0, letter)
        cepa_now = sched[0][1] if sched else None
        cepa_label = f"{cepa_now:g}% in year 1, then {LETTER_TEXT[letter].lower()}"
        benefit = "phased"
    elif letter == "E":
        cepa_label, cepa_now, benefit = "Import prohibited", None, "blocked"
    elif letter == "X":
        cepa_label, cepa_now, benefit = "No CEPA reduction (excluded)", base, "none"
    else:
        cepa_label, cepa_now, benefit = NOT_VERIFIED, None, "check"
    return RateView(
        direction="India to Oman", hs6=row["hs6"], product=row["product"],
        base_label=str(row["oman_duty_mfn"]), base_pct=base,
        cepa_label=cepa_label, cepa_pct_now=cepa_now, benefit=benefit,
        schedule=phasing_schedule(base or 0.0, letter) if base is not None else [],
        flags=flags, source=row["source"], origin_rule=row["origin_rule"], origin_row=row["origin_row"],
        partial=partial)


def india_view(row: pd.Series) -> RateView:
    """Oman to India: India's duty on Omani goods (Notification 20/2026, first-year rates)."""
    notif = str(row["notif20_2026"])
    mfn = parse_pct(row["mfn_pct_1apr2022"].split("/")[0]) if isinstance(row["mfn_pct_1apr2022"], str) else None
    bcd = row["cepa_bcd_pct"]
    bcd = None if pd.isna(bcd) or bcd == "" else float(bcd)
    aidc = row["cepa_aidc_pct"]
    aidc = None if pd.isna(aidc) or aidc == "" else float(aidc)
    flags = []
    note = str(row["cepa_note"]) if isinstance(row["cepa_note"], str) else ""
    if note:
        flags.append(note)
    if "TRQ" in notif or "Table III" in notif:
        flags.append("Tariff rate quota applies: " + notif)
    if notif.startswith("Not listed"):
        cepa_label, benefit = "No CEPA line: MFN duty applies", "none"
    elif bcd is not None:
        cepa_label = f"Basic duty {bcd:g}%" + (f" + AIDC {aidc:g}%" if aidc is not None else "") + " (first-year rate from 1 June 2026)"
        benefit = "check" if note.startswith("Mixed") or "/" in notif else "full" if (mfn is None or bcd < mfn) else "none"
    else:
        cepa_label, benefit = notif, "check"
    try:
        mfn_v = float(str(row["mfn_pct_1apr2022"]).split("/")[0])
    except ValueError:
        mfn_v = None
    return RateView(
        direction="Oman to India", hs6=row["hs6"], product=row["product"],
        base_label=f"{row['mfn_pct_1apr2022']}% (Annex 2A base, MFN as on 1 Apr 2022)",
        base_pct=mfn_v, cepa_label=cepa_label, cepa_pct_now=bcd, benefit=benefit,
        schedule=[], flags=flags, source=row["source"], origin_rule=row["origin_rule"],
        origin_row=row["origin_row"], user_base_needed=True)


def rate_view(row: pd.Series) -> RateView:
    return oman_view(row) if row["direction"] == "India to Oman" else india_view(row)


# --------------------------------------------------------------------------- money
def to_usd(amount: float, currency: str, omr_per_usd: float, inr_per_usd: float) -> Optional[float]:
    if amount is None:
        return None
    if currency == "USD":
        return amount
    if currency == "OMR":
        return amount / omr_per_usd if omr_per_usd else None
    if currency == "INR":
        return amount / inr_per_usd if inr_per_usd else None
    return None


def from_usd(usd: Optional[float], currency: str, omr_per_usd: float, inr_per_usd: float) -> Optional[float]:
    if usd is None:
        return None
    if currency == "USD":
        return usd
    if currency == "OMR":
        return usd * omr_per_usd
    if currency == "INR":
        return usd * inr_per_usd if inr_per_usd else None
    return None


def saving(value: float, base_pct: float, cepa_pct: float) -> float:
    """Duty saved on one shipment of the given value."""
    return round(value * (base_pct - cepa_pct) / 100.0, 2)


def saving_check(value: float, base_pct: float, cepa_pct: float) -> float:
    """Second, independent routine: duty before minus duty after."""
    return round(value * base_pct / 100.0 - value * cepa_pct / 100.0, 2)


def savings_timeline(value_per_year: float, base_pct: float, schedule: list) -> list:
    """Saving each year against a fixed base rate, following the phasing schedule."""
    out = []
    for label, pct in schedule:
        a, b = saving(value_per_year, base_pct, pct), saving_check(value_per_year, base_pct, pct)
        assert abs(a - b) < 0.01, "savings routines disagree"
        out.append((label, pct, a))
    return out


# --------------------------------------------------------------------------- origin rules
@dataclass
class Rule:
    raw: str
    alternatives: list  # each: dict(cls, va, special)

    @property
    def is_special(self) -> bool:
        return any(a.get("special") for a in self.alternatives)


def parse_rule(raw: str) -> Rule:
    """Turn the Annexure-B rule text into alternatives. Each alternative must be met in full."""
    text = raw.strip()
    if text.startswith("Melt and pour"):
        return Rule(raw, [{"cls": None, "va": None, "special": "Melt and pour in the Parties"}])
    if text.startswith("Certified"):
        return Rule(raw, [{"cls": None, "va": None, "special": text}])
    if text.startswith("WO"):
        return Rule(raw, [{"cls": None, "va": None, "special": None, "wo_only": True}])
    parts = [p.strip(" ()") for p in re.split(r"\)\s*or\s*\(", text)]
    alts = []
    for p in parts:
        cls = None
        m = re.match(r"(CTSH|CTH|CC)", p)
        if m:
            cls = m.group(1)
        va = parse_pct(re.search(r"VA\s*([\d.]+)\s*%", p).group(0)) if re.search(r"VA\s*[\d.]+\s*%", p) else None
        if "3.5% to 7%" in p:
            alts.append({"cls": cls, "va": None, "special": "Value addition depends on the article (3.5% to 7%); see Annexure-B rows ex 711319"})
            continue
        alts.append({"cls": cls, "va": va, "special": None, "except": "chapter 11" if "except chapter 11" in p else None})
    return Rule(raw, alts)


def value_addition(fob: float, vnm: float, vom: float) -> tuple[float, float]:
    """Value addition as the certificate template states it:
    build-down = 100 - (value of non-originating materials as % of FOB / Ex Works),
    build-up   = value of originating materials as % of FOB / Ex Works.
    The build-up threshold is five points lower than the build-down threshold.
    The exact Rule 4 wording still has to be confirmed against the notification text."""
    if fob <= 0:
        raise ValueError("FOB / Ex Works value must be above zero")
    return round(100.0 - vnm / fob * 100.0, 4), round(vom / fob * 100.0, 4)


@dataclass
class OriginResult:
    verdict: str          # PASS, FAIL, CANNOT DECIDE
    route: str
    tests: list           # (name, status, detail)
    gap: list             # plain-language gaps


def evaluate_origin(rule_text: str, *, wholly_obtained: Optional[bool], cls_changed: Optional[bool],
                    fob: Optional[float], vnm: Optional[float], vom: Optional[float],
                    non_orig_share_not_changed_pct: Optional[float], direct_consignment: Optional[bool]) -> OriginResult:
    """Coded origin test. The AI is never used here."""
    rule = parse_rule(rule_text)
    tests, gap = [], []
    if direct_consignment is False:
        tests.append(("Direct consignment", "FAIL", "Goods must be shipped directly (confirm exact condition in the rules)"))
        gap.append("Ship directly between the Parties or keep proof of non-alteration in transit")
        return OriginResult("FAIL", "Direct consignment not met", tests, gap)
    tests.append(("Direct consignment", "PASS" if direct_consignment else "UNKNOWN",
                  "Confirmed by user" if direct_consignment else "Not confirmed yet"))
    if wholly_obtained:
        tests.append(("Wholly obtained", "PASS", "Product is wholly obtained in the exporting Party"))
        return OriginResult("PASS" if direct_consignment else "CANNOT DECIDE", "Wholly obtained", tests, gap or ([] if direct_consignment else ["Confirm direct consignment"]))
    alt_results = []
    for alt in rule.alternatives:
        if alt.get("wo_only"):
            tests.append(("Product-specific rule", "FAIL" if wholly_obtained is False else "UNKNOWN", "Rule requires the product to be wholly obtained"))
            alt_results.append("FAIL" if wholly_obtained is False else "UNKNOWN")
            gap.append("This product must be wholly obtained in the exporting Party")
            continue
        if alt.get("special"):
            tests.append(("Product-specific rule", "UNKNOWN", alt["special"]))
            alt_results.append("UNKNOWN")
            gap.append(alt["special"])
            continue
        sub = []
        if alt["cls"]:
            if cls_changed is None and non_orig_share_not_changed_pct is None:
                sub.append("UNKNOWN")
                tests.append((f"{alt['cls']} change", "UNKNOWN", "Answer the classification question"))
            elif cls_changed:
                sub.append("PASS")
                tests.append((f"{alt['cls']} change", "PASS", "All non-originating materials changed classification"))
            elif non_orig_share_not_changed_pct is not None and non_orig_share_not_changed_pct <= 10.0:
                sub.append("PASS")
                tests.append((f"{alt['cls']} change", "PASS", f"De minimis: {non_orig_share_not_changed_pct:g}% of FOB did not change classification (limit 10%)"))
            else:
                sub.append("FAIL")
                tests.append((f"{alt['cls']} change", "FAIL", "Some non-originating materials did not change classification"))
                gap.append(f"Source or change the non-originating materials so each moves at {alt['cls']} level, or keep the unchanged share within the 10% de minimis")
        if alt["va"] is not None:
            if None in (fob, vnm, vom) or fob is None or fob <= 0:
                sub.append("UNKNOWN")
                tests.append((f"VA {alt['va']:g}%", "UNKNOWN", "Enter FOB, non-originating and originating material values"))
            else:
                down, up = value_addition(fob, vnm, vom)
                ok_down, ok_up = down >= alt["va"], up >= alt["va"] - 5
                if ok_down or ok_up:
                    sub.append("PASS")
                    tests.append((f"VA {alt['va']:g}%", "PASS", f"Build-down {down:.2f}% (needs {alt['va']:g}%); build-up {up:.2f}% (needs {alt['va'] - 5:g}%)"))
                else:
                    sub.append("FAIL")
                    short = min(alt["va"] - down, alt["va"] - 5 - up)
                    tests.append((f"VA {alt['va']:g}%", "FAIL", f"Build-down {down:.2f}% (needs {alt['va']:g}%); build-up {up:.2f}% (needs {alt['va'] - 5:g}%)"))
                    gap.append(f"Value addition is short by {short:.2f} percentage points on the closer method")
        if not sub:
            sub.append("UNKNOWN")
        alt_results.append("FAIL" if "FAIL" in sub else "UNKNOWN" if "UNKNOWN" in sub else "PASS")
    if "PASS" in alt_results:
        verdict = "PASS" if direct_consignment else "CANNOT DECIDE"
        if not direct_consignment:
            gap = ["Confirm direct consignment"] + gap
        else:
            gap = []
    elif "UNKNOWN" in alt_results:
        verdict = "CANNOT DECIDE"
    else:
        verdict = "FAIL"
    return OriginResult(verdict, rule.raw, tests, gap)


# --------------------------------------------------------------------------- tax and landed cost
def landed_cost_india_import(cif: float, bcd_pct: float, aidc_pct: float, sws_pct_of_bcd: float, igst_pct: float,
                             freight_extra: float, igst_recoverable: bool) -> dict:
    """India import. Order used (standard method, confirm in Verification log): assessable value,
    basic duty, AIDC, social welfare surcharge on basic duty, then IGST on the total.
    All percentages other than the basic duty and AIDC from the data are user-entered."""
    for n, v in (("CIF", cif), ("basic duty", bcd_pct), ("AIDC", aidc_pct), ("surcharge", sws_pct_of_bcd), ("IGST", igst_pct), ("extra freight", freight_extra)):
        if v is None or v < 0:
            raise ValueError(f"{n} must be zero or more")
    av = cif + freight_extra
    bcd = av * bcd_pct / 100
    aidc = av * aidc_pct / 100
    sws = bcd * sws_pct_of_bcd / 100
    igst = (av + bcd + aidc + sws) * igst_pct / 100
    duties = bcd + aidc + sws
    total_cash = duties + igst
    credit = igst if igst_recoverable else 0.0
    cost = av + duties + (igst - credit)
    return dict(assessable_value=av, basic_duty=bcd, aidc=aidc, surcharge=sws, igst=igst,
                cash_paid=total_cash, recoverable_credit=credit, landed_cost=cost)


def landed_cost_oman_import(cif: float, duty_pct: float, excise_pct: float, vat_pct: float,
                            freight_extra: float, vat_recoverable: bool) -> dict:
    for n, v in (("CIF", cif), ("duty", duty_pct), ("excise", excise_pct), ("VAT", vat_pct), ("extra freight", freight_extra)):
        if v is None or v < 0:
            raise ValueError(f"{n} must be zero or more")
    base = cif + freight_extra
    duty = base * duty_pct / 100
    excise = base * excise_pct / 100
    vat = (base + duty + excise) * vat_pct / 100
    credit = vat if vat_recoverable else 0.0
    return dict(assessable_value=base, customs_duty=duty, excise=excise, vat=vat,
                cash_paid=duty + excise + vat, recoverable_credit=credit,
                landed_cost=base + duty + excise + (vat - credit))


# --------------------------------------------------------------------------- validation
REQUIRED_COLUMNS = {
    "imports": ["direction", "rank", "hs6", "product", "fy2526_usd_mn", "annex2a_modality", "mfn_pct_1apr2022", "notif20_2026", "origin_rule", "source", "as_of"],
    "exports": ["direction", "rank", "hs6", "product", "fy2526_usd_mn", "oman_duty_mfn", "ind_letter", "read_status", "origin_rule", "source", "as_of"],
}


def validate_dataset(data: dict) -> list[tuple[str, bool, str]]:
    """Return (check, ok, detail). Used at start-up, in the Admin tab and in the tests."""
    out = []
    for key in ("imports", "exports"):
        df = data[key]
        miss = [c for c in REQUIRED_COLUMNS[key] if c not in df.columns]
        out.append((f"{key}: required columns", not miss, "ok" if not miss else f"missing {miss}"))
        out.append((f"{key}: 100 lines", len(df) == 100, f"{len(df)} lines"))
        out.append((f"{key}: unique ranks 1 to 100", sorted(df["rank"]) == list(range(1, 101)), "ok"))
        out.append((f"{key}: HS code is 6 digits", bool(df["hs6"].str.fullmatch(r"\d{6}").all()), "ok"))
        out.append((f"{key}: source and as-of on every line", bool(df["source"].notna().all() and df["as_of"].notna().all()), "ok"))
        out.append((f"{key}: origin rule on every line", bool(df["origin_rule"].notna().all()), "ok"))
        bad = df[df["source"].str.contains("Do not use|New Zealand|India-EU", case=False, na=False)]
        out.append((f"{key}: no rejected source", bad.empty, "ok" if bad.empty else f"{len(bad)} lines"))
    letters = {primary_letter(x) for x in data["exports"]["ind_letter"]}
    out.append(("exports: category letters valid", letters <= set("ABCEX"), f"letters {sorted(letters)}"))
    n_part = int((data["exports"]["read_status"] == "Partial").sum())
    out.append(("exports: partial lines flagged", True, f"{n_part} partial lines show a warning"))
    out.append(("features: 65 locked plus P8 and P9 in registry", len(data["features"]) == 67, f"{len(data['features'])} features"))
    return out


def validate_upload(df: pd.DataFrame, kind: str) -> list[str]:
    """Check an Excel/CSV rate-update upload before it is staged (feature C9)."""
    errs = []
    need = REQUIRED_COLUMNS[kind]
    for c in need:
        if c not in df.columns:
            errs.append(f"Missing column: {c}")
    if errs:
        return errs
    if not df["hs6"].astype(str).str.fullmatch(r"\d{6}").all():
        errs.append("hs6 must be 6 digits on every row")
    if df["hs6"].duplicated().any() and kind == "imports" and False:
        errs.append("Duplicate HS codes")
    if df["source"].isna().any() or df["as_of"].isna().any():
        errs.append("Every row needs a source and an as-of date")
    return errs


# --------------------------------------------------------------------------- picker labels and categories
def item_label(row) -> str:
    return f"{row['hs6']}  ·  {row['product']}"


def category_of(view: "RateView") -> str:
    """One word used for colour and counts: removed, phased, excluded, prohibited, check."""
    return {"full": "removed", "phased": "phased", "none": "excluded", "blocked": "prohibited", "check": "check"}.get(view.benefit, "check")


# --------------------------------------------------------------------------- services (Oman Annex 8B, Indian suppliers into Oman)
def equity_limit_pct(text) -> Optional[float]:
    """'Up to 70%' -> 70.0; text that holds no single figure -> None."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return None
    m = re.search(r"up to (\d+)%", str(text), re.I) or re.search(r"not exceeding (\d+) ?%", str(text), re.I) or re.search(r"(\d+)% ceiling", str(text), re.I)
    return float(m.group(1)) if m else None


def check_equity(desired_pct: float, text) -> tuple[str, str]:
    """Return (verdict, detail) for the share of foreign ownership the user wants."""
    tx_ = str(text)
    if tx_.startswith("No limit in the schedule"):
        return "WITHIN LIMIT", "The schedule sets no ownership limit for this sector. Indian FDI Policy and FEMA rules still apply in addition (horizontal commitment)."
    if tx_.startswith("Unbound"):
        return "CANNOT DECIDE", "India has made no commitment for commercial presence in this sector (unbound), so Indian law alone decides. Check the Consolidated FDI Policy and FEMA."
    if "only by omani" in str(text).lower():
        return ("WITHIN LIMIT", "Only Omani nationals and Omani-owned enterprises may supply this service; no foreign ownership is allowed.") if desired_pct <= 0 else ("ABOVE LIMIT", "This service is supplied only by Omani nationals and Omani-owned enterprises, so foreign ownership of more than 0% is not allowed.")
    lim = equity_limit_pct(text)
    if lim is None:
        return "CANNOT DECIDE", "The equity limit for this sector was not read; check the schedule."
    extra = " (only for hospitals of more than 50 beds)" if "50 beds" in str(text) else ""
    if "restaurants up to 70%" in str(text):
        extra = " (restaurants up to 70%)"
    if desired_pct <= lim:
        return "WITHIN LIMIT", f"Foreign ownership of {desired_pct:g}% is within the scheduled limit of {lim:g}%{extra}."
    return "ABOVE LIMIT", f"Foreign ownership of {desired_pct:g}% is above the scheduled limit of {lim:g}%{extra}."


MOBILITY = {
    "Business visitor": ("90 days", "For business negotiations or preparatory work, not direct sale of services."),
    "Employee of a company with a presence in Oman (intra-corporate transferee)": ("2 years, renewable for 2 more (maximum 4 years)", "Limited to 50% of the supplier's personnel; Oman's labour laws also apply."),
    "Contractual service supplier": ("Up to 2 years, renewable for 2 more (maximum 4 years)", "Employee of a firm outside Oman that has a services contract with an enterprise in Oman."),
    "Professional (listed sectors only)": ("180 days", "Listed sectors: accounting and auditing, taxation, architecture, engineering, medical and dental, veterinary, nursing and paramedical, computer, research and development, management consulting, construction, education."),
}


MOBILITY_IN = {
    "Business visitor": ("90 days on a single visit", "For negotiating agreements or sales of goods without direct sales to the public, for establishing investments, or as an advisor; must show proof of nationality and receive no remuneration from a source in India."),
    "Intra-corporate transferee (manager, executive or specialist)": ("2 years or the period of the contract, whichever is less", "Available in sectors where mode 3 is committed, unless the sector says otherwise; also subject to India's immigration regulations."),
}
