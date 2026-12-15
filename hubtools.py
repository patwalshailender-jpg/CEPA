"""Tools behind the eight cards that were guide-only: G11, T8, B2, B8, B13, B15, B16, B17.

Every rule, step and figure in this file was read on an official page on 15 Dec 2026; the page is named next to it.
Nothing here sets a number for the user: the EPCG tool multiplies a figure the user enters by the factor in the Foreign Trade Policy.
Where a detail was not found on an official page, the text says so rather than filling it in.
"""
from __future__ import annotations

import pathlib
import re
import unicodedata

import pandas as pd
from rapidfuzz import fuzz, process

DATA_DIR = pathlib.Path(__file__).resolve().parent / "data"

U = {
    "gi_list": "https://ipindia.gov.in/frontend/pdf/gi/registered/Total_Registered_GI_details_of_GI_Application_in_India.pdf",
    "gi_status": "https://search.ipindia.gov.in/GIRPublic/",
    "gi_steps": "https://www.ipindia.gov.in/pages/gi/learn/filing-process-step-by-step",
    "gi_forms": "https://www.ipindia.gov.in/geographical-indications-before-you-apply-forms",
    "gi_form1": "https://ipindia.gov.in/writereaddata/Portal/IPOFormUpload/1_66_1/Form-gi-01.pdf",
    "gi_guidelines": "https://www.ipindia.gov.in/pages/gi/learn/application-filing-guidelines",
    "gi_act": "https://www.ipindia.gov.in/pages/gi/learn/gi-act-1999",
    "gi_rules": "https://ipindia.gov.in/geographical-acts",
    "gi_users": "https://ipindia.gov.in/writereaddata/Portal/Images/pdf/Details_of_GI_Authorised_User_Applications_Registered.pdf",
    "oman_gi_law": "https://www.wipo.int/wipolex/en/legislation/details/3380",
    "oman_gi_news": "https://tejarah.gov.om/en/media/news/urfnl8hio5kbgmwxgd3iwn59",
    "oman_gi_news2": "https://omannews.gov.om/topics/en/80/show/127978",
    "eu_frankincense": "https://inenuitvoer.sdu.nl/content/CELEX-32026R2509-20261203-ENG",
    "wipo_geneva": "https://www.wipo.int/en/web/lisbon-system/w/news/2021/news_0006",
    "ftp5": "https://content.dgft.gov.in/Website/Chapter_5_Revised_FTP_v1.2.2.pdf",
    "epcg_portal": "https://www.dgft.gov.in/CP?opt=epcg",
    "rd38": "https://opaz.gov.om/upload/files/decisions/Royal_Decree38_2025_Issuing_the_law_of_Special_Economic_Zones_and_Free_Zones_English.pdf",
    "cdsco_import": "https://cdsco.gov.in/opencms/opencms/en/Import-Registration",
    "cdsco_guidance": "https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/import-registration/Final-guidance-Rev-1-Dated-04.08.2026.pdf",
    "drugs_rules": "https://cdsco.gov.in/opencms/resources/UploadCDSCOWeb/2022/drug_rules/Drugs%20Rules%201945_2024%2009.pdf",
    "cdsco_mdr_faq": "https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/mdfaq24.pdf",
    "cdsco_nd_faq": "https://cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/New-Drugs/FAQs/faqonndandctRules24set25.pdf",
    "moh_product": "https://www.moh.gov.om/en/services/businesses/drug-safety-center/request-for-registration-of-pharmaceutical-product",
    "moh_company": "https://moh.gov.om/en/services/businesses/drug-safety-center/request-for-registration-of-pharmaceutical-company/",
    "moh_dsc": "https://www.moh.gov.om/en/hospitals-directorates/directorates-and-centers-at-hq/drug-safety-center",
    "moh_clearance": "https://moh.gov.om/en/services/businesses/drug-safety-center/clearance-of-medicine/",
    "moh_health": "https://moh.gov.om/en/services/businesses/drug-safety-center/request-for-registration-of-health-products",
    "moh_guideline": "https://www.moh.gov.om/media/zwlfchwk/guideline-on-oman-regulatory-framework-for-medicial-company-and-products-approval-1.pdf",
    "closed_209": "https://qanoon.om/p/2020/mociip20200209/",
    "closed_364": "https://qanoon.om/p/2023/mociip20230364/",
    "closed_435": "https://qanoon.om/p/2024/mociip20240435",
    "mca_spice_faq": "http://www.mca.gov.in/content/mca/global/en/help-faq/faqs/company-services/incorporation.html",
    "mca_spice_kit": "https://www.mca.gov.in/content/dam/mca-aem-forms/instructionkits/Instruction%20Kit_SPICe%20+%20Part%20B.pdf",
    "mca_pubco": "https://www.mca.gov.in/content/dam/mca/pdf/mca-services/company-e-filing/incorporation-change-services/Incorporating%20a%20Public%20Limited%20Company%20in%20India.pdf",
    "cv_rules": "https://taxinformation.cbic.gov.in/content-page/explore-rules/1000825/1000002",
    "oman_cv": "https://www.wto.org/english/thewto_e/acc_e/omn_e/WTACCOMN25_LEG_1.pdf",
    "oman_itl": "https://tms.taxoman.gov.om/portal/documents/20126/1455220/income+tax+law+english.pdf",
    "dtaa_oman": "https://incometaxindia.gov.in/DTAA/108690000000000067.htm",
    "dtaa_notif": "https://incometaxindia.gov.in/w/notification-no.-69/2025-f.-no.-501/6/1991-ftd-ii-/-s.o.-2858-e-",
    "oman_dta": "https://tms.taxoman.gov.om/portal/double-tax-agreements",
}


