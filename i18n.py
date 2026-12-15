"""UI strings in English, Arabic and Hindi.

Trade terms follow a small glossary. These translations are a first draft: Arabic and
Hindi speakers must review them before submission (see MASTER_PROMPT.md, language checks).
Legal terms, duty rates and HS descriptions are never machine-translated on the fly.
"""

LANGS = {"English": "en", "العربية": "ar", "हिन्दी": "hi"}

STR = {
    "en": {
        "tab_overview": "Overview", "pick_goods": "Pick a product (type to search)", "pick_services": "Pick a service sector",
        "settings": "Settings", "summary": "In plain words", "official_links": "Official sources", "open": "Open",
        "step_find": "Find", "step_duty": "Duty", "step_qualify": "Qualify", "step_file": "File",
        "pick_prompt": "Pick a product above to see its duty, origin rule, documents and tax in every tab.",
        "search_words": "Search in words", "guide_note": "Basic summary and official sources",
        "app": "CEPA Finder", "tagline": "What the India-Oman CEPA can save you, whether you qualify, and what to file",
        "dir_label": "Direction", "i2o": "India to Oman", "o2i": "Oman to India",
        "tab_concept": "Concept note", "tab_goods": "Product or service", "tab_services": "Services",
        "tab_elig": "Check eligibility", "tab_pass": "CEPA Passport", "tab_tax": "Tax and invoicing",
        "tab_hub": "Business hub", "tab_lib": "CEPA Library", "tab_help": "Sources and help", "tab_admin": "Admin",
        "search": "Search a product or an HS code", "search_ph": "For example: rice, polyethylene, 271012",
        "pick": "Confirm the product", "no_match": "No match in the prototype sample (top 100 items each way).",
        "outside": "Outside prototype sample: no rate shown", "before": "Duty before CEPA", "under": "Duty under CEPA",
        "source": "Source", "as_of": "Updated as of", "disclaimer": "Demonstration only, not legal, tax or customs advice.",
        "origin_rule": "Origin rule", "value": "Shipment value", "currency": "Currency", "saving_ship": "Saving per shipment",
        "saving_year": "Saving per year", "shipments": "Shipments per year", "base_user": "Base duty you pay (%), user-entered",
        "not_verified": "Not yet verified", "partial": "Partial: only some tariff lines were verified",
        "report_err": "Report an error", "err_ph": "What looks wrong?", "send": "Send", "thanks": "Thank you. Your report is saved locally.",
        "pass": "Pass", "fail": "Fail", "cannot": "Cannot decide yet", "gap": "Gap to qualify",
        "ask": "Ask in plain words", "ask_ph": "For example: how soon does the duty on this product reach zero?",
        "ai_off": "AI answers are off (no key set). Showing the stored facts instead.",
        "language": "Language", "rate_inr": "INR per USD (user-entered)", "rate_omr": "OMR per USD",
        "download": "Download", "services_empty": "The services dataset is not loaded yet. Load the verified services annexes to switch this tab on.",
        "hub_empty": "This guide needs verified content. It is listed in the feature registry as a data-to-load item.",
    },
    "ar": {
        "tab_overview": "نظرة عامة", "pick_goods": "اختر منتجاً (اكتب للبحث)", "pick_services": "اختر قطاع خدمات",
        "settings": "الإعدادات", "summary": "بكلمات بسيطة", "official_links": "المصادر الرسمية", "open": "فتح",
        "step_find": "ابحث", "step_duty": "الرسوم", "step_qualify": "الأهلية", "step_file": "المستندات",
        "pick_prompt": "اختر منتجاً أعلاه لعرض رسومه وقاعدة المنشأ والمستندات والضرائب في كل تبويب.",
        "search_words": "ابحث بالكلمات", "guide_note": "ملخص مبسط والمصادر الرسمية",
        "app": "باحث سيبا", "tagline": "ما الذي توفره اتفاقية الشراكة الاقتصادية الشاملة بين الهند وعُمان، وهل تستحق الاستفادة منها، وما المستندات المطلوبة",
        "dir_label": "الاتجاه", "i2o": "من الهند إلى عُمان", "o2i": "من عُمان إلى الهند",
        "tab_concept": "مذكرة المفهوم", "tab_goods": "المنتج أو الخدمة", "tab_services": "الخدمات",
        "tab_elig": "فحص الأهلية", "tab_pass": "جواز السيبا", "tab_tax": "الضرائب والفوترة",
        "tab_hub": "مركز الأعمال", "tab_lib": "مكتبة سيبا", "tab_help": "المصادر والمساعدة", "tab_admin": "الإدارة",
        "search": "ابحث عن منتج أو رمز النظام المنسق", "search_ph": "مثال: أرز، بولي إيثيلين، 271012",
        "pick": "أكّد المنتج", "no_match": "لا توجد نتيجة في عينة النموذج الأولي (أعلى 100 صنف في كل اتجاه).",
        "outside": "خارج عينة النموذج الأولي: لا يُعرض أي معدل", "before": "الرسوم قبل الاتفاقية", "under": "الرسوم بموجب الاتفاقية",
        "source": "المصدر", "as_of": "آخر تحديث", "disclaimer": "للعرض التوضيحي فقط، وليس مشورة قانونية أو ضريبية أو جمركية.",
        "origin_rule": "قاعدة المنشأ", "value": "قيمة الشحنة", "currency": "العملة", "saving_ship": "الوفر لكل شحنة",
        "saving_year": "الوفر السنوي", "shipments": "عدد الشحنات في السنة", "base_user": "الرسوم الأساسية التي تدفعها (%)، يُدخلها المستخدم",
        "not_verified": "لم يُتحقق منه بعد", "partial": "جزئي: لم يُتحقق إلا من بعض البنود الجمركية",
        "report_err": "أبلغ عن خطأ", "err_ph": "ما الذي يبدو خاطئاً؟", "send": "إرسال", "thanks": "شكراً. حُفظ بلاغك محلياً.",
        "pass": "مستوفٍ", "fail": "غير مستوفٍ", "cannot": "لا يمكن الحكم بعد", "gap": "الفجوة المطلوب سدّها",
        "ask": "اسأل بكلمات بسيطة", "ask_ph": "مثال: متى تصل الرسوم على هذا المنتج إلى الصفر؟",
        "ai_off": "إجابات الذكاء الاصطناعي متوقفة (لا يوجد مفتاح). تُعرض الحقائق المخزنة بدلاً منها.",
        "language": "اللغة", "rate_inr": "روبية لكل دولار (يُدخلها المستخدم)", "rate_omr": "ريال عُماني لكل دولار",
        "download": "تنزيل", "services_empty": "لم تُحمَّل بيانات الخدمات بعد. حمّل ملاحق الخدمات الموثقة لتفعيل هذا التبويب.",
        "hub_empty": "يحتاج هذا الدليل إلى محتوى موثق. وهو مدرج في سجل الميزات ضمن بنود البيانات المطلوب تحميلها.",
    },
    "hi": {
        "tab_overview": "अवलोकन", "pick_goods": "उत्पाद चुनें (खोजने के लिए लिखें)", "pick_services": "सेवा क्षेत्र चुनें",
        "settings": "सेटिंग", "summary": "सरल शब्दों में", "official_links": "आधिकारिक स्रोत", "open": "खोलें",
        "step_find": "खोजें", "step_duty": "शुल्क", "step_qualify": "पात्रता", "step_file": "दस्तावेज़",
        "pick_prompt": "हर टैब में शुल्क, मूल नियम, दस्तावेज़ और कर देखने के लिए ऊपर उत्पाद चुनें।",
        "search_words": "शब्दों में खोजें", "guide_note": "संक्षिप्त सारांश और आधिकारिक स्रोत",
        "app": "सीईपीए फाइंडर", "tagline": "भारत-ओमान सीईपीए से आपको कितनी बचत हो सकती है, क्या आप पात्र हैं और कौन से दस्तावेज़ चाहिए",
        "dir_label": "दिशा", "i2o": "भारत से ओमान", "o2i": "ओमान से भारत",
        "tab_concept": "संकल्पना नोट", "tab_goods": "उत्पाद या सेवा", "tab_services": "सेवाएँ",
        "tab_elig": "पात्रता जाँच", "tab_pass": "सीईपीए पासपोर्ट", "tab_tax": "कर और बीजक",
        "tab_hub": "व्यापार केंद्र", "tab_lib": "सीईपीए पुस्तकालय", "tab_help": "स्रोत और सहायता", "tab_admin": "प्रशासन",
        "search": "उत्पाद या एचएस कोड खोजें", "search_ph": "उदाहरण: चावल, पॉलीएथिलीन, 271012",
        "pick": "उत्पाद की पुष्टि करें", "no_match": "प्रोटोटाइप नमूने (हर दिशा में शीर्ष 100 मद) में कोई परिणाम नहीं।",
        "outside": "प्रोटोटाइप नमूने से बाहर: कोई दर नहीं दिखाई गई", "before": "सीईपीए से पहले शुल्क", "under": "सीईपीए के अंतर्गत शुल्क",
        "source": "स्रोत", "as_of": "अद्यतन तिथि", "disclaimer": "केवल प्रदर्शन के लिए, कानूनी, कर या सीमा शुल्क सलाह नहीं।",
        "origin_rule": "मूल नियम", "value": "खेप का मूल्य", "currency": "मुद्रा", "saving_ship": "प्रति खेप बचत",
        "saving_year": "वार्षिक बचत", "shipments": "प्रति वर्ष खेपें", "base_user": "आप जो आधार शुल्क देते हैं (%), उपयोगकर्ता द्वारा दर्ज",
        "not_verified": "अभी सत्यापित नहीं", "partial": "आंशिक: केवल कुछ शुल्क पंक्तियाँ सत्यापित हुईं",
        "report_err": "त्रुटि की सूचना दें", "err_ph": "क्या गलत लग रहा है?", "send": "भेजें", "thanks": "धन्यवाद। आपकी सूचना स्थानीय रूप से सहेजी गई।",
        "pass": "उत्तीर्ण", "fail": "अनुत्तीर्ण", "cannot": "अभी निर्णय संभव नहीं", "gap": "पात्र बनने के लिए कमी",
        "ask": "सरल शब्दों में पूछें", "ask_ph": "उदाहरण: इस उत्पाद पर शुल्क कब तक शून्य होगा?",
        "ai_off": "एआई उत्तर बंद हैं (कोई कुंजी नहीं)। संग्रहीत तथ्य दिखाए जा रहे हैं।",
        "language": "भाषा", "rate_inr": "प्रति डॉलर रुपये (उपयोगकर्ता द्वारा दर्ज)", "rate_omr": "प्रति डॉलर ओमानी रियाल",
        "download": "डाउनलोड", "services_empty": "सेवाओं का डेटा अभी लोड नहीं हुआ। इस टैब को चालू करने के लिए सत्यापित सेवा अनुलग्नक लोड करें।",
        "hub_empty": "इस मार्गदर्शिका के लिए सत्यापित सामग्री चाहिए। यह फ़ीचर रजिस्टर में डेटा-लोड मद के रूप में दर्ज है।",
    },
}


