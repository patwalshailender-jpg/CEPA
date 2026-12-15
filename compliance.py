"""Compliance helpers added on 15 December 2026 (nothing in the earlier modules was changed to make room for them).

Contents
  T4   India GST place of supply, zero-rating and export route, with the Oman VAT side, both directions
  T6   Oman e-invoicing start date (Tax Authority Decision 189/2026) and the India threshold
  B12  B-READY coverage status for the five countries
  B6   CBIC Circular 43/2026-Customs summary
  P8   Draft purchase order (English only)
  P9   Letter-of-credit application draft with date and cover checks (English only)

Every statement below was read on an official page on 15 December 2026; the page is named next to it.
Where a point was not read in full, the text says so. Nothing here is legal, tax or customs advice.
"""
from __future__ import annotations

import datetime as dt
import io
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

AS_OF = "15 Dec 2026"
DEMO = "Draft for your own preparation. Not legal, tax, customs or banking advice. Nothing is sent or stored by the tool."

_CBIC = "https://taxinformation.cbic.gov.in/content/html/tax_repository/gst"
_OTA = "https://tms.taxoman.gov.om/portal"
SRC = {
    "igst10": ("IGST Act 2017, section 10 (CBIC tax portal)", f"{_CBIC}/acts/2017_IGST_Act/active/chapterv/section10_v1.00.html"),
    "igst11": ("IGST Act 2017, section 11 (CBIC tax portal)", f"{_CBIC}/acts/2017_IGST_Act/active/chapterv/section11_v1.00.html"),
    "igst12": ("IGST Act 2017, section 12 (CBIC tax portal)", f"{_CBIC}/acts/2017_IGST_Act/active/chapterv/section12_v1.00.html"),
    "igst13": ("IGST Act 2017, section 13 (CBIC tax portal)", f"{_CBIC}/acts/2017_IGST_Act/active/chapterv/section13_v1.00.html"),
    "igst16": ("IGST Act 2017, section 16, zero rated supply (CBIC tax portal)", f"{_CBIC}/acts/2017_IGST_Act/active/chaptervii/section16_v1.00.html"),
    "igst2": ("IGST Act 2017, sections 2(6), 2(11), 5 and 7(4) (India Code, full text)", "https://www.indiacode.nic.in/bitstream/123456789/2251/1/A201713.pdf"),
    "rcm10": ("Notification 10/2017-Integrated Tax (Rate): reverse charge on import of services, serial 1 (CBIC tax portal)", "https://taxinformation.cbic.gov.in/view-pdf/1001188/ENG/Notifications"),
    "rule96a": ("CGST Rules, rule 96A, export under bond or LUT (CBIC tax portal)", f"{_CBIC}/rules/cgst_rules/active/chapter10/rule96a_v1.00.html"),
    "lut_faq": ("GST portal: Letter of Undertaking (FORM GST RFD-11) FAQ", "https://tutorial.gst.gov.in/userguide/refund/Furnishing_of_Letter_of_Undertaking_for_Export_of_Goods_or_Services.htm"),
    "lut_circ": ("CBIC Circular 8/8/2017-GST on bond and LUT", "https://cbic-gst.gov.in/pdf/Final_Master_circular_LUT_Bond_04102017.pdf"),
    "circ203": ("GST Council: Circular 203/15/2023-GST (transport of goods, section 13(9) omitted)", "https://gstcouncil.gov.in/sites/default/files/2024-06/circular-no-203-15-2023.pdf"),
    "om_vat_law": ("Oman VAT Law, Royal Decree 121/2020 (Tax Authority)", f"{_OTA}/documents/20126/1414820/VAT+Law+.pdf/9cbe8926-066b-d48d-2b7f-14f41b4c19a8?t=1733169733344"),
    "om_guide": ("Oman Tax Authority: VAT guide on imports and exports (2023)", f"{_OTA}/documents/20126/1414820/VAT+Taxpayer+Guide+(Imports+%26+Exports).pdf"),
    "ona189": ("Oman News Agency: Decision 189/2026 on electronic tax invoices, 9 Aug 2026", "https://omannews.gov.om/topics/en/80/show/130047"),
    "dec189": ("Ministry of Justice and Legal Affairs: Decision 189/2026 (Arabic, official listing)", "https://mjla.gov.om/decisions/ar/1073/show/2242"),
    "qanoon189": ("Qanoon.om: full text of Decision 189/2026 (Arabic; gives Official Gazette no. 1660 of 9 Aug 2026)", "https://qanoon.om/p/2026/ta20260189/"),
    "ota_faq": ("Oman Tax Authority: e-invoicing FAQ (Fawtara)", f"{_OTA}/e-invoicing-faq"),
    "ota_sp": ("Oman Tax Authority: accredited e-invoicing service providers (Fawtara)", f"{_OTA}/service-provider-accredited"),
    "wb_cov": ("World Bank: economies covered by B-READY", "https://www.worldbank.org/en/businessready/about-us/covered-economies"),
    "wb_faq": ("World Bank: B-READY FAQ (scoring approach)", "https://www.worldbank.org/en/businessready/about-us/faq"),
    "dpiit": ("DPIIT: B-READY and India's participation", "https://apps.dpiit.gov.in/b-ready"),
    "circ43": ("CBIC Circular 43/2026-Customs, 24 Sep 2026 (official portal page)", "https://taxinformation.cbic.gov.in/view-pdf/1003345/ENG/Circulars"),
    "circ43pdf": ("CBIC Circular 43/2026-Customs, official PDF file (scanned, with a text layer)", "https://taxinformation.cbic.gov.in/content/pdf/tax_repository/customs/circulars/cs-circulars-2026/Circular-No-43-2026.pdf"),
    "circ43mundra": ("Mundra Customs Public Notice, 29 Sep 2026, bringing Circular 43/2026 to the trade", "https://gujaratcustoms.gov.in/juridictional_commissionerate/public//storage/pdfs/qtEuIHStjNA8ayzVnVRGGJmzalzUZ61GOYZpB4Cf.pdf"),
    "ucp600": ("ICC Digital Library: UCP 600 (articles 6, 14, 28)", "https://library.iccwbo.org/content/tfb/RULES/tfb-ucp600-rules.htm"),
    "tajawob": ("Tajawob: Oman government platform for suggestions, complaints, reports and enquiries", "https://tajawob.om/"),
    "mociip": ("Ministry of Commerce, Industry and Investment Promotion: contact and e-participation", "https://tejarah.gov.om/e-participation"),
    "manafeth": ("NCSI Manafeth: Oman trade statistics gateway (goods, country, customs outlet)", "https://manafeth.ncsi.gov.om/"),
}