# --------------------------------------------------------------------------------------- loaders
def _load(name: str, columns: list[str]) -> pd.DataFrame:
    """CSV first; if the file is missing or unreadable, the built-in copy in embedded_data.py; never raises."""
    try:
        return pd.read_csv(DATA_DIR / f"{name}.csv", dtype=str, keep_default_na=False)
    except Exception:
        pass
    try:
        from embedded_data import EMBEDDED
        rows = EMBEDDED.get(name)
        if rows:
            return pd.DataFrame(rows, dtype=str)
    except Exception:
        pass
    return pd.DataFrame(columns=columns)


def load_india_gi() -> pd.DataFrame:
    return _load("india_gi", ["serial", "application_no", "name", "category", "state_or_country", "origin"])


def load_closed_activities() -> pd.DataFrame:
    return _load("oman_closed_activities", ["no", "code", "activity_arabic", "activity_english_gloss", "decision"])


# --------------------------------------------------------------------------------------- B13 / B15 GI directory and checker
INDIA_GI_LIST_DATE = "7 Jan 2026"

OMAN_GI = [dict(
    name="Omani frankincense (اللبان العُماني)", country="Oman", product="Frankincense natural aromatic resin derived from Boswellia sacra trees",
    status="Recorded as a Geographical Indication in the WIPO International Register under the Geneva Act of the Lisbon Agreement (WIPO notified the European Commission on 27 Mar 2026). "
           "Protected in the EU by Commission Implementing Regulation (EU) 2026/2509 of 12 Nov 2026.",
    sources=[("Ministry of Commerce, Industry and Investment Promotion, 20 Apr 2026", U["oman_gi_news"]),
             ("Commission Implementing Regulation (EU) 2026/2509", U["eu_frankincense"])])]

OMAN_GI_NOTE = ("Only one Omani GI was found on official pages: Omani frankincense. Oman's Law on the Protection of Geographical Indications (Royal Decree 40/2000) protects a GI "
                "whether or not it is registered (Art 3(a)), and no public register of national GI entries was found. WIPO named Al-Jabali goats and the Al-Saidi dagger (khanjar) as products "
                "that could be protected; that is not a registration.")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s).strip()


def gi_search(query: str, df: pd.DataFrame, limit: int = 12, min_score: int = 60) -> pd.DataFrame:
    """Fuzzy search of the IP India list by GI name; returns the best rows with a score."""
    q = _norm(query)
    if not q:
        return df.head(0).assign(score=[])
    names = [_norm(n) for n in df["name"]]
    hits = process.extract(q, names, scorer=fuzz.WRatio, limit=limit * 2)
    rows = []
    for _, score, idx in hits:
        if score >= min_score:
            r = df.iloc[idx].to_dict()
            r["score"] = int(round(score))
            rows.append(r)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    return out.sort_values("score", ascending=False).head(limit).reset_index(drop=True)


