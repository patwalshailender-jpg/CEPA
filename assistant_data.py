"""The CEPA Finder help assistant: 30 prepared questions and answers in English, Hindi and Arabic.

Answers use only facts that are already in the tool (see the guides and data). Each answer points to a
tab. Hindi and Arabic are first drafts and need review by native speakers. No AI model is used here,
so an answer cannot invent a number.
"""
from __future__ import annotations

import os

# The assistant's name follows the language the person chose: English David, Hindi समीर, Arabic نور.
NAME_BY_LANG = {"en": "David", "hi": "समीर", "ar": "نور"}
NAME = NAME_BY_LANG["en"]  # English name, kept for code that needs one name


def name(lang: str) -> str:
    """Assistant name in the chosen language (falls back to English)."""
    return NAME_BY_LANG.get(lang, NAME_BY_LANG["en"])


N_HI, N_AR = NAME_BY_LANG["hi"], NAME_BY_LANG["ar"]

UI = {
    "en": dict(title=f"{NAME}, your CEPA assistant", open=f"Ask {NAME}", hello=f"Hello, I am {NAME}, your CEPA Finder assistant. How may I help you today? Please choose a topic or type your question.",
               topics="Topics", type_ph="Type your question here", send="Send", go="Take me there", more="Is there something else I can help you with?",
               close="Thank you for reaching out. Have a good day!", nomatch="I am sorry, I could not find an exact answer to that. These questions may help:", clear="Start again",
               popular="Popular questions", you="You", again="Choose another question"),
    "hi": dict(title=f"{N_HI}, आपके CEPA सहायक", open=f"{N_HI} से पूछें", hello=f"नमस्कार, मैं {N_HI} हूँ, CEPA Finder का सहायक। मैं आपकी क्या सहायता कर सकता हूँ? कृपया कोई विषय चुनें या अपना प्रश्न लिखें।",
               topics="विषय", type_ph="अपना प्रश्न यहाँ लिखें", send="भेजें", go="वहाँ ले चलें", more="क्या मैं आपकी किसी और बात में सहायता कर सकता हूँ?",
               close="संपर्क करने के लिए धन्यवाद। आपका दिन शुभ हो!", nomatch="क्षमा करें, मुझे इसका सटीक उत्तर नहीं मिला। ये प्रश्न सहायक हो सकते हैं:", clear="फिर से शुरू करें",
               popular="लोकप्रिय प्रश्न", you="आप", again="दूसरा प्रश्न चुनें"),
    "ar": dict(title=f"{N_AR}، مساعدك في CEPA", open=f"اسأل {N_AR}", hello=f"مرحباً، أنا {N_AR}، مساعد CEPA Finder. كيف يمكنني مساعدتك اليوم؟ يرجى اختيار موضوع أو كتابة سؤالك.",
               topics="المواضيع", type_ph="اكتب سؤالك هنا", send="إرسال", go="خذني إلى هناك", more="هل هناك شيء آخر يمكنني مساعدتك فيه؟",
               close="شكراً لتواصلك معنا. أتمنى لك يوماً سعيداً!", nomatch="عذراً، لم أجد إجابة دقيقة. قد تفيدك هذه الأسئلة:", clear="ابدأ من جديد",
               popular="أسئلة شائعة", you="أنت", again="اختر سؤالاً آخر"),
}

TOPICS = {  # topic id: labels
    "start": {"en": "Getting started", "hi": "शुरुआत", "ar": "البداية"},
    "duty": {"en": "Duty and origin", "hi": "शुल्क और मूल", "ar": "الرسوم وقواعد المنشأ"},
    "serv": {"en": "Services and staff", "hi": "सेवाएँ और कर्मचारी", "ar": "الخدمات والموظفون"},
    "tax": {"en": "Tax and invoices", "hi": "कर और बीजक", "ar": "الضرائب والفواتير"},
    "biz": {"en": "Business hub", "hi": "व्यापार केंद्र", "ar": "مركز الأعمال"},
    "help": {"en": "Sources and limits", "hi": "स्रोत और सीमाएँ", "ar": "المصادر والحدود"},
}