def _src(*keys):
    return [SRC[k] for k in keys]


# ----------------------------------------------------------------------------- T4 place of supply
SERVICE_KINDS = {
    "General service (not in the special list)": (
        "The place of supply is the location of the recipient. If the recipient's location is not available in the ordinary course of business, it is the location of the supplier.",
        "IGST Act s.13(2) and proviso (supplier or recipient outside India)", ["igst13"]),
    "Service on goods that must be made physically available": (
        "The place of supply is where the service is actually performed. If it is given remotely by electronic means, it is where the goods are at the time of the service. "
        "A proviso excludes goods temporarily imported for repairs and then exported. Read the full sub-section 13(3) for the other services performed on the spot.",
        "IGST Act s.13(3)(a) and provisos", ["igst13"]),
    "Service directly related to immovable property": (
        "The place of supply is the location where the immovable property is, or is intended to be. Read the full sub-section 13(4) (includes experts and estate agents).",
        "IGST Act s.13(4)", ["igst13"]),
    "Online information and database access or retrieval": (
        "The place of supply is the location of the recipient.", "IGST Act s.13(12)", ["igst13"]),
    "Transport of goods": (
        "Sub-section 13(9) was omitted from 1 October 2023, so the general rule in 13(2) or another sub-section of s.13 now decides. Read Circular 203/15/2023-GST.",
        "IGST Act s.13 as amended by Finance Act 2023; Circular 203/15/2023-GST", ["igst13", "circ203"]),
    "Service the Government has notified for 'effective use and enjoyment'": (
        "Sub-section 13(13) lets the Government notify services whose place of supply is the place of effective use and enjoyment, to avoid double tax or no tax. Check the notifications.",
        "IGST Act s.13(13)", ["igst13"]),
}
EXPORT_SERVICE_CONDITIONS = [
    "The supplier of the service is located in India.",
    "The recipient of the service is located outside India.",
    "The place of supply of the service is outside India.",
    "Payment for the service has been received by the supplier in convertible foreign exchange (see the IGST Act definition for the Indian-rupee exception that RBI permits).",
    "The supplier and the recipient are not merely establishments of a distinct person.",
]