def gi_check(query: str, df: pd.DataFrame) -> dict:
    """Answer 'is this name on the IP India list?'. Never says a product is not a GI: it says it is not on the list read."""
    q = _norm(query)
    if not q:
        return dict(verdict="empty", rows=pd.DataFrame(), message="Type a product name.")
    for ent in OMAN_GI:
        if "frankincense" in q and "oman" in q or q in ("omani frankincense", "frankincense oman"):
            return dict(verdict="oman", rows=pd.DataFrame(), message=ent["name"] + ": " + ent["status"], oman=ent)
    exact = df[df["name"].map(_norm) == q]
    if not exact.empty:
        return dict(verdict="listed", rows=exact.assign(score=100).reset_index(drop=True),
                    message=f"Listed in the IP India register of GIs (list dated {INDIA_GI_LIST_DATE}). Confirm the current status and authorised users on the Registry's own search.")
    close = gi_search(query, df, limit=8, min_score=72)
    if not close.empty:
        return dict(verdict="close", rows=close,
                    message="No exact entry, but similar names are listed. A GI name is registered as written; check the Registry before using any of these names.")
    return dict(verdict="not_found", rows=pd.DataFrame(),
                message=f"No match in the IP India list dated {INDIA_GI_LIST_DATE}. This does not prove the product is not a GI: applications registered after that date are not in the list. "
                        "Check the Registry's status search, and do not call the product a GI product until it is confirmed.")


def gi_summary(df: pd.DataFrame) -> pd.DataFrame:
    ind = df[df["origin"] == "Indian GI"]
    t = ind.groupby("category").size().rename("registered GIs").reset_index()
    return t.sort_values("registered GIs", ascending=False)


# --------------------------------------------------------------------------------------- B17 registration guide and B16 export guide
GI_INDIA_STEPS = [
    ("Who may apply", "An association of persons or producers, or an organisation or authority established by or under law, that represents the producers of the goods; the application carries an affidavit on how the applicant represents them (GI Act 1999, s.11; IP India step 1).", U["gi_steps"]),
    ("Prepare the application", "Form GI-1: GI-1(A) for one class, GI-1(B) for a convention country, GI-1(C) for different classes, GI-1(D). Attach the Statement of Case, the special characteristics and standards, certified map(s) of the area, and the inspection structure if there is one. IP India pages differ on the number of copies of the map and of the application (duplicate or triplicate): confirm with the Registry.", U["gi_forms"]),
    ("File at the Registry", "Send to the Geographical Indications Registry, Intellectual Property Office Building, Industrial Estate, G.S.T Road, Guindy, Chennai 600032 (tel 044-22502030). An address for service in India is needed, through a legal practitioner or registered agent.", U["gi_steps"]),
    ("Scrutiny and examination", "The Examiner checks the application; deficiencies are to be remedied within one month; a consultative group of experts examines the Statement of Case.", U["gi_steps"]),
    ("Show cause notice", "If the Registrar objects, reply within two months or ask for a hearing; an appeal request is made within one month.", U["gi_steps"]),
    ("Publication", "An accepted application is published in the GI Journal within three months of acceptance.", U["gi_steps"]),
    ("Opposition", "Opposition within three months of publication, extendable by one month (Form GI-2(C)); counter-statement within two months (Form GI-2(B)).", U["gi_steps"]),
    ("Registration", "If accepted, the GI is registered and a certificate is issued; the date of filing is deemed the date of registration.", U["gi_steps"]),
    ("Validity and renewal", "A registration is valid for 10 years and is renewed in Form GI-4(A); restoration is Form GI-4(B).", U["gi_steps"]),
    ("Authorised users", "A producer of the registered goods applies jointly with the registered proprietor in Form GI-3(A); renewal is Form GI-3(B). Authorised users are entered in Part B of the register (GI Act s.17; GI Rules 2002, rule 56).", U["gi_users"]),
    ("Appeal", "An appeal against the Registrar's decision lies to the High Court.", U["gi_steps"]),
]
GI_INDIA_FEE_NOTE = ("Fee conflict on IP India's own pages: Form GI-1 prints Rs 5,000 per application (Rs 5,000 per class for forms C and D), while IP India's Application Filing Guidelines page says Rs 1,000. "
                     "Confirm the fee with the Registry before paying. Renewal and authorised-user fees were not read.")