# (id, topic, tab key to open, keywords (English), {lang: (question, answer)})
QA = [
    ("q01", "start", "tab_overview", "cepa what is start in force 1 june 2026 agreement",
     {"en": ("What is the India-Oman CEPA and when did it start?", "It is the Comprehensive Economic Partnership Agreement between India and Oman. It was signed on 18 December 2025 and has been in force since 1 June 2026. The Overview tab shows the main figures."),
      "hi": ("भारत-ओमान CEPA क्या है और यह कब शुरू हुआ?", "यह भारत और ओमान के बीच व्यापक आर्थिक भागीदारी समझौता है। इस पर 18 दिसंबर 2025 को हस्ताक्षर हुए और यह 1 जून 2026 से लागू है। मुख्य आँकड़े अवलोकन टैब में हैं।"),
      "ar": ("ما هي اتفاقية الشراكة الاقتصادية الشاملة بين الهند وعُمان ومتى بدأت؟", "هي اتفاقية الشراكة الاقتصادية الشاملة بين الهند وعُمان. وُقّعت في 18 ديسمبر 2025 وهي سارية منذ 1 يونيو 2026. تجد الأرقام الرئيسية في تبويب النظرة العامة.")}),
    ("q02", "start", "tab_overview", "direction switch india to oman oman to india both ways",
     {"en": ("How do I switch between India to Oman and Oman to India?", "Use the Direction buttons at the top of the page. Every tab then shows the rates, rules and checklists for the direction you chose."),
      "hi": ("मैं भारत से ओमान और ओमान से भारत के बीच कैसे बदलूँ?", "पृष्ठ के ऊपर दिए गए दिशा बटन का उपयोग करें। हर टैब आपकी चुनी दिशा के अनुसार दर, नियम और चेकलिस्ट दिखाता है।"),
      "ar": ("كيف أنتقل بين الهند إلى عُمان وعُمان إلى الهند؟", "استخدم أزرار الاتجاه في أعلى الصفحة. ستعرض كل التبويبات الرسوم والقواعد وقوائم التحقق للاتجاه الذي اخترته.")}),
    ("q03", "start", "tab_goods", "find product search duty hs code pick",
     {"en": ("How do I find the duty on my product?", "Pick the product in the Pick goods box (type its name or HS code), or browse the top 100 list in the Product or service tab. The tab then shows the duty before and under CEPA, the origin rule and the source."),
      "hi": ("मैं अपने उत्पाद पर शुल्क कैसे देखूँ?", "उत्पाद चुनें बॉक्स में उत्पाद का नाम या HS कोड लिखें, या उत्पाद या सेवा टैब में शीर्ष 100 सूची देखें। टैब CEPA से पहले और बाद का शुल्क, मूल नियम और स्रोत दिखाएगा।"),
      "ar": ("كيف أعرف الرسوم على منتجي؟", "اختر المنتج من خانة اختيار المنتج (اكتب اسمه أو رمز HS) أو تصفح قائمة أفضل 100 في تبويب المنتج أو الخدمة. سيعرض التبويب الرسم قبل الاتفاقية وبعدها وقاعدة المنشأ والمصدر.")}),
    ("q04", "start", "tab_goods", "compare five products basket up to 5 items",
     {"en": ("Can I work with more than one product?", "Yes. You can pick up to 5 items in total (goods and services). Use the Working on selector under the pick boxes to move between them."),
      "hi": ("क्या मैं एक से अधिक उत्पादों पर काम कर सकता हूँ?", "हाँ। आप कुल 5 वस्तुएँ (उत्पाद और सेवाएँ) चुन सकते हैं। उनके बीच जाने के लिए चयन बॉक्स के नीचे 'किस पर काम कर रहे हैं' का उपयोग करें।"),
      "ar": ("هل يمكنني العمل على أكثر من منتج؟", "نعم، يمكنك اختيار ما يصل إلى 5 عناصر في المجموع (سلع وخدمات). استخدم محدد العمل على أسفل خانات الاختيار للتنقل بينها.")}),
    ("q05", "duty", "tab_help", "category letters a b c e x meaning legend",
     {"en": ("What do the category letters A, B, C, E and X mean?", "For India to Oman: A means Oman removed the duty from 1 June 2026, B means phased to zero over 5 years, C over 10 years, E means Oman prohibits the import, and X means excluded from the reduction. The legend table in Sources and help explains each one."),
      "hi": ("श्रेणी अक्षर A, B, C, E और X का क्या अर्थ है?", "भारत से ओमान के लिए: A का अर्थ है ओमान ने 1 जून 2026 से शुल्क हटा दिया, B का अर्थ 5 वर्ष में शून्य, C का अर्थ 10 वर्ष में शून्य, E का अर्थ ओमान में आयात प्रतिबंधित, और X का अर्थ कटौती से बाहर। स्रोत और सहायता टैब की तालिका में विवरण है।"),
      "ar": ("ماذا تعني الحروف A وB وC وE وX؟", "للاتجاه من الهند إلى عُمان: A تعني أن عُمان ألغت الرسم من 1 يونيو 2026، وB تدرّج إلى الصفر خلال 5 سنوات، وC خلال 10 سنوات، وE تعني أن عُمان تحظر الاستيراد، وX تعني الاستثناء من التخفيض. يشرح جدول المفتاح في تبويب المصادر والمساعدة كل حرف.")}),
    ("q06", "duty", "tab_elig", "origin rules wo cth ctsh va value addition qualify",
     {"en": ("What are the origin rules WO, CTH, CTSH and VA?", "WO means wholly obtained. CC, CTH and CTSH mean a change of chapter, heading or subheading. VA means a minimum value addition, for example 40%. Open Check eligibility to test your product against its rule."),
      "hi": ("मूल नियम WO, CTH, CTSH और VA क्या हैं?", "WO का अर्थ पूर्णतः प्राप्त। CC, CTH और CTSH का अर्थ अध्याय, शीर्षक या उप-शीर्षक में परिवर्तन। VA का अर्थ न्यूनतम मूल्य संवर्धन, जैसे 40%। अपने उत्पाद को उसके नियम पर जाँचने के लिए पात्रता जाँच खोलें।"),
      "ar": ("ما هي قواعد المنشأ WO وCTH وCTSH وVA؟", "WO تعني المنتجات المتحصَّل عليها بالكامل. وCC وCTH وCTSH تعني تغيير الفصل أو البند أو البند الفرعي. وVA تعني حداً أدنى للقيمة المضافة مثل 40%. افتح فحص الأهلية لاختبار منتجك وفق قاعدته.")}),
    ("q07", "duty", "tab_pass", "proof of origin certificate how to get apply issue",
     {"en": ("How do I get the proof of origin?", "Prepare the certificate details in the CEPA Passport tab (draft certificate form) and apply to the issuing authority. The P2 guide in that tab links the official sources. The authority's own form is the one that counts."),
      "hi": ("मूल प्रमाण कैसे प्राप्त करें?", "सीईपीए पासपोर्ट टैब में प्रमाणपत्र का मसौदा तैयार करें और जारीकर्ता प्राधिकरण को आवेदन करें। उसी टैब में P2 गाइड आधिकारिक स्रोत देता है। प्राधिकरण का अपना फ़ॉर्म ही मान्य है।"),
      "ar": ("كيف أحصل على شهادة المنشأ؟", "جهّز بيانات الشهادة في تبويب جواز سيبا (نموذج المسودة) ثم قدّم الطلب إلى الجهة المصدرة. يتضمن الدليل P2 في التبويب الروابط الرسمية. النموذج الذي تعتمده الجهة هو المعتمد.")}),
    ("q08", "duty", "tab_pass", "validity valid 12 months expiry proof of origin",
     {"en": ("How long is a proof of origin valid?", "12 months from the date of issue. The validity tracker in the CEPA Passport tab shows your expiry date and the days left."),
      "hi": ("मूल प्रमाण कितने समय तक मान्य रहता है?", "जारी होने की तिथि से 12 महीने। सीईपीए पासपोर्ट टैब का वैधता ट्रैकर समाप्ति तिथि और शेष दिन दिखाता है।"),
      "ar": ("ما مدة صلاحية شهادة المنشأ؟", "12 شهراً من تاريخ الإصدار. يعرض متتبع الصلاحية في تبويب جواز سيبا تاريخ الانتهاء والأيام المتبقية.")}),
    ("q09", "duty", "tab_pass", "records keep 5 years verification reply 10 working days",
     {"en": ("How long must I keep records, and how fast must I reply to a verification request?", "Keep origin records for 5 years and reply to an origin verification request within 10 working days. The Passport tab calculates both dates from the dates you enter."),
      "hi": ("रिकॉर्ड कितने समय तक रखने हैं और सत्यापन अनुरोध का उत्तर कितनी जल्दी देना है?", "मूल के रिकॉर्ड 5 वर्ष रखें और सत्यापन अनुरोध का उत्तर 10 कार्य दिवसों में दें। पासपोर्ट टैब आपकी दर्ज तिथियों से दोनों तिथियाँ निकालता है।"),
      "ar": ("كم مدة الاحتفاظ بالسجلات وما المهلة للرد على طلب التحقق؟", "احتفظ بسجلات المنشأ 5 سنوات وردّ على طلب التحقق خلال 10 أيام عمل. يحسب تبويب الجواز التاريخين من التواريخ التي تدخلها.")}),
    ("q10", "duty", "tab_pass", "861020 bill of entry supporting document code india import oman goods claim",
     {"en": ("How do I claim the CEPA rate when importing Omani goods into India?", "Declare the supporting document code 861020 in the Bill of Entry, as set out in CBIC ICES Advisory 33/2026, and hold the proof of origin. The clearance checklist in the CEPA Passport tab (Oman to India) includes this step."),
      "hi": ("ओमान का माल भारत में आयात करते समय CEPA दर का दावा कैसे करें?", "CBIC ICES सलाह 33/2026 के अनुसार बिल ऑफ एंट्री में सहायक दस्तावेज़ कोड 861020 घोषित करें और मूल प्रमाण रखें। सीईपीए पासपोर्ट टैब (ओमान से भारत) की निकासी चेकलिस्ट में यह चरण है।"),
      "ar": ("كيف أطالب بالرسم التفضيلي عند استيراد سلع عُمانية إلى الهند؟", "صرّح برمز المستند الداعم 861020 في بيان الدخول وفق إشعار CBIC ICES رقم 33/2026 واحتفظ بشهادة المنشأ. تتضمن قائمة التخليص في تبويب جواز سيبا (من عُمان إلى الهند) هذه الخطوة.")}),
    ("q11", "duty", "tab_goods", "savings calculate shipment value annual per year duty saved",
     {"en": ("How do I calculate my savings?", "In the Product or service tab choose your product, enter the shipment value and the number of shipments, and confirm the normal duty. The tool shows the saving per shipment and per year. Base duty and exchange rates are entered by you."),
      "hi": ("मैं अपनी बचत कैसे निकालूँ?", "उत्पाद या सेवा टैब में उत्पाद चुनें, खेप का मूल्य और खेपों की संख्या दर्ज करें और सामान्य शुल्क की पुष्टि करें। टूल प्रति खेप और प्रति वर्ष बचत दिखाता है। मूल शुल्क और विनिमय दर आप स्वयं दर्ज करते हैं।"),
      "ar": ("كيف أحسب وفري؟", "في تبويب المنتج أو الخدمة اختر منتجك وأدخل قيمة الشحنة وعدد الشحنات وأكّد الرسم المعتاد. تعرض الأداة الوفر لكل شحنة وفي السنة. أنت من يُدخل الرسم الأساسي وأسعار الصرف.")}),
    ("q12", "duty", "tab_goods", "tariff rate quota trq apply authorisation dgft",
     {"en": ("What is a tariff rate quota and how do I apply?", "A tariff rate quota gives the lower duty only up to a set quantity. For Omani goods into India, applications go through the DGFT Import Management System (Tariff Rate Quota). The Product tab flags lines with a quota and the G6 guide gives the notices."),
      "hi": ("टैरिफ दर कोटा क्या है और आवेदन कैसे करें?", "टैरिफ दर कोटा में कम शुल्क केवल एक निर्धारित मात्रा तक मिलता है। ओमान के माल के भारत में आयात के लिए आवेदन DGFT के आयात प्रबंधन प्रणाली (टैरिफ दर कोटा) से होता है। उत्पाद टैब कोटा वाली लाइनों को चिह्नित करता है और G6 गाइड में अधिसूचनाएँ हैं।"),
      "ar": ("ما هي حصة التعرفة الجمركية وكيف أتقدم بطلب؟", "حصة التعرفة تمنح الرسم المخفض حتى كمية محددة فقط. بالنسبة للسلع العُمانية المستوردة إلى الهند يُقدَّم الطلب عبر نظام إدارة الاستيراد لدى DGFT (حصة التعرفة). يشير تبويب المنتج إلى البنود ذات الحصة ويتضمن الدليل G6 الإشعارات.")}),
    ("q13", "duty", "tab_goods", "restricted prohibited anti-dumping safeguard licence halal permit",
     {"en": ("How do I check restrictions, anti-dumping duties, licences and permits?", "The Product tab flags prohibited and excluded lines. The G9 guide covers anti-dumping, safeguard and countervailing measures and the G10 guide covers licences, standards, labelling and halal. Both link the official sources."),
      "hi": ("प्रतिबंध, एंटी-डंपिंग शुल्क, लाइसेंस और अनुमतियाँ कैसे जाँचूँ?", "उत्पाद टैब प्रतिबंधित और बहिष्कृत लाइनों को चिह्नित करता है। G9 गाइड एंटी-डंपिंग, सुरक्षा और प्रतिकारी उपायों को और G10 गाइड लाइसेंस, मानक, लेबलिंग और हलाल को कवर करता है। दोनों में आधिकारिक स्रोत हैं।"),
      "ar": ("كيف أتحقق من القيود ورسوم مكافحة الإغراق والتراخيص والتصاريح؟", "يشير تبويب المنتج إلى البنود المحظورة والمستثناة. يغطي الدليل G9 مكافحة الإغراق والوقاية والرسوم التعويضية، ويغطي G10 التراخيص والمعايير والوسم والحلال. وكلاهما يرتبط بالمصادر الرسمية.")}),
    ("q14", "serv", "tab_goods", "services sector find browse commitments schedule",
     {"en": ("How do I find my service sector?", "In the Product or service tab, open the services browser: it lists every sector in the host country's schedule (Annex 8B for Oman, Annex 8A for India) with a Select button. No official top-100 services list exists, so the tool shows all scheduled sectors."),
      "hi": ("मैं अपना सेवा क्षेत्र कैसे ढूँढूँ?", "उत्पाद या सेवा टैब में सेवा ब्राउज़र खोलें: इसमें मेज़बान देश की अनुसूची (ओमान के लिए अनुबंध 8B, भारत के लिए 8A) के सभी क्षेत्र चयन बटन के साथ हैं। कोई आधिकारिक शीर्ष-100 सेवा सूची नहीं है, इसलिए टूल सभी अनुसूचित क्षेत्र दिखाता है।"),
      "ar": ("كيف أجد قطاع خدمتي؟", "في تبويب المنتج أو الخدمة افتح متصفح الخدمات: يسرد كل قطاع في جدول البلد المضيف (الملحق 8B لعُمان و8A للهند) مع زر اختيار. لا توجد قائمة رسمية لأفضل 100 خدمة، لذلك تعرض الأداة جميع القطاعات المجدولة.")}),
    ("q15", "serv", "tab_goods", "foreign ownership limit equity mode 3 company percent",
     {"en": ("How much of a company can I own in the other country?", "Select your sector and use the quick check: it compares the ownership you want with the limit in the schedule (mode 3, commercial presence). It says within limit, above limit or cannot decide when the schedule text does not give a number."),
      "hi": ("दूसरे देश में मैं कंपनी का कितना हिस्सा रख सकता हूँ?", "अपना क्षेत्र चुनें और त्वरित जाँच का उपयोग करें: यह आपके चाहे स्वामित्व की तुलना अनुसूची की सीमा (मोड 3, वाणिज्यिक उपस्थिति) से करती है। यह सीमा के भीतर, सीमा से ऊपर या निर्णय असंभव बताती है।"),
      "ar": ("ما نسبة الملكية المسموحة لي في شركة بالبلد الآخر؟", "اختر قطاعك واستخدم الفحص السريع: يقارن الملكية التي تريدها بالحد الوارد في الجدول (النمط 3، التواجد التجاري). يخبرك إن كانت ضمن الحد أو فوقه أو لا يمكن الحكم.")}),
    ("q16", "serv", "tab_goods", "staff movement visa business visitor transferee mode 4",
     {"en": ("What rules apply when I send staff to the other country?", "Choose the staff category (business visitor, intra-corporate transferee, contract supplier and others) in the staff section of the Product or service tab. It shows the stay allowed under the host country's horizontal commitments. Visa rules remain with the immigration authority."),
      "hi": ("दूसरे देश में कर्मचारी भेजने पर कौन से नियम लागू होते हैं?", "उत्पाद या सेवा टैब के कर्मचारी खंड में श्रेणी (व्यावसायिक आगंतुक, कंपनी-अंतर्गत स्थानांतरित, अनुबंध आपूर्तिकर्ता आदि) चुनें। यह मेज़बान देश की प्रतिबद्धताओं के अनुसार अनुमत ठहराव दिखाता है। वीज़ा नियम आव्रजन प्राधिकरण के पास हैं।"),
      "ar": ("ما القواعد عند إرسال موظفين إلى البلد الآخر؟", "اختر فئة الموظف (زائر أعمال، منقول داخل الشركة، مورّد بعقد وغيرها) في قسم الموظفين بتبويب المنتج أو الخدمة. يعرض مدة الإقامة المسموحة وفق التزامات البلد المضيف. تبقى قواعد التأشيرة لدى سلطة الهجرة.")}),
    ("q17", "tax", "tab_tax", "invoice generator commercial invoice draft create",
     {"en": ("How do I prepare a commercial invoice?", "Use the invoice generator in the Tax and invoicing tab. It builds a draft from your selection. It is not an Indian GST tax invoice or an Oman VAT invoice; check the mandatory fields in the guides on that tab."),
      "hi": ("वाणिज्यिक बीजक कैसे बनाऊँ?", "कर और बीजक टैब में बीजक जनरेटर का उपयोग करें। यह आपके चयन से मसौदा बनाता है। यह भारतीय GST कर बीजक या ओमान VAT बीजक नहीं है; उस टैब के गाइड में अनिवार्य फ़ील्ड देखें।"),
      "ar": ("كيف أُعدّ فاتورة تجارية؟", "استخدم مولّد الفواتير في تبويب الضرائب والفواتير. ينشئ مسودة من اختيارك. وهي ليست فاتورة ضريبية هندية لـ GST ولا فاتورة ضريبة قيمة مضافة عُمانية؛ راجع الحقول الإلزامية في أدلة ذلك التبويب.")}),
    ("q18", "tax", "tab_tax", "vat gst igst tax rate import oman india 5% 18%",
     {"en": ("Which VAT or GST applies to my shipment?", "Oman charges VAT of 5% on imports, with exports zero-rated. India charges IGST on imports and GST on supplies; the standard GST rate is 18%. The tool does not assume a rate for your goods: enter the rate in the Tax tab. The T4 guide gives the sources."),
      "hi": ("मेरी खेप पर कौन सा VAT या GST लागू होगा?", "ओमान आयात पर 5% VAT लेता है और निर्यात शून्य-दर है। भारत आयात पर IGST और आपूर्ति पर GST लेता है; मानक GST दर 18% है। टूल आपके माल की दर नहीं मानता: कर टैब में दर स्वयं दर्ज करें। स्रोत T4 गाइड में हैं।"),
      "ar": ("أي ضريبة قيمة مضافة أو GST تنطبق على شحنتي؟", "تفرض عُمان ضريبة قيمة مضافة 5% على الواردات وتُعامل الصادرات بنسبة صفر. تفرض الهند IGST على الواردات وGST على التوريدات؛ والنسبة القياسية 18%. لا تفترض الأداة نسبة لسلعتك: أدخلها في تبويب الضرائب. ويورد الدليل T4 المصادر.")}),
    ("q19", "tax", "tab_tax", "withholding tax wht non-resident payment services treaty dtaa",
     {"en": ("Is there withholding tax on payments to Oman?", "Oman applies 10% withholding tax on payments to non-residents for services, interest and royalties; withholding on dividends and interest has been suspended by Royal Directive (11 January 2023). The India-Oman tax treaty has its own caps. The T5 guide has the sources."),
      "hi": ("क्या ओमान को भुगतान पर स्रोत पर कर कटौती है?", "ओमान अनिवासियों को सेवाओं, ब्याज और रॉयल्टी के भुगतान पर 10% स्रोत कर लेता है; लाभांश और ब्याज पर कटौती शाही निर्देश (11 जनवरी 2023) से स्थगित है। भारत-ओमान कर संधि की अपनी सीमाएँ हैं। स्रोत T5 गाइड में हैं।"),
      "ar": ("هل توجد ضريبة استقطاع على المدفوعات إلى عُمان؟", "تطبق عُمان ضريبة استقطاع 10% على مدفوعات غير المقيمين مقابل الخدمات والفوائد والإتاوات؛ وأُوقف استقطاع أرباح الأسهم والفوائد بمرسوم سلطاني (11 يناير 2023). ولاتفاقية الازدواج الضريبي بين الهند وعُمان حدودها. المصادر في الدليل T5.")}),
    ("q20", "tax", "tab_tax", "e-invoice india irn 5 crore einvoicing",
     {"en": ("Do I need an e-invoice in India?", "India's e-invoicing is mandatory for businesses above Rs 5 crore turnover from 1 August 2023 (Notification 10/2023-Central Tax). Oman e-invoicing has not been covered by the tool. Read the T6 guide and check the notification in force."),
      "hi": ("क्या भारत में मुझे ई-बीजक चाहिए?", "भारत में 1 अगस्त 2023 से 5 करोड़ रुपये से अधिक टर्नओवर वाले व्यवसायों के लिए ई-बीजक अनिवार्य है (अधिसूचना 10/2023-केंद्रीय कर)। ओमान के ई-बीजक को टूल में शामिल नहीं किया गया है। T6 गाइड पढ़ें और लागू अधिसूचना देखें।"),
      "ar": ("هل أحتاج إلى فاتورة إلكترونية في الهند؟", "الفوترة الإلكترونية إلزامية في الهند للأعمال التي يتجاوز دوران أعمالها 5 كرور روبية اعتباراً من 1 أغسطس 2023 (الإشعار 10/2023). لم تغطِّ الأداة الفوترة الإلكترونية في عُمان. اقرأ الدليل T6 وتحقق من الإشعار السارية.")}),
    ("q21", "tax", "tab_tax", "export incentives rodtep ftp free zone benefits",
     {"en": ("Are there export incentives I should know about?", "India's Foreign Trade Policy 2023 (Chapter 4) and the RoDTEP scheme, extended to 31 December 2026, are covered in the T8 guide, together with Oman free-zone decisions. Check each scheme for your product code before you rely on it."),
      "hi": ("क्या कोई निर्यात प्रोत्साहन हैं जिनके बारे में मुझे जानना चाहिए?", "भारत की विदेश व्यापार नीति 2023 (अध्याय 4) और RoDTEP योजना, जो 31 दिसंबर 2026 तक बढ़ाई गई है, T8 गाइड में ओमान के मुक्त क्षेत्र निर्णयों के साथ दी गई हैं। भरोसा करने से पहले अपने उत्पाद कोड पर हर योजना जाँचें।"),
      "ar": ("هل هناك حوافز للتصدير يجب أن أعرفها؟", "يغطي الدليل T8 سياسة التجارة الخارجية الهندية 2023 (الفصل 4) وبرنامج RoDTEP الممدد حتى 31 ديسمبر 2026 مع قرارات المناطق الحرة في عُمان. تحقق من كل برنامج لرمز منتجك قبل الاعتماد عليه.")}),
    ("q22", "biz", "tab_hub", "start business compare oman uae saudi india china startup score",
     {"en": ("How do I compare starting a business in Oman, UAE, Saudi Arabia, India and China?", "Open the Business hub and the B12 Startup Launchpad. It shows verified public facts (tax, VAT, market size, growth, tax treaty, foreign ownership, support schemes) with sources, scores objective items automatically, lets you score support and policy yourself, and works out profit from your own prices and costs."),
      "hi": ("ओमान, यूएई, सऊदी अरब, भारत और चीन में व्यवसाय शुरू करने की तुलना कैसे करूँ?", "व्यापार केंद्र में B12 स्टार्टअप लॉन्चपैड खोलें। यह स्रोतों के साथ सत्यापित सार्वजनिक तथ्य (कर, VAT, बाज़ार आकार, वृद्धि, कर संधि, विदेशी स्वामित्व, सहायता योजनाएँ) दिखाता है, वस्तुनिष्ठ बिंदुओं को स्वतः अंक देता है, सहायता और नीति के अंक आप देते हैं, और आपके मूल्य व लागत से लाभ निकालता है।"),
      "ar": ("كيف أقارن بين إنشاء عمل في عُمان والإمارات والسعودية والهند والصين؟", "افتح مركز الأعمال ثم B12 منصة إطلاق الشركات الناشئة. تعرض حقائق عامة موثقة بمصادرها (الضريبة، القيمة المضافة، حجم السوق، النمو، الاتفاقية الضريبية، الملكية الأجنبية، برامج الدعم) وتقيّم البنود الموضوعية تلقائياً وتتيح لك تقييم الدعم والسياسات وتحسب الربح من أسعارك وتكاليفك.")}),
    ("q23", "biz", "tab_hub", "non-tariff barrier report customs delay certificate rejected complaint",
     {"en": ("A barrier is blocking my shipment. Where do I report it?", "Open the Business hub and B10 Non-tariff barrier guide. Choose the barrier type (for example customs delay, rejected certificate of origin, standards or halal) to see the steps, the evidence to collect, the official channels and the CEPA reference. You can download a note to send yourself; the tool sends nothing."),
      "hi": ("एक बाधा मेरी खेप रोक रही है। इसकी शिकायत कहाँ करूँ?", "व्यापार केंद्र में B10 गैर-शुल्क बाधा गाइड खोलें। बाधा का प्रकार चुनें (जैसे सीमा शुल्क में देरी, अस्वीकृत मूल प्रमाणपत्र, मानक या हलाल) और चरण, जुटाने के साक्ष्य, आधिकारिक माध्यम और CEPA संदर्भ देखें। आप भेजने के लिए नोट डाउनलोड कर सकते हैं; टूल कुछ नहीं भेजता।"),
      "ar": ("عائق يمنع شحنتي. أين أبلّغ عنه؟", "افتح مركز الأعمال ودليل B10 للعوائق غير الجمركية. اختر نوع العائق (مثل تأخير التخليص أو رفض شهادة المنشأ أو المعايير أو الحلال) لتعرض الخطوات والأدلة المطلوبة والقنوات الرسمية ومرجع الاتفاقية. يمكنك تنزيل مذكرة لترسلها بنفسك؛ لا ترسل الأداة شيئاً.")}),
    ("q24", "biz", "tab_hub", "gi geographical indication product directory tag register",
     {"en": ("How do I check or register a GI product?", "The Business hub has four GI guides (B13 directory, B15 tag checker, B16 export guide, B17 registration guide) with the official registry links. Only describe a product as a GI product if you find it on the official register."),
      "hi": ("GI उत्पाद की जाँच या पंजीकरण कैसे करूँ?", "व्यापार केंद्र में चार GI गाइड हैं (B13 निर्देशिका, B15 टैग जाँच, B16 निर्यात गाइड, B17 पंजीकरण गाइड) जिनमें आधिकारिक रजिस्ट्री के लिंक हैं। किसी उत्पाद को GI तभी कहें जब वह आधिकारिक रजिस्टर में मिले।"),
      "ar": ("كيف أتحقق من منتج المؤشر الجغرافي أو أسجّله؟", "يضم مركز الأعمال أربعة أدلة للمؤشر الجغرافي (B13 الدليل، B15 فاحص الوسم، B16 التصدير، B17 التسجيل) مع روابط السجل الرسمي. لا تصف منتجاً بأنه مؤشر جغرافي إلا إذا وجدته في السجل الرسمي.")}),
    ("q25", "biz", "tab_hub", "startup support scheme startup india riyada sme subsidy funding",
     {"en": ("What start-up support is available?", "The B14 guide covers Startup India (DPIIT recognition) and Oman's Riyada SME Development Authority, and the B12 comparison summarises schemes in the UAE and Saudi Arabia too. Each item carries its source."),
      "hi": ("स्टार्टअप के लिए कौन सी सहायता उपलब्ध है?", "B14 गाइड स्टार्टअप इंडिया (DPIIT मान्यता) और ओमान के रियादा SME विकास प्राधिकरण को कवर करता है, और B12 तुलना यूएई और सऊदी अरब की योजनाओं का भी सार देती है। हर बिंदु के साथ उसका स्रोत है।"),
      "ar": ("ما الدعم المتاح للشركات الناشئة؟", "يغطي الدليل B14 مبادرة ستارت أب إنديا (اعتماد DPIIT) وهيئة تطوير المؤسسات الصغيرة والمتوسطة «ريادة» في عُمان، وتلخص مقارنة B12 برامج الإمارات والسعودية أيضاً. وكل بند مرفق بمصدره.")}),
    ("q26", "biz", "tab_hub", "rbi overseas investment odi fema invest in oman checklist",
     {"en": ("What rules apply when an Indian company invests in Oman?", "The B4 guide gives the RBI overseas investment checklist with the official links. Read the current rules before you remit funds. The tool does not file anything for you."),
      "hi": ("जब कोई भारतीय कंपनी ओमान में निवेश करती है तो कौन से नियम लागू होते हैं?", "B4 गाइड में आधिकारिक लिंक के साथ RBI विदेशी निवेश चेकलिस्ट है। धन भेजने से पहले वर्तमान नियम पढ़ें। टूल आपकी ओर से कुछ दाखिल नहीं करता।"),
      "ar": ("ما القواعد عندما تستثمر شركة هندية في عُمان؟", "يقدم الدليل B4 قائمة تحقق بنك الاحتياطي الهندي للاستثمار في الخارج مع الروابط الرسمية. اقرأ القواعد الحالية قبل تحويل الأموال. لا تقدم الأداة أي طلب نيابة عنك.")}),
    ("q27", "biz", "tab_hub", "change alerts transfer pricing valuation advance ruling classification",
     {"en": ("How do I get certainty on classification or origin before shipping?", "An advance ruling can settle classification or origin treatment before you ship. The B11 guide explains the process, B6 covers change alerts and B8 covers customs valuation and transfer pricing."),
      "hi": ("शिपिंग से पहले वर्गीकरण या मूल पर निश्चितता कैसे पाऊँ?", "अग्रिम निर्णय शिपिंग से पहले वर्गीकरण या मूल पर स्थिति स्पष्ट कर सकता है। B11 गाइड प्रक्रिया समझाता है, B6 परिवर्तन चेतावनियाँ और B8 सीमा शुल्क मूल्यांकन व ट्रांसफर प्राइसिंग।"),
      "ar": ("كيف أتأكد من التصنيف أو المنشأ قبل الشحن؟", "يمكن لقرار مسبق أن يحسم التصنيف أو معاملة المنشأ قبل الشحن. يشرح الدليل B11 الإجراء، ويغطي B6 تنبيهات التغيير، ويغطي B8 التقييم الجمركي والتسعير التحويلي.")}),
    ("q28", "start", "tab_overview", "language currency settings hindi arabic omr inr usd",
     {"en": ("How do I change the language or currency?", "Use the language buttons at the top (English, Hindi, Arabic) and the Settings menu for currency (USD, OMR, INR) and exchange rates. The INR per USD rate is entered by you; the tool does not assume one."),
      "hi": ("भाषा या मुद्रा कैसे बदलूँ?", "ऊपर भाषा बटन (अंग्रेज़ी, हिंदी, अरबी) और मुद्रा (USD, OMR, INR) व विनिमय दर के लिए सेटिंग्स मेनू का उपयोग करें। INR प्रति USD दर आप स्वयं दर्ज करते हैं; टूल कोई दर नहीं मानता।"),
      "ar": ("كيف أغيّر اللغة أو العملة؟", "استخدم أزرار اللغة في الأعلى (الإنجليزية والهندية والعربية) وقائمة الإعدادات للعملة (USD وOMR وINR) وأسعار الصرف. سعر الروبية مقابل الدولار تدخله أنت؛ لا تفترض الأداة سعراً.")}),
    ("q29", "help", "tab_help", "sources data where numbers come from how current verified",
     {"en": ("Where do the numbers come from, and how current are they?", "Rates and rules are read from official documents such as the Oman Customs Tariff 2026, India Notification 20/2026-Customs and the CEPA annexes. Every result shows its source and the date it was read. The Sources and help tab lists every source with a count."),
      "hi": ("आँकड़े कहाँ से आते हैं और कितने नवीनतम हैं?", "दरें और नियम आधिकारिक दस्तावेज़ों से पढ़े गए हैं, जैसे ओमान सीमा शुल्क टैरिफ 2026, भारत अधिसूचना 20/2026-सीमा शुल्क और CEPA अनुबंध। हर परिणाम अपना स्रोत और पढ़ने की तिथि दिखाता है। स्रोत और सहायता टैब हर स्रोत की गिनती के साथ सूची देता है।"),
      "ar": ("من أين تأتي الأرقام وما مدى حداثتها؟", "تُقرأ الرسوم والقواعد من وثائق رسمية مثل التعرفة الجمركية العُمانية 2026 والإشعار الهندي 20/2026 وملاحق الاتفاقية. تعرض كل نتيجة مصدرها وتاريخ قراءتها. يسرد تبويب المصادر والمساعدة كل مصدر مع العدد.")}),
    ("q30", "help", "tab_help", "advice legal disclaimer limits guardrail accuracy error report correction feedback",
     {"en": ("Is this legal or tax advice, and how do I report an error?", "No. The tool is for demonstration and guidance only, and the official notification in force on your shipment date prevails. The Limits and guardrails section in Sources and help explains what the tool does and does not do. Use the Report an error box on any tab to send a correction."),
      "hi": ("क्या यह कानूनी या कर सलाह है, और त्रुटि की सूचना कैसे दूँ?", "नहीं। टूल केवल प्रदर्शन और मार्गदर्शन के लिए है, और आपकी खेप की तिथि पर लागू आधिकारिक अधिसूचना ही मान्य है। स्रोत और सहायता में सीमाएँ और सुरक्षा उपाय बताए गए हैं। सुधार भेजने के लिए किसी भी टैब पर 'त्रुटि बताएँ' बॉक्स का उपयोग करें।"),
      "ar": ("هل هذه استشارة قانونية أو ضريبية وكيف أبلّغ عن خطأ؟", "لا. الأداة للعرض والإرشاد فقط، والإشعار الرسمي السارية في تاريخ شحنتك هو المعتمد. يشرح قسم الحدود والضمانات في المصادر والمساعدة ما تفعله الأداة وما لا تفعله. استخدم مربع الإبلاغ عن خطأ في أي تبويب لإرسال تصحيح.")}),
]


