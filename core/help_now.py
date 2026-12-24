"""Help now: the one shared way every crisis-number button on the InnerLight
site reaches a real person, on every device.

Why it exists: every 988, 911 and other number button on the site was a plain
phone link ("tel:" or "sms:"). A phone dials it. A computer has no phone to
dial, so on most computers the button did nothing at all. That is a dead end,
and dead ends are forbidden (Immutable Principle 1).

What it does:
- On a phone, a call or text button still dials at once, exactly as before.
  If the call does not open within a moment, the choices below come up on
  their own so the person is never left with nothing.
- On a computer or tablet, pressing any number button opens the Help now
  choices at the very top of the screen: chat with 988 right there in a new
  tab, call or text 988 from their phone by pointing the phone's camera at a
  code, call from the computer if it can make calls, 911 for danger, and more
  ways (Veterans, Deaf and hard of hearing, Spanish, Crisis Text Line).
- Every word is written out here in all 14 site languages, so it never calls
  a translation service and costs nothing to run.
- The existing buttons keep their phone link, so if this file ever fails to
  load, they behave exactly as they did before.

Every number and address here is a nationally established service (Immutable
Principle 13): 988 (and its chat, videophone, Veterans line), 911, 711 relay,
Crisis Text Line 741741.
"""
import json