def place_of_supply(direction: str, supply: str = "Goods", service_kind: Optional[str] = None) -> list[dict]:
    """Rows (party, question, answer, source, url) for the chosen direction. Only statements read on official pages."""
    if supply not in ("Goods", "Services"):
        raise ValueError("supply must be Goods or Services")
    rows: list[dict] = []

    def add(party, q, a, *keys, label=None):
        s = _src(*keys)
        rows.append(dict(party=party, question=q, answer=a, source=label or s[0][0], url=s[0][1]))

    if direction == "India to Oman":
        if supply == "Goods":
            add("India (supplier)", "Place of supply of exported goods", "The location outside India (export of goods).", "igst11")
            add("India (supplier)", "Tax treatment", "Export of goods is a zero-rated supply. Input tax credit may be used for zero-rated supplies.", "igst16")
            add("India (supplier)", "Export without paying IGST",
                "Furnish a bond or Letter of Undertaking (FORM GST RFD-11) before export, then claim refund of unutilised input tax credit under section 54 of the CGST Act.", "igst16", "lut_faq")
            add("India (supplier)", "Time limits under the LUT",
                "Rule 96A: if the goods are not exported within 3 months of the export invoice (or a longer period the Commissioner allows), the tax and interest are payable within 15 days after that.", "rule96a")
            add("India (supplier)", "Validity of the LUT", "The LUT is valid for the financial year in which it is tendered (CBIC Circular 8/8/2017-GST; check the current rule text).", "lut_circ")
            add("India (supplier)", "Paying IGST and claiming refund instead",
                "Allowed only for persons or goods the Government notifies (section 16(4)).", "igst16")
            add("India (supplier)", "Goods that carry export duty",
                "No refund of unutilised input tax credit or of IGST is allowed where the zero-rated goods are subject to export duty (section 16(5), inserted by the Finance (No. 2) Act 2024).", "igst16")
            add("India (supplier)", "Sale proceeds not received",
                "A refund taken under the LUT route must be deposited with interest within 30 days after the FEMA time limit for receipt of foreign exchange (proviso to section 16(3)).", "igst16")
            add("Oman (buyer)", "VAT on import", "Oman VAT of 5% is charged on imports unless exempt or zero-rated and is collected by Customs with the duties (see the T4 guide for the VAT Law articles).", "om_vat_law")
        else:
            kind = service_kind or "General service (not in the special list)"
            rule, ref, keys = SERVICE_KINDS[kind]
            add("India (supplier)", f"Place of supply: {kind}", f"{rule} ({ref})", *keys)
            add("India (supplier)", "When is it an export of services?", " ".join(f"({i}) {c}" for i, c in enumerate(EXPORT_SERVICE_CONDITIONS, 1)), "igst2")
            add("India (supplier)", "Tax treatment and route", "An export of services is a zero-rated supply; the bond or LUT route and the time limits in rule 96A apply (one year, or the FEMA period, for receipt of payment in foreign exchange).", "igst16", "rule96a")
            add("Oman (buyer)", "VAT on a service bought from a non-resident", "Where Oman is the place of supply, a taxable recipient reverse-charges Oman VAT (Tax Authority VAT guide on imports and exports).", "om_guide")
    elif direction == "Oman to India":
        if supply == "Goods":
            add("India (importer)", "Place of supply of imported goods", "The location of the importer.", "igst11")
            add("India (importer)", "IGST and credit", "Enter the IGST rate yourself in the Tax tab; the tool does not assume it. Whether the IGST is available as credit depends on your registration and use.", "igst11")
            add("Oman (supplier)", "Export of goods from Oman", "Zero rate on export of goods outside the GCC (VAT Law, Arts 51 to 53). Conditions in the Tax Authority guide: goods actually exported outside the GCC within 90 days of supply, not consumed or changed before export, and export evidence kept.", "om_vat_law", "om_guide")
        else:
            kind = service_kind or "General service (not in the special list)"
            rule, ref, keys = SERVICE_KINDS[kind]
            add("India (recipient)", f"Place of supply: {kind}", f"{rule} ({ref})", *keys)
            add("India (recipient)", "Who pays the IGST (import of services)",
                "A service from a supplier outside India to a recipient in India, with the place of supply in India, is an 'import of services' (s.2(11)) and is treated as an inter-State supply (s.7(4)), so IGST applies (s.5(1)). "
                "Section 5(3) lets the Government name supplies on which the recipient pays by reverse charge. Notification 10/2017-Integrated Tax (Rate), serial 1, names any service supplied by a person located outside India to a person in India "
                "other than a non-taxable online recipient (s.2(16)): the recipient pays the whole IGST on reverse charge. For online information and database access sold to a non-taxable online recipient, s.14 puts the tax on the overseas supplier instead. "
                "Exemption notifications under the IGST Act, and whether the IGST paid is available as credit to you, were not read: check them for your case.", "igst2", "rcm10", "igst13")
            add("Oman (supplier)", "Zero rate on export of services",
                "VAT Law, Arts 51 to 53: a taxable supplier resident in Oman serving a customer with no residence in the GCC who benefits outside the GCC, except the services listed in Art 24 (transport, real estate, lease of transport, electronic and telecom, hotel and similar). Zero-rate only if every condition is certain.", "om_vat_law", "om_guide")
    else:
        raise ValueError("direction must be India to Oman or Oman to India")
    return rows