def question_list(lang: str, topic: str | None = None) -> list[tuple[str, str]]:
    return [(qid, qa[lang][0]) for qid, tp, _tab, _kw, qa in QA if topic is None or tp == topic]


def get(qid: str):
    for row in QA:
        if row[0] == qid:
            return row
    return None


def match(query: str, lang: str, limit: int = 3) -> list[str]:
    """Best matching question ids for free text. Uses fuzzy matching on the question, keywords and every language."""
    q = (query or "").strip().lower()
    if len(q) < 2:
        return []
    from rapidfuzz import fuzz
    scored = []
    for qid, _tp, _tab, kw, qa in QA:
        texts = [qa[lang][0].lower(), kw] + [v[0].lower() for v in qa.values()]
        s = max(fuzz.token_set_ratio(q, tx) for tx in texts)
        # a direct word hit in the keywords counts more than a fuzzy overlap
        words = [w for w in q.replace("?", " ").split() if len(w) > 2]
        hits = sum(1 for w in words if w in kw)
        s = s + 10 * hits
        scored.append((s, qid))
    scored.sort(reverse=True)
    return [qid for s, qid in scored[:limit] if s >= 55]


# ------------------------------------------------------------------------------------------------ basic conversation
# Greetings, "how are you", "who are you", "help" and "ok" get a short, friendly reply. Real questions still go to match().
_PUNCT = str.maketrans({c: " " for c in "!?.,;:\"()[]{}\u061f\u060c\u0964"})