GI_OMAN_STEPS = [
    ("What the law says", "Oman's Law on the Protection of Geographical Indications (Royal Decree 40/2000) protects a GI whether it is registered or not (Art 3(a)). A register of geographical indications is kept by the competent administration of the Ministry.", U["oman_gi_law"]),
    ("Application route", "As read on 14 Dec 2026 in the Oman law text on WIPO Lex (Arts 52 and 53): producers in the named area apply to the Registrar; an accepted application is published in the Official Gazette, opposition is allowed, and then it is registered. Check the article numbers against the text, because the same page was read in two sittings.", U["oman_gi_law"]),
    ("Misleading use", "Using a GI in a way that misleads, including with words such as kind, style or imitation, is prohibited (Art 5).", U["oman_gi_law"]),
    ("Filing, examination, registration, publication and fees", "These are set by the Regulations under the Law. The Regulations and the fee schedule were not found on an official page. Ask the National Office of Intellectual Property, Ministry of Commerce, Industry and Investment Promotion.", U["oman_gi_law"]),
    ("International route", "Oman acceded to the Geneva Act of the Lisbon Agreement (in force for Oman on 30 Jun 2021). Omani frankincense was registered through it in 2026, so it is protected in the other contracting parties.", U["wipo_geneva"]),
]

GI_EXPORT_STEPS = [
    ("Confirm the GI status of your product", "India: search the IP India list or the Registry's status search (B15). Oman: only Omani frankincense was found registered (B13).", U["gi_status"]),
    ("Confirm you may use the name", "India: authorised users are entered in Part B of the register; ask the registered proprietor to apply for you (B17). Oman: the law protects registered and unregistered GIs; use of a GI that misleads is prohibited (Art 5).", U["gi_users"]),
    ("Find the HS code and the CEPA duty", "Use the goods search in this app (HS code, base duty, CEPA duty, phasing and the origin rule).", ""),
    ("Prepare the CEPA proof of origin", "Follow the CEPA Passport tab: certificate of origin in English, under Notification 48/2026-Customs (N.T.).", ""),
    ("Check protection in the destination market", "Omani frankincense is protected in the EU by Regulation (EU) 2026/2509. For other destinations protection depends on that market's law; it was not researched here.", U["eu_frankincense"]),
    ("Labelling and proof of authenticity", "No GI-specific labelling or authenticity rule was found in the pages read. Use the registered name exactly as registered and ask the Registry (India) or the National Office of Intellectual Property (Oman) for the written rule that applies to your product.", ""),
]


# --------------------------------------------------------------------------------------- T8 export benefits
EPCG_CASES = {
    "standard": dict(label="Standard EPCG authorisation", factor=6.0, para="FTP 5.01(b)", note="Export obligation (EO) is 6 times the duties, taxes and cess saved, to be fulfilled within 6 years from the date of the authorisation."),
    "indigenous": dict(label="Capital goods sourced in India", factor=4.5, para="FTP 5.04(d)", note="Specific EO is 25% less than under 5.01 (that is 4.5 times). The average export obligation is unchanged. For domestic sourcing the EO is worked on notional duty (para 5.08)."),
    "green": dict(label="Green Technology Products", factor=4.5, para="FTP 5.10", note="Specific EO is 75% of the standard (4.5 times). The product list is in Handbook of Procedures para 5.26."),
    "north_east": dict(label="Unit in the North East, Jammu and Kashmir or Ladakh", factor=1.5, para="FTP 5.11", note="Specific EO is 25% of the standard (1.5 times) for units in Arunachal Pradesh, Assam, Manipur, Meghalaya, Mizoram, Nagaland, Sikkim, Tripura, Jammu and Kashmir and Ladakh."),
}


def epcg_obligation(duty_saved_inr: float, case: str = "standard") -> dict:
    """Specific export obligation = duty saved (entered by the user) x factor from FTP chapter 5.
    Only one of paras 5.04(d), 5.09, 5.10 and 5.11 can be used on one authorisation (5.04(l))."""
    if duty_saved_inr is None or duty_saved_inr < 0:
        raise ValueError("duty saved must be zero or more")
    c = EPCG_CASES[case]
    eo = round(float(duty_saved_inr) * c["factor"], 2)
    return dict(case=case, label=c["label"], factor=c["factor"], paragraph=c["para"], note=c["note"], duty_saved=float(duty_saved_inr),
                specific_eo=eo, block1_minimum=round(eo * 0.5, 2), block1_years=4, total_years=6,
                early_fulfilment_75pct=round(eo * 0.75, 2))


