"""Content and logic added in version 2 of CEPA Finder: guide content that is never blank, non-tariff
barrier guide, five-country start-up comparison, passport action pack, legend, glossary, guardrails
and the sources register.

Everything here is plain Python so that it can be tested without Streamlit. Facts are only those read
from official or trusted sources (each carries its source URL and the date it was read). A value that
was not read is the text NOT_VERIFIED, never an estimate.
"""
from __future__ import annotations

import datetime as dt
import math
from typing import Optional

import pandas as pd

NOT_VERIFIED = "Not yet verified"
READ_ON = "14-15 December 2026"

# ----------------------------------------------------------------------------- guide content (never blank)
# Last-resort official starting points, used only when a guide has neither stored links nor a review.
FALLBACK_LINKS = {
    "India to Oman": [("India-Oman CEPA text and annexes (Department of Commerce)", "https://www.commerce.gov.in/india-oman-cepa-agreement"),
                      ("Oman Customs", "https://www.customs.gov.om/")],
    "Oman to India": [("India-Oman CEPA text and annexes (Department of Commerce)", "https://www.commerce.gov.in/india-oman-cepa-agreement"),
                      ("CBIC (Indian customs)", "https://www.cbic.gov.in/")],
}

ITEM_HINTS = {
    "T4": "Add the VAT or GST rate that applies to {item} in the Tax tab. Oman VAT and India IGST are entered by you; the tool does not assume them.",
    "T5": "If you pay a non-resident for services linked to {item}, check withholding tax and the India-Oman tax treaty before you pay.",
    "T6": "Use the invoice generator in the Tax tab for {item}; check the mandatory invoice fields in the host country's rules first.",
    "T8": "For {item}, check whether an export incentive applies to your product code before you rely on one in your price.",
    "P2": "Ask the issuing authority which office issues the proof of origin for {item}, and keep a copy with the shipment file.",
    "G6": "Check {item} against the quota list. If it is not on the list, no quota applies on this schedule.",
    "G9": "Search the trade-remedy notices for {item} (HS {hs6}) before you ship.",
    "G10": "Check licences, labelling, halal and health permits for {item} with the importing country's authority.",
    "G11": "Only for medicines and medical products: check whether {item} needs marketing authorisation.",
    "B2": "Starting a business around {item}: read the set-up steps for {host}, then use the comparison in the Business hub (B12).",
    "B3": "Check the tax treaty position for profits, dividends, interest and royalties linked to {item}.",
    "B4": "If an Indian company invests in {host} to make or sell {item}, check the overseas investment rules first.",
    "B6": "Change alerts: re-check the rate and origin rule for {item} before every shipment; notifications can change.",
    "B8": "Customs value of {item} must follow the valuation rules; related-party prices need transfer-pricing support.",
    "B11": "An advance ruling can fix the classification or origin treatment of {item} before you ship. Use the customs advance-ruling process.",
    "B13": "Look up {item} in the GI directory. If it is not listed, do not describe it as a GI product.",
    "B14": "Check which start-up support applies to a business around {item} in {host}.",
    "B15": "Check whether {item} carries a GI tag on the official register before you use the tag in marketing.",
    "B16": "Export rules for a GI product follow the normal goods rules plus the GI authorisation. Start with the official registry.",
    "B17": "To register a GI for {item}, the applicant is normally an association of producers. Start with the official registry guidance.",
    "S5": "Check the ownership limit and staff rules for {item} in {host}'s services schedule.",
}


def _split_summary(txt: str) -> list[str]:
    return [p.strip() for p in str(txt or "").split("||") if p.strip()]


def split_heading(item: str) -> tuple[str, str]:
    """A stored point reads 'Heading:: explanation'. Returns (heading, explanation); heading is '' when absent."""
    if "::" in item:
        h, _, body = item.partition("::")
        if h.strip() and len(h) <= 90:
            return h.strip(), body.strip()
    return "", item.strip()


def guide_content(ref: str, guides: pd.DataFrame, reviews: pd.DataFrame, features: Optional[pd.DataFrame], direction: str) -> dict:
    """Everything a guide card shows. Never empty: reviewed bullets, else the stored summary, else the
    feature description, and always at least one official link."""
    out = dict(ref=ref, status="Links only", bullets=[], points=[], sources_read="", not_covered="", read_on="", what="", links=[], fallback=False)
    if reviews is not None and not reviews.empty and "ref" in reviews.columns:
        r = reviews[reviews["ref"] == ref]
        if not r.empty:
            r = r.iloc[0]
            out["status"] = str(r.get("review_status", "")) or "Reviewed"
            out["bullets"] = _split_summary(r.get("summary", ""))
            out["points"] = [split_heading(b) for b in out["bullets"]]
            out["sources_read"] = str(r.get("sources_read", "") or "")
            out["not_covered"] = str(r.get("not_covered", "") or "")
            out["read_on"] = str(r.get("read_on", "") or "")
    if guides is not None and not guides.empty and "ref" in guides.columns:
        g = guides[guides["ref"] == ref]
        if not g.empty:
            out["what"] = str(g["what_it_covers"].iloc[0] or "")
            seen = set()
            for _, row in g.iterrows():
                url = row.get("source_url")
                if isinstance(url, str) and url.startswith("http") and url not in seen:
                    seen.add(url)
                    out["links"].append((str(row.get("source_label", "")).strip(), url))
    if not out["what"] and features is not None and not features.empty and "ref" in features.columns:
        f = features[features["ref"] == ref]
        if not f.empty:
            out["what"] = str(f["feature"].iloc[0]) + ". " + str(f.get("how_to_use", pd.Series([""])).iloc[0])
    if not out["links"]:
        out["links"] = list(FALLBACK_LINKS.get(direction, FALLBACK_LINKS["India to Oman"]))
        out["fallback"] = True
    if not out["bullets"] and not out["what"]:
        out["what"] = "Official sources for this topic are linked below. Read them directly; this tool has not summarised them."
    return out


