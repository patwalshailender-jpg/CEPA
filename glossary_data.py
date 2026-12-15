"""Verified term list for the Hindi and Arabic interface (read 15 Dec 2026).
Each entry gives wording seen on an official page and the page it was seen on. A term with no wording for one language
was not found on an official page, so the app does not claim one. This list does not replace a native reviewer:
it fixes the vocabulary so that the same concept is worded the same way everywhere in the app."""

PIB_CEPA = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2267654&lang=2&reg=48"
PIB_TEXTILE = "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2268761&lang=2&reg=48"
GST_HI = "https://gstcouncil.gov.in/sites/default/files/2024-02/gst-overview-hindi.pdf"
CGST_HI = "https://indiacode.gov.in/server/api/core/bitstreams/905c79e4-f31a-46ec-9e14-0276103680e0/content"
IGST_HI = "https://www.indiacode.nic.in/bitstream/123456789/2251/2/h201713.pdf"
N10_HI = "https://cbic-gst.gov.in/hindi/pdf/integrated-tax-rate/Notification10-IGST-Hindi.pdf"
OM_CUSTOMS = "https://www.customs.gov.om/ar/agreements/cepa"
OM_DEC189 = "https://qanoon.om/p/2026/ta20260189/"
OM_VAT_AR = ("https://tms.taxoman.gov.om/portal/documents/20126/1414820/%D9%85%D8%B1%D8%B3%D9%88%D9%85+%D9%82%D8%A7%D9%86%D9%88%D9%86+"
             "%D8%B6%D8%B1%D9%8A%D8%A8%D8%A9+%D8%A7%D9%84%D9%82%D9%8A%D9%85%D8%A9+%D8%A7%D9%84%D9%85%D8%B6%D8%A7%D9%81%D8%A9.pdf/"
             "9ea1fc8a-46cd-9ad8-df5d-f596302c078a?t=1733169735722")