LABELS = {
    'en': {
        "t": "Reach 988 now",
        "sub": "Free, any hour. A trained person answers.",
        "sub_fail": "If the call didn't start, you can text or chat instead.",
        "chat": "Chat with 988 now",
        "chat_s": "Opens the official 988 chat in a new tab",
        "callp": "Call 988 from your phone",
        "callp_s": "Point your phone's camera here, or dial 988",
        "textp": "Text 988 from your phone",
        "textp_s": "Point your phone's camera here, or text 988",
        "call": "Call 988",
        "text": "Text 988",
        "here": "Call from this computer",
        "here_s": "Works only if this computer is set up to make calls",
        "d911": "In danger right now? Call 911",
        "d911_s": "If you can't talk, you can text 911 in many areas",
        "copy": "Copy the number",
        "copied": "Copied",
        "more": "More ways to reach help",
        "vet": "Veterans: call 988 and press 1, or text 838255",
        "deaf": "Deaf or hard of hearing: use the 988 videophone in ASL, or dial 711 then 988",
        "ctl": "Crisis Text Line: text HOME to 741741, or chat online",
        "close": "Close",
        "n_t": "Call {n}",
        "n_s": "Use your phone to call {n}. This computer may not be able to make calls.",
        "e_t": "Call 911 now",
        "e_s": "Use your phone or any phone. If you can't talk, you can text 911 in many areas.",
        "e_chat": "Need to talk instead? Chat with 988",
        "sms_t": "Text {n}",
        "sms_s": "Use your phone to text {n}. This computer may not be able to send texts."
},
    'es': {
        "t": "Comunícate con el 988 ahora",
        "sub": "Gratis, a cualquier hora. Te atiende una persona capacitada.",
        "sub_fail": "Si la llamada no empezó, puedes enviar un mensaje o chatear.",
        "chat": "Chatea con el 988 ahora",
        "chat_s": "Abre el chat oficial del 988 en una pestaña nueva",
        "callp": "Llama al 988 desde tu teléfono",
        "callp_s": "Apunta la cámara de tu teléfono aquí, o marca 988",
        "textp": "Envía un mensaje al 988 desde tu teléfono",
        "textp_s": "Apunta la cámara de tu teléfono aquí, o envía un mensaje al 988",
        "call": "Llama al 988",
        "text": "Envía un mensaje al 988",
        "here": "Llamar desde esta computadora",
        "here_s": "Solo funciona si esta computadora puede hacer llamadas",
        "d911": "¿Estás en peligro ahora? Llama al 911",
        "d911_s": "Si no puedes hablar, en muchas zonas puedes enviar un mensaje al 911",
        "copy": "Copiar el número",
        "copied": "Copiado",
        "more": "Más formas de recibir ayuda",
        "vet": "Veteranos: llama al 988 y marca 1, o envía un mensaje al 838255",
        "deaf": "Personas sordas o con pérdida auditiva: usa el videoteléfono del 988 en ASL, o marca 711 y luego 988",
        "ctl": "Crisis Text Line: envía HOME al 741741, o chatea en línea",
        "close": "Cerrar",
        "n_t": "Llama al {n}",
        "n_s": "Usa tu teléfono para llamar al {n}. Puede que esta computadora no pueda hacer llamadas.",
        "e_t": "Llama al 911 ahora",
        "e_s": "Usa tu teléfono o cualquier teléfono. Si no puedes hablar, en muchas zonas puedes enviar un mensaje al 911.",
        "e_chat": "¿Prefieres hablar con alguien? Chatea con el 988",
        "sms_t": "Envía un mensaje al {n}",
        "sms_s": "Usa tu teléfono para enviar un mensaje al {n}. Puede que esta computadora no pueda enviar mensajes."
},
    'zh': {
        "t": "现在联系 988",
        "sub": "免费，全天候。由受过培训的人接听。",
        "sub_fail": "如果电话没有拨出，你可以改为发短信或在线聊天。",
        "chat": "现在与 988 在线聊天",
        "chat_s": "在新标签页中打开 988 官方聊天",
        "callp": "用手机拨打 988",
        "callp_s": "用手机相机对准这里，或直接拨打 988",
        "textp": "用手机发短信给 988",
        "textp_s": "用手机相机对准这里，或直接发短信给 988",
        "call": "拨打 988",
        "text": "发短信给 988",
        "here": "用这台电脑拨打",
        "here_s": "只有这台电脑能打电话时才有效",
        "d911": "现在有危险吗？请拨打 911",
        "d911_s": "如果你无法说话，许多地区可以发短信给 911",
        "copy": "复制号码",
        "copied": "已复制",
        "more": "更多求助方式",
        "vet": "退伍军人：拨打 988 后按 1，或发短信至 838255",
        "deaf": "聋人或听力障碍者：使用 988 美国手语视频电话，或先拨 711 再拨 988",
        "ctl": "Crisis Text Line：发送 HOME 至 741741，或在线聊天",
        "close": "关闭",
        "n_t": "拨打 {n}",
        "n_s": "请用手机拨打 {n}。这台电脑可能无法打电话。",
        "e_t": "现在拨打 911",
        "e_s": "用你的手机或任何电话拨打。如果你无法说话，许多地区可以发短信给 911。",
        "e_chat": "想找人说说话？与 988 在线聊天",
        "sms_t": "发短信给 {n}",
        "sms_s": "请用手机发短信给 {n}。这台电脑可能无法发短信。"
},
    'hi': {
        "t": "अभी 988 से संपर्क करें",
        "sub": "मुफ़्त, किसी भी समय। एक प्रशिक्षित व्यक्ति जवाब देता है।",
        "sub_fail": "अगर कॉल शुरू नहीं हुई, तो आप संदेश भेज सकते हैं या चैट कर सकते हैं।",
        "chat": "अभी 988 से चैट करें",
        "chat_s": "988 की आधिकारिक चैट नए टैब में खुलती है",
        "callp": "अपने फ़ोन से 988 पर कॉल करें",
        "callp_s": "अपने फ़ोन का कैमरा यहाँ रखें, या 988 डायल करें",
        "textp": "अपने फ़ोन से 988 पर संदेश भेजें",
        "textp_s": "अपने फ़ोन का कैमरा यहाँ रखें, या 988 पर संदेश भेजें",
        "call": "988 पर कॉल करें",
        "text": "988 पर संदेश भेजें",
        "here": "इस कंप्यूटर से कॉल करें",
        "here_s": "यह तभी काम करता है जब यह कंप्यूटर कॉल कर सकता हो",
        "d911": "क्या आप अभी खतरे में हैं? 911 पर कॉल करें",
        "d911_s": "अगर आप बोल नहीं सकते, तो कई इलाकों में 911 पर संदेश भेज सकते हैं",
        "copy": "नंबर कॉपी करें",
        "copied": "कॉपी हो गया",
        "more": "मदद पाने के और तरीके",
        "vet": "पूर्व सैनिक: 988 पर कॉल करें और 1 दबाएँ, या 838255 पर संदेश भेजें",
        "deaf": "बधिर या कम सुनने वाले लोग: ASL में 988 वीडियोफ़ोन का उपयोग करें, या 711 डायल करें फिर 988",
        "ctl": "Crisis Text Line: 741741 पर HOME भेजें, या ऑनलाइन चैट करें",
        "close": "बंद करें",
        "n_t": "{n} पर कॉल करें",
        "n_s": "{n} पर कॉल करने के लिए अपने फ़ोन का उपयोग करें। हो सकता है यह कंप्यूटर कॉल न कर सके।",
        "e_t": "अभी 911 पर कॉल करें",
        "e_s": "अपने फ़ोन या किसी भी फ़ोन से कॉल करें। अगर आप बोल नहीं सकते, तो कई इलाकों में 911 पर संदेश भेज सकते हैं।",
        "e_chat": "बात करनी है? 988 से चैट करें",
        "sms_t": "{n} पर संदेश भेजें",
        "sms_s": "{n} पर संदेश भेजने के लिए अपने फ़ोन का उपयोग करें। हो सकता है यह कंप्यूटर संदेश न भेज सके।"
},
    'pa': {
        "t": "ਹੁਣੇ 988 ਨਾਲ ਸੰਪਰਕ ਕਰੋ",
        "sub": "ਮੁਫ਼ਤ, ਕਿਸੇ ਵੀ ਸਮੇਂ। ਇੱਕ ਸਿੱਖਿਅਤ ਵਿਅਕਤੀ ਜਵਾਬ ਦਿੰਦਾ ਹੈ।",
        "sub_fail": "ਜੇ ਕਾਲ ਸ਼ੁਰੂ ਨਹੀਂ ਹੋਈ, ਤਾਂ ਤੁਸੀਂ ਸੁਨੇਹਾ ਭੇਜ ਸਕਦੇ ਹੋ ਜਾਂ ਚੈਟ ਕਰ ਸਕਦੇ ਹੋ।",
        "chat": "ਹੁਣੇ 988 ਨਾਲ ਚੈਟ ਕਰੋ",
        "chat_s": "988 ਦੀ ਅਧਿਕਾਰਤ ਚੈਟ ਨਵੀਂ ਟੈਬ ਵਿੱਚ ਖੁੱਲ੍ਹਦੀ ਹੈ",
        "callp": "ਆਪਣੇ ਫ਼ੋਨ ਤੋਂ 988 ਉੱਤੇ ਕਾਲ ਕਰੋ",
        "callp_s": "ਆਪਣੇ ਫ਼ੋਨ ਦਾ ਕੈਮਰਾ ਇੱਥੇ ਕਰੋ, ਜਾਂ 988 ਡਾਇਲ ਕਰੋ",
        "textp": "ਆਪਣੇ ਫ਼ੋਨ ਤੋਂ 988 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜੋ",
        "textp_s": "ਆਪਣੇ ਫ਼ੋਨ ਦਾ ਕੈਮਰਾ ਇੱਥੇ ਕਰੋ, ਜਾਂ 988 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜੋ",
        "call": "988 ਉੱਤੇ ਕਾਲ ਕਰੋ",
        "text": "988 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜੋ",
        "here": "ਇਸ ਕੰਪਿਊਟਰ ਤੋਂ ਕਾਲ ਕਰੋ",
        "here_s": "ਇਹ ਤਾਂ ਹੀ ਕੰਮ ਕਰਦਾ ਹੈ ਜੇ ਇਹ ਕੰਪਿਊਟਰ ਕਾਲ ਕਰ ਸਕਦਾ ਹੋਵੇ",
        "d911": "ਕੀ ਤੁਸੀਂ ਹੁਣੇ ਖ਼ਤਰੇ ਵਿੱਚ ਹੋ? 911 ਉੱਤੇ ਕਾਲ ਕਰੋ",
        "d911_s": "ਜੇ ਤੁਸੀਂ ਬੋਲ ਨਹੀਂ ਸਕਦੇ, ਤਾਂ ਕਈ ਇਲਾਕਿਆਂ ਵਿੱਚ 911 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜ ਸਕਦੇ ਹੋ",
        "copy": "ਨੰਬਰ ਕਾਪੀ ਕਰੋ",
        "copied": "ਕਾਪੀ ਹੋ ਗਿਆ",
        "more": "ਮਦਦ ਲੈਣ ਦੇ ਹੋਰ ਤਰੀਕੇ",
        "vet": "ਸਾਬਕਾ ਫ਼ੌਜੀ: 988 ਉੱਤੇ ਕਾਲ ਕਰੋ ਅਤੇ 1 ਦਬਾਓ, ਜਾਂ 838255 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜੋ",
        "deaf": "ਬੋਲੇ ਜਾਂ ਘੱਟ ਸੁਣਨ ਵਾਲੇ ਲੋਕ: ASL ਵਿੱਚ 988 ਵੀਡੀਓਫ਼ੋਨ ਵਰਤੋ, ਜਾਂ 711 ਡਾਇਲ ਕਰੋ ਫਿਰ 988",
        "ctl": "Crisis Text Line: 741741 ਉੱਤੇ HOME ਭੇਜੋ, ਜਾਂ ਆਨਲਾਈਨ ਚੈਟ ਕਰੋ",
        "close": "ਬੰਦ ਕਰੋ",
        "n_t": "{n} ਉੱਤੇ ਕਾਲ ਕਰੋ",
        "n_s": "{n} ਉੱਤੇ ਕਾਲ ਕਰਨ ਲਈ ਆਪਣਾ ਫ਼ੋਨ ਵਰਤੋ। ਹੋ ਸਕਦਾ ਹੈ ਇਹ ਕੰਪਿਊਟਰ ਕਾਲ ਨਾ ਕਰ ਸਕੇ।",
        "e_t": "ਹੁਣੇ 911 ਉੱਤੇ ਕਾਲ ਕਰੋ",
        "e_s": "ਆਪਣਾ ਫ਼ੋਨ ਜਾਂ ਕੋਈ ਵੀ ਫ਼ੋਨ ਵਰਤੋ। ਜੇ ਤੁਸੀਂ ਬੋਲ ਨਹੀਂ ਸਕਦੇ, ਤਾਂ ਕਈ ਇਲਾਕਿਆਂ ਵਿੱਚ 911 ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜ ਸਕਦੇ ਹੋ।",
        "e_chat": "ਗੱਲ ਕਰਨੀ ਹੈ? 988 ਨਾਲ ਚੈਟ ਕਰੋ",
        "sms_t": "{n} ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜੋ",
        "sms_s": "{n} ਉੱਤੇ ਸੁਨੇਹਾ ਭੇਜਣ ਲਈ ਆਪਣਾ ਫ਼ੋਨ ਵਰਤੋ। ਹੋ ਸਕਦਾ ਹੈ ਇਹ ਕੰਪਿਊਟਰ ਸੁਨੇਹਾ ਨਾ ਭੇਜ ਸਕੇ।"
},
    'bn': {
        "t": "এখনই 988-এর সঙ্গে যোগাযোগ করুন",
        "sub": "বিনামূল্যে, যেকোনো সময়। একজন প্রশিক্ষিত মানুষ উত্তর দেন।",
        "sub_fail": "কল শুরু না হলে, আপনি টেক্সট বা চ্যাট করতে পারেন।",
        "chat": "এখনই 988-এর সঙ্গে চ্যাট করুন",
        "chat_s": "988-এর অফিসিয়াল চ্যাট নতুন ট্যাবে খোলে",
        "callp": "আপনার ফোন থেকে 988 নম্বরে কল করুন",
        "callp_s": "আপনার ফোনের ক্যামেরা এখানে ধরুন, অথবা 988 ডায়াল করুন",
        "textp": "আপনার ফোন থেকে 988 নম্বরে টেক্সট করুন",
        "textp_s": "আপনার ফোনের ক্যামেরা এখানে ধরুন, অথবা 988 নম্বরে টেক্সট করুন",
        "call": "988 নম্বরে কল করুন",
        "text": "988 নম্বরে টেক্সট করুন",
        "here": "এই কম্পিউটার থেকে কল করুন",
        "here_s": "এই কম্পিউটার কল করতে পারলে তবেই কাজ করে",
        "d911": "এখনই বিপদে আছেন? 911 নম্বরে কল করুন",
        "d911_s": "কথা বলতে না পারলে, অনেক এলাকায় 911 নম্বরে টেক্সট করা যায়",
        "copy": "নম্বরটি কপি করুন",
        "copied": "কপি হয়েছে",
        "more": "সাহায্য পাওয়ার আরও উপায়",
        "vet": "প্রাক্তন সৈনিক: 988 নম্বরে কল করে 1 চাপুন, অথবা 838255 নম্বরে টেক্সট করুন",
        "deaf": "বধির বা কম শুনতে পান এমন মানুষ: ASL-এ 988 ভিডিওফোন ব্যবহার করুন, অথবা 711 ডায়াল করে তারপর 988",
        "ctl": "Crisis Text Line: 741741 নম্বরে HOME লিখে পাঠান, অথবা অনলাইনে চ্যাট করুন",
        "close": "বন্ধ করুন",
        "n_t": "{n} নম্বরে কল করুন",
        "n_s": "{n} নম্বরে কল করতে আপনার ফোন ব্যবহার করুন। এই কম্পিউটার হয়তো কল করতে পারে না।",
        "e_t": "এখনই 911 নম্বরে কল করুন",
        "e_s": "আপনার ফোন বা যেকোনো ফোন ব্যবহার করুন। কথা বলতে না পারলে, অনেক এলাকায় 911 নম্বরে টেক্সট করা যায়।",
        "e_chat": "কথা বলতে চান? 988-এর সঙ্গে চ্যাট করুন",
        "sms_t": "{n} নম্বরে টেক্সট করুন",
        "sms_s": "{n} নম্বরে টেক্সট করতে আপনার ফোন ব্যবহার করুন। এই কম্পিউটার হয়তো টেক্সট পাঠাতে পারে না।"
},
    'tl': {
        "t": "Kumonekta sa 988 ngayon",
        "sub": "Libre, anumang oras. Isang sinanay na tao ang sasagot.",
        "sub_fail": "Kung hindi nagsimula ang tawag, puwede kang mag-text o makipag-chat.",
        "chat": "Makipag-chat sa 988 ngayon",
        "chat_s": "Binubuksan ang opisyal na chat ng 988 sa bagong tab",
        "callp": "Tumawag sa 988 gamit ang iyong telepono",
        "callp_s": "Itutok dito ang camera ng iyong telepono, o i-dial ang 988",
        "textp": "Mag-text sa 988 gamit ang iyong telepono",
        "textp_s": "Itutok dito ang camera ng iyong telepono, o mag-text sa 988",
        "call": "Tumawag sa 988",
        "text": "Mag-text sa 988",
        "here": "Tumawag mula sa computer na ito",
        "here_s": "Gagana lang kung kayang tumawag ng computer na ito",
        "d911": "Nasa panganib ka ba ngayon? Tumawag sa 911",
        "d911_s": "Kung hindi ka makapagsalita, puwede kang mag-text sa 911 sa maraming lugar",
        "copy": "Kopyahin ang numero",
        "copied": "Nakopya na",
        "more": "Iba pang paraan para makakuha ng tulong",
        "vet": "Mga beterano: tumawag sa 988 at pindutin ang 1, o mag-text sa 838255",
        "deaf": "Bingi o mahina ang pandinig: gamitin ang 988 videophone sa ASL, o i-dial ang 711 at saka 988",
        "ctl": "Crisis Text Line: i-text ang HOME sa 741741, o makipag-chat online",
        "close": "Isara",
        "n_t": "Tumawag sa {n}",
        "n_s": "Gamitin ang iyong telepono para tumawag sa {n}. Maaaring hindi makatawag ang computer na ito.",
        "e_t": "Tumawag sa 911 ngayon",
        "e_s": "Gamitin ang iyong telepono o anumang telepono. Kung hindi ka makapagsalita, puwede kang mag-text sa 911 sa maraming lugar.",
        "e_chat": "Gusto mo bang may makausap? Makipag-chat sa 988",
        "sms_t": "Mag-text sa {n}",
        "sms_s": "Gamitin ang iyong telepono para mag-text sa {n}. Maaaring hindi makapagpadala ng text ang computer na ito."
},
    'to': {
        "t": "Fetuʻutaki ki he 988 he taimí ni",
        "sub": "Taʻetotongi, ʻi ha taimi pē. ʻE tali koe ʻe ha tokotaha kuo ako.",
        "sub_fail": "Kapau naʻe ʻikai kamata ʻa e telefoní, ʻe lava ke ke fai ha pōpoaki pe fetalanoaʻaki.",
        "chat": "Fetalanoaʻaki mo e 988 he taimí ni",
        "chat_s": "ʻOku ne fakaava ʻa e fetalanoaʻaki ʻa e 988 ʻi ha peesi foʻou",
        "callp": "Telefoni ki he 988 mei hoʻo telefoní",
        "callp_s": "Fakahangataha ʻa e kemipia ʻo hoʻo telefoní ki heni, pe taa ʻa e 988",
        "textp": "Fai ha pōpoaki ki he 988 mei hoʻo telefoní",
        "textp_s": "Fakahangataha ʻa e kemipia ʻo hoʻo telefoní ki heni, pe fai ha pōpoaki ki he 988",
        "call": "Telefoni ki he 988",
        "text": "Fai ha pōpoaki ki he 988",
        "here": "Telefoni mei he komipiuta ko ʻeni",
        "here_s": "ʻE ngāue pē kapau ʻoku lava ʻe he komipiuta ko ʻeni ʻo telefoni",
        "d911": "ʻOku ke ʻi ha fakatuʻutāmaki he taimí ni? Telefoni ki he 911",
        "d911_s": "Kapau ʻoku ʻikai te ke lava ʻo lea, ʻe lava ke ke fai ha pōpoaki ki he 911 ʻi he ngaahi feituʻu lahi",
        "copy": "Hiki ʻa e fika",
        "copied": "Kuo hiki",
        "more": "Ngaahi founga kehe ke maʻu ai ha tokoni",
        "vet": "Kau sōtia kuo mālōlō: telefoni ki he 988 pea lomiʻi ʻa e 1, pe fai ha pōpoaki ki he 838255",
        "deaf": "Kau tuli pe faingataʻaʻia ʻi he fanongo: ngāueʻaki ʻa e vitiōfoni ʻa e 988 ʻi he ASL, pe taa ʻa e 711 pea toki 988",
        "ctl": "Crisis Text Line: fekau ʻa e HOME ki he 741741, pe fetalanoaʻaki ʻi he ʻinitaneti",
        "close": "Tāpuni",
        "n_t": "Telefoni ki he {n}",
        "n_s": "Ngāueʻaki hoʻo telefoní ke telefoni ki he {n}. Mahalo ʻe ʻikai lava ʻe he komipiuta ko ʻeni ʻo telefoni.",
        "e_t": "Telefoni ki he 911 he taimí ni",
        "e_s": "Ngāueʻaki hoʻo telefoní pe ha telefoni pē. Kapau ʻoku ʻikai te ke lava ʻo lea, ʻe lava ke ke fai ha pōpoaki ki he 911 ʻi he ngaahi feituʻu lahi.",
        "e_chat": "Fie talanoa? Fetalanoaʻaki mo e 988",
        "sms_t": "Fai ha pōpoaki ki he {n}",
        "sms_s": "Ngāueʻaki hoʻo telefoní ke fai ha pōpoaki ki he {n}. Mahalo ʻe ʻikai lava ʻe he komipiuta ko ʻeni ʻo fekau pōpoaki."
},
    'sw': {
        "t": "Wasiliana na 988 sasa",
        "sub": "Bure, saa yoyote. Mtu aliyefunzwa atajibu.",
        "sub_fail": "Kama simu haikuanza, unaweza kutuma ujumbe au kupiga gumzo.",
        "chat": "Piga gumzo na 988 sasa",
        "chat_s": "Hufungua gumzo rasmi la 988 kwenye kichupo kipya",
        "callp": "Piga simu 988 kwa simu yako",
        "callp_s": "Elekeza kamera ya simu yako hapa, au piga 988",
        "textp": "Tuma ujumbe 988 kwa simu yako",
        "textp_s": "Elekeza kamera ya simu yako hapa, au tuma ujumbe 988",
        "call": "Piga simu 988",
        "text": "Tuma ujumbe 988",
        "here": "Piga simu kutoka kompyuta hii",
        "here_s": "Inafanya kazi tu kama kompyuta hii inaweza kupiga simu",
        "d911": "Uko hatarini sasa? Piga simu 911",
        "d911_s": "Kama huwezi kuzungumza, maeneo mengi yanaruhusu kutuma ujumbe 911",
        "copy": "Nakili nambari",
        "copied": "Imenakiliwa",
        "more": "Njia zaidi za kupata msaada",
        "vet": "Maveterani: piga simu 988 kisha bonyeza 1, au tuma ujumbe 838255",
        "deaf": "Viziwi au wenye shida ya kusikia: tumia simu ya video ya 988 kwa ASL, au piga 711 kisha 988",
        "ctl": "Crisis Text Line: tuma HOME kwa 741741, au piga gumzo mtandaoni",
        "close": "Funga",
        "n_t": "Piga simu {n}",
        "n_s": "Tumia simu yako kupiga {n}. Huenda kompyuta hii haiwezi kupiga simu.",
        "e_t": "Piga simu 911 sasa",
        "e_s": "Tumia simu yako au simu yoyote. Kama huwezi kuzungumza, maeneo mengi yanaruhusu kutuma ujumbe 911.",
        "e_chat": "Unataka kuzungumza na mtu? Piga gumzo na 988",
        "sms_t": "Tuma ujumbe {n}",
        "sms_s": "Tumia simu yako kutuma ujumbe kwa {n}. Huenda kompyuta hii haiwezi kutuma ujumbe."
},
    'am': {
        "t": "አሁን 988ን ያግኙ",
        "sub": "ነፃ ነው፣ በማንኛውም ሰዓት። የሰለጠነ ሰው ይመልስልዎታል።",
        "sub_fail": "ጥሪው ካልጀመረ፣ መልእክት መላክ ወይም መወያየት ይችላሉ።",
        "chat": "አሁን ከ988 ጋር ይወያዩ",
        "chat_s": "የ988 ኦፊሴላዊ ውይይት በአዲስ ትር ይከፈታል",
        "callp": "ከስልክዎ ወደ 988 ይደውሉ",
        "callp_s": "የስልክዎን ካሜራ እዚህ ያስጠጉ፣ ወይም 988 ይደውሉ",
        "textp": "ከስልክዎ ወደ 988 መልእክት ይላኩ",
        "textp_s": "የስልክዎን ካሜራ እዚህ ያስጠጉ፣ ወይም ወደ 988 መልእክት ይላኩ",
        "call": "ወደ 988 ይደውሉ",
        "text": "ወደ 988 መልእክት ይላኩ",
        "here": "ከዚህ ኮምፒውተር ይደውሉ",
        "here_s": "የሚሰራው ይህ ኮምፒውተር መደወል ከቻለ ብቻ ነው",
        "d911": "አሁን አደጋ ላይ ነዎት? ወደ 911 ይደውሉ",
        "d911_s": "መናገር ካልቻሉ፣ በብዙ አካባቢዎች ወደ 911 መልእክት መላክ ይችላሉ",
        "copy": "ቁጥሩን ይቅዱ",
        "copied": "ተቀድቷል",
        "more": "እርዳታ ለማግኘት ሌሎች መንገዶች",
        "vet": "የቀድሞ ወታደሮች፦ ወደ 988 ደውለው 1 ይጫኑ፣ ወይም ወደ 838255 መልእክት ይላኩ",
        "deaf": "መስማት የተሳናቸው ወይም የመስማት ችግር ያለባቸው፦ የ988 የቪዲዮ ስልክ በASL ይጠቀሙ፣ ወይም 711 ደውለው ከዚያ 988",
        "ctl": "Crisis Text Line፦ HOME ብለው ወደ 741741 ይላኩ፣ ወይም በመስመር ላይ ይወያዩ",
        "close": "ዝጋ",
        "n_t": "ወደ {n} ይደውሉ",
        "n_s": "ወደ {n} ለመደወል ስልክዎን ይጠቀሙ። ይህ ኮምፒውተር መደወል ላይችል ይችላል።",
        "e_t": "አሁን ወደ 911 ይደውሉ",
        "e_s": "ስልክዎን ወይም ማንኛውንም ስልክ ይጠቀሙ። መናገር ካልቻሉ፣ በብዙ አካባቢዎች ወደ 911 መልእክት መላክ ይችላሉ።",
        "e_chat": "ማውራት ይፈልጋሉ? ከ988 ጋር ይወያዩ",
        "sms_t": "ወደ {n} መልእክት ይላኩ",
        "sms_s": "ወደ {n} መልእክት ለመላክ ስልክዎን ይጠቀሙ። ይህ ኮምፒውተር መልእክት መላክ ላይችል ይችላል።"
},
    'ha': {
        "t": "Tuntuɓi 988 yanzu",
        "sub": "Kyauta, a kowane lokaci. Mutum da aka horar zai amsa.",
        "sub_fail": "Idan kiran bai fara ba, za ka iya aika saƙo ko yin hira.",
        "chat": "Yi hira da 988 yanzu",
        "chat_s": "Yana buɗe hirar 988 ta hukuma a sabon shafi",
        "callp": "Kira 988 da wayarka",
        "callp_s": "Nuna kyamarar wayarka nan, ko ka buga 988",
        "textp": "Aika saƙo zuwa 988 da wayarka",
        "textp_s": "Nuna kyamarar wayarka nan, ko ka aika saƙo zuwa 988",
        "call": "Kira 988",
        "text": "Aika saƙo zuwa 988",
        "here": "Kira daga wannan kwamfuta",
        "here_s": "Yana aiki ne kawai idan wannan kwamfuta za ta iya yin kira",
        "d911": "Kana cikin haɗari yanzu? Kira 911",
        "d911_s": "Idan ba za ka iya magana ba, a wurare da yawa za ka iya aika saƙo zuwa 911",
        "copy": "Kwafi lambar",
        "copied": "An kwafa",
        "more": "Ƙarin hanyoyin samun taimako",
        "vet": "Tsofaffin sojoji: kira 988 ka danna 1, ko aika saƙo zuwa 838255",
        "deaf": "Kurame ko masu matsalar ji: yi amfani da wayar bidiyo ta 988 da ASL, ko buga 711 sannan 988",
        "ctl": "Crisis Text Line: aika HOME zuwa 741741, ko yi hira ta intanet",
        "close": "Rufe",
        "n_t": "Kira {n}",
        "n_s": "Yi amfani da wayarka don kiran {n}. Wataƙila wannan kwamfuta ba za ta iya yin kira ba.",
        "e_t": "Kira 911 yanzu",
        "e_s": "Yi amfani da wayarka ko kowace waya. Idan ba za ka iya magana ba, a wurare da yawa za ka iya aika saƙo zuwa 911.",
        "e_chat": "Kana son yin magana? Yi hira da 988",
        "sms_t": "Aika saƙo zuwa {n}",
        "sms_s": "Yi amfani da wayarka don aika saƙo zuwa {n}. Wataƙila wannan kwamfuta ba za ta iya aika saƙo ba."
},
    'ru': {
        "t": "Свяжитесь с 988 сейчас",
        "sub": "Бесплатно, в любое время. Отвечает обученный человек.",
        "sub_fail": "Если звонок не начался, можно написать сообщение или в чат.",
        "chat": "Чат с 988 сейчас",
        "chat_s": "Откроет официальный чат 988 в новой вкладке",
        "callp": "Позвоните на 988 со своего телефона",
        "callp_s": "Наведите сюда камеру телефона или наберите 988",
        "textp": "Напишите на 988 со своего телефона",
        "textp_s": "Наведите сюда камеру телефона или напишите на 988",
        "call": "Позвонить на 988",
        "text": "Написать на 988",
        "here": "Позвонить с этого компьютера",
        "here_s": "Сработает, только если этот компьютер умеет звонить",
        "d911": "Вы в опасности прямо сейчас? Звоните 911",
        "d911_s": "Если вы не можете говорить, во многих местах можно написать на 911",
        "copy": "Скопировать номер",
        "copied": "Скопировано",
        "more": "Другие способы получить помощь",
        "vet": "Ветераны: позвоните на 988 и нажмите 1 или напишите на 838255",
        "deaf": "Глухие и слабослышащие: видеотелефон 988 на ASL или наберите 711, затем 988",
        "ctl": "Crisis Text Line: отправьте HOME на 741741 или напишите в онлайн-чат",
        "close": "Закрыть",
        "n_t": "Позвонить на {n}",
        "n_s": "Позвоните на {n} со своего телефона. Этот компьютер может не уметь звонить.",
        "e_t": "Звоните 911 сейчас",
        "e_s": "С вашего или любого телефона. Если вы не можете говорить, во многих местах можно написать на 911.",
        "e_chat": "Хотите поговорить? Чат с 988",
        "sms_t": "Написать на {n}",
        "sms_s": "Напишите на {n} со своего телефона. Этот компьютер может не уметь отправлять сообщения."
},
    'uk': {
        "t": "Зв'яжіться з 988 зараз",
        "sub": "Безкоштовно, будь-коли. Відповідає навчена людина.",
        "sub_fail": "Якщо дзвінок не почався, можна написати повідомлення або в чат.",
        "chat": "Чат з 988 зараз",
        "chat_s": "Відкриє офіційний чат 988 у новій вкладці",
        "callp": "Зателефонуйте на 988 зі свого телефона",
        "callp_s": "Наведіть сюди камеру телефона або наберіть 988",
        "textp": "Напишіть на 988 зі свого телефона",
        "textp_s": "Наведіть сюди камеру телефона або напишіть на 988",
        "call": "Зателефонувати на 988",
        "text": "Написати на 988",
        "here": "Зателефонувати з цього комп'ютера",
        "here_s": "Спрацює, лише якщо цей комп'ютер може телефонувати",
        "d911": "Ви в небезпеці просто зараз? Телефонуйте 911",
        "d911_s": "Якщо ви не можете говорити, у багатьох місцях можна написати на 911",
        "copy": "Скопіювати номер",
        "copied": "Скопійовано",
        "more": "Інші способи отримати допомогу",
        "vet": "Ветерани: зателефонуйте на 988 і натисніть 1 або напишіть на 838255",
        "deaf": "Глухі та люди зі зниженим слухом: відеотелефон 988 мовою ASL або наберіть 711, потім 988",
        "ctl": "Crisis Text Line: надішліть HOME на 741741 або напишіть в онлайн-чат",
        "close": "Закрити",
        "n_t": "Зателефонувати на {n}",
        "n_s": "Зателефонуйте на {n} зі свого телефона. Цей комп'ютер може не вміти телефонувати.",
        "e_t": "Телефонуйте 911 зараз",
        "e_s": "Зі свого чи будь-якого телефона. Якщо ви не можете говорити, у багатьох місцях можна написати на 911.",
        "e_chat": "Хочете поговорити? Чат з 988",
        "sms_t": "Написати на {n}",
        "sms_s": "Напишіть на {n} зі свого телефона. Цей комп'ютер може не вміти надсилати повідомлення."
},
    'bs': {
        "t": "Kontaktirajte 988 sada",
        "sub": "Besplatno, u bilo koje doba. Javlja se obučena osoba.",
        "sub_fail": "Ako poziv nije počeo, možete poslati poruku ili razgovarati putem chata.",
        "chat": "Razgovarajte s 988 putem chata sada",
        "chat_s": "Otvara službeni chat 988 u novoj kartici",
        "callp": "Nazovite 988 sa svog telefona",
        "callp_s": "Usmjerite kameru telefona ovdje ili birajte 988",
        "textp": "Pošaljite poruku na 988 sa svog telefona",
        "textp_s": "Usmjerite kameru telefona ovdje ili pošaljite poruku na 988",
        "call": "Nazovi 988",
        "text": "Pošalji poruku na 988",
        "here": "Pozovi s ovog računara",
        "here_s": "Radi samo ako ovaj računar može upućivati pozive",
        "d911": "Jeste li sada u opasnosti? Nazovite 911",
        "d911_s": "Ako ne možete govoriti, na mnogim mjestima možete poslati poruku na 911",
        "copy": "Kopiraj broj",
        "copied": "Kopirano",
        "more": "Još načina da dobijete pomoć",
        "vet": "Veterani: nazovite 988 i pritisnite 1 ili pošaljite poruku na 838255",
        "deaf": "Gluhe i nagluhe osobe: koristite 988 videotelefon na ASL-u ili birajte 711, pa 988",
        "ctl": "Crisis Text Line: pošaljite HOME na 741741 ili razgovarajte putem chata",
        "close": "Zatvori",
        "n_t": "Nazovi {n}",
        "n_s": "Koristite svoj telefon da nazovete {n}. Ovaj računar možda ne može upućivati pozive.",
        "e_t": "Nazovite 911 sada",
        "e_s": "Koristite svoj ili bilo koji telefon. Ako ne možete govoriti, na mnogim mjestima možete poslati poruku na 911.",
        "e_chat": "Želite razgovarati? Razgovarajte s 988 putem chata",
        "sms_t": "Pošalji poruku na {n}",
        "sms_s": "Koristite svoj telefon da pošaljete poruku na {n}. Ovaj računar možda ne može slati poruke."
},
}
ES_LINE = 'En español: llama al 988 y marca 2, o envía AYUDA al 988'