def item_hint(ref: str, item: str, hs6: str, host: str) -> str:
    tpl = ITEM_HINTS.get(ref)
    return tpl.format(item=item, hs6=hs6, host=host) if tpl else ""


# ----------------------------------------------------------------------------- B10: non-tariff barrier guide
# Channels and CEPA references below were read on 14-15 December 2026 (see BARRIER_SOURCES).
CH_DGFT_COMPLAINT = ("DGFT helpdesk: complaints and suggestions (India)", "https://www.dgft.gov.in/CP?opt=complaintssuggestion")
CH_DGFT_QCTD = ("DGFT: quality complaints and trade disputes (India)", "https://www.dgft.gov.in/CP?opt=quality-compaints")
CH_TPCI = ("TPCI trade help desk (industry body, not a government office)", "https://tpci.in/grievance-cell")
CH_DGTR = ("DGTR help desk: trade remedies (India)", "http://dgtr.gov.in/en/about-help-desk-and-facilitation-centre")
CH_CEPA = ("India-Oman CEPA text and annexes", "https://www.commerce.gov.in/india-oman-cepa-agreement")
CH_OMAN_CUSTOMS = ("Oman Customs (Royal Oman Police, customs.gov.om)", "https://www.customs.gov.om/")
CH_TRADE_CONNECT = ("Trade Connect, DGFT e-platform (sign-in with OTP; use it yourself)", "https://www.trade.gov.in/pages/free-trade-agreements")

BARRIERS = [
    dict(key="customs_delay", label="Customs clearance delay or detention",
         what="Your consignment is held at the port or customs station longer than expected, or detained for checks.",
         steps=["Ask the customs broker or importer for the reason in writing (query memo, detention notice).",
                "Answer every query with the documents asked for, and note dates and reference numbers.",
                "If the delay continues, raise it with the trade help desk of the exporting side and with the importer's customs office.",
                "For a repeated pattern, report it to the CEPA Committee on Trade in Goods through your trade ministry contact."],
         evidence=["Bill of Entry or declaration number and date", "Detention or query notice", "Proof of origin, invoice, packing list", "Timeline of dates"],
         where=[CH_DGFT_COMPLAINT, CH_OMAN_CUSTOMS, CH_TPCI], cepa="Art 2.20 (Committee on Trade in Goods examines difficulties); Ch 6 Customs (Art 6.7 single window, Art 6.19 subcommittee)."),
    dict(key="origin_rejected", label="Proof of origin rejected or origin verification requested",
         what="Customs does not accept the certificate of origin, or asks the exporter or producer to verify origin.",
         steps=["Read the rejection or verification request and note the deadline (the CEPA rules give 10 working days for a reply to a verification request).",
                "Collect the origin working: cost statement, bill of materials, supplier declarations, production records.",
                "Check the product-specific rule for your HS line in the Check eligibility tab.",
                "Reply in writing within the time limit. Keep records for 5 years."],
         evidence=["Proof of origin and issuing-authority details", "Cost statement and value-addition working", "Supplier declarations and production records", "Customs notice"],
         where=[CH_CEPA, CH_DGFT_COMPLAINT, CH_TPCI], cepa="Ch 3 Rules of Origin; Notification 48/2026-Customs (N.T.) Annexure-B (product-specific rules)."),
    dict(key="hs_dispute", label="HS classification dispute",
         what="The importing customs office classifies your product under a different line from the one on your documents.",
         steps=["Compare the 6-digit HS code on your documents with the tariff line used by customs.",
                "Ask for the classification order or reasons in writing.",
                "Consider an advance ruling for future shipments (the CEPA customs chapter provides for advance rulings on origin or classification).",
                "Appeal through the importing country's customs appeal route if you disagree."],
         evidence=["Product catalogue, technical data sheet, composition", "HS code reasoning", "Previous clearances of the same product"],
         where=[CH_CEPA, CH_OMAN_CUSTOMS, CH_DGFT_COMPLAINT], cepa="Ch 6 Customs, Art 6.8 (advance rulings on origin or classification)."),
    dict(key="valuation", label="Customs valuation dispute",
         what="Customs doubts the declared transaction value or adds costs to it.",
         steps=["Ask which valuation rule customs is applying and why.",
                "Provide the contract, invoice, payment proof and any related-party details.",
                "Keep transfer-pricing support if buyer and seller are related.",
                "Use the appeal route of the importing country if the dispute is not settled."],
         evidence=["Contract and invoice", "Bank payment proof", "Freight and insurance documents", "Related-party agreements"],
         where=[CH_OMAN_CUSTOMS, CH_DGFT_COMPLAINT], cepa="Ch 6 Customs (customs valuation follows each Party's law; see the chapter)."),
    dict(key="licence", label="Import licence, permit or prohibition",
         what="The product needs a licence or permit, or is prohibited or restricted in the importing country.",
         steps=["Check the Prohibited or Restricted flag shown for your product on the Product tab.",
                "Ask the importer to confirm the licence or permit requirement with the authority before shipping.",
                "For India imports under a tariff rate quota, apply for the authorisation first (DGFT Import Management System).",
                "If the requirement is not in the CEPA schedule or notification, report it as a barrier."],
         evidence=["Product and HS code", "Licence or permit refusal", "Authority's written reply"],
         where=[CH_DGFT_COMPLAINT, CH_OMAN_CUSTOMS, CH_TPCI], cepa="Art 2.20 (Committee on Trade in Goods); schedule rows for prohibited lines (letter E in Oman's schedule)."),
    dict(key="sps", label="Food, plant or animal health (SPS) requirement",
         what="Health certificate, inspection, testing or registration required for food, plants or animals.",
         steps=["Ask the importing authority for the exact requirement and the contact point.",
                "Check whether Annex 4A (certification by the Export Inspection Council) applies to your product.",
                "Collect lab reports and certificates from the exporting side.",
                "If the requirement is unclear or unfair, ask your trade ministry to raise it through the SPS contact points or the SPS subcommittee."],
         evidence=["Health or phytosanitary certificate", "Lab test reports", "Consignment documents", "Authority's notice"],
         where=[CH_CEPA, CH_TPCI, CH_DGFT_COMPLAINT], cepa="Ch 4 SPS (Art 4.12 technical discussions, Art 4.13 contact points, Art 4.14 SPS subcommittee); Annex 4A."),
    dict(key="tbt", label="Standards, testing or labelling (technical barrier)",
         what="Product standards, conformity testing, marking or labelling rules differ and block or delay entry.",
         steps=["Get the technical regulation or standard that applies and the reason for the check.",
                "Check whether your test report is accepted or a local re-test is demanded.",
                "If goods are detained, ask for the reasons in writing; the CEPA TBT chapter requires notification of the reasons to the importer.",
                "Ask your trade ministry to raise the issue through the TBT contact point or subcommittee."],
         evidence=["Standard or regulation cited", "Test reports", "Label artwork", "Detention notice"],
         where=[CH_CEPA, CH_TPCI, CH_DGFT_QCTD], cepa="Ch 5 TBT (Art 5.11 contact point, Art 5.12 subcommittee)."),
    dict(key="halal", label="Halal certification",
         what="Halal certification is demanded or the certifying body is not accepted.",
         steps=["Ask the importing authority which certifying bodies it accepts.",
                "Check Annex 5B on mutual recognition of halal certification.",
                "Obtain the certificate from a recognised body and attach it to the consignment documents."],
         evidence=["Halal certificate", "Certifying body details", "Product and ingredient list"],
         where=[CH_CEPA, CH_TPCI], cepa="Annex 5B (halal certification, mutual recognition)."),
    dict(key="pharma", label="Pharmaceutical or medical product approval",
         what="Marketing authorisation, registration or inspection is needed before medicines or medical products can be sold.",
         steps=["Check the importing country's registration route and the documents needed.",
                "Check Annex 5A (pharmaceutical products): marketing authorisation within 90 days where no inspection is needed, 270 working days where an inspection is required.",
                "Track the dates of submission; if the periods are exceeded, ask your trade ministry to raise it."],
         evidence=["Registration dossier and submission date", "Authority's acknowledgement", "Inspection notice"],
         where=[CH_CEPA, CH_DGFT_COMPLAINT], cepa="Annex 5A (pharmaceuticals); Ch 5 TBT."),
    dict(key="trade_remedy", label="Anti-dumping, safeguard or countervailing duty",
         what="An extra duty is applied on your product, or an investigation has been started.",
         steps=["Read the notice: product, countries, duty rate, period, and the deadline to respond.",
                "Register as an interested party and file a reply before the deadline.",
                "For the bilateral safeguard, note that the other Party must be notified within 7 days of starting an investigation (Art 7.4)."],
         evidence=["Notice of initiation or final findings", "Your sales and cost data", "Proof of origin"],
         where=[CH_DGTR, CH_CEPA], cepa="Ch 7 Trade Remedies (Art 7.2 anti-dumping and countervailing, Art 7.3 global safeguards, Art 7.4 bilateral safeguard)."),
    dict(key="other", label="Other (describe it yourself)",
         what="A barrier that does not fit the types above.",
         steps=["Write down what happened, when, which authority and which document.",
                "Raise it with the trade help desk of your own country first.",
                "Ask your trade ministry whether it can be taken to the Committee on Trade in Goods."],
         evidence=["Dates, names of offices, reference numbers, copies of notices"],
         where=[CH_DGFT_COMPLAINT, CH_TPCI, CH_CEPA], cepa="Art 2.20 (Committee on Trade in Goods)."),
]