EPCG_NOTES = [
    ("What it allows", "Import of capital goods (except the negative list in Appendix 5F) for pre-production, production and post-production at zero customs duty; for physical exports IGST and compensation cess are also exempt (FTP 5.01(a))."),
    ("Who may apply", "Manufacturer exporters with or without supporting manufacturers, merchant exporters tied to supporting manufacturers, service providers, and certified Common Service Providers on the conditions given (FTP 5.02). An IEC is needed and the application is made on the DGFT portal."),
    ("Validity of the authorisation", "Imports are allowed for 24 months from the date of the authorisation; revalidation is not permitted (FTP 5.01(d))."),
    ("Actual user condition", "The imported capital goods stay under the actual user condition until the export obligation is complete and the EODC is issued (FTP 5.03)."),
    ("Average export obligation", "On top of the specific obligation, the average of exports of the same and similar products in the three preceding licensing years has to be maintained; only exports above that average count (FTP 5.04(c))."),
    ("Blocks", "DGFT's EPCG FAQ: at least 50% of the specific obligation in the first block (4 years) and the rest in the second block (2 years). Extension of the first block needs a request within 6 months of its expiry and a composition fee of Rs 5,000 (duty saved up to Rs 2 crore), Rs 10,000 (above 2 up to 10 crore) or Rs 15,000 (above 10 crore) (HBP 5.13(c))."),
    ("Early fulfilment", "If at least 75% of the specific obligation and 100% of the average obligation are met in half the period or less, the rest is condoned (FTP 5.09)."),
    ("Only one reduction", "Only one of paras 5.04(d), 5.09, 5.10 and 5.11 applies to one authorisation (FTP 5.04(l))."),
    ("GST on exports", "Zero-rating of exports under IGST is covered in the T4 tool (IGST Act and CGST rule 96A); it is not repeated here."),
]

OMAN_ZONE_BENEFITS = [
    ("Ownership", "The capital of the operator, the enterprise and the real estate developer may be wholly owned by non-Omanis.", "Art 8"),
    ("Minimum capital", "The board may exempt an enterprise or developer from the minimum capital in the Commercial Companies Law or any other law.", "Art 9"),
    ("Income tax", "Exemption from tax under the Income Tax Law for 10 years from the start of the activity, renewable for two similar periods for activities of a special nature, by decision of the Minister of Finance. Banks, financial institutions, insurance and reinsurance companies, telecom service providers, construction companies, and land and maritime transport are excluded. Tax returns must still be filed.", "Art 27"),
    ("Customs on inputs", "Equipment and materials needed for the licensed activity are not subject to customs taxes when introduced into the zone. Disposal for other purposes needs the authority's approval and payment of the customs due.", "Art 28"),
    ("Customs on exports", "Products exported from the zone are not subject to customs tax.", "Art 29"),
    ("Temporary admission", "Temporary admission and export for repair or manufacture are provided for.", "Art 14"),
    ("Origin of zone goods", "Goods made in the zone are treated as locally produced for exports, taking into account international agreements ratified by Oman. Whether a zone product meets the CEPA origin rule still has to be tested under Notification 48/2026-Customs (N.T.).", "Art 35"),
    ("Profit transfer", "Free transfer of profits abroad.", "Art 33"),
    ("Customs territory", "Sites inside a special economic zone may be treated as belonging to the customs territory.", "Art 20"),
]
OMAN_ZONE_NOTE = ("Each zone's own incentives are set by the royal decree that establishes it (Art 2), and detail by the Executive Regulations (Decision 81/2026, read earlier in the T-card). "
                  "Check the zone you plan to use with the Public Authority for Special Economic Zones and Free Zones.")