# ----------------------------------------------------------------------------- T6 e-invoicing
OMAN_EINV_THRESHOLD_OMR = 5_000_000
OMAN_EINV_GROUP_A = dt.date(2027, 4, 1)
OMAN_EINV_GROUP_B = dt.date(2027, 10, 1)
OMAN_EINV_NOTES = [
    "Decision No. 189/2026 was issued on 3 August 2026 and published in the Official Gazette (no. 1660) on 9 August 2026. It amends the VAT Executive Regulations: a VAT-registered business must issue tax invoices in an approved, secure electronic format with a unique number (Art 143), within 15 days of the event that triggers the invoice.",
    "Paper invoices, PDF invoices and images sent by e-mail are not electronic tax invoices under the new rules.",
    "The invoice must be issued through a system linked to an e-invoicing service provider accredited by the Tax Authority (five-corner model: supplier, supplier's provider, buyer's provider, buyer, Tax Authority).",
    "Start dates are in Article 3 of the Decision itself: 1 April 2027 for taxable persons whose annual supplies exceed OMR 5 million, 1 October 2027 for those whose supplies do not exceed it. The current Tax Authority FAQ (page updated 24 Nov 2026) and its FAQ PDF of 31 Aug 2026 give the same two dates.",
    "When you count annual supplies, include taxable supplies at 5% and 0% (leaving out capital assets), supplies under the reverse charge, and intra-GCC supplies. The test follows Articles 55 and 56 of the VAT Law. A non-resident counts only its Oman supplies. A VAT group is tested as a group.",
    "A pilot for the first group of large taxpayers (Tier 1) started in August 2026; the FAQ PDF gives a grace period to the end of October 2026 and allows optional early adoption by others.",
    "Why you may see another schedule: the Tax Authority introduction page (last updated 26 July 2026, before the Decision) lists four generic phases (pilot, expansion, SME onboarding, full roll-out) with no dates; that is the superseded outline. One sentence in the FAQ PDF of 31 Aug 2026 says the above-OMR 5 million compliance date is 1 April 2026; that conflicts with the Decision and with the rest of the same FAQ, and looks like a typing error. The Decision governs.",
    "The Tax Authority may excuse a taxable person from issuing electronic invoices, on a reasoned written request, for a period it sets, if returns and tax are filed and paid on time (Art 143 bis 2). Questions: fawtara@taxoman.gov.om.",
]


def oman_einvoice(vat_registered: bool, supplies_apr26_mar27_omr: float, expected_apr27_mar28_omr: float = 0.0) -> dict:
    """Start date under Decision 189/2026. Over OMR 5 million in either period: 1 April 2027; otherwise 1 October 2027."""
    if not vat_registered:
        return dict(applies=False, start=None, group="n/a", text="The Decision applies to VAT-registered businesses. If you are not VAT-registered in Oman, it does not apply to you today; "
                    "if you register later, check the start date again.", sources=_src("dec189", "qanoon189", "ona189", "ota_faq"))
    for v in (supplies_apr26_mar27_omr, expected_apr27_mar28_omr):
        if v is None or v < 0:
            raise ValueError("supplies must be zero or more")
    big = supplies_apr26_mar27_omr > OMAN_EINV_THRESHOLD_OMR or expected_apr27_mar28_omr > OMAN_EINV_THRESHOLD_OMR
    start = OMAN_EINV_GROUP_A if big else OMAN_EINV_GROUP_B
    basis = ("Your supplies are above OMR 5,000,000 in one of the two test periods (April 2026 to March 2027, or the expected April 2027 to March 2028)." if big
             else "Neither test period is above OMR 5,000,000.")
    return dict(applies=True, start=start, group="A" if big else "B", text=f"{basis} Start date: {start.isoformat()}.", sources=_src("dec189", "qanoon189", "ona189", "ota_faq"))


def india_einvoice(aggregate_turnover_crore: float) -> dict:
    """India: e-invoicing is mandatory above Rs 5 crore (Notification 10/2023-Central Tax, from 1 Aug 2023), as read in the T6 guide."""
    if aggregate_turnover_crore < 0:
        raise ValueError("turnover must be zero or more")
    if aggregate_turnover_crore > 5:
        return dict(applies=True, text="Above Rs 5 crore: report B2B invoices to the Invoice Registration Portal to get the IRN and QR code. A B2B invoice without a valid IRN is not valid.")
    return dict(applies=False, text="Rs 5 crore or less: not mandatory on this threshold. Check whether your turnover in any earlier year crossed it before you rely on this.")