# Oman-side channels, read on official pages on 15 Dec 2026 (added on top of the lists above; nothing removed).
CH_OMAN_MOCIIP = ("Oman Ministry of Commerce, Industry and Investment Promotion: contact and e-participation (phone +968 80000070, info@tejarah.gov.om)", "https://tejarah.gov.om/e-participation")
CH_OMAN_TAJAWOB = ("Tajawob: Oman government platform for complaints, suggestions, reports and enquiries to government entities", "https://tajawob.om/")
for _b in BARRIERS:
    if _b["key"] != "trade_remedy":
        _b["where"] = list(_b["where"]) + [CH_OMAN_MOCIIP, CH_OMAN_TAJAWOB]

BARRIER_NOTE = ("Oman side: two official general channels were read on 15 Dec 2026 and are listed in every guide: the Ministry of Commerce, Industry and Investment Promotion "
                "(phone +968 80000070, info@tejarah.gov.om, contact form at tejarah.gov.om) and Tajawob (tajawob.om), the government platform that takes complaints, suggestions, reports and enquiries. "
                "No office that handles India-Oman CEPA barriers only was found, so for a CEPA point also use Oman Customs and ask your trade ministry to raise it in the CEPA committee. "
                "The tool does not send anything for you.")


def barrier_note_text(barrier: dict, item: str, direction: str, description: str) -> str:
    """Plain-text note the user can download and send themselves. Nothing is sent by the tool."""
    lines = [f"Non-tariff barrier note ({direction})", f"Prepared on {dt.date.today().isoformat()} with CEPA Finder (demonstration only)", "",
             f"Barrier type: {barrier['label']}", f"Product or service: {item or 'not selected'}", "", "What happened (your words):", description.strip() or "(not filled in)", "",
             "Steps to follow:"] + [f"{i}. {s}" for i, s in enumerate(barrier["steps"], 1)] + ["", "Evidence to attach:"] + [f"- {e}" for e in barrier["evidence"]] \
        + ["", "Where to raise it:"] + [f"- {a} {b}" for a, b in barrier["where"]] + ["", f"CEPA reference: {barrier['cepa']}", "", "Demonstration only, not legal, tax or customs advice."]
    return "\n".join(lines)