_SMALL_WORDS = {
    "hello": ["hello", "hi", "hey", "hii", "hiya", "greetings", "good morning", "good afternoon", "good evening", "salam", "salam alaikum",
              "assalamu alaikum", "assalamualaikum", "as salam alaykum", "namaste", "namaskar", "\u0928\u092e\u0938\u094d\u0924\u0947", "\u0928\u092e\u0938\u094d\u0915\u093e\u0930",
              "\u0939\u0948\u0932\u094b", "\u0939\u0947\u0932\u094b", "\u0939\u093e\u092f", "\u0645\u0631\u062d\u0628\u0627", "\u0645\u0631\u062d\u0628\u0627\u064b", "\u0623\u0647\u0644\u0627", "\u0627\u0647\u0644\u0627",
              "\u0627\u0644\u0633\u0644\u0627\u0645 \u0639\u0644\u064a\u0643\u0645", "\u0647\u0644\u0627", "\u0635\u0628\u0627\u062d \u0627\u0644\u062e\u064a\u0631", "\u0645\u0633\u0627\u0621 \u0627\u0644\u062e\u064a\u0631"],
    "how": ["how are you", "how are u", "how r you", "how do you do", "how is it going", "kaise ho", "\u0915\u0948\u0938\u0947 \u0939\u094b", "\u0906\u092a \u0915\u0948\u0938\u0947 \u0939\u0948\u0902",
            "\u0915\u0948\u0938\u0947 \u0939\u0948\u0902 \u0906\u092a", "\u0643\u064a\u0641 \u062d\u0627\u0644\u0643", "\u0643\u064a\u0641 \u0627\u0644\u062d\u0627\u0644"],
    "who": ["who are you", "what are you", "your name", "what is your name", "are you a bot", "are you ai", "are you real", "aap kaun ho",
            "\u0906\u092a \u0915\u094c\u0928 \u0939\u0948\u0902", "\u0924\u0941\u092e \u0915\u094c\u0928 \u0939\u094b", "\u0906\u092a\u0915\u093e \u0928\u093e\u092e", "\u0645\u0646 \u0623\u0646\u062a", "\u0645\u0646 \u0627\u0646\u062a",
            "\u0645\u0627 \u0627\u0633\u0645\u0643", "\u0645\u0627 \u0647\u0648 \u0627\u0633\u0645\u0643"],
    "help": ["help", "help me", "can you help", "can you help me", "what can you do", "how can you help", "need help", "\u092e\u0926\u0926", "\u0938\u0939\u093e\u092f\u0924\u093e",
             "\u0645\u0633\u0627\u0639\u062f\u0629", "\u0633\u0627\u0639\u062f\u0646\u064a"],
    "ok": ["ok", "okay", "fine", "good", "great", "nice", "cool", "got it", "alright", "\u0920\u0940\u0915", "\u0920\u0940\u0915 \u0939\u0948", "\u0627\u0644\u062d\u0645\u062f \u0644\u0644\u0647", "\u062d\u0633\u0646\u0627", "\u062d\u0633\u0646\u0627\u064b", "\u062a\u0645\u0627\u0645"],
}
_SMALL_MAX = {"hello": 4, "how": 6, "who": 6, "help": 5, "ok": 3}