# ----------------------------------------------------------------------------- B12 B-READY status
BREADY_STATUS = {
    "Oman": ("B-READY 2026 edition (planned)", "Listed under the 2026 edition on the World Bank page."),
    "UAE": ("B-READY 2027 edition (planned)", "Listed under the 2027 edition, not 2024, 2025 or 2026."),
    "Saudi Arabia": ("B-READY 2026 edition (planned)", "Listed under the 2026 edition."),
    "India": ("B-READY 2026 edition (planned)", "DPIIT expects India's report in late 2026 (estimated November 2026)."),
    "China": ("B-READY 2026 edition (planned)", "Listed under the 2026 edition."),
}
BREADY_NOTE = ("B-READY replaces Doing Business. The World Bank says it does not publish one overall score per economy, only scores for three pillars and ten topics. "
               "The 2025 edition covers 101 economies and none of these five. No published score for these five was found on World Bank Data on 15 December 2026, "
               "so the app keeps the Doing Business 2020 rank as the last comparable figure for all five and shows the B-READY edition for each. "
               "When a score is published, enter it in your own judgment scores.")


def bready_table() -> list[dict]:
    return [dict(country=c, edition=e, note=n) for c, (e, n) in BREADY_STATUS.items()]


# ----------------------------------------------------------------------------- B6 CBIC Circular 43/2026
CIRCULAR_43 = [
    "CBIC Circular 43/2026-Customs (F.No. CBIC-15021/70/2026-ICD-CBIC), dated 24 September 2026, explains how section 28DA of the Customs Act and CAROTAR 2020 apply to preferential claims under trade agreements.",
    "Para 1: each trade agreement has its own framework for determining and verifying origin; if CAROTAR conflicts with the rules of origin of the agreement, the agreement prevails (rule 8(3) of CAROTAR).",
    "Paras 2.1.2 and 2.1.3: Form-I under CAROTAR is not submitted with the Bill of Entry and is not a precondition for preferential duty. Form-I information may be asked of the importer only if the Bill of Entry is stopped for origin checks and the officer has reason to believe the origin criteria are not met. The paragraphs are worded generally and repeat the Board's letter of 13 Nov 2020.",
    "Paras 2.2.1 to 2.2.3: under section 28DA(11) an earlier denial may be applied to later imports of identical goods from the same producer or exporter. Goods are not 'identical' merely by description, tariff line, exporter, producer or technical features; the importer must first be allowed to give more information, and a material difference means the claim is examined on its merits.",
    "Paras 2.1.1, 2.1.4 and 2.1.5 are written for the India-UK CETA (Origin Declaration as proof of origin; no duty to obtain the exporter's confidential information; verification through the exporting Party's Verification Authority). The circular does not mention the India-Oman CEPA, so this tool does not treat those three paragraphs as Oman rules.",
    "For an Oman claim: follow the CEPA rules of origin in Notification 48/2026-Customs (N.T.) and ICES Advisory 33/2026. Keep your origin information ready, because Form-I information can still be asked for if your Bill of Entry is stopped.",
]
CIRCULAR_43_NOTE = ("Read on 15 Dec 2026 from the CBIC PDF file (a scanned image with a text layer: subject, para 1 and paras 2.1.4 and 2.1.5 were checked in it) and from the Mundra Customs public notice of 29 Sep 2026 that brings the circular to the trade (paras 1 to 2.2.3). "
                    "The CBIC web viewer page itself would not load in the tool. Check the paragraph you rely on against the CBIC PDF.")


# ----------------------------------------------------------------------------- shared money helpers
def _d(x) -> Decimal:
    return Decimal(str(x))


def _q2(x: Decimal) -> Decimal:
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


INCOTERMS = ["EXW", "FCA", "FAS", "FOB", "CFR", "CIF", "CPT", "CIP", "DAP", "DPU", "DDP"]
SEA_ONLY = {"FAS", "FOB", "CFR", "CIF"}


# ----------------------------------------------------------------------------- P8 draft purchase order
def po_totals(lines: list[dict]) -> tuple[Decimal, list[dict]]:
    out, total = [], Decimal("0")
    for ln in lines:
        q, p = _d(ln.get("qty", 0)), _d(ln.get("price", 0))
        if q < 0 or p < 0:
            raise ValueError("quantity and price must be zero or more")
        amt = _q2(q * p)
        total += amt
        out.append({**ln, "amount": amt})
    return _q2(total), out