# Scan codes made once from the fixed text "tel:988" and "SMSTO:988:", and
# checked by decoding them back. They never change, so no code library runs
# on the server and nothing is sent anywhere to draw them.
QR_TEL_988 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 25 25" role="img" shape-rendering="crispEdges"><rect width="25" height="25" fill="#fff"/><path fill="#000" d="M2 2h7v1h-7zM10 2h2v1h-2zM14 2h1v1h-1zM16 2h7v1h-7zM2 3h1v1h-1zM8 3h1v1h-1zM10 3h3v1h-3zM14 3h1v1h-1zM16 3h1v1h-1zM22 3h1v1h-1zM2 4h1v1h-1zM4 4h3v1h-3zM8 4h1v1h-1zM11 4h1v1h-1zM16 4h1v1h-1zM18 4h3v1h-3zM22 4h1v1h-1zM2 5h1v1h-1zM4 5h3v1h-3zM8 5h1v1h-1zM10 5h5v1h-5zM16 5h1v1h-1zM18 5h3v1h-3zM22 5h1v1h-1zM2 6h1v1h-1zM4 6h3v1h-3zM8 6h1v1h-1zM10 6h1v1h-1zM12 6h3v1h-3zM16 6h1v1h-1zM18 6h3v1h-3zM22 6h1v1h-1zM2 7h1v1h-1zM8 7h1v1h-1zM10 7h2v1h-2zM13 7h2v1h-2zM16 7h1v1h-1zM22 7h1v1h-1zM2 8h7v1h-7zM10 8h1v1h-1zM12 8h1v1h-1zM14 8h1v1h-1zM16 8h7v1h-7zM11 9h2v1h-2zM14 9h1v1h-1zM5 10h1v1h-1zM8 10h1v1h-1zM11 10h1v1h-1zM14 10h1v1h-1zM17 10h3v1h-3zM21 10h2v1h-2zM2 11h5v1h-5zM9 11h6v1h-6zM17 11h1v1h-1zM21 11h2v1h-2zM2 12h2v1h-2zM6 12h4v1h-4zM11 12h1v1h-1zM13 12h2v1h-2zM16 12h1v1h-1zM19 12h2v1h-2zM22 12h1v1h-1zM4 13h2v1h-2zM11 13h1v1h-1zM13 13h2v1h-2zM17 13h1v1h-1zM19 13h1v1h-1zM21 13h2v1h-2zM4 14h5v1h-5zM10 14h2v1h-2zM13 14h1v1h-1zM16 14h1v1h-1zM21 14h2v1h-2zM10 15h1v1h-1zM12 15h2v1h-2zM15 15h1v1h-1zM20 15h3v1h-3zM2 16h7v1h-7zM12 16h1v1h-1zM15 16h2v1h-2zM18 16h4v1h-4zM2 17h1v1h-1zM8 17h1v1h-1zM16 17h2v1h-2zM19 17h1v1h-1zM22 17h1v1h-1zM2 18h1v1h-1zM4 18h3v1h-3zM8 18h1v1h-1zM13 18h3v1h-3zM18 18h2v1h-2zM22 18h1v1h-1zM2 19h1v1h-1zM4 19h3v1h-3zM8 19h1v1h-1zM10 19h5v1h-5zM16 19h1v1h-1zM18 19h1v1h-1zM20 19h3v1h-3zM2 20h1v1h-1zM4 20h3v1h-3zM8 20h1v1h-1zM14 20h1v1h-1zM18 20h1v1h-1zM22 20h1v1h-1zM2 21h1v1h-1zM8 21h1v1h-1zM11 21h3v1h-3zM18 21h2v1h-2zM2 22h7v1h-7zM12 22h1v1h-1zM15 22h2v1h-2zM21 22h1v1h-1z"/></svg>'
QR_SMS_988 = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 25 25" role="img" shape-rendering="crispEdges"><rect width="25" height="25" fill="#fff"/><path fill="#000" d="M2 2h7v1h-7zM10 2h1v1h-1zM12 2h1v1h-1zM16 2h7v1h-7zM2 3h1v1h-1zM8 3h1v1h-1zM16 3h1v1h-1zM22 3h1v1h-1zM2 4h1v1h-1zM4 4h3v1h-3zM8 4h1v1h-1zM11 4h1v1h-1zM13 4h1v1h-1zM16 4h1v1h-1zM18 4h3v1h-3zM22 4h1v1h-1zM2 5h1v1h-1zM4 5h3v1h-3zM8 5h1v1h-1zM10 5h1v1h-1zM12 5h3v1h-3zM16 5h1v1h-1zM18 5h3v1h-3zM22 5h1v1h-1zM2 6h1v1h-1zM4 6h3v1h-3zM8 6h1v1h-1zM12 6h1v1h-1zM14 6h1v1h-1zM16 6h1v1h-1zM18 6h3v1h-3zM22 6h1v1h-1zM2 7h1v1h-1zM8 7h1v1h-1zM11 7h3v1h-3zM16 7h1v1h-1zM22 7h1v1h-1zM2 8h7v1h-7zM10 8h1v1h-1zM12 8h1v1h-1zM14 8h1v1h-1zM16 8h7v1h-7zM12 9h1v1h-1zM14 9h1v1h-1zM4 10h1v1h-1zM6 10h3v1h-3zM10 10h1v1h-1zM14 10h2v1h-2zM19 10h1v1h-1zM22 10h1v1h-1zM3 11h1v1h-1zM6 11h2v1h-2zM10 11h2v1h-2zM15 11h1v1h-1zM17 11h1v1h-1zM19 11h4v1h-4zM2 12h2v1h-2zM5 12h1v1h-1zM7 12h2v1h-2zM11 12h1v1h-1zM13 12h2v1h-2zM16 12h1v1h-1zM18 12h1v1h-1zM22 12h1v1h-1zM4 13h1v1h-1zM7 13h1v1h-1zM9 13h1v1h-1zM11 13h2v1h-2zM17 13h1v1h-1zM19 13h1v1h-1zM21 13h1v1h-1zM2 14h2v1h-2zM7 14h2v1h-2zM10 14h1v1h-1zM13 14h3v1h-3zM17 14h4v1h-4zM22 14h1v1h-1zM10 15h1v1h-1zM14 15h3v1h-3zM19 15h1v1h-1zM2 16h7v1h-7zM16 16h1v1h-1zM19 16h1v1h-1zM21 16h2v1h-2zM2 17h1v1h-1zM8 17h1v1h-1zM10 17h4v1h-4zM15 17h1v1h-1zM19 17h1v1h-1zM2 18h1v1h-1zM4 18h3v1h-3zM8 18h1v1h-1zM10 18h1v1h-1zM12 18h3v1h-3zM19 18h4v1h-4zM2 19h1v1h-1zM4 19h3v1h-3zM8 19h1v1h-1zM11 19h3v1h-3zM15 19h1v1h-1zM17 19h5v1h-5zM2 20h1v1h-1zM4 20h3v1h-3zM8 20h1v1h-1zM10 20h1v1h-1zM12 20h3v1h-3zM17 20h1v1h-1zM19 20h2v1h-2zM22 20h1v1h-1zM2 21h1v1h-1zM8 21h1v1h-1zM12 21h1v1h-1zM15 21h3v1h-3zM19 21h1v1h-1zM21 21h2v1h-2zM2 22h7v1h-7zM11 22h1v1h-1zM15 22h3v1h-3zM20 22h1v1h-1zM22 22h1v1h-1z"/></svg>'