SMALL = {
    "en": dict(
        hello=f"Hello! I am {NAME}, your CEPA Finder assistant. Ask me about duty, origin rules, documents, tax or starting a business, or choose a question below.",
        how="I am well, thank you. How can I help you with the India-Oman CEPA today?",
        who=f"I am {NAME}, the help assistant of CEPA Finder. I answer from the guides and data in this tool, so I do not invent numbers.",
        help="I can answer questions on what the CEPA is, duty and origin rules, documents, tax and invoicing, and starting a business. Type a question or pick one below.",
        ok="Glad to help. Is there something else you would like to know?"),
    "hi": dict(
        hello=f"\u0928\u092e\u0938\u094d\u0924\u0947! \u092e\u0948\u0902 {N_HI} \u0939\u0942\u0901, CEPA Finder \u0915\u093e \u0938\u0939\u093e\u092f\u0915\u0964 \u0936\u0941\u0932\u094d\u0915, \u092e\u0942\u0932 \u0928\u093f\u092f\u092e, \u0926\u0938\u094d\u0924\u093e\u0935\u0947\u091c\u093c, \u0915\u0930 \u092f\u093e \u0935\u094d\u092f\u0935\u0938\u093e\u092f \u0936\u0941\u0930\u0942 \u0915\u0930\u0928\u0947 \u0915\u0947 \u092c\u093e\u0930\u0947 \u092e\u0947\u0902 \u092a\u0942\u091b\u0947\u0902, \u092f\u093e \u0928\u0940\u091a\u0947 \u0938\u0947 \u0915\u094b\u0908 \u092a\u094d\u0930\u0936\u094d\u0928 \u091a\u0941\u0928\u0947\u0902\u0964",
        how="\u092e\u0948\u0902 \u0920\u0940\u0915 \u0939\u0942\u0901, \u0927\u0928\u094d\u092f\u0935\u093e\u0926\u0964 India-Oman CEPA \u0915\u0947 \u092c\u093e\u0930\u0947 \u092e\u0947\u0902 \u092e\u0948\u0902 \u0906\u092a\u0915\u0940 \u0915\u094d\u092f\u093e \u0938\u0939\u093e\u092f\u0924\u093e \u0915\u0930 \u0938\u0915\u0924\u093e \u0939\u0942\u0901?",
        who=f"\u092e\u0948\u0902 {N_HI} \u0939\u0942\u0901, CEPA Finder \u0915\u093e \u0938\u0939\u093e\u092f\u0915\u0964 \u092e\u0948\u0902 \u0907\u0938 \u091f\u0942\u0932 \u0915\u0940 \u0917\u093e\u0907\u0921 \u0914\u0930 \u0921\u0947\u091f\u093e \u0938\u0947 \u0909\u0924\u094d\u0924\u0930 \u0926\u0947\u0924\u093e \u0939\u0942\u0901, \u0907\u0938\u0932\u093f\u090f \u0915\u094b\u0908 \u0938\u0902\u0916\u094d\u092f\u093e \u0905\u092a\u0928\u0947 \u092e\u0928 \u0938\u0947 \u0928\u0939\u0940\u0902 \u092c\u0924\u093e\u0924\u093e\u0964",
        help="\u092e\u0948\u0902 CEPA \u0915\u094d\u092f\u093e \u0939\u0948, \u0936\u0941\u0932\u094d\u0915 \u0914\u0930 \u092e\u0942\u0932 \u0928\u093f\u092f\u092e, \u0926\u0938\u094d\u0924\u093e\u0935\u0947\u091c\u093c, \u0915\u0930 \u0914\u0930 \u0907\u0928\u0935\u0949\u0907\u0938\u093f\u0902\u0917, \u0924\u0925\u093e \u0935\u094d\u092f\u0935\u0938\u093e\u092f \u0936\u0941\u0930\u0942 \u0915\u0930\u0928\u0947 \u0915\u0947 \u092a\u094d\u0930\u0936\u094d\u0928\u094b\u0902 \u092e\u0947\u0902 \u092e\u0926\u0926 \u0915\u0930 \u0938\u0915\u0924\u093e \u0939\u0942\u0901\u0964 \u0905\u092a\u0928\u093e \u092a\u094d\u0930\u0936\u094d\u0928 \u0932\u093f\u0916\u0947\u0902 \u092f\u093e \u0928\u0940\u091a\u0947 \u0938\u0947 \u091a\u0941\u0928\u0947\u0902\u0964",
        ok="\u0938\u0939\u093e\u092f\u0924\u093e \u0915\u0930\u0915\u0947 \u0916\u0941\u0936\u0940 \u0939\u0941\u0908\u0964 \u0915\u094d\u092f\u093e \u0906\u092a \u0915\u0941\u091b \u0914\u0930 \u091c\u093e\u0928\u0928\u093e \u091a\u093e\u0939\u0947\u0902\u0917\u0947?"),
    "ar": dict(
        hello=f"\u0645\u0631\u062d\u0628\u0627\u064b! \u0623\u0646\u0627 {N_AR}\u060c \u0645\u0633\u0627\u0639\u062f CEPA Finder. \u0627\u0633\u0623\u0644\u0646\u064a \u0639\u0646 \u0627\u0644\u0631\u0633\u0648\u0645 \u0648\u0642\u0648\u0627\u0639\u062f \u0627\u0644\u0645\u0646\u0634\u0623 \u0648\u0627\u0644\u0645\u0633\u062a\u0646\u062f\u0627\u062a \u0648\u0627\u0644\u0636\u0631\u064a\u0628\u0629 \u0623\u0648 \u0628\u062f\u0621 \u0639\u0645\u0644 \u062a\u062c\u0627\u0631\u064a\u060c \u0623\u0648 \u0627\u062e\u062a\u0631 \u0633\u0624\u0627\u0644\u0627\u064b \u0645\u0646 \u0627\u0644\u0623\u0633\u0641\u0644.",
        how="\u0623\u0646\u0627 \u0628\u062e\u064a\u0631\u060c \u0634\u0643\u0631\u0627\u064b \u0644\u0643. \u0643\u064a\u0641 \u064a\u0645\u0643\u0646\u0646\u064a \u0645\u0633\u0627\u0639\u062f\u062a\u0643 \u0628\u0634\u0623\u0646 \u0627\u062a\u0641\u0627\u0642\u064a\u0629 CEPA \u0628\u064a\u0646 \u0627\u0644\u0647\u0646\u062f \u0648\u0639\u064f\u0645\u0627\u0646 \u0627\u0644\u064a\u0648\u0645\u061f",
        who=f"\u0623\u0646\u0627 {N_AR}\u060c \u0645\u0633\u0627\u0639\u062f CEPA Finder. \u0623\u062c\u064a\u0628 \u0645\u0646 \u0627\u0644\u0623\u062f\u0644\u0629 \u0648\u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a \u0627\u0644\u0645\u0648\u062c\u0648\u062f\u0629 \u0641\u064a \u0647\u0630\u0647 \u0627\u0644\u0623\u062f\u0627\u0629\u060c \u0644\u0630\u0644\u0643 \u0644\u0627 \u0623\u062e\u062a\u0644\u0642 \u0623\u064a \u0623\u0631\u0642\u0627\u0645.",
        help="\u064a\u0645\u0643\u0646\u0646\u064a \u0627\u0644\u0625\u062c\u0627\u0628\u0629 \u0639\u0646 \u0623\u0633\u0626\u0644\u0629 \u062d\u0648\u0644 \u0627\u0644\u0627\u062a\u0641\u0627\u0642\u064a\u0629 \u0648\u0627\u0644\u0631\u0633\u0648\u0645 \u0648\u0642\u0648\u0627\u0639\u062f \u0627\u0644\u0645\u0646\u0634\u0623 \u0648\u0627\u0644\u0645\u0633\u062a\u0646\u062f\u0627\u062a \u0648\u0627\u0644\u0636\u0631\u064a\u0628\u0629 \u0648\u0627\u0644\u0641\u0648\u062a\u0631\u0629 \u0648\u0628\u062f\u0621 \u0639\u0645\u0644 \u062a\u062c\u0627\u0631\u064a. \u0627\u0643\u062a\u0628 \u0633\u0624\u0627\u0644\u0643 \u0623\u0648 \u0627\u062e\u062a\u0631 \u0645\u0646 \u0627\u0644\u0623\u0633\u0641\u0644.",
        ok="\u0633\u0639\u062f\u062a \u0628\u0645\u0633\u0627\u0639\u062f\u062a\u0643. \u0647\u0644 \u062a\u0631\u064a\u062f \u0645\u0639\u0631\u0641\u0629 \u0634\u064a\u0621 \u0622\u062e\u0631\u061f"),
}


def _has_phrase(toks: list[str], phrase: str) -> bool:
    p = phrase.split()
    n = len(p)
    return any(toks[i:i + n] == p for i in range(len(toks) - n + 1))


def smalltalk(query: str, lang: str) -> str | None:
    """A short friendly reply to a greeting, "how are you", "who are you", "help" or "ok"; None when it is a real question."""
    toks = (query or "").lower().translate(_PUNCT).split()
    if not toks:
        return None
    for kind in ("how", "who", "help", "hello", "ok"):  # most specific first: "hello, how are you" is a how-are-you
        if len(toks) <= _SMALL_MAX[kind] and any(_has_phrase(toks, w) for w in _SMALL_WORDS[kind]):
            return SMALL.get(lang, SMALL["en"])[kind]
    return None