def po_clauses(po: dict) -> list[tuple[str, str]]:
    seller_country = "Oman" if po["direction"] == "Oman to India" else "India"
    buyer_country = "India" if po["direction"] == "Oman to India" else "Oman"
    cl = [("Goods and price", "The Seller sells and the Buyer buys the goods listed in the table at the prices shown. Prices are in " + po["currency"] + " and are for the Incoterms 2020 term " + po["incoterm"] + (f", {po['delivery_place']}" if po.get("delivery_place") else "") + ".")]
    if po.get("origin_clause", True):
        t = (f"The Seller shall supply goods of {seller_country} origin and give the Buyer the proof of origin needed to claim preferential treatment under the India-Oman CEPA (Chapter 3, Rules of Origin). "
             "The Seller shall keep origin records for at least five years and reply to any origin verification request within ten working days.")
        if po["direction"] == "Oman to India":
            t += " The Buyer will declare supporting document code 861020 in the Bill of Entry to claim the benefit (CBIC ICES Advisory 33/2026)."
        cl.append(("Origin and proof of origin", t))
    cl.append(("Delivery", f"Delivery term {po['incoterm']}" + (f" at {po['delivery_place']}" if po.get("delivery_place") else "") + (f", by {po['delivery_date']}" if po.get("delivery_date") else "") + ". Partial shipments: [to be agreed]."))
    cl.append(("Payment", po.get("payment_terms") or "[to be agreed]"))
    cl.append(("Taxes and duties", f"Prices exclude VAT, GST and customs duty unless stated. Each party bears the taxes the law of its own country puts on it ({seller_country} for the Seller, {buyer_country} for the Buyer). Draft wording for a lawyer to review."))
    cl.append(("Quality and inspection", "[to be agreed: specification, standard, inspection and acceptance period]"))
    cl.append(("Governing law and disputes", "[to be agreed by the parties]"))
    if po.get("notes"):
        cl.append(("Other terms", po["notes"]))
    return cl


def build_po_text(po: dict) -> str:
    total, rows = po_totals(po["lines"])
    L = ["DRAFT PURCHASE ORDER (not valid until both parties sign)", "=" * 56,
         f"PO number: {po.get('po_number') or '[to fill]'}    Date: {po.get('po_date')}", f"Direction: {po['direction']}", "",
         "BUYER", f"  {po['buyer_name'] or '[name]'}", f"  {po['buyer_address'] or '[address]'}", f"  Tax or registration no.: {po.get('buyer_tax_id') or '[to fill]'}", "",
         "SELLER", f"  {po['seller_name'] or '[name]'}", f"  {po['seller_address'] or '[address]'}", f"  Tax or registration no.: {po.get('seller_tax_id') or '[to fill]'}", "",
         f"GOODS ({po['currency']})", "  # | Description | HS code | Qty | Unit | Unit price | Amount"]
    for i, r in enumerate(rows, 1):
        L.append(f"  {i} | {r.get('desc', '')} | {r.get('hs6', '')} | {r.get('qty')} | {r.get('unit', '')} | {r.get('price')} | {r['amount']:,.2f}")
    L += [f"  TOTAL ({po['currency']}): {total:,.2f}", ""]
    for n, (h, t) in enumerate(po_clauses(po), 1):
        L += [f"{n}. {h}", f"   {t}", ""]
    L += ["Signed for the Buyer: ______________________   Date: __________", "Signed for the Seller: _____________________   Date: __________", "", DEMO]
    return "\n".join(L)


def _docx_module():
    try:
        import docx  # python-docx
        return docx
    except Exception:  # pragma: no cover - the text version is the fallback
        return None