# ----------------------------------------------------------------------------- B12: five-country comparison
COUNTRIES = ["Oman", "UAE", "Saudi Arabia", "India", "China"]
WB_URL = "https://api.worldbank.org/v2/country/OMN;ARE;SAU;IND;CHN/indicator/NY.GDP.MKTP.CD?format=json&date=2024"

# Numbers read on 15 December 2026 from the World Bank API (data last updated 11 Nov 2026), year 2024.
NUMERIC = {
    "GDP (US$ billion, 2024)": {"Oman": 107.1372, "UAE": 552.3249, "Saudi Arabia": 1254.1408, "India": 3760.8135, "China": 18729.6684},
    "Population (million, 2024)": {"Oman": 5.2815, "UAE": 10.9864, "Saudi Arabia": 35.3003, "India": 1450.9358, "China": 1408.975},
    "GDP growth (%, 2024)": {"Oman": 1.63, "UAE": 3.99, "Saudi Arabia": 2.65, "India": 7.10, "China": 4.96},
    "GDP per person (US$, 2024)": {"Oman": 20285, "UAE": 50274, "Saudi Arabia": 35528, "India": 2592, "China": 13293},
}
NUMERIC_SRC = ("World Bank, World Development Indicators API (NY.GDP.MKTP.CD, SP.POP.TOTL, NY.GDP.MKTP.KD.ZG, NY.GDP.PCAP.CD), data updated 11 Nov 2026", WB_URL)

CIT = {"Oman": 15.0, "UAE": 9.0, "Saudi Arabia": 20.0, "India": 25.0, "China": 25.0}
VAT = {"Oman": 5.0, "UAE": 5.0, "Saudi Arabia": 15.0, "India": 18.0, "China": 13.0}
from compliance import BREADY_STATUS as _BREADY
DB2020_RANK = {"UAE": 16, "China": 31, "Saudi Arabia": 62, "India": 63, "Oman": 68}

FACTS = [  # (parameter, {country: text}, source label, source url)
    ("Corporate income tax (headline)", {
        "Oman": "15%. Small enterprises 3% under conditions. Oil and gas 55%.",
        "UAE": "0% on income up to AED 375,000; 9% above; qualifying free-zone income 0%; 15% top-up for large multinational groups.",
        "Saudi Arabia": "20% on the non-Saudi/non-GCC share; zakat 2.5% on the Saudi/GCC share; oil and hydrocarbons 50% to 85%.",
        "India": "Domestic company FY 2026-27 (AY 2026-27): 25% if turnover up to Rs 400 crore, 22% under s.115BAA, 15% under s.115BAB for new manufacturers, otherwise 30%; plus surcharge and 4% cess.",
        "China": "25%; 15% for qualified high-tech; effective 5% on small low-profit income up to CNY 3 million (1 Jan 2023 to 31 Dec 2027)."},
     "Oman Tax Authority; UAE Federal Tax Authority; PwC Worldwide Tax Summaries (Saudi Arabia, China, reviewed Jul 2026); Income Tax Department India",
     "http://tms.taxoman.gov.om/portal/web/taxportal/tax-rate"),
    ("VAT or GST (standard)", {"Oman": "5% (0% on exports, international transport)", "UAE": "5%", "Saudi Arabia": "15% (0% on exports)",
                               "India": "GST 18% standard (rates 5%, 18%, 40% from 22 Sep 2025)", "China": "13% (9% and 6% for some supplies, 0% on exports, 3% small-scale)"},
     "Oman Tax Portal; PwC Saudi Arabia overview; MOFCOM Invest in China; India GST rates read from Parliament documents (sansad.in)", "https://www.cbic.gov.in/"),
    ("Withholding tax on payments to non-residents", {"Oman": "10% on services, interest and royalties (dividends and interest suspended by Royal Directive, 11 Jan 2023)", "UAE": NOT_VERIFIED,
                                                      "Saudi Arabia": "5% dividends, 5% interest, 15% royalties (PwC overview; range 5% to 20% by payment type)", "India": NOT_VERIFIED, "China": "10% on China-source passive income (treaty rates may be lower)"},
     "Oman Tax Portal; PwC Worldwide Tax Summaries (Saudi Arabia); MOFCOM Invest in China", "https://taxsummaries.pwc.com/saudi-arabia"),
    ("Tax treaty with India (DTAA)", {"Oman": "In force 3 Jun 1997", "UAE": "In force 22 Sep 1993", "Saudi Arabia": "In force 1 Nov 2006", "India": "Home country", "China": "In force 21 Nov 1994"},
     "Income Tax Department of India, DTAA pages; ZATCA (Saudi Arabia)", "https://incometaxindia.gov.in/DTAA/108690000000000067.htm"),
    ("Foreign ownership of a new company", {
        "Oman": "100% allowed in most sectors under the Foreign Capital Investment Law (2019); no minimum capital; a negative list applies.",
        "UAE": "100% on the mainland under Federal Decree-Law 26/2020 (refined by 32/2021), with strategic-sector exceptions.",
        "Saudi Arabia": "Wholly foreign-owned firms allowed with a MISA licence; commercial activity needs SAR 30 million capital plus conditions (MISA Investor Guide, 13th edition).",
        "India": "FDI under the automatic route in most sectors; government approval in others; investors from land-border countries (including China) need government approval.",
        "China": "National treatment outside the 2024 Negative List."},
     "u.ae; US State Dept Investment Climate Statement (Oman 2024); MISA; Invest India and NSWS; NDRC Negative List 2024", "https://misa.gov.sa/app/uploads/2026/11/Investor_Guide_13_04_EN.pdf"),
    ("Government support for start-ups", {
        "Oman": "SME Development Authority (Riyada): Riyada card, ten financing programmes incl. export financing, incubation and grants (Promising Omani Startups Programme).",
        "UAE": "National Programme for SMEs (Federal Law 2/2014); government procurement incentives for SMEs; Emirates Development Bank financing.",
        "Saudi Arabia": "Monsha'at SME Support Centers and support programmes; loan guarantee programmes (up to 90% of a loan, to SAR 15 million).",
        "India": "Startup India (DPIIT recognition; turnover ceiling Rs 200 crore, Deep Tech Rs 300 crore), Fund of Funds, Seed Fund Scheme; s.140 Income Tax Act 2025: 100% profit deduction for 3 of 10 years for start-ups incorporated 1 Apr 2016 to 1 Apr 2030.",
        "China": NOT_VERIFIED},
     "SME Development Authority Oman; uaesme.ae; Monsha'at; Startup India and DPIIT", "https://www.startupindia.gov.in/"),
    ("Import duty regime", {"Oman": "GCC common external tariff 5% on CIF value for most goods (417 exempt items; tobacco 100%).", "UAE": "GCC common external tariff 5% (same rules).",
                            "Saudi Arabia": "GCC common external tariff 5%; higher rates apply on some listed goods.", "India": "Enter the duty for your product yourself.", "China": "Enter the duty for your product yourself."},
     "GCC customs union (ICP UAE page); Oman Customs Tariff 2026", "https://icp.gov.ae/en/customs-union-for-gcc"),
    ("Ease of doing business (World Bank Doing Business 2020 rank, of 190)", {c: str(r) for c, r in DB2020_RANK.items()},
     "World Bank Doing Business 2020 (the last edition; the series is not updated). B-READY, its successor, has no published score for these five yet; see the next row.", "https://www.worldbank.org/en/programs/business-enabling-environment"),
    ("B-READY (World Bank successor to Doing Business): edition covering the economy", {c: e for c, (e, _n) in _BREADY.items()},
     "World Bank covered-economies page, read 15 Dec 2026. No published B-READY score for these five yet; B-READY gives pillar and topic scores, not one overall rank.", "https://www.worldbank.org/en/businessready/about-us/covered-economies"),
]

