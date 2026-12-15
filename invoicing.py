"""Invoice engine for the CEPA Finder invoice generator: India GST export invoice, Oman VAT tax invoice, e-invoice drafts and return feeds.

No Streamlit here, so every rule can be tested. Money uses Decimal. The tool never assumes a tax rate for India (the user enters the IGST rate);
the Oman VAT standard rate of 5% is the rate in the VAT Law and is applied only to lines marked category S.

Sources read on 15 Dec 2026 (named next to each rule below):
  India  CGST Rules 2017 rule 46 (CBIC); e-invoice schema INV-01 v1.1 (einvoice1.gst.gov.in); GSTR-1 tables 6A, 12, 13 and GSTR-3B table 3.1(b) (tutorial.gst.gov.in)
  Oman   Executive Regulations of the VAT Law (Decision 53/2021) articles 143 and 144; Tax Authority VAT return guide; Peppol PINT OM (docs.peppol.eu/poac/om)
Nothing here is filed with a government portal: the IRN and QR code come only from the Invoice Registration Portal, and the Oman file comes from an accredited service provider.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import uuid
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Dict, Iterable, List, Optional, Tuple

AS_OF = "15 Dec 2026"
OMAN_VAT_RATE = Decimal("0.05")

SRC = {
    "rule46": ("CGST Rules 2017, rule 46 (CBIC)", "https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/chapter6/rule46_v1.00.html"),
    "schema": ("GST e-invoice schema INV-01 v1.1 (e-invoice portal)", "https://einvoice1.gst.gov.in/Documents/EINVOICE_SCHEMA.xlsx"),
    "einv_faq": ("GST e-invoice FAQs", "https://einvoice.gst.gov.in/faqs"),
    "gstr1": ("GSTR-1 tutorial (GST portal)", "https://tutorial.gst.gov.in/"),
    "lut": ("Furnishing a Letter of Undertaking, FORM GST RFD-11 (GST portal)", "https://tutorial.gst.gov.in/"),
    "om_reg": ("Oman VAT Executive Regulations, Decision 53/2021, articles 143 and 144", "https://tms.taxoman.gov.om/"),
    "om_return": ("Oman Tax Authority: VAT Taxpayer Guide, VAT return filing", "https://tms.taxoman.gov.om/"),
    "pint": ("Peppol PINT OM (Oman) billing specification", "https://docs.peppol.eu/poac/om/pint-om/bis/"),
}

ENDORSE_IGST = "SUPPLY MEANT FOR EXPORT/SUPPLY TO SEZ UNIT OR SEZ DEVELOPER FOR AUTHORISED OPERATIONS ON PAYMENT OF INTEGRATED TAX"
ENDORSE_LUT = "SUPPLY MEANT FOR EXPORT/SUPPLY TO SEZ UNIT OR SEZ DEVELOPER FOR AUTHORISED OPERATIONS UNDER BOND OR LETTER OF UNDERTAKING WITHOUT PAYMENT OF INTEGRATED TAX"

UQC = ("BAG", "BAL", "BDL", "BKL", "BOU", "BOX", "BTL", "BUN", "CAN", "CBM", "CCM", "CMS", "CTN", "DOZ", "DRM", "GGK", "GMS", "GRS", "GYD", "KGS", "KLR", "KME",
       "MLT", "MTR", "MTS", "NOS", "OTH", "PAC", "PCS", "PRS", "QTL", "ROL", "SET", "SQF", "SQM", "SQY", "TBS", "TGM", "THD", "TON", "TUB", "UGS", "UNT", "YDS")
UNIT_TO_UQC = {"kg": "KGS", "kgs": "KGS", "tonne": "MTS", "tonnes": "MTS", "ton": "TON", "pieces": "PCS", "pcs": "PCS", "piece": "PCS", "nos": "NOS", "units": "UNT",
               "litre": "LTR", "litres": "LTR", "metres": "MTR", "meter": "MTR", "metre": "MTR", "box": "BOX", "boxes": "BOX", "sets": "SET", "set": "SET", "hours": "OTH"}
COUNTRY_CODE = {"Oman": "OM", "India": "IN"}

_B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


# ------------------------------------------------------------------------------------------------ money helpers
def D(x) -> Decimal:
    if isinstance(x, Decimal):
        return x
    try:
        return Decimal(str(x).strip().replace(",", "") or "0")
    except InvalidOperation:
        return Decimal("0")


def q2(x) -> Decimal:
    return D(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def q3(x) -> Decimal:
    return D(x).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)


def qc(x, ccy: str) -> Decimal:
    """OMR has three decimals, INR and USD two."""
    return q3(x) if str(ccy).upper() == "OMR" else q2(x)


def fmt(x, ccy: str = "") -> str:
    d = qc(x, ccy) if ccy else q2(x)
    return f"{d:,.3f}" if str(ccy).upper() == "OMR" else f"{d:,.2f}"


# ------------------------------------------------------------------------------------------------ identifiers
_GSTIN = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def gstin_check_digit(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = _B36.index(ch) * (1 if i % 2 == 0 else 2)
        total += v // 36 + v % 36
    return _B36[(36 - total % 36) % 36]


def gstin_check(g: str) -> Tuple[str, str]:
    """Return (level, message). level is ok, warn or err. Format is the 15-character GSTIN layout; the last character is a check digit."""
    g = (g or "").strip().upper()
    if not g:
        return "err", "Supplier GSTIN is missing (rule 46(a))."
    if not _GSTIN.match(g):
        return "err", "GSTIN does not match the 15-character format (2-digit state code, PAN, entity number, Z, check character)."
    if gstin_check_digit(g[:14]) != g[14]:
        return "warn", "GSTIN format is right but the check character does not match. Confirm the number on the GST portal."
    return "ok", "GSTIN format and check character are valid. Whether it is active is shown only on the GST portal."


_INVNO = re.compile(r"^[A-Za-z0-9/-]{1,16}$")


def invoice_no_issues(no: str, einvoice: bool = True) -> List[Tuple[str, str]]:
    no = (no or "").strip()
    out: List[Tuple[str, str]] = []
    if not no:
        return [("err", "Invoice number is missing.")]
    if len(no) > 16:
        out.append(("err", "Invoice number is longer than 16 characters (rule 46(b))."))
    if not re.match(r"^[A-Za-z0-9/-]+$", no):
        out.append(("err", "Invoice number may contain only letters, digits, '/' and '-' (rule 46(b))."))
    if einvoice and (no[0] in "0/-"):
        out.append(("warn", "An e-invoice number should not start with 0, '/' or '-' (reported by a secondary source; confirm in the schema notes)."))
    return out


def _date(x) -> Optional[dt.date]:
    if isinstance(x, dt.date):
        return x
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except ValueError:
        return None


def _ddmmyyyy(d: Optional[dt.date]) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


# ------------------------------------------------------------------------------------------------ India: GST export invoice
def india_export(inv: Dict) -> Dict:
    """inv keys (strings or numbers): kind, no, date, currency, fx (INR per 1 unit of invoice currency), route LUT|IGST, goods (bool), lut_arn, lut_date,
    seller{name,addr,gstin,state_code,pin,loc}, buyer{name,addr,country,city}, lines[{desc,code,qty,unit,uqc,price,discount,rate}],
    other_charges, shipping_bill_no, shipping_bill_date, port, iec, incoterm, delivery, place_note."""
    ccy = str(inv.get("currency", "USD")).upper()
    fx = D(inv.get("fx", "0")) if ccy != "INR" else Decimal("1")
    route = inv.get("route", "LUT")
    goods = bool(inv.get("goods", True))
    issues: List[Tuple[str, str]] = []
    lines = []
    for i, ln in enumerate(inv.get("lines", []), 1):
        qty, price, disc = D(ln.get("qty", 0)), D(ln.get("price", 0)), D(ln.get("discount", 0))
        rate = D(ln.get("rate", 0))
        gross = q2(qty * price)
        gross_inr = q2(gross * fx)
        disc_inr = q2(D(disc) * fx)
        taxable = q2(gross_inr - disc_inr)
        igst = q2(taxable * rate / Decimal("100")) if route == "IGST" else Decimal("0.00")
        code = re.sub(r"\s", "", str(ln.get("code", "")))
        unit = str(ln.get("unit", "")).strip()
        uqc = str(ln.get("uqc", "") or UNIT_TO_UQC.get(unit.lower(), "")).upper()
        lines.append(dict(sl=i, desc=str(ln.get("desc", "")), code=code, qty=qty, unit=unit, uqc=uqc, price=price, discount=disc, gross=gross, gross_fc=gross,
                          gross_inr=gross_inr, discount_inr=disc_inr, taxable=taxable, rate=rate, igst=igst, total=q2(taxable + igst)))
    other = q2(D(inv.get("other_charges", 0)) * fx)
    assess = q2(sum((l["taxable"] for l in lines), Decimal("0")))
    igst_total = q2(sum((l["igst"] for l in lines), Decimal("0")))
    total = q2(assess + igst_total + other)
    fc_total = q2(sum((l["gross"] - l["discount"] for l in lines), Decimal("0")) + D(inv.get("other_charges", 0)))
    s, b = inv.get("seller", {}), inv.get("buyer", {})
    d = _date(inv.get("date"))
    # compliance checks
    lv, msg = gstin_check(s.get("gstin", ""))
    issues.append((lv, msg))
    sc = str(s.get("state_code", "")).strip()
    g = str(s.get("gstin", "")).strip().upper()
    if g and sc and g[:2] != sc.zfill(2):
        issues.append(("err", "Seller state code does not match the first two digits of the GSTIN."))
    for lv2, m2 in invoice_no_issues(inv.get("no", "")):
        issues.append((lv2, m2))
    if not d:
        issues.append(("err", "Invoice date is missing (rule 46(c))."))
    if not str(s.get("name", "")).strip() or not str(s.get("addr", "")).strip():
        issues.append(("err", "Supplier name and address are required (rule 46(a))."))
    if not str(b.get("name", "")).strip() or not str(b.get("addr", "")).strip():
        issues.append(("err", "Recipient name and address are required for an export invoice (rule 46, export proviso)."))
    if not str(b.get("country", "")).strip():
        issues.append(("err", "Country of destination is required on an export invoice irrespective of value (rule 46, export proviso)."))
    if not str(inv.get("delivery", "")).strip():
        issues.append(("warn", "Delivery address is not entered (rule 46(o))."))
    if not lines:
        issues.append(("err", "Add at least one line."))
    if ccy != "INR" and fx <= 0:
        issues.append(("err", f"Enter the rupee value of 1 {ccy} (exchange rate). The GST amounts are shown in rupees."))
    zero = [str(l["sl"]) for l in lines if l["qty"] <= 0 or l["price"] <= 0]
    if zero:
        issues.append(("warn", f"Line {', '.join(zero)}: quantity or unit price is zero."))
    for l in lines:
        if not l["desc"].strip():
            issues.append(("err", f"Line {l['sl']}: description is missing (rule 46(h))."))
        digits = re.sub(r"\D", "", l["code"])
        if len(digits) < 4:
            issues.append(("err", f"Line {l['sl']}: HSN/SAC must have at least 4 digits (6 if aggregate turnover is above Rs 5 crore; notification 78/2020)."))
        elif len(digits) < 6:
            issues.append(("warn", f"Line {l['sl']}: only {len(digits)} digits. Use 6 digits if your aggregate turnover is above Rs 5 crore (notification 78/2020)."))
        if goods and (not l["uqc"] or (l["uqc"] not in UQC)):
            issues.append(("warn", f"Line {l['sl']}: unit quantity code {l['uqc'] or 'missing'} is not in the common UQC list; choose a GST UQC code."))
        if not goods and len(digits) >= 2 and not digits.startswith("99"):
            issues.append(("warn", f"Line {l['sl']}: a service accounting code (SAC) starts with 99. The CPC code shown for a service is not the SAC."))
    if route == "LUT":
        if not str(inv.get("lut_arn", "")).strip():
            issues.append(("warn", "LUT acknowledgement number (ARN) is not entered. A Letter of Undertaking in FORM GST RFD-11 must be furnished before export without payment of IGST."))
    else:
        if all(l["rate"] <= 0 for l in lines) and lines:
            issues.append(("err", "You chose to pay IGST but no IGST rate is entered. Enter the rate for each line; the tool does not assume one."))
    if goods:
        if not str(inv.get("shipping_bill_no", "")).strip():
            issues.append(("warn", "Shipping bill number is not entered yet. It is needed for GSTR-1 table 6A and for the e-invoice export details."))
        port = str(inv.get("port", "")).strip().upper()
        if port and not re.match(r"^[A-Z0-9]{6}$", port):
            issues.append(("warn", "Port code should be the 6-character ICEGATE code (for example INMAA4)."))
        if not port:
            issues.append(("warn", "Port code is not entered."))
    iec = str(inv.get("iec", "")).strip()
    if goods and iec and not re.match(r"^[A-Z0-9]{10}$", iec.upper()):
        issues.append(("warn", "Importer-Exporter Code (IEC) has 10 characters."))
    if igst_total == 0 and route == "IGST" and lines:
        issues.append(("warn", "IGST is zero. Check the rate entered."))
    if sum(1 for lv3, _ in issues if lv3 == "err") == 0:
        issues.append(("ok", "All mandatory rule 46 fields for an export invoice are present."))
    endorsement = ENDORSE_IGST if route == "IGST" else ENDORSE_LUT
    res = dict(kind="IN_GST", no=str(inv.get("no", "")), date=d, currency=ccy, fx=fx, route=route, goods=goods, lines=lines, assessable=assess, igst=igst_total,
               other_charges=other, total=total, total_fc=fc_total, endorsement=endorsement, issues=issues, seller=s, buyer=b,
               supply_type="EXPWP" if route == "IGST" else "EXPWOP", shipping_bill_no=str(inv.get("shipping_bill_no", "")), shipping_bill_date=_date(inv.get("shipping_bill_date")),
               port=str(inv.get("port", "")).upper(), lut_arn=str(inv.get("lut_arn", "")), lut_date=_date(inv.get("lut_date")), iec=iec, incoterm=str(inv.get("incoterm", "")),
               delivery=str(inv.get("delivery", "")), country=str(b.get("country", "")))
    res["einvoice"] = einvoice_json(res)
    res["einvoice_issues"] = validate_einvoice(res["einvoice"])
    return res


def _n(x: Decimal, places: int = 2):
    return float(x.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP))


def einvoice_json(r: Dict) -> List[Dict]:
    """Draft INV-01 v1.1 payload for the e-invoice bulk tool or the IRP. The IRN and QR code are created by the IRP, not here."""
    s, b = r["seller"], r["buyer"]
    items = []
    for l in r["lines"]:
        items.append(dict(SlNo=str(l["sl"]), PrdDesc=l["desc"][:300], IsServc="N" if r["goods"] else "Y", HsnCd=re.sub(r"\D", "", l["code"]), Qty=_n(l["qty"], 3),
                          Unit=l["uqc"] or "OTH", UnitPrice=_n(q2(l["gross_inr"] / l["qty"]) if l["qty"] else Decimal(0), 2), TotAmt=_n(l["gross_inr"]),
                          Discount=_n(l["discount_inr"]), AssAmt=_n(l["taxable"]), GstRt=_n(l["rate"]), IgstAmt=_n(l["igst"]), CesRt=0, CesAmt=0, TotItemVal=_n(l["total"])))
    doc = dict(Version="1.1",
               TranDtls=dict(TaxSch="GST", SupTyp=r["supply_type"], RegRev="N", IgstOnIntra="N"),
               DocDtls=dict(Typ="INV", No=r["no"], Dt=_ddmmyyyy(r["date"])),
               SellerDtls=dict(Gstin=str(s.get("gstin", "")).upper(), LglNm=str(s.get("name", ""))[:100], Addr1=str(s.get("addr", ""))[:100], Loc=str(s.get("loc", "") or "")[:50],
                               Pin=_pin(s.get("pin")), Stcd=str(s.get("state_code", "")).zfill(2)),
               BuyerDtls=dict(Gstin="URP", LglNm=str(b.get("name", ""))[:100], Pos="96", Addr1=str(b.get("addr", ""))[:100], Loc=str(b.get("city", "") or b.get("country", ""))[:50], Pin=999999, Stcd="96"),
               ItemList=items,
               ValDtls=dict(AssVal=_n(r["assessable"]), CgstVal=0, SgstVal=0, IgstVal=_n(r["igst"]), CesVal=0, StCesVal=0, Discount=0, OthChrg=_n(r["other_charges"]),
                            RndOffAmt=0, TotInvVal=_n(r["total"]), TotInvValFc=_n(r["total_fc"])))
    exp = dict(ForCur=r["currency"], CntCode=COUNTRY_CODE.get(r["country"], str(r["country"])[:2].upper()), RefClm="Y" if r["route"] == "IGST" else "N")
    if r["goods"]:
        exp.update(ShipBNo=r["shipping_bill_no"][:20], ShipBDt=_ddmmyyyy(r["shipping_bill_date"]), Port=r["port"])
    doc["ExpDtls"] = exp
    return [doc]


def _pin(x) -> int:
    try:
        return int(re.sub(r"\D", "", str(x)) or 0)
    except ValueError:
        return 0


def validate_einvoice(payload: List[Dict]) -> List[Tuple[str, str]]:
    """Checks against the field rules read in the official schema workbook (INV-01 v1.1). A pass here is not an IRP acceptance."""
    out: List[Tuple[str, str]] = []
    for doc in payload:
        dd = doc["DocDtls"]
        if not dd["No"] or len(dd["No"]) > 16:
            out.append(("err", "DocDtls.No must be 1 to 16 characters."))
        if not re.match(r"^\d{2}/\d{2}/\d{4}$", dd["Dt"] or ""):
            out.append(("err", "DocDtls.Dt must be dd/mm/yyyy."))
        sd = doc["SellerDtls"]
        if gstin_check(sd["Gstin"])[0] == "err":
            out.append(("err", "SellerDtls.Gstin is not a valid GSTIN format."))
        if not (100000 <= sd["Pin"] <= 999999):
            out.append(("err", "SellerDtls.Pin must be a 6-digit pin code (100000 to 999999)."))
        if not sd["Loc"]:
            out.append(("err", "SellerDtls.Loc (place) is required."))
        if not sd["Addr1"] or len(sd["Addr1"]) < 1:
            out.append(("err", "SellerDtls.Addr1 is required."))
        bd = doc["BuyerDtls"]
        if not bd["LglNm"]:
            out.append(("err", "BuyerDtls.LglNm is required."))
        out.append(("warn", "BuyerDtls.Pin 999999 is a placeholder for a foreign buyer; confirm the value the IRP accepts (not stated in the schema notes read)."))
        for it in doc["ItemList"]:
            if not (3 <= len(it["PrdDesc"]) <= 300):
                out.append(("err", f"Item {it['SlNo']}: PrdDesc must be 3 to 300 characters."))
            if len(it["HsnCd"]) < 4:
                out.append(("err", f"Item {it['SlNo']}: HsnCd must have at least 4 digits."))
            if it["UnitPrice"] < 0 or it["Qty"] < 0:
                out.append(("err", f"Item {it['SlNo']}: quantity and unit price cannot be negative."))
            if abs(it["TotAmt"] - it["Discount"] - it["AssAmt"]) > 0.011:
                out.append(("err", f"Item {it['SlNo']}: TotAmt less Discount must equal AssAmt."))
        vd = doc["ValDtls"]
        s_ass = round(sum(i["AssAmt"] for i in doc["ItemList"]), 2)
        s_igst = round(sum(i["IgstAmt"] for i in doc["ItemList"]), 2)
        if abs(s_ass - vd["AssVal"]) > 0.011 or abs(s_igst - vd["IgstVal"]) > 0.011:
            out.append(("err", "ValDtls totals do not match the item list."))
        if abs(vd["AssVal"] + vd["IgstVal"] + vd["OthChrg"] - vd["TotInvVal"]) > 0.011:
            out.append(("err", "TotInvVal must equal AssVal + IgstVal + OthChrg."))
        ex = doc.get("ExpDtls", {})
        if not ex.get("ForCur") or not ex.get("CntCode"):
            out.append(("err", "ExpDtls.ForCur and ExpDtls.CntCode are required for an export."))
        if "ShipBNo" in ex and not ex["ShipBNo"]:
            out.append(("warn", "Shipping bill details are blank; they are optional in the schema but needed for GSTR-1."))
    if not any(lv == "err" for lv, _ in out):
        out.insert(0, ("ok", "The draft passes the schema field checks. The IRN and QR code are generated only by the Invoice Registration Portal."))
    return out


# ------------------------------------------------------------------------------------------------ Oman: VAT tax invoice
CATS = {"S": "Standard rate 5%", "Z": "Zero-rated", "E": "Exempt", "O": "Outside scope"}


def oman_tax_invoice(inv: Dict) -> Dict:
    """Oman VAT tax invoice with the 13 items of article 144 of the Executive Regulations and the Peppol PINT OM data pack."""
    ccy = str(inv.get("currency", "OMR")).upper()
    rate_fx = D(inv.get("fx", "0")) if ccy != "OMR" else Decimal("1")  # OMR per 1 unit of invoice currency
    s, b = inv.get("seller", {}), inv.get("buyer", {})
    issues: List[Tuple[str, str]] = []
    lines = []
    for i, ln in enumerate(inv.get("lines", []), 1):
        cat = str(ln.get("cat", "S")).upper()
        qty, price, disc = D(ln.get("qty", 0)), D(ln.get("price", 0)), D(ln.get("discount", 0))
        gross = qc(qty * price, ccy)
        taxable = qc(gross - disc, ccy)
        vat = qc(taxable * OMAN_VAT_RATE, ccy) if cat == "S" else Decimal("0")
        lines.append(dict(sl=i, desc=str(ln.get("desc", "")), code=str(ln.get("code", "")), qty=qty, unit=str(ln.get("unit", "")), price=price, discount=disc, gross=gross,
                          taxable=taxable, cat=cat, rate=OMAN_VAT_RATE * 100 if cat == "S" else Decimal("0"), vat=vat, total=qc(taxable + vat, ccy)))
    taxable_total = qc(sum((l["taxable"] for l in lines), Decimal("0")), ccy)
    vat_total = qc(sum((l["vat"] for l in lines), Decimal("0")), ccy)
    total = qc(taxable_total + vat_total, ccy)
    issue_d, supply_d, pay_d, adv_d = _date(inv.get("date")), _date(inv.get("supply_date")), _date(inv.get("payment_date")), _date(inv.get("advance_date"))
    to_omr = (lambda x: q3(D(x) * rate_fx))
    taxable_omr, vat_omr, total_omr = (to_omr(taxable_total), to_omr(vat_total), to_omr(total)) if ccy != "OMR" else (taxable_total, vat_total, total)
    # article 144 checks
    if not str(s.get("name", "")).strip() or not str(s.get("addr", "")).strip():
        issues.append(("err", "Supplier full name and address are required (article 144(4))."))
    vatin_in = str(s.get("vatin", "")).strip().upper()
    if not vatin_in:
        issues.append(("err", "Supplier VAT registration number (tax ID) is required (article 144(4))."))
    elif not re.match(r"^OM\d{10}$", vatin_in):
        issues.append(("warn", "The Oman VAT number is normally OM followed by 10 digits. Confirm the number on your registration certificate."))
    if not str(b.get("name", "")).strip() or not str(b.get("addr", "")).strip():
        issues.append(("err", "Customer full name and address are required (article 144(5))."))
    if not str(b.get("taxid", "")).strip():
        issues.append(("warn", "Customer tax identification number is not entered. If the customer has none, state the equivalent in the customer's country of residence (article 144(5))."))
    if not str(inv.get("no", "")).strip():
        issues.append(("err", "Sequential invoice number is required (article 144(3))."))
    if not issue_d:
        issues.append(("err", "Date of issue is required (article 144(2))."))
    if not supply_d:
        issues.append(("err", "Date of supply is required (article 144(2))."))
    if issue_d and supply_d and (issue_d - supply_d).days > 15:
        issues.append(("warn", "The invoice is issued more than 15 days after the supply. The Tax Authority guide requires issue within 15 days of the supply or payment."))
    if not lines:
        issues.append(("err", "Add at least one line."))
    zero = [str(l["sl"]) for l in lines if l["qty"] <= 0 or l["price"] <= 0]
    if zero:
        issues.append(("warn", f"Line {', '.join(zero)}: quantity or unit price is zero."))
    for l in lines:
        if not l["desc"].strip():
            issues.append(("err", f"Line {l['sl']}: description is missing (article 144(6))."))
        if l["cat"] not in CATS:
            issues.append(("err", f"Line {l['sl']}: category must be S, Z, E or O."))
    if ccy != "OMR" and rate_fx <= 0:
        issues.append(("err", f"Enter the exchange rate (OMR per 1 {ccy}). The VAT must be shown in OMR (PINT OM BTOM-003)."))
    if any(l["cat"] == "Z" for l in lines):
        issues.append(("warn", "Zero-rated export of goods needs proof that the goods left the GCC within 90 days (article 52 of the Executive Regulations, T4 guide). Keep the customs export declaration."))
    if total_omr < Decimal("500") and total_omr > 0:
        issues.append(("warn", "The total is below OMR 500. A simplified tax invoice may be allowed for supplies below this value; confirm the conditions with the Tax Authority."))
    if not any(lv == "err" for lv, _ in issues):
        issues.insert(0, ("ok", "All items of article 144 that this tool can check are present."))
    res = dict(kind="OM_VAT", no=str(inv.get("no", "")), date=issue_d, supply_date=supply_d, payment_date=pay_d, advance_date=adv_d, currency=ccy, fx=rate_fx, lines=lines,
               taxable=taxable_total, vat=vat_total, total=total, taxable_omr=taxable_omr, vat_omr=vat_omr, total_omr=total_omr, seller=s, buyer=b, issues=issues,
               export=bool(inv.get("export", False)), notes=str(inv.get("notes", "")))
    res["pint"] = pint_pack(res)
    return res


def pint_uuid(vatin: str, no: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"om-vat|{vatin}|{no}"))


def transaction_bitmap(export: bool = False, simplified: bool = False) -> str:
    """BTOM-001: 20 characters of 1 and 0. Position 1 full tax invoice, 2 simplified, 7 export (as read in the PINT OM specification)."""
    bits = ["0"] * 20
    bits[1 if simplified else 0] = "1"
    if export:
        bits[6] = "1"
    return "".join(bits)


def pint_pack(r: Dict) -> Dict:
    """Data pack for the accredited service provider. Field names follow the PINT OM business terms read on docs.peppol.eu; it is not an XML file."""
    s, b = r["seller"], r["buyer"]
    vatin = str(s.get("vatin", "")).strip().upper()
    iid = pint_uuid(vatin, r["no"])
    pack = {"CustomizationID": "urn:peppol:pint:billing-1@om-1", "ProfileID": "urn:peppol:bis:billing", "InvoiceTypeCode": "380",
            "BTOM-001 transaction type": transaction_bitmap(r["export"]), "BTOM-002 invoice UUID (version 5)": iid, "BTOM-004 seller UUID": str(uuid.uuid5(uuid.NAMESPACE_URL, f"om-seller|{vatin}")),
            "ID": r["no"], "IssueDate": r["date"].isoformat() if r["date"] else "", "DocumentCurrencyCode": r["currency"], "TaxCurrencyCode": "OMR",
            "Seller": {"name": s.get("name", ""), "address": s.get("addr", ""), "VATIN": vatin},
            "Buyer": {"name": b.get("name", ""), "address": b.get("addr", ""), "tax id": b.get("taxid", "")},
            "Lines": [{"id": l["sl"], "description": l["desc"], "quantity": str(l["qty"]), "unit price": str(l["price"]), "net amount": str(l["taxable"]),
                       "VAT category": l["cat"], "VAT rate": str(l["rate"]), "VAT amount": str(l["vat"])} for l in r["lines"]],
            "Totals": {"net": str(r["taxable"]), "VAT": str(r["vat"]), "gross": str(r["total"])}}
    if r["currency"] != "OMR":
        pack["BTOM-003 exchange rate (OMR per 1 %s)" % r["currency"]] = str(r["fx"])
        pack["VAT in OMR (tax accounting currency)"] = str(r["vat_omr"])
    return pack


def pint_uuid_ok(u: str) -> bool:
    return bool(re.match(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-5[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$", u))


# ------------------------------------------------------------------------------------------------ return feeds
def _by_kind(register: Iterable[Dict], kind: str) -> List[Dict]:
    return [r for r in register if r.get("kind") == kind]


def compute(rec_input: Dict) -> Dict:
    return india_export(rec_input) if rec_input.get("kind") == "IN_GST" else oman_tax_invoice(rec_input)


def gstr1_feed(results: List[Dict]) -> Dict:
    """Feed for GSTR-1 table 6A (exports), table 12 (HSN summary), table 13 (documents issued) and GSTR-3B table 3.1(b). Figures are in rupees."""
    inv = [r for r in results if r["kind"] == "IN_GST"]
    t6a = []
    for r in sorted(inv, key=lambda x: (x["date"] or dt.date.min, x["no"])):
        rates = sorted({l["rate"] for l in r["lines"]}) or [Decimal(0)]
        for rt in rates:
            ls = [l for l in r["lines"] if l["rate"] == rt]
            t6a.append(dict(export_type="WPAY" if r["route"] == "IGST" else "WOPAY", invoice_no=r["no"], invoice_date=_ddmmyyyy(r["date"]),
                            invoice_value=str(r["total"]), port_code=r["port"], shipping_bill_no=r["shipping_bill_no"], shipping_bill_date=_ddmmyyyy(r["shipping_bill_date"]),
                            rate=str(rt), taxable_value=str(q2(sum((l["taxable"] for l in ls), Decimal(0)))), igst=str(q2(sum((l["igst"] for l in ls), Decimal(0)))), cess="0.00"))
    hsn: Dict[Tuple, Dict] = {}
    for r in inv:
        for l in r["lines"]:
            k = (re.sub(r"\D", "", l["code"]), l["uqc"], str(l["rate"]))
            h = hsn.setdefault(k, dict(hsn=k[0], description=l["desc"][:30], uqc=k[1] or "NA", total_quantity=Decimal(0), rate=k[2], total_value=Decimal(0), taxable_value=Decimal(0), igst=Decimal(0), cgst="0.00", sgst="0.00", cess="0.00"))
            h["total_quantity"] += l["qty"]
            h["total_value"] += l["total"]
            h["taxable_value"] += l["taxable"]
            h["igst"] += l["igst"]
    t12 = [{**h, "total_quantity": str(h["total_quantity"]), "total_value": str(q2(h["total_value"])), "taxable_value": str(q2(h["taxable_value"])), "igst": str(q2(h["igst"]))} for h in hsn.values()]
    nos = sorted(r["no"] for r in inv)
    t13 = [dict(nature="Invoices for outward supply", sr_no_from=nos[0], sr_no_to=nos[-1], total_number=len(nos), cancelled=0)] if nos else []
    taxable = q2(sum((r["assessable"] for r in inv), Decimal(0)))
    igst = q2(sum((r["igst"] for r in inv), Decimal(0)))
    t6a_igst = q2(sum((D(x["igst"]) for x in t6a), Decimal(0)))
    return dict(table_6A=t6a, table_12=t12, table_13=t13,
                gstr3b_3_1_b=dict(taxable_value=str(taxable), igst=str(igst), check=("The IGST in 3.1(b) must not be less than the IGST in tables 6A and 6B: " + ("matches." if igst >= t6a_igst else "does not match; review."))),
                count=len(inv))


def oman_quarter(d: Optional[dt.date]) -> str:
    if not d:
        return ""
    q = (d.month - 1) // 3 + 1
    return f"{d.year}-Q{q}"


def quarter_due(q: str) -> Optional[dt.date]:
    m = re.match(r"^(\d{4})-Q([1-4])$", q or "")
    if not m:
        return None
    y, n = int(m.group(1)), int(m.group(2))
    end = {1: dt.date(y, 3, 31), 2: dt.date(y, 6, 30), 3: dt.date(y, 9, 30), 4: dt.date(y, 12, 31)}[n]
    return end + dt.timedelta(days=30)


def oman_vat_feed(results: List[Dict], quarter: str, purchases: Optional[Dict] = None) -> Dict:
    """Feed for the Oman VAT return by tax period (calendar quarter). Output boxes come from the invoices; input boxes are typed by the user.
    Boxes read in the Tax Authority return guide: 1a, 1b, 1c, 3a, 5a, 6a, 7a, 7b. Net VAT is output VAT less input VAT."""
    p = {k: D(v) for k, v in (purchases or {}).items()}
    inv = [r for r in results if r["kind"] == "OM_VAT" and oman_quarter(r["supply_date"] or r["date"]) == quarter]
    b1a = dict(value=Decimal(0), vat=Decimal(0))
    b1b = Decimal(0)
    b1c = Decimal(0)
    b3a = Decimal(0)
    out_of_scope = Decimal(0)
    for r in inv:
        for l in r["lines"]:
            v_omr = q3(l["taxable"] * r["fx"])
            vat_omr = q3(l["vat"] * r["fx"])
            if l["cat"] == "S":
                b1a["value"] += v_omr
                b1a["vat"] += vat_omr
            elif l["cat"] == "Z":
                if r["export"]:
                    b3a += v_omr
                else:
                    b1b += v_omr
            elif l["cat"] == "E":
                b1c += v_omr
            else:
                out_of_scope += v_omr
    box_5a = q3(b1a["vat"] + p.get("2a_vat", 0) + p.get("2b_vat", 0) + p.get("4a_vat", 0))
    box_6 = q3(p.get("6a_vat", 0) + p.get("6b_vat", 0) + p.get("6c_vat", 0) + p.get("6d_vat", 0))
    net = q3(box_5a + p.get("5b_vat", 0) - box_6)
    due = quarter_due(quarter)
    boxes = [("1a", "Supplies at 5%: value excluding VAT (OMR)", q3(b1a["value"])), ("1a", "Supplies at 5%: VAT (OMR)", q3(b1a["vat"])),
             ("1b", "Zero-rated supplies in Oman, excluding exports (OMR)", q3(b1b)), ("1c", "Exempt supplies (OMR)", q3(b1c)),
             ("3a", "Zero-rated exports (OMR)", q3(b3a)), ("5a", "Total VAT due on sales and reverse-charge purchases (OMR)", box_5a),
             ("7b", "Input VAT: 6a + 6b + 6c + 6d (OMR)", box_6), ("Net", "Net VAT payable (+) or refundable (-): output less input (OMR)", net)]
    notes = []
    if out_of_scope:
        notes.append(f"Outside-scope supplies of OMR {q3(out_of_scope)} are not in any return box.")
    if net < Decimal("-100"):
        notes.append("A refund above OMR 100 needs the 'I want to be refunded' tick and the Taxpayer Checklist spreadsheet with the invoice listings, as set out in the return guide.")
    notes.append("The guide's own total line for box 7c adds boxes 7a and 7b. Net VAT is output VAT less input VAT, so check the portal's calculated figure before you file.")
    return dict(quarter=quarter, invoices=len(inv), boxes=boxes, net=net, due=due, notes=notes)


def buyer_side_feed(results: List[Dict], inv_rate_pct: Optional[Dict] = None) -> Dict:
    """Indicative feed for the buyer of the invoices in the register. Customs value, import duty and credit eligibility are set by the customs authorities."""
    oman_buys = [r for r in results if r["kind"] == "IN_GST"]
    india_buys = [r for r in results if r["kind"] == "OM_VAT"]
    om_rows = []
    for r in oman_buys:
        box = "4b (imports of goods, value)" if r["goods"] else "2b (reverse charge on services from outside the GCC)"
        om_rows.append(dict(invoice=r["no"], currency=r["currency"], invoice_value=str(r["total_fc"]), oman_return_box=box,
                            remark="Goods: customs value is fixed by Oman Customs and collected with the duties. Services: VAT is worked out by the portal in box 2b."))
    in_rows = []
    for r in india_buys:
        in_rows.append(dict(invoice=r["no"], currency=r["currency"], invoice_value=str(r["total"]),
                            india_return_table="Services: GSTR-3B table 3.1(d), reverse charge. Goods: IGST is paid on the bill of entry; the credit table is Not yet verified in this tool.",
                            remark="Enter the IGST rate yourself on the return; this tool does not assume one."))
    return dict(oman_buyer=om_rows, india_buyer=in_rows)


# ------------------------------------------------------------------------------------------------ register (session memory only, user downloads and uploads)
def register_to_json(items: List[Dict]) -> str:
    return json.dumps(items, indent=2, default=str)


def register_from_json(text: str) -> List[Dict]:
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("The file must hold a list of invoices.")
    out = []
    for it in data:
        if not isinstance(it, dict) or it.get("kind") not in ("IN_GST", "OM_VAT"):
            raise ValueError("An entry is not an invoice saved by this tool.")
        out.append(it)
    return out


def duplicates(items: List[Dict]) -> List[str]:
    seen, dup = set(), []
    for it in items:
        k = (it.get("kind"), str(it.get("no", "")).strip().upper(), (it.get("seller", {}) or {}).get("gstin", ""))
        if k in seen:
            dup.append(str(it.get("no")))
        seen.add(k)
    return dup