# --------------------------------------------------------------------------------------- G11 pharmaceutical approval guide
PHARMA_INDIA = {
    "Finished drug or active ingredient": [
        ("Registration Certificate", "Apply in Form 40 on the SUGAM portal (cdscoonline.gov.in) for a Registration Certificate in Form 41. It registers the foreign manufacturing site and the drugs. The applicant is the manufacturer's authorised agent in India holding a manufacturing or sale licence, or the foreign manufacturer with a wholesale licence (Drugs Rules 1945, rules 24A and 27A; CDSCO).", U["cdsco_import"]),
        ("Time", "The Registration Certificate is issued within nine months of a complete application, extendable by up to three months (CDSCO guidance).", U["cdsco_guidance"]),
        ("Import licence", "Import licence in Form 10 (Form 10A for Schedule X drugs), applied for on SUGAM with the Registration Certificate (rules 23, 24 and 27).", U["cdsco_guidance"]),
        ("New drugs", "Permission to import a new drug for sale or distribution comes first from the Central Licensing Authority (application in Form CT-18, permission in Form CT-19); the import licence application is then accompanied by the permission in Form CT-19 or CT-20 (CDSCO FAQ on New Drugs and Clinical Trials Rules 2019, Q77 and Q85).", U["cdsco_nd_faq"]),
    ],
    "Medical device": [
        ("Import licence", "All medical devices are regulated under the Medical Devices Rules 2017. Apply in Form MD-14 with the documents in the Fourth Schedule (Part I, Part II and Part III Appendix I and II) and the fee in the Second Schedule (CDSCO FAQ Q88 and Q89).", U["cdsco_mdr_faq"]),
        ("Class A, non-sterile and non-measuring", "The importer fulfils the registration requirements to obtain a registration number instead of an import licence (CDSCO FAQ Q88).", U["cdsco_mdr_faq"]),
        ("Who may import", "A firm holding a licence to manufacture, a wholesale licence or a registration certificate in Form MD-42; an authorised agent is appointed by the overseas manufacturer by power of attorney (CDSCO FAQ Q90 and Q91).", U["cdsco_mdr_faq"]),
    ],
}
PHARMA_OMAN = {
    "Medicine (pharmaceutical product)": [
        ("Register the company", "Documents as listed in Form A and the payment bill, through the Ministry of Health e-portal. Service period 360 working days, and 60 working days for innovative companies (Drug Safety Center).", U["moh_company"]),
        ("Register the product", "File in eCTD format with the documents in the eCTD guideline and the payment invoice; all certificates must be approved and valid. Service period 360 working days. The page shows a fee of 500 without a currency; confirm the amount on the page.", U["moh_product"]),
        ("Company registration validity and inspection waiver", "The guideline sets 5 years for the company registration certificate and allows an inspection waiver where the company holds a valid approval from a listed reference authority (FDA, EMA, TGA, MHRA, Health Canada, PMDA, SFDA, Swissmedic) within the last 2 years. Read the guideline for the exact conditions.", U["moh_guideline"]),
        ("Customs release and release to the market", "Apply on the e-portal with the commercial invoice, certificate of analysis and pharmaceutical registration certificate, plus the extra documents some products need. The batch number and production and expiry dates must be on the commercial invoice. Fee: OMR 5 per batch imported. Service period 1 working day.", U["moh_clearance"]),
        ("Medicine not registered", "The Ministry's service catalogue also lists clearance of a medicine that is not registered; read its prerequisites before importing.", U["moh_dsc"]),
    ],
    "Health product": [
        ("Register the product", "Needs a copy of the pharmaceutical warehouse licence, a copy of the commercial agency certificate from the Ministry of Commerce and Industry, the request form and the documents it lists, through the e-health portal. 360 working days; fee 240 for each product (Drug Safety Center page).", U["moh_health"]),
    ],
}
PHARMA_OMAN_CAUTION = ("A private consultancy page reports Drug Safety Center circulars 51/2026 and 84/2026 limiting new registrations by the ownership of the local agent. "
                       "No official page for these circulars was found, so this tool does not rely on them. Ask the Drug Safety Center whether any such restriction applies before you plan a filing.")


# --------------------------------------------------------------------------------------- B2 starting a business
def closed_activity_search(query: str, df: pd.DataFrame, limit: int = 15) -> pd.DataFrame:
    """Search the 123 activities closed to foreign investors in Oman (English line, Arabic text or code)."""
    q = query.strip()
    if not q:
        return df.head(0)
    q2 = q.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    if q2.isdigit():
        return df[df["code"].str.startswith(q2)].head(limit)
    ql = q2.lower()
    mask = df["activity_english_gloss"].str.lower().str.contains(re.escape(ql), regex=True) | df["activity_arabic"].str.contains(re.escape(q2), regex=True)
    hit = df[mask]
    if not hit.empty:
        return hit.head(limit)
    best = process.extract(ql, [n.lower() for n in df["activity_english_gloss"]], scorer=fuzz.WRatio, limit=limit)
    return df.iloc[[i for _, sc, i in best if sc >= 70]]