OBJECTIVE_PARAMS = [  # name, direction of "better", source for auto score
    ("Lower company tax", "low"), ("Lower VAT or GST", "low"), ("Market size (GDP)", "high"), ("Market growth", "high"),
    ("Income per person (buying power)", "high"), ("Ease of business (Doing Business 2020)", "low_rank"), ("Tax treaty with your home country", "yes"),
]
JUDGMENT_PARAMS = ["Government support and subsidy", "Policy stability", "Market openness to your product", "Export opportunity from there"]


def _scale(values: dict, better: str) -> dict:
    """Score 1 to 5 from the spread of the five countries. Log scale for size."""
    xs = {k: v for k, v in values.items() if v is not None}
    if not xs:
        return {}
    f = (lambda v: math.log10(v)) if better == "high_log" else (lambda v: v)
    ys = {k: f(v) for k, v in xs.items()}
    lo, hi = min(ys.values()), max(ys.values())
    out = {}
    for k, y in ys.items():
        z = 0.5 if hi == lo else (y - lo) / (hi - lo)
        out[k] = round(1 + 4 * (1 - z if better in ("low", "low_rank") else z), 2)
    return out


def dtaa_with_home(home: str) -> dict:
    """True / None per country for a treaty with the user's home country. Only India-Oman, India-UAE, India-KSA and India-China treaties were read."""
    if home == "India":
        return {"Oman": True, "UAE": True, "Saudi Arabia": True, "India": None, "China": True}
    return {"Oman": None, "UAE": None, "Saudi Arabia": None, "India": True, "China": None}   # Oman's other treaties not read


def auto_scores(home: str) -> pd.DataFrame:
    rows = {
        "Lower company tax": _scale(CIT, "low"),
        "Lower VAT or GST": _scale(VAT, "low"),
        "Market size (GDP)": _scale(NUMERIC["GDP (US$ billion, 2024)"], "high_log"),
        "Market growth": _scale(NUMERIC["GDP growth (%, 2024)"], "high"),
        "Income per person (buying power)": _scale(NUMERIC["GDP per person (US$, 2024)"], "high_log"),
        "Ease of business (Doing Business 2020)": _scale({k: float(v) for k, v in DB2020_RANK.items()}, "low_rank"),
    }
    dt_ = dtaa_with_home(home)
    rows["Tax treaty with your home country"] = {c: (5.0 if v else None) for c, v in dt_.items() if c != home} | ({home: None})
    return pd.DataFrame(rows).T.reindex(columns=COUNTRIES).astype(float)


def weighted_total(scores: pd.DataFrame, weights: dict) -> pd.Series:
    """Weighted average on a 1 to 5 scale then 0 to 100. A parameter with no score for a country is left out for that country (not guessed)."""
    out = {}
    for c in scores.columns:
        num = den = 0.0
        for p, w in weights.items():
            if p in scores.index:
                v = scores.loc[p, c]
                if v is not None and not pd.isna(v) and w > 0:
                    num += float(v) * w
                    den += w
        out[c] = round((num / den - 1) / 4 * 100, 1) if den else None
    return pd.Series(out)