# keys: concept, hi, hi_src, hi_url, ar, ar_src, ar_url, avoid_hi, avoid_ar, note
GLOSSARY = [
    dict(concept="India-Oman CEPA", hi="भारत-ओमान व्यापक आर्थिक भागीदारी समझौता (सीईपीए)", hi_src="PIB Hindi, 1 Jun 2026", hi_url=PIB_CEPA,
         ar="اتفاقية الشراكة الاقتصادية الشاملة (CEPA) بين سلطنة عمان وجمهورية الهند", ar_src="Oman Customs, Arabic agreement page", ar_url=OM_CUSTOMS,
         avoid_hi=["सेपा"], avoid_ar=[], note="The short Hindi form is सीईपीए, as PIB writes it."),
    dict(concept="Customs duty", hi="सीमा शुल्क", hi_src="GST Council Hindi overview", hi_url=GST_HI,
         ar="الرسوم الجمركية", ar_src="Oman Customs, Arabic agreement page", ar_url=OM_CUSTOMS, avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Zero duty (duty-free access)", hi="शून्य शुल्क", hi_src="PIB Hindi, 1 Jun 2026", hi_url=PIB_CEPA,
         ar="", ar_src="", ar_url="", avoid_hi=[], avoid_ar=[], note="Arabic wording for zero duty was not checked on an official page."),
    dict(concept="Certificate of origin", hi="मूल प्रमाण पत्र", hi_src="PIB Hindi, 3 Jun 2026", hi_url=PIB_TEXTILE,
         ar="شهادة المنشأ", ar_src="Oman Customs, Arabic agreement page", ar_url=OM_CUSTOMS, avoid_hi=["उत्पत्ति प्रमाण"], avoid_ar=[],
         note="A DGFT public notice in Hindi writes उद्गम प्रमाण पत्र. Both are official; the app uses the PIB form everywhere."),
    dict(concept="Preferential treatment (preferential duty)", hi="तरजीही शुल्क", hi_src="PIB Hindi, 1 Jun 2026", hi_url=PIB_CEPA,
         ar="المعاملة التفضيلية", ar_src="Oman Customs, Arabic agreement page", ar_url=OM_CUSTOMS, avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Invoice", hi="बीजक", hi_src="CGST Act 2017, Hindi text, s.2(66)", hi_url=CGST_HI,
         ar="الفاتورة", ar_src="Oman Customs, Arabic agreement page (purchase invoice)", ar_url=OM_CUSTOMS, avoid_hi=["चालान"], avoid_ar=[],
         note="Hindi statute and CBIC leaflets use बीजक. The everyday word चालान is not used in the app."),
    dict(concept="Tax invoice", hi="कर बीजक", hi_src="CGST Act 2017, Hindi text, s.2(66)", hi_url=CGST_HI,
         ar="الفاتورة الضريبية", ar_src="Oman Tax Authority Decision 189/2026, Arabic text", ar_url=OM_DEC189, avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Electronic tax invoice (e-invoice)", hi="", hi_src="", hi_url="",
         ar="الفاتورة الضريبية الإلكترونية", ar_src="Oman Tax Authority Decision 189/2026, Arabic text", ar_url=OM_DEC189, avoid_hi=[], avoid_ar=[],
         note="No official Hindi wording was found. The app writes ई-बीजक, built from the official word बीजक; a reviewer should confirm it."),
    dict(concept="Reverse charge", hi="प्रतिलोम प्रभार", hi_src="CGST Act 2017, Hindi text, s.2(98)", hi_url=CGST_HI,
         ar="آلية الاحتساب (التكليف) العكسي", ar_src="Oman VAT Law (Royal Decree 121/2020), Arabic gazette text", ar_url=OM_VAT_AR,
         avoid_hi=["रिवर्स चार्ज"], avoid_ar=[], note="The app's Arabic shortens it to الاحتساب العكسي."),
    dict(concept="Goods and Services Tax (GST)", hi="माल और सेवा कर", hi_src="GST Council Hindi overview", hi_url=GST_HI,
         ar="", ar_src="", ar_url="", avoid_hi=[], avoid_ar=[], note="No official Arabic wording for the Indian GST was checked."),
    dict(concept="Integrated GST (IGST)", hi="एकीकृत माल और सेवा कर", hi_src="IGST Act 2017, Hindi text", hi_url=IGST_HI,
         ar="", ar_src="", ar_url="", avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Import of services", hi="सेवाओं का आयात", hi_src="IGST Act 2017, Hindi text, s.2(11)", hi_url=IGST_HI,
         ar="", ar_src="", ar_url="", avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Value Added Tax (VAT)", hi="", hi_src="", hi_url="",
         ar="ضريبة القيمة المضافة", ar_src="Oman Tax Authority Decision 189/2026, Arabic text", ar_url=OM_DEC189, avoid_hi=[], avoid_ar=[],
         note="Hindi writes the abbreviation VAT in this app."),
    dict(concept="Taxable person (Oman)", hi="", hi_src="", hi_url="",
         ar="الخاضع للضريبة", ar_src="Oman Tax Authority Decision 189/2026, Arabic text", ar_url=OM_DEC189, avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Tax Authority (Oman)", hi="", hi_src="", hi_url="",
         ar="جهاز الضرائب", ar_src="Oman Tax Authority Decision 189/2026, Arabic text", ar_url=OM_DEC189, avoid_hi=[], avoid_ar=[], note=""),
    dict(concept="Notification", hi="अधिसूचना", hi_src="CBIC Hindi, Notification 10/2017-Integrated Tax (Rate)", hi_url=N10_HI,
         ar="", ar_src="", ar_url="", avoid_hi=[], avoid_ar=[], note=""),
]

# English phrase fragment (lower case) -> token the Hindi / Arabic text must contain when the phrase is translated
REQUIRED_HI = {"invoice": "बीजक", "customs duty": "सीमा शुल्क", "certificate of origin": "मूल प्रमाण"}
REQUIRED_AR = {"customs duty": "جمرك", "certificate of origin": "شهادة المنشأ"}