def build_po_docx(po: dict) -> Optional[bytes]:
    docx = _docx_module()
    if docx is None:
        return None
    total, rows = po_totals(po["lines"])
    d = docx.Document()
    d.add_heading("Draft purchase order", 1)
    d.add_paragraph("Not valid until both parties sign. " + DEMO)
    d.add_paragraph(f"PO number: {po.get('po_number') or '[to fill]'}    Date: {po.get('po_date')}    Direction: {po['direction']}")
    t = d.add_table(rows=1, cols=2)
    t.style = "Table Grid"
    t.rows[0].cells[0].text = "BUYER\n" + "\n".join([po["buyer_name"] or "[name]", po["buyer_address"] or "[address]", f"Tax no.: {po.get('buyer_tax_id') or '[to fill]'}"])
    t.rows[0].cells[1].text = "SELLER\n" + "\n".join([po["seller_name"] or "[name]", po["seller_address"] or "[address]", f"Tax no.: {po.get('seller_tax_id') or '[to fill]'}"])
    d.add_paragraph("")
    g = d.add_table(rows=1, cols=7)
    g.style = "Table Grid"
    for i, h in enumerate(["#", "Description", "HS code", "Qty", "Unit", f"Unit price ({po['currency']})", f"Amount ({po['currency']})"]):
        g.rows[0].cells[i].text = h
    for i, r in enumerate(rows, 1):
        c = g.add_row().cells
        for j, v in enumerate([str(i), r.get("desc", ""), str(r.get("hs6", "")), str(r.get("qty")), str(r.get("unit", "")), str(r.get("price")), f"{r['amount']:,.2f}"]):
            c[j].text = v
    d.add_paragraph(f"TOTAL ({po['currency']}): {total:,.2f}")
    for n, (h, tx) in enumerate(po_clauses(po), 1):
        d.add_heading(f"{n}. {h}", 3)
        d.add_paragraph(tx)
    d.add_paragraph("Signed for the Buyer: ______________________   Date: __________")
    d.add_paragraph("Signed for the Seller: _____________________   Date: __________")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------- P9 letter of credit application
def lc_checks(lc: dict, today: Optional[dt.date] = None) -> list[tuple[str, str]]:
    """Returns (level, message); level is error, warn or info. Dates and amounts are checked in code."""
    today = today or dt.date.today()
    out: list[tuple[str, str]] = []
    amt = _d(lc.get("amount", 0))
    if amt <= 0:
        out.append(("error", "The credit amount must be more than zero."))
    ship, exp = lc["latest_shipment"], lc["expiry"]
    if ship < today:
        out.append(("error", "The latest shipment date is already past."))
    if exp < ship:
        out.append(("error", "The expiry date is before the latest shipment date. The seller could not present documents in time."))
    else:
        gap = (exp - ship).days
        pres = int(lc.get("presentation_days", 21))
        if gap < pres:
            out.append(("warn", f"Only {gap} calendar days between the latest shipment date and expiry. If the seller ships on the last day, the effective presentation period is {gap} days, not {pres}."))
        else:
            out.append(("info", f"{gap} days between the latest shipment date and expiry; the presentation period of {pres} days fits."))
    pres = int(lc.get("presentation_days", 21))
    if pres < 1:
        out.append(("error", "The presentation period must be at least 1 day."))
    elif pres != 21:
        out.append(("info", "The default under UCP 600 article 14(c) is 21 calendar days after shipment for a presentation with original transport documents, and never after expiry. Your credit states " + str(pres) + " days."))
    else:
        out.append(("info", "21 calendar days after shipment is the UCP 600 article 14(c) default for a presentation with original transport documents; expiry still applies."))
    inc = lc.get("incoterm", "")
    if inc in SEA_ONLY and lc.get("transport") not in (None, "", "Sea"):
        out.append(("warn", f"{inc} is for sea and inland waterway transport only; you chose {lc.get('transport')}."))
    if inc in ("CIF", "CIP") and "Insurance document" in lc.get("documents", []):
        mn = _q2(amt * Decimal("1.10"))
        out.append(("info", f"Insurance: unless the credit states another cover, UCP 600 article 28(f)(ii) requires at least 110% of the CIF or CIP value: {mn:,.2f} {lc['currency']} on a value of {_q2(amt):,.2f}."))
    if inc in ("CIF", "CIP") and "Insurance document" not in lc.get("documents", []):
        out.append(("warn", f"{inc} means the seller arranges insurance, but no insurance document is listed."))
    if not lc.get("documents"):
        out.append(("error", "No documents are listed. A credit works on documents; a condition with no named document is disregarded (UCP 600 article 14(h))."))
    if not str(lc.get("goods", "")).strip():
        out.append(("warn", "Describe the goods. The commercial invoice description must correspond to the credit (UCP 600 article 18(c))."))
    out.append(("info", "The bank has up to five banking days to examine the documents (UCP 600 article 14(b)). Amendments need the beneficiary's consent."))
    return out


LC_DOCUMENTS = ["Commercial invoice", "Packing list", "Bill of lading or other transport document", "Insurance document", "Proof of origin (CEPA)", "Certificate of quality or inspection", "Health or phytosanitary certificate", "Halal certificate", "Beneficiary's certificate"]