LINKS = {
    "chat": "https://chat.988lifeline.org/",
    "vet": "https://www.veteranscrisisline.net/get-help-now/chat/",
    "deaf": "https://988lifeline.org/deaf-hard-of-hearing-hearing-loss/",
    "ctl": "https://connect.crisistextline.org/chat",
}

VERSION = "20261223a"
SCRIPT_TAG = '<script src="/help-now.js?v=' + VERSION + '"></script>'

_JS = r"""(function(){
if (window.ilHelpNow) return;
var L = @@L@@, ES = @@ES@@, QR = {tel: @@QT@@, sms: @@QS@@}, U = @@U@@;
function lang(){
  var c = window._ilLang || '';
  if (!c) { try { c = sessionStorage.getItem('il_lang') || ''; } catch(e){} }
  if (!c) { var m = document.cookie.match(/(?:^|; )il_lang=([a-z]{2})/); if (m) c = m[1]; }
  if (!c) c = (document.documentElement.getAttribute('lang') || 'en').slice(0, 2);
  return L[c] ? c : 'en';
}
function T(k, n){ var d = L[lang()] || L.en; var s = d[k] || L.en[k] || ''; return n ? s.split('{n}').join(n) : s; }
function isPhone(){
  try { if (navigator.userAgentData && navigator.userAgentData.mobile === true) return true; } catch(e){}
  var ua = navigator.userAgent || '';
  return /iPhone|iPod|Windows Phone|Android.*Mobile|Mobile.*Firefox|BlackBerry|IEMobile|Opera Mini/i.test(ua);
}
function show(n){ if (n.length === 10) return '(' + n.slice(0,3) + ') ' + n.slice(3,6) + '-' + n.slice(6); if (n.length === 11 && n[0] === '1') return show(n.slice(1)); return n; }
function el(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; }
var CSS = '#ilhn{position:fixed;inset:0;z-index:2147483000;font-family:system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif;}'
 + '#ilhn *{box-sizing:border-box;}'
 + '#ilhn .ilhn-back{position:absolute;inset:0;background:rgba(16,20,32,.55);}'
 + '#ilhn .ilhn-card{position:absolute;top:0;left:0;right:0;margin:0 auto;max-width:620px;max-height:100%;overflow:auto;background:#FFFFFF;color:#1B1F2A;'
 + 'border-radius:0 0 22px 22px;padding:calc(env(safe-area-inset-top,0px) + 14px) 16px 18px;box-shadow:0 12px 40px rgba(0,0,0,.3);}'
 + '#ilhn .ilhn-head{display:flex;align-items:flex-start;gap:10px;}'
 + '#ilhn h2{flex:1;margin:4px 0 2px;font-size:22px;line-height:1.25;font-weight:800;color:#1B1F2A;}'
 + '#ilhn .ilhn-x{flex:none;width:48px;height:48px;border-radius:999px;border:2px solid #D9DEE8;background:#FFFFFF;color:#1B1F2A;font-size:24px;line-height:1;cursor:pointer;}'
 + '#ilhn .ilhn-sub{margin:2px 0 12px;font-size:15.5px;line-height:1.4;color:#3D4457;}'
 + '#ilhn .ilhn-big{display:block;margin:0 0 12px;font-size:40px;font-weight:800;letter-spacing:1px;color:#1B1F2A;}'
 + '#ilhn .ilhn-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;}'
 + '#ilhn .ilhn-tile{display:flex;flex-direction:column;justify-content:center;gap:4px;min-height:68px;padding:12px 14px;border-radius:16px;'
 + 'border:2px solid #D9DEE8;background:#F5F7FB;color:#1B1F2A !important;text-decoration:none !important;text-align:start;font:inherit;cursor:pointer;width:100%;}'
 + '#ilhn .ilhn-tile b{font-size:17px;line-height:1.25;font-weight:800;}'
 + '#ilhn .ilhn-tile span{font-size:13.5px;line-height:1.35;color:#3D4457;}'
 + '#ilhn .ilhn-tile.red{background:#C0262D;border-color:#C0262D;color:#FFFFFF !important;}'
 + '#ilhn .ilhn-tile.red span{color:#FFFFFF;}'
 + '#ilhn .ilhn-tile.danger{background:#FFFFFF;border-color:#C0262D;}'
 + '#ilhn .ilhn-tile.danger b{color:#A11D24;}'
 + '#ilhn .ilhn-code{display:block;width:132px;height:132px;margin-top:6px;background:#FFFFFF;border-radius:8px;padding:4px;}'
 + '#ilhn .ilhn-tile.open .ilhn-code{width:240px;height:240px;}'
 + '#ilhn .ilhn-code svg{display:block;width:100%;height:100%;}'
 + '#ilhn h3{margin:16px 0 8px;font-size:15px;font-weight:800;color:#3D4457;}'
 + '#ilhn .ilhn-more .ilhn-tile{min-height:56px;}'
 + '#ilhn .ilhn-more .ilhn-tile b{font-size:15px;font-weight:700;}'
 + '#ilhn a:focus-visible,#ilhn button:focus-visible{outline:3px solid #5B3CC4;outline-offset:2px;}'
 + '@media (max-width:420px){#ilhn .ilhn-grid{grid-template-columns:1fr;}}';
var box = null, lastFocus = null;
function close(){
  if (!box) return;
  box.remove(); box = null;
  try { document.documentElement.style.overflow = ''; } catch(e){}
  try { if (lastFocus && lastFocus.focus) lastFocus.focus(); } catch(e){}
}
function tileLink(label, sub, href, cls, direct, newTab){
  var a = el('a', 'ilhn-tile' + (cls ? ' ' + cls : ''));
  a.href = href; a.appendChild(el('b', '', label)); if (sub) a.appendChild(el('span', '', sub));
  if (direct) a.setAttribute('data-ilhn-direct', '1');
  if (newTab) { a.target = '_blank'; a.rel = 'noopener'; }
  return a;
}
function tileCode(label, sub, svg){
  var b = el('button', 'ilhn-tile'); b.type = 'button'; b.setAttribute('aria-expanded', 'false');
  b.appendChild(el('b', '', label)); b.appendChild(el('span', '', sub));
  var c = el('span', 'ilhn-code'); c.setAttribute('aria-hidden', 'true'); c.innerHTML = svg; b.appendChild(c);
  b.onclick = function(){ var o = b.classList.toggle('open'); b.setAttribute('aria-expanded', o ? 'true' : 'false'); };
  return b;
}
function tileCopy(num){
  var b = el('button', 'ilhn-tile'); b.type = 'button';
  var lb = el('b', '', T('copy')); b.appendChild(lb); b.appendChild(el('span', '', show(num)));
  b.onclick = function(){
    var done = function(){ lb.textContent = T('copied'); setTimeout(function(){ lb.textContent = T('copy'); }, 2500); };
    try { navigator.clipboard.writeText(num).then(done, function(){}); }
    catch(e){ try { var t = el('textarea'); t.value = num; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); done(); } catch(_){} }
  };
  return b;
}
function moreWays(card){
  card.appendChild(el('h3', '', T('more')));
  var g = el('div', 'ilhn-grid ilhn-more');
  g.appendChild(tileLink(T('vet'), '', U.vet, '', false, true));
  g.appendChild(tileLink(T('deaf'), '', U.deaf, '', false, true));
  g.appendChild(tileLink(ES, '', U.chat, '', false, true));
  g.appendChild(tileLink(T('ctl'), '', U.ctl, '', false, true));
  card.appendChild(g);
}
function open(kind, num, opts){
  opts = opts || {};
  close();
  lastFocus = document.activeElement;
  var phone = isPhone();
  box = el('div'); box.id = 'ilhn'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-labelledby', 'ilhn-t');
  var st = el('style'); st.textContent = CSS; box.appendChild(st);
  var back = el('div', 'ilhn-back'); back.onclick = close; box.appendChild(back);
  var card = el('div', 'ilhn-card'); box.appendChild(card);
  var head = el('div', 'ilhn-head');
  var h = el('h2'); h.id = 'ilhn-t'; head.appendChild(h);
  var x = el('button', 'ilhn-x', '\u00d7'); x.type = 'button'; x.setAttribute('aria-label', T('close')); x.onclick = close; head.appendChild(x);
  card.appendChild(head);
  var sub = el('p', 'ilhn-sub'); card.appendChild(sub);
  var g = el('div', 'ilhn-grid'); card.appendChild(g);
  if (num === '988') {
    h.textContent = T('t'); sub.textContent = opts.failed ? T('sub_fail') : T('sub');
    if (phone) {
      g.appendChild(tileLink(T('call'), '', 'tel:988', 'red', true));
      g.appendChild(tileLink(T('text'), '', 'sms:988', '', true));
      g.appendChild(tileLink(T('chat'), T('chat_s'), U.chat, '', false, true));
      g.appendChild(tileLink(T('d911'), T('d911_s'), 'tel:911', 'danger', true));
    } else {
      g.appendChild(tileLink(T('chat'), T('chat_s'), U.chat, 'red', false, true));
      g.appendChild(tileLink(T('d911'), T('d911_s'), 'tel:911', 'danger', true));
      g.appendChild(tileCode(T('callp'), T('callp_s'), QR.tel));
      g.appendChild(tileCode(T('textp'), T('textp_s'), QR.sms));
      g.appendChild(tileLink(T('here'), T('here_s'), 'tel:988', '', true));
      g.appendChild(tileCopy('988'));
    }
    moreWays(card);
  } else if (num === '911') {
    h.textContent = T('e_t'); sub.textContent = T('e_s');
    card.insertBefore(el('span', 'ilhn-big', '911'), g);
    g.appendChild(tileLink(T('here'), T('here_s'), 'tel:911', 'danger', true));
    g.appendChild(tileCopy('911'));
    g.appendChild(tileLink(T('e_chat'), T('chat_s'), U.chat, '', false, true));
  } else {
    var shown = show(num), isText = (kind === 'text');
    h.textContent = T(isText ? 'sms_t' : 'n_t', shown); sub.textContent = T(isText ? 'sms_s' : 'n_s', shown);
    card.insertBefore(el('span', 'ilhn-big', shown), g);
    g.appendChild(tileLink(T('here'), T('here_s'), (isText ? 'sms:' : 'tel:') + num, '', true));
    g.appendChild(tileCopy(num));
    g.appendChild(tileLink(T('chat'), T('chat_s'), U.chat, 'red', false, true));
  }
  document.body.appendChild(box);
  try { document.documentElement.style.overflow = 'hidden'; } catch(e){}
  var first = g.querySelector('a,button'); try { (first || x).focus(); } catch(e){}
}
function watch(kind, num){
  if (num !== '988' && num !== '911') return;
  var gone = false; var mark = function(){ gone = true; };
  document.addEventListener('visibilitychange', mark, {once: true});
  window.addEventListener('blur', mark, {once: true});
  window.addEventListener('pagehide', mark, {once: true});
  setTimeout(function(){ if (!gone && document.visibilityState === 'visible' && !box) open(kind, num, {failed: true}); }, 2000);
}
function parse(href){
  var m = /^(tel|sms|smsto):(.*)$/i.exec(href || ''); if (!m) return null;
  var n = m[2].split(/[?;,]/)[0].replace(/[^0-9]/g, '');
  if (!n) return null;
  return {kind: /^tel$/i.test(m[1]) ? 'call' : 'text', num: n};
}
document.addEventListener('click', function(ev){
  var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
  if (!a || a.hasAttribute('data-ilhn-direct')) return;
  var p = parse(a.getAttribute('href')); if (!p) return;
  if (isPhone()) { watch(p.kind, p.num); return; }
  ev.preventDefault();
  open(p.kind, p.num);
}, true);
document.addEventListener('keydown', function(ev){
  if (!box) return;
  if (ev.key === 'Escape') { close(); return; }
  if (ev.key === 'Tab') {
    var f = box.querySelectorAll('a[href],button'); if (!f.length) return;
    var a = f[0], z = f[f.length - 1];
    if (ev.shiftKey && document.activeElement === a) { ev.preventDefault(); z.focus(); }
    else if (!ev.shiftKey && document.activeElement === z) { ev.preventDefault(); a.focus(); }
  }
});
function dial(num, kind){
  kind = kind || 'call';
  if (isPhone()) { watch(kind, num); window.location.href = (kind === 'text' ? 'sms:' : 'tel:') + num; }
  else open(kind, num);
}
function mark(){
  if (isPhone()) return;
  var as = document.querySelectorAll('a[href^="tel:"],a[href^="sms:"]');
  for (var i = 0; i < as.length; i++) { if (!as[i].hasAttribute('data-ilhn-direct')) as[i].setAttribute('aria-haspopup', 'dialog'); }
}
if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mark); else mark();
window.ilHelpNow = {open: open, dial: dial, close: close, isPhone: isPhone};
})();
"""