_FALLBACK = {"tab_lib": "CEPA Library"}


def _readable(key: str) -> str:
    """A missing string never shows a raw key such as tab_lib: use a known name or a readable version of the key."""
    if key in _FALLBACK:
        return _FALLBACK[key]
    return key.replace("tab_", "", 1).replace("_", " ").strip().capitalize() or key


def t(lang: str, key: str) -> str:
    return STR.get(lang, STR["en"]).get(key) or STR["en"].get(key) or _readable(key)


STR["en"].update({"tab_compare": "Compare", "working_on": "Working on (the tabs follow this item)", "pick_goods": "Pick goods (up to 5 in total)", "pick_services": "Pick services",
                  "pick_prompt": "Pick a product or a service above to see its duty or rules, origin, documents and tax in every tab."})
STR["hi"].update({"tab_compare": "तुलना", "working_on": "जिस पर काम कर रहे हैं (टैब इसी को दिखाते हैं)", "pick_goods": "वस्तुएँ चुनें (कुल अधिकतम 5)", "pick_services": "सेवाएँ चुनें",
                  "pick_prompt": "ऊपर कोई वस्तु या सेवा चुनें; हर टैब में उसका शुल्क या नियम, मूल, दस्तावेज़ और कर दिखेंगे।"})
STR["ar"].update({"tab_compare": "مقارنة", "working_on": "العنصر قيد العمل (تتبعه التبويبات)", "pick_goods": "اختر السلع (حتى 5 في المجموع)", "pick_services": "اختر الخدمات",
                  "pick_prompt": "اختر منتجاً أو خدمة أعلاه لترى الرسوم أو القواعد والمنشأ والمستندات والضرائب في كل تبويب."})