def economics(country: str, price: float, units: float, unit_cost: float, freight: float, duty_pct: float, fixed: float, tax_rate_pct: float) -> dict:
    """Simple profit per country from the user's own inputs. Duty is charged on the imported cost plus freight (CIF). VAT or GST is a pass-through and is left out."""
    landed = unit_cost + freight
    duty = landed * duty_pct / 100.0
    unit_margin = price - landed - duty
    pbt = unit_margin * units - fixed
    tax = max(pbt, 0.0) * tax_rate_pct / 100.0
    pat = pbt - tax
    revenue = price * units
    return dict(country=country, unit_margin=round(unit_margin, 2), margin_pct=round(unit_margin / price * 100, 1) if price else None,
                profit_before_tax=round(pbt, 2), tax=round(tax, 2), profit_after_tax=round(pat, 2), net_margin_pct=round(pat / revenue * 100, 1) if revenue else None)


# ----------------------------------------------------------------------------- passport action pack
def passport_steps(direction: str) -> dict:
    """Checklist for goods. Each step: (key, text, in-app place, source note)."""
    pre = [("hs", "Confirm the 6-digit HS code and tariff line", "Product or service", "Tool"),
           ("origin", "Run the origin check and keep the figures (cost statement if value addition is used)", "Check eligibility", "CEPA Ch 3; Notification 48/2026"),
           ("direct", "Confirm the goods will ship directly", "Check eligibility", "CEPA Ch 3"),
           ("poo", "Prepare the proof of origin (Certificate of Origin template)", "CEPA Passport", "CEPA Ch 3"),
           ("licence", "Check prohibitions, quotas and licences", "Product or service", "Tool; DGFT notices")]
    clr = [("poo_doc", "Proof of origin showing the 6-digit HS code and origin criterion (WO or PSR)", "CEPA Passport", "CEPA Ch 3"),
           ("inv", "Commercial invoice and packing list (standard shipping documents)", "Tax and invoicing", "Standard practice"),
           ("tdoc", "Transport document", "", "Standard practice"),
           ("claim", "Importer claims the CEPA rate on the customs declaration", "", "Customs procedure")]
    if direction == "Oman to India":
        clr.append(("code861020", "Declare supporting document code 861020 in the Bill of Entry to claim the benefit", "", "CBIC ICES Advisory 33/2026"))
    post = [("keep", "Keep origin records for 5 years", "", "CEPA Ch 3"),
            ("reply", "Reply to any origin verification request within 10 working days", "", "CEPA Ch 3"),
            ("valid", "Track the proof of origin validity (12 months)", "CEPA Passport", "CEPA Ch 3")]
    return {"Before shipping": pre, "At clearance": clr, "After clearance": post}


def item_actions(item: dict, direction: str) -> list[str]:
    """Item-specific actions from the data of the selected product. item: product, hs6, origin_rule, flags, benefit."""
    acts = []
    rule = str(item.get("origin_rule", ""))
    if rule.startswith("WO"):
        acts.append("Origin criterion is wholly obtained (WO): collect evidence that the goods are wholly obtained (for example farm, mine or catch records).")
    if "VA" in rule:
        acts.append(f"Origin rule is {rule}: prepare a cost statement showing the value-added share, and keep the bill of materials.")
    if "CTH" in rule or "CTSH" in rule or "CC" in rule.split():
        acts.append("Tariff-shift element: list every non-originating input with its HS code, to show the required shift.")
    if "Melt and pour" in rule:
        acts.append("Melt-and-pour rule: keep the foundry or smelter record showing where the metal was melted and poured.")
    for f in item.get("flags", []) or []:
        fl = str(f).lower()
        if "quota" in fl or "trq" in fl:
            acts.append("A tariff rate quota applies: obtain the quota authorisation before shipping (India: DGFT Import Management System, Tariff Rate Quota).")
        elif "prohibit" in fl:
            acts.append("A prohibition is flagged for this line: confirm with customs which lines are prohibited before you ship.")
        elif "excluded" in fl or "mixed" in fl:
            acts.append("Some lines are excluded: confirm the exact 8-digit tariff line before you claim the CEPA rate.")
    if item.get("benefit") == "none":
        acts.append("No CEPA reduction is shown for this line: the normal duty applies, so a proof of origin gives no duty benefit.")
    if item.get("benefit") == "blocked":
        acts.append("Import is prohibited: do not ship until the authority confirms otherwise.")
    return acts


def working_days_after(start: dt.date, n: int) -> dt.date:
    d, c = start, 0
    while c < n:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            c += 1
    return d


def add_years(d: dt.date, n: int) -> dt.date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:
        return d.replace(year=d.year + n, day=28)


def readiness(done: dict[str, int], totals: dict[str, int]) -> tuple[str, str]:
    """Overall status and the next action from ticks per group."""
    pre_ok = done.get("Before shipping", 0) == totals.get("Before shipping", 1)
    clr_ok = done.get("At clearance", 0) == totals.get("At clearance", 1)
    post_ok = done.get("After clearance", 0) == totals.get("After clearance", 1)
    if not pre_ok:
        left = totals["Before shipping"] - done.get("Before shipping", 0)
        return "Not ready to ship", f"{left} step(s) before shipping are still open."
    if not clr_ok:
        left = totals["At clearance"] - done.get("At clearance", 0)
        return "Ready to ship; clearance papers open", f"{left} clearance step(s) are still open."
    if not post_ok:
        return "Cleared; follow-up open", "Keep records, track validity and be ready for a verification request."
    return "All steps done", "Keep the file for 5 years."