# The nine languages added Dec 24, 2026 bring their own crisis-panel words
# (core/i18n_ui/<lang>.json, HELP_NOW) once they are shown. The app sets this
# to a function that returns {lang: words} for the shown ones.
EXTRA_LABELS = None


def _labels():
    d = dict(LABELS)
    if EXTRA_LABELS is not None:
        try:
            for k, v in (EXTRA_LABELS() or {}).items():
                if k not in d and isinstance(v, dict):
                    d[k] = v
        except Exception:
            pass
    return d


def build_js():
    return (_JS.replace("@@L@@", json.dumps(_labels(), ensure_ascii=False))
               .replace("@@ES@@", json.dumps(ES_LINE, ensure_ascii=False))
               .replace("@@QT@@", json.dumps(QR_TEL_988))
               .replace("@@QS@@", json.dumps(QR_SMS_988))
               .replace("@@U@@", json.dumps(LINKS)))


_JS_BUILT = None
_JS_KEY = None


def js():
    global _JS_BUILT, _JS_KEY
    key = None
    if EXTRA_LABELS is not None:
        try:
            key = tuple(sorted((EXTRA_LABELS() or {}).keys()))
        except Exception:
            key = None
    if _JS_BUILT is None or key != _JS_KEY:
        _JS_BUILT = build_js()
        _JS_KEY = key
    return _JS_BUILT


def inject(html):
    """Add the Help now script to a page that has any phone or text link."""
    if not html or "/help-now.js" in html:
        return html
    if "tel:" not in html and "sms:" not in html:
        return html
    i = html.rfind("</body>")
    if i < 0:
        return html
    return html[:i] + SCRIPT_TAG + html[i:]


def register(app):
    from flask import Response, request

    @app.route("/help-now.js")
    def help_now_js():
        r = Response(js(), mimetype="application/javascript")
        r.headers["Cache-Control"] = "public, max-age=600"
        return r

    @app.after_request
    def _help_now_inject(resp):
        try:
            if (resp.mimetype == "text/html" and not resp.direct_passthrough
                    and not resp.is_streamed and resp.status_code == 200):
                body = resp.get_data(as_text=True)
                new = inject(body)
                if new is not body and new != body:
                    resp.set_data(new)
        except Exception:
            pass
        return resp

    return app