def build_lc_text(lc: dict) -> str:
    chk = lc_checks(lc)
    L = ["DRAFT LETTER OF CREDIT APPLICATION DETAILS (to help you complete your bank's own form)", "=" * 70,
         f"Direction: {lc['direction']}", f"Date: {lc.get('date')}", "",
         "Applicant (buyer / importer):", f"  {lc['applicant'] or '[name]'}", f"  {lc.get('applicant_address') or '[address]'}", "",
         "Beneficiary (seller / exporter):", f"  {lc['beneficiary'] or '[name]'}", f"  {lc.get('beneficiary_address') or '[address]'}", "",
         f"Form of credit: irrevocable, subject to UCP 600", f"Available by: {lc.get('available_by')}", f"Amount: {lc['currency']} {_q2(_d(lc['amount'])):,.2f}",
         f"Latest shipment date: {lc['latest_shipment']}", f"Expiry date: {lc['expiry']}   Place of expiry: {lc.get('expiry_place') or '[to fill]'}",
         f"Presentation period after shipment: {lc.get('presentation_days')} calendar days (not after expiry)",
         f"Port of loading: {lc.get('port_load') or '[to fill]'}   Port of discharge: {lc.get('port_discharge') or '[to fill]'}",
         f"Incoterms 2020: {lc.get('incoterm')}   Partial shipments: {lc.get('partial')}   Transhipment: {lc.get('tranship')}",
         "", "Goods:", f"  {lc.get('goods') or '[describe]'}", "", "Documents required:"] + [f"  - {d}" for d in lc.get("documents", [])]
    if lc.get("extra_terms"):
        L += ["", "Other terms (each must be backed by a named document):", f"  {lc['extra_terms']}"]
    L += ["", f"Bank charges: {lc.get('charges') or '[to fill: usually each side its own]'}", f"Confirmation: {lc.get('confirm')}", "", "Checks run by the tool:"]
    L += [f"  [{lvl.upper()}] {msg}" for lvl, msg in chk]
    L += ["", "Reference: ICC UCP 600 (articles 6, 14, 18, 28). Your bank's form and its credit policy decide. " + DEMO]
    return "\n".join(L)


def build_lc_docx(lc: dict) -> Optional[bytes]:
    docx = _docx_module()
    if docx is None:
        return None
    d = docx.Document()
    d.add_heading("Letter of credit application details (draft)", 1)
    d.add_paragraph("To help you complete your bank's own application form. " + DEMO)
    t = d.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    rows = [("Direction", lc["direction"]), ("Applicant", f"{lc['applicant']}\n{lc.get('applicant_address', '')}"), ("Beneficiary", f"{lc['beneficiary']}\n{lc.get('beneficiary_address', '')}"),
            ("Form", "Irrevocable, subject to UCP 600"), ("Available by", lc.get("available_by")), ("Amount", f"{lc['currency']} {_q2(_d(lc['amount'])):,.2f}"),
            ("Latest shipment date", str(lc["latest_shipment"])), ("Expiry date and place", f"{lc['expiry']}  {lc.get('expiry_place', '')}"),
            ("Presentation period", f"{lc.get('presentation_days')} calendar days after shipment, not after expiry"),
            ("Ports", f"{lc.get('port_load', '')} to {lc.get('port_discharge', '')}"), ("Incoterms 2020", lc.get("incoterm")),
            ("Partial shipments / transhipment", f"{lc.get('partial')} / {lc.get('tranship')}"), ("Goods", lc.get("goods", "")),
            ("Documents required", "\n".join(lc.get("documents", []))), ("Other terms", lc.get("extra_terms", "")), ("Charges", lc.get("charges", "")), ("Confirmation", lc.get("confirm"))]
    for k, v in rows:
        c = t.add_row().cells
        c[0].text, c[1].text = str(k), str(v or "")
    d.add_heading("Checks run by the tool", 3)
    for lvl, msg in lc_checks(lc):
        d.add_paragraph(f"[{lvl.upper()}] {msg}")
    d.add_paragraph("Reference: ICC UCP 600 (articles 6, 14, 18, 28). Your bank's form and its credit policy decide.")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


# ----------------------------------------------------------------------------- sources register contribution
def register_sources() -> list[tuple[str, str, str]]:
    used = {"T4": ["rcm10", "igst10", "igst11", "igst12", "igst13", "igst16", "igst2", "rule96a", "lut_faq", "lut_circ", "circ203", "om_vat_law", "om_guide"],
            "T6": ["dec189", "qanoon189", "ona189", "ota_faq", "ota_sp"], "B12": ["wb_cov", "wb_faq", "dpiit"], "B6": ["circ43", "circ43pdf", "circ43mundra"], "P9": ["ucp600"],
            "B10": ["tajawob", "mociip"], "B13 market data": ["manafeth"]}
    out = []
    for where, keys in used.items():
        for k in keys:
            out.append((SRC[k][0], SRC[k][1], where))
    return out