# ----------------------------------------------------------------------------- legend, glossary, guardrails
GLOSSARY = [
    ("HS code", "Harmonized System: the international 6-digit product code. Countries add digits (India 8, Oman 12) for their own tariff lines."),
    ("Tariff line", "One row of a country's customs tariff, with its own duty rate."),
    ("MFN duty", "Most-favoured-nation duty: the normal duty before the CEPA reduction."),
    ("CEPA", "Comprehensive Economic Partnership Agreement between India and Oman, in force from 1 June 2026."),
    ("Proof of origin", "The certificate or declaration that shows the goods qualify as originating, needed to claim the CEPA rate."),
    ("WO", "Wholly obtained: goods fully grown, mined, caught or made in the Party."),
    ("CC / CTH / CTSH", "Change of chapter, heading or subheading: the non-originating inputs must move to a different chapter, heading or subheading from the final product."),
    ("VA (value addition)", "A minimum share of the product's value that must be added in the Party, for example VA 40%."),
    ("PSR", "Product-specific rule: the origin rule written for a particular HS line."),
    ("De minimis", "A small share (10% in this CEPA) of non-originating material that is allowed even if it fails the shift rule."),
    ("TEI / TEP / TR / EXC / TRQ", "Tariff Elimination Immediate; Tariff Elimination Phased; Tariff Reduction; Exclusion; Tariff Rate Quota (Annex 2A legend)."),
    ("TRQ", "Tariff rate quota: a lower duty applies only up to a set quantity."),
    ("ICES 861020", "India's customs system (ICES) supporting-document code the importer declares to claim the CEPA benefit on Omani goods (CBIC Advisory 33/2026)."),
    ("CAROTAR", "Indian rules for checking origin claims under trade agreements; they set the importer's duties and the verification process."),
    ("IGST / GST", "India's goods and services tax; IGST is charged on imports on top of customs duty."),
    ("VAT", "Oman's value added tax (5%), charged on imports and local supplies."),
    ("WHT", "Withholding tax: tax deducted from a payment to a non-resident."),
    ("DTAA", "Double taxation avoidance agreement: a treaty that stops the same income being taxed twice."),
    ("CPC", "Central Product Classification: the code list used for services sectors."),
    ("Mode 1 to 4", "Four ways to supply a service: 1 cross-border, 2 consumption abroad, 3 commercial presence (a local company), 4 movement of people."),
    ("GI", "Geographical Indication: a name that identifies a product from a place (for example a regional craft or food)."),
    ("CIF / FOB", "Cost, insurance and freight / free on board: price terms. Customs duty is normally charged on the CIF value."),
    ("Incoterms", "International trade terms (EXW, FOB, CIF, DDP and others) that say who pays freight, insurance and duty."),
    ("RoDTEP", "India's scheme refunding embedded taxes on exports, extended to 31 Dec 2026."),
]

LETTER_MEANING_FOR_YOU = {
    "A": "Oman's duty on this Indian product is zero from 1 June 2026. A proof of origin is needed to claim it.",
    "B": "Duty falls to zero in equal steps over 5 years (to 1 June 2030). The duty today is the stepped rate.",
    "C": "Duty falls to zero in steps over 10 years (to 1 June 2035).",
    "E": "Oman prohibits import of this product. There is no CEPA benefit to claim.",
    "X": "Excluded from the CEPA reduction. The normal duty applies.",
    "X or E": "Some lines are excluded (X) and some prohibited (E). Check the exact 12-digit line.",
    "A (some lines E)": "Duty removed, but some lines (for example shopping and waste bags) are prohibited (E).",
}

INDIA_MODALITY_LEGEND = [
    ("TEI", "Tariff Elimination Immediate", "Duty is removed from the start."),
    ("TEP", "Tariff Elimination Phased", "Duty falls to zero over the stated years (for example TEP 5y)."),
    ("TR", "Tariff Reduction", "Duty is cut by a set share or to a set rate. Written in this tool's data as TR50 5y for a 50% cut over 5 years."),
    ("EXC", "Exclusion", "Excluded from the CEPA reduction: the normal duty applies."),
    ("TRQ", "Tariff Rate Quota", "A lower duty applies only up to a quota; apply for the authorisation first."),
    ("x2, x3 ...", "Several 8-digit lines", "The number shows how many 8-digit lines under the 6-digit code follow that modality."),
]

BADGE_LEGEND = [
    ("Duty removed", "Duty is zero from 1 June 2026.", "Product tab"),
    ("Phased to zero", "Duty falls to zero by the date shown.", "Product tab"),
    ("Excluded", "No CEPA reduction.", "Product tab"),
    ("Prohibited", "Import prohibited.", "Product tab"),
    ("Check the line", "The tool cannot decide; check the exact tariff line.", "Product tab"),
]

ORIGIN_LEGEND = [("WO", "Wholly obtained"), ("CC", "Change of chapter"), ("CTH", "Change of tariff heading"), ("CTSH", "Change of tariff subheading"),
                 ("VA(X)", "Value addition of at least X%"), ("Melt and pour", "Metal melted and poured in the Parties")]

STATUS_LEGEND = [("Live", "Works on stored, verified data."), ("Partial", "Works for part of the cases; the rest says what is missing."), ("Shell", "Screen and logic are in place; the data or the live connection is not.")]

GUARDRAILS = [
    ("Numbers come from stored data", "The AI never sets a duty, a rate or an amount. Every number is read from the verified data or typed by you."),
    ("You confirm the tariff line", "The tool suggests a line; you confirm it. A wrong line gives a wrong rate."),
    ("Source and date on every result", "Each result shows its source and the date it was read."),
    ("No benefit shown for E or X lines", "Prohibited and excluded lines never show a CEPA saving."),
    ("Not verified is shown as not verified", "If a figure was not read from an official source, the tool says so. It does not estimate."),
    ("Your inputs stay yours", "Base duty, exchange rates, freight, IGST and VAT are entered by you. Nothing you type is stored as an invoice."),
    ("Nothing is sent for you", "The tool prepares notes and checklists. You send them and you file with the authority."),
    ("Rejected sources are not used", "Sources found unreliable or not official were removed and are not used."),
]