CLOSED_NOTE = ("The list is the consolidation of Ministerial Decisions 209/2020 (70 activities), 364/2023 (two removed, 27 added) and 435/2024 (28 added): 123 activities. "
               "The Arabic text and the activity code are the wording in the decisions as published on Qanoon.om; the English line is a plain translation added for convenience. "
               "Existing investment projects at the date of Decision 209/2020 were excluded, and assigning them to others needs the Minister's written approval (Art 2). "
               "A permitted activity can still need a sector licence.")

INDIA_INC_STEPS = [
    ("Digital signature", "Directors and subscribers need a Digital Signature Certificate before the SPICe+ forms are signed (MCA).", U["mca_spice_kit"]),
    ("Name", "SPICe+ Part A is the name reservation (MCA).", U["mca_spice_kit"]),
    ("SPICe+ Part B", "One integrated form for incorporation, DIN, PAN, TAN, EPFO and ESIC registration, professional tax registration (Maharashtra, Karnataka and West Bengal), bank account and an optional GSTIN (MCA). SPICe+ is mandatory for companies incorporated since 23 Feb 2020.", U["mca_spice_kit"]),
    ("Linked forms", "INC-33 (e-MoA), INC-34 (e-AoA), INC-9 and URC-1 are filed with it; Section 8 companies use AGILE PRO-S with INC-13 and INC-31. The e-MoA/e-AoA route allows up to 7 subscribers; SPICe+ allows allotment of up to 3 DINs, more through DIR-3.", U["mca_spice_faq"]),
    ("Foreign national as subscriber or director", "MCA's FAQ: a foreign national needs a valid DIN and a valid business visa for the e-MoA/e-AoA route; otherwise apostilled MoA and AoA are attached (Rule 13(5)(d), Companies (Incorporation) Rules 2014). Read the current FAQ before filing.", U["mca_spice_faq"]),
    ("Certificate of Incorporation", "PAN, TAN and the GSTIN (if opted) are issued with the incorporation (MCA).", U["mca_spice_kit"]),
]
INDIA_INC_NOTE = "Foreign investment limits and sector conditions were not read here. Use the RBI and FEMA card in this tab for the foreign investment side."