DISCLAIMERS = [
    "Demonstration only. This is not legal, tax, customs or investment advice.",
    "Rates, rules and thresholds change. Check the official source and the notification in force on the date of your shipment or decision.",
    "The tool covers the top 100 goods lines each way and the sectors in the services schedules. Other products show no rate.",
    "Phasing steps are indicative. The notified rate on the date of import is the one that counts.",
    "Results depend on what you enter. Check every input.",
    "The start-up comparison uses public figures and your own judgment scores. It is a screening aid, not a recommendation to invest.",
    "Third-party summaries (for example PwC and Deloitte tax summaries) are used where an official page was not available; the official law prevails.",
    "Hindi and Arabic text are first drafts and need review by native speakers.",
    "The tool does not file, send, pay or register anything for you.",
    "Do not enter personal data, passwords or bank details.",
]


def legend_counts(exports: pd.DataFrame, imports: pd.DataFrame) -> pd.DataFrame:
    """How many of the 100 export lines fall under each letter (India to Oman), from the data."""
    ex = exports.copy()
    vc = ex["ind_letter"].value_counts()
    rows = []
    for k in ["A", "B", "C", "E", "X", "X or E", "A (some lines E)"]:
        rows.append(dict(Letter=k, Meaning=ex.loc[ex["ind_letter"] == k, "letter_meaning"].iloc[0] if k in vc else "", **{"What it means for you": LETTER_MEANING_FOR_YOU[k]}, **{"Lines in the sample": int(vc.get(k, 0))}))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- sources register
OFFICIAL_HOSTS = ("gov.in", "gov.om", "gov.sa", "gov.ae", "gov.cn", "u.ae", "tax.gov.ae", "worldbank.org", "ifrs.org", "egazette.gov.in", "incometaxindia.gov.in", "icp.gov.ae", "oecd.org")


def host_of(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc.replace("www.", "")


def build_sources_register(guides: pd.DataFrame, reviews: pd.DataFrame, links: dict, extra: list[tuple[str, str, str]], data_sources: list[str]) -> pd.DataFrame:
    """One row per source actually used by the app: where it appears and its type. Counted by code, not by hand."""
    rows = []
    for s in data_sources:
        rows.append(dict(Source=s, Where="Data columns (rates and rules)", Link="", Type="Official"))
    for k, lst in links.items():
        for lab, url in lst:
            rows.append(dict(Source=lab, Where="Product tab links", Link=url, Type="Official" if _is_official(url) else "Trusted or private copy"))
    if guides is not None and not guides.empty:
        for _, r in guides.iterrows():
            u = r.get("source_url")
            if isinstance(u, str) and u.startswith("http"):
                rows.append(dict(Source=str(r["source_label"]), Where=f"Guide {r['ref']}", Link=u, Type="Official" if _is_official(u) else "Trusted or news"))
    if reviews is not None and not reviews.empty:
        for _, r in reviews.iterrows():
            rows.append(dict(Source=str(r["sources_read"])[:160], Where=f"Guide review {r['ref']}", Link="", Type="Read for the review"))
    for lab, url, where in extra:
        rows.append(dict(Source=lab, Where=where, Link=url, Type="Official" if _is_official(url) else "Trusted"))
    df = pd.DataFrame(rows)
    return df.drop_duplicates(subset=["Source", "Where"]).reset_index(drop=True)


def _is_official(url: str) -> bool:
    h = host_of(url)
    return any(h.endswith(x) for x in OFFICIAL_HOSTS)


def extra_sources() -> list[tuple[str, str, str]]:
    out = [(NUMERIC_SRC[0], NUMERIC_SRC[1], "B12 comparison")]
    for p, _vals, lab, url in FACTS:
        out.append((f"{p}: {lab}", url, "B12 comparison"))
    seen = set()
    for b in BARRIERS:
        for lab, url in b["where"]:
            if url not in seen:
                seen.add(url)
                out.append((lab, url, "B10 barrier guide"))
    return out


# ----------------------------------------------------------------------------- features page
TAB_OF = {"All tabs": "tab_overview", "Goods": "tab_goods", "Services": "tab_goods", "Check eligibility": "tab_elig", "CEPA Passport": "tab_pass",
          "Tax and invoicing": "tab_tax", "Business hub": "tab_hub", "CEPA Library": "tab_lib", "Help": "tab_help", "Admin": None}


# ----------------------------------------------------------------------------- action pack download
def build_action_pack_xlsx(rows: list[dict], dates: list[tuple[str, str]], title: str) -> bytes:
    """Excel file of the checklist (Item, Direction, Stage, Step, Source, Status) and the key dates. The user's ticks only; nothing is sent anywhere."""
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = "Checklist"
    head = ["Item", "Direction", "Stage", "Step", "Source or basis", "Status"]
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13)
    ws.append(head)
    for c in ws[2]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0B1F3A")
    for r in rows:
        ws.append([r["item"], r["direction"], r["stage"], r["step"], r["source"], "Done" if r["done"] else "Open"])
    for col, w in zip("ABCDEF", (34, 16, 18, 80, 36, 10)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=3):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    w2 = wb.create_sheet("Key dates")
    w2.append(["Date", "Meaning"])
    for c in w2[1]:
        c.font = Font(bold=True)
    for a, b in dates:
        w2.append([a, b])
    w2.column_dimensions["A"].width = 20
    w2.column_dimensions["B"].width = 90
    w3 = wb.create_sheet("Notes")
    w3.append(["Demonstration only, not legal, tax or customs advice. Prepared with CEPA Finder on " + dt.date.today().isoformat() + ". Check the official source for each step."])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def modality_counts(imports: pd.DataFrame) -> dict:
    """How many of the 100 Oman-to-India lines carry each Annex 2A modality (a line can carry several)."""
    col = imports["annex2a_modality"].astype(str)
    return {k: int(col.str.contains(r"\b" + k, regex=True).sum()) for k in ("TEI", "TEP", "TR", "EXC")}