# --------------------------------------------------------------------------------------- B8 valuation and transfer pricing
VALUATION_METHODS_INDIA = [
    ("Rule 3", "Transaction value, adjusted under rule 10", "Accepted if there are no restrictions on disposal or use beyond those in rule 3(2)(a), the sale is not subject to a condition whose value cannot be determined, no resale proceeds accrue to the seller unless adjustable under rule 10, and the buyer and seller are not related or, if related, the value is acceptable under rule 3(3)."),
    ("Rule 4", "Transaction value of identical goods", "Sold for export to India and imported at or about the same time."),
    ("Rule 5", "Transaction value of similar goods", "Same conditions, for similar goods."),
    ("Rule 6", "If the earlier rules fail", "Go on to rule 7, then rule 8; rule 3(4) says to proceed sequentially through rules 4 to 9."),
    ("Rule 7", "Deductive value", "Based on the unit price in India of the imported, identical or similar goods, less the deductions in the rule."),
    ("Rule 8", "Computed value", "Cost of production, profit and general expenses, as the rule lists."),
    ("Rule 9", "Residual method", "Reasonable means consistent with the rules and Section 14 of the Customs Act."),
]
VALUATION_ADDITIONS_INDIA = [
    ("Commissions and brokerage, except buying commissions", "rule 10(1)(a)(i)"),
    ("Cost of containers treated as one with the goods", "rule 10(1)(a)(ii)"),
    ("Cost of packing, whether labour or materials", "rule 10(1)(a)(iii)"),
    ("Assists: materials, components, parts, tools, dies, moulds, materials consumed, and engineering, development, design work and the like carried out outside India, supplied free or at reduced cost by the buyer", "rule 10(1)(b)"),
    ("Royalties and licence fees that the buyer must pay as a condition of the sale", "rule 10(1)(c)"),
    ("Proceeds of any later resale, disposal or use that accrue to the seller", "rule 10(1)(d)"),
    ("Other payments made as a condition of sale, by the buyer to the seller or to a third party for the seller's obligation", "rule 10(1)(e)"),
    ("Transport, loading, unloading and handling to the place of importation, and insurance to that place", "rule 10(2)"),
]
VALUATION_ALERTS = [
    ("Are the buyer and seller related?",
     "The transaction value is accepted if the circumstances of the sale show that the relationship did not influence the price, or if the importer shows the declared value closely approximates a test value (identical or similar goods sold to unrelated buyers in India, deductive value, or computed value) (rule 3(3)). Keep the transfer-pricing file ready.", "rule 3(3)"),
    ("Do you pay a royalty, licence fee or technology charge linked to the goods?",
     "Add it if it is a condition of the sale and not already in the price (rule 10(1)(c)); the Explanation to rule 10 says it is added even if the goods are put through the process after importation.", "rule 10(1)(c)"),
    ("Did you supply moulds, tools, materials or design work to the seller free or cheaply?",
     "Add their apportioned value unless already in the price (rule 10(1)(b)).", "rule 10(1)(b)"),
    ("Does any part of your resale proceeds go back to the seller?",
     "Add it (rule 10(1)(d)); if it cannot be quantified, the transaction value cannot be used (rule 3(2)(c)).", "rule 10(1)(d)"),
    ("Is the price subject to a condition whose value cannot be determined?",
     "The transaction value is not accepted and the value goes down the sequence of rules 4 to 9 (rules 3(2)(b) and 3(4)).", "rule 3(2)(b)"),
    ("Is the declared value low against what the officer expects?",
     "The officer may ask for documents; if reasonable doubt remains, the declared value is treated as not the transaction value and rules 4 to 9 apply in sequence (rule 12). On request you get the grounds in writing and a hearing.", "rule 12"),
]
VALUATION_OMAN = [
    ("Basis", "The draft Oman customs valuation law submitted to the WTO during accession (2015) follows the same order as the WTO Agreement: transaction value (Art 3, with a rule for related parties), identical goods, similar goods, deductive value (90-day window), computed value, then flexible methods. The importer may ask for the deductive and computed methods to be applied in reverse order."),
    ("Limit of this reading", "This is the draft filed with the WTO, not the text in force. Oman applies the GCC Common Customs Law. Confirm the current text and the additions to price with Oman Customs."),
]
TP_OMAN = [
    ("Arm's length rule", "Income Tax Law (Royal Decree 28/2009): where a transaction between related persons gives lower taxable income or a larger loss than between independent persons, its effects are disregarded and income is worked out on independent terms (Art 126). The other party may be adjusted correspondingly on a written request within 12 months (Arts 127 and 128).", U["oman_itl"]),
    ("Related persons", "One controls the other, or both are controlled by a third person (Arts 132 and 133), or they are relatives up to the third degree or by marriage (Art 125).", U["oman_itl"]),
    ("Methods and documentation", "No transfer pricing methods or documentation rules were found in the articles read (Arts 125 to 128). Keep contracts, invoices and comparables that show the price is at arm's length.", U["oman_itl"]),
]
DTAA_NOTES = [
    ("Agreement", "India-Oman agreement for avoidance of double taxation, signed 2 April 1997; Protocol signed 27 January 2025, in force 28 May 2025 (Notification 69/2025, S.O. 2858(E), 25 June 2025).", U["dtaa_oman"]),
    ("Royalties and technical fees", "The Protocol reduces the cap on tax in the source country from 15% to 10% where the recipient is the beneficial owner (Article 13(2) royalties, Article 14(2) technical fees).", U["dtaa_notif"]),
    ("When it applies", "In India, for income of fiscal years beginning on or after 1 April 2026; in Oman, for income of any tax year following entry into force.", U["dtaa_notif"]),
    ("Other changes", "The Protocol adds a corresponding-adjustment provision for associated enterprises, a principal purpose test, and removes the tax-sparing paragraph.", U["dtaa_oman"]),
    ("Not read", "The dividend, interest and capital gains articles and the mutual agreement procedure were not read from the official text here.", U["oman_dta"]),
]
