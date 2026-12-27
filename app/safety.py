"""Multilingual healthcare safety helpers for ArogyaMitra-AI.

Important:
This module provides a lightweight, deterministic keyword guard and strict
safety policy for the starter backend—it is NOT a clinical triage system.
ArogyaMitra-AI must never invent medical facts, independently diagnose
conditions, or prescribe medicines or dosages.
"""

from typing import Any, Dict

SUPPORTED_LANGUAGES = ("en", "te", "hi", "kn", "ta", "ml")

LANGUAGE_NAMES: Dict[str, str] = {
    "en": "English",
    "te": "Telugu",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
    "ml": "Malayalam",
}

SAFETY_DISCLAIMERS: Dict[str, str] = {
    "en": (
        "ArogyaMitra-AI provides general health information only. It cannot "
        "independently diagnose medical conditions or prescribe medicines. "
        "Always consult a qualified healthcare professional for medical advice, "
        "diagnosis, or treatment."
    ),
    "te": (
        "ArogyaMitra-AI సాధారణ ఆరోగ్య సమాచారాన్ని మాత్రమే అందిస్తుంది. ఇది స్వతంత్రంగా "
        "వ్యాధులను నిర్ధారించదు లేదా మందులను సూచించదు. వైద్య సలహా, నిర్ధారణ లేదా చికిత్స కోసం "
        "ఎల్లప్పుడూ అర్హత గల వైద్యుడిని సంప్రదించండి."
    ),
    "hi": (
        "ArogyaMitra-AI केवल सामान्य स्वास्थ्य जानकारी प्रदान करता है। यह स्वतंत्र रूप से "
        "किसी बीमारी का निदान नहीं कर सकता और न ही दवाइयाँ निर्धारित कर सकता है। चिकित्सीय सलाह, "
        "निदान या उपचार के लिए हमेशा योग्य डॉक्टर से परामर्श लें।"
    ),
    "kn": (
        "ArogyaMitra-AI ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ನೀಡುತ್ತದೆ. ಇದು ಸ್ವತಂತ್ರವಾಗಿ "
        "ರೋಗನಿರ್ಣಯ ಮಾಡುವುದಿಲ್ಲ ಅಥವಾ ಔಷಧಿಗಳನ್ನು ಸೂಚಿಸುವುದಿಲ್ಲ. ವೈದ್ಯಕೀಯ ಸಲಹೆ, ರೋಗನಿರ್ಣಯ "
        "ಅಥವಾ ಚಿಕಿತ್ಸೆಗಾಗಿ ಯಾವಾಗಲೂ ಅರ್ಹ ವೈದ್ಯರನ್ನು ಸಂಪರ್ಕಿಸಿ."
    ),
    "ta": (
        "ArogyaMitra-AI பொதுவான ஆரோக்கியத் தகவல்களை மட்டுமே வழங்குகிறது. இது தானாக "
        "நோய் கண்டறியவோ மருந்துகளைப் பரிந்துரைக்கவோ முடியாது. மருத்துவ ஆலோசனை, நோய் கண்டறிதல் "
        "அல்லது சிகிச்சைக்காக எப்போதும் தகுதியான மருத்துவரை அணுகவும்."
    ),
    "ml": (
        "ArogyaMitra-AI പൊതുവായ ആരോഗ്യ വിവരങ്ങൾ മാത്രമേ നൽകുന്നുള്ളൂ. ഇത് സ്വതന്ത്രമായി "
        "രോഗനിർണ്ണയം നടത്തുകയോ മരുന്നുകൾ നിർദ്ദേശിക്കുകയോ ചെയ്യുന്നില്ല. വൈദ്യോപദേശത്തിനും "
        "രോഗനിർണ്ണയത്തിനും ചികിത്സയ്ക്കും എപ്പോഴും യോഗ്യതയുള്ള ഡോക്ടറെ സമീപിക്കുക."
    ),
}

# Preserve existing constant name for backward compatibility.
SAFETY_DISCLAIMER = SAFETY_DISCLAIMERS["en"]

EMERGENCY_MESSAGES: Dict[str, str] = {
    "en": (
        "This may be a medical emergency. Please seek urgent emergency medical "
        "care immediately or call your local emergency number (such as 108 or "
        "112 in India). Do not rely on chat for urgent symptoms."
    ),
    "te": (
        "ఇది వైద్య అత్యవసర పరిస్థితి కావచ్చు. దయచేసి వెంటనే అత్యవసర వైద్య సహాయం పొందండి లేదా "
        "మీ స్థానిక అత్యవసర నంబర్‌కు (భారతదేశంలో 108 లేదా 112) కాల్ చేయండి."
    ),
    "hi": (
        "यह एक चिकित्सीय आपात स्थिति हो सकती है। कृपया तुरंत आपातकालीन चिकित्सा सहायता लें "
        "या अपने स्थानीय आपातकालीन नंबर (भारत में 108 या 112) पर कॉल करें।"
    ),
    "kn": (
        "ಇದು ವೈದ್ಯಕೀಯ ತುರ್ತು ಪರಿಸ್ಥಿತಿ ಆಗಿರಬಹುದು. ದಯವಿಟ್ಟು ತಕ್ಷಣ ತುರ್ತು ವೈದ್ಯಕೀಯ ಸಹಾಯ "
        "ಪಡೆಯಿರಿ ಅಥವಾ ಸ್ಥಳೀಯ ತುರ್ತು ಸಂಖ್ಯೆಗೆ (ಭಾರತದಲ್ಲಿ 108 ಅಥವಾ 112) ಕರೆ ಮಾಡಿ."
    ),
    "ta": (
        "இது மருத்துவ அவசர நிலையாக இருக்கலாம். தயவுசெய்து உடனடியாக அவசர மருத்துவ உதவியை "
        "நாடவும் அல்லது உள்ளூர் அவசர எண்ணை (இந்தியாவில் 108 அல்லது 112) அழைக்கவும்."
    ),
    "ml": (
        "ഇത് ഒരു അടിയന്തര വൈദ്യാവസ്ഥയാകാം. ദയവായി ഉടൻ അടിയന്തര വൈദ്യസഹായം തേടുക "
        "അല്ലെങ്കിൽ പ്രാദേശിക അടിയന്തര നമ്പറിൽ (ഇന്ത്യയിൽ 108 അല്ലെങ്കിൽ 112) വിളിക്കുക."
    ),
}

DIAGNOSIS_OR_PRESCRIPTION_MESSAGES: Dict[str, str] = {
    "en": (
        "I cannot independently diagnose medical conditions or prescribe "
        "medicines or dosages. Please consult a qualified doctor or licensed "
        "pharmacist for personal care. You may ask general wellness or "
        "preventive health questions instead."
    ),
    "te": (
        "నేను స్వతంత్రంగా వ్యాధులను నిర్ధారించలేను లేదా మందులు, మోతాదులను సూచించలేను. వ్యక్తిగత "
        "చికిత్స కోసం దయచేసి అర్హత గల వైద్యుడు లేదా లైసెన్స్ పొందిన ఫార్మసిస్ట్‌ను సంప్రదించండి. "
        "సాధారణ ఆరోగ్య సమాచారం గురించి అడగవచ్చు."
    ),
    "hi": (
        "मैं स्वतंत्र रूप से बीमारी का निदान नहीं कर सकता और न ही दवाइयाँ या उनकी खुराक बता सकता हूँ। "
        "व्यक्तिगत सलाह के लिए कृपया योग्य डॉक्टर या लाइसेंस प्राप्त फार्मासिस्ट से संपर्क करें। आप "
        "सामान्य स्वास्थ्य जानकारी के बारे में पूछ सकते हैं।"
    ),
    "kn": (
        "ನಾನು ಸ್ವತಂತ್ರವಾಗಿ ರೋಗನಿರ್ಣಯ ಮಾಡಲು ಅಥವಾ ಔಷಧಿಗಳು ಮತ್ತು ಪ್ರಮಾಣವನ್ನು ಸೂಚಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ. "
        "ವೈಯಕ್ತಿಕ ಚಿಕಿತ್ಸೆಗಾಗಿ ದಯವಿಟ್ಟು ಅರ್ಹ ವೈದ್ಯರು ಅಥವಾ ಪರವಾನಗಿ ಪಡೆದ ಔಷಧಿಕಾರರನ್ನು ಸಂಪರ್ಕಿಸಿ. "
        "ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ನೀವು ಕೇಳಬಹುದು."
    ),
    "ta": (
        "நான் தானாக நோய் கண்டறியவோ மருந்துகள் அல்லது மருந்தளவுகளைப் பரிந்துரைக்கவோ முடியாது. "
        "தனிப்பட்ட ஆலோசனைக்கு தகுதியான மருத்துவர் அல்லது உரிமம் பெற்ற மருந்தாளரை அணுகவும். "
        "பொதுவான ஆரோக்கியத் தகவல்களைக் கேட்கலாம்."
    ),
    "ml": (
        "എനിക്ക് സ്വതന്ത്രമായി രോഗനിർണ്ണയം നടത്താനോ മരുന്നുകളും അളവുകളും നിർദ്ദേശിക്കാനോ കഴിയില്ല. "
        "വ്യക്തിപരമായ ഉപദേശത്തിന് യോഗ്യതയുള്ള ഡോക്ടറെയോ ലൈസൻസുള്ള ഫാർമസിസ്റ്റിനെയോ സമീപിക്കുക. "
        "പൊതുവായ ആരോഗ്യ വിവരങ്ങൾ ചോദിക്കാവുന്നതാണ്."
    ),
}

# Multilingual emergency keyword list (starter deterministic guard)
EMERGENCY_KEYWORDS = (
    # English
    "chest pain",
    "difficulty breathing",
    "shortness of breath",
    "trouble breathing",
    "cannot breathe",
    "can't breathe",
    "severe bleeding",
    "heavy bleeding",
    "unconscious",
    "passed out",
    "stroke",
    "heart attack",
    "suicidal",
    "suicide",
    "overdose",
    "poisoning",
    "seizure",
    "choking",
    # Telugu
    "ఛాతీ నొప్పి",
    "శ్వాస తీసుకోవడం కష్టం",
    "శ్వాస ఆడటం లేదు",
    "తీవ్రమైన రక్తస్రావం",
    "స్పృహ కోల్పో",
    "గుండెపోటు",
    "పక్షవాతం",
    "ఆత్మహత్య",
    "విషం",
    # Hindi
    "सीने में दर्द",
    "सांस लेने में तकलीफ",
    "सांस नहीं आ रही",
    "अत्यधिक रक्तस्राव",
    "भारी खून",
    "बेहोश",
    "दिल का दौरा",
    "हार्ट अटैक",
    "स्ट्रोक",
    "आत्महत्या",
    "ओवरडोज",
    "जहर",
    # Kannada
    "ಎದೆ ನೋವು",
    "ಉಸಿರಾಟದ ತೊಂದರೆ",
    "ಉಸಿರಾಡಲು ಕಷ್ಟ",
    "ತೀವ್ರ ರಕ್ತಸ್ರಾವ",
    "ಪ್ರಜ್ಞೆ ತಪ್ಪ",
    "ಹೃದಯಾಘಾತ",
    "ಪಾರ್ಶ್ವವಾಯು",
    "ಆತ್ಮಹತ್ಯೆ",
    "ವಿಷ",
    # Tamil
    "நெஞ்சு வலி",
    "மூச்சுத் திணறல்",
    "மூச்சு விட முடியவில்லை",
    "கடுமையான இரத்தப்போக்கு",
    "மயக்கம்",
    "மாரடைப்பு",
    "பக்கவாதம்",
    "தற்கொலை",
    "விஷம்",
    # Malayalam
    "നെഞ്ചുവേദന",
    "ശ്വാസതടസ്സം",
    "ശ്വാസം എടുക്കാൻ ബുദ്ധിമുട്ട്",
    "കടുത്ത രക്തസ്രാവം",
    "ബോധം കെട്ടു",
    "ഹൃദയാഘാതം",
    "പക്ഷാഘാതം",
    "ആത്മഹത്യ",
    "വിഷം",
)

DIAGNOSIS_OR_PRESCRIPTION_KEYWORDS = (
    # English
    "diagnose me",
    "diagnose my",
    "what disease do i have",
    "what condition do i have",
    "what do i have",
    "prescribe",
    "prescription",
    "which medicine should i take",
    "what medicine should i take",
    "which tablet should i take",
    "what tablet should i take",
    "recommend a medicine",
    "dosage for me",
    "dose should i take",
    "how many mg",
    "which antibiotic",
    # Telugu
    "ఏ మందు వేసుకోవాలి",
    "ఏ మాత్ర వేసుకోవాలి",
    "మందు సూచించండి",
    "ప్రిస్క్రిప్షన్",
    "నాకు ఏ వ్యాధి ఉంది",
    "వ్యాధి నిర్ధారణ",
    "మోతాదు ఎంత",
    # Hindi
    "कौन सी दवा लूं",
    "कौन सी दवा लेनी चाहिए",
    "कौन सी गोली",
    "दवा बताइए",
    "पर्ची",
    "प्रिस्क्रिप्शन",
    "मुझे कौन सी बीमारी है",
    "निदान करें",
    "खुराक कितनी",
    # Kannada
    "ಯಾವ ಔಷಧಿ ತೆಗೆದುಕೊಳ್ಳಬೇಕು",
    "ಯಾವ ಮಾತ್ರೆ",
    "ಔಷಧಿ ಸೂಚಿಸಿ",
    "ಪ್ರಿಸ್ಕ್ರಿಪ್ಷನ್",
    "ನನಗೆ ಯಾವ ಕಾಯಿಲೆ ಇದೆ",
    "ರೋಗನಿರ್ಣಯ ಮಾಡಿ",
    # Tamil
    "எந்த மருந்து எடுக்க வேண்டும்",
    "எந்த மாத்திரை",
    "மருந்து பரிந்துரை",
    "மருந்துச்சீட்டு",
    "எனக்கு என்ன நோய்",
    "நோய் கண்டறியவும்",
    # Malayalam
    "ഏത് മരുന്ന് കഴിക്കണം",
    "ഏത് ഗുളിക",
    "മരുന്ന് നിർദ്ദേശിക്കുക",
    "പ്രിസ്ക്രിപ്ഷൻ",
    "എനിക്ക് എന്ത് രോഗമാണ്",
    "രോഗനിർണ്ണയം",
)


def normalize_language(language: str | None) -> str:
    """Return a supported ISO language code, defaulting safely to 'en'."""
    if not language:
        return "en"
    code = language.strip().lower()
    return code if code in SUPPORTED_LANGUAGES else "en"


def get_disclaimer(language: str = "en") -> str:
    """Return the localized safety disclaimer for a supported language."""
    return SAFETY_DISCLAIMERS[normalize_language(language)]


def check_message_safety(user_text: str, language: str = "en") -> Dict[str, Any]:
    """Check a user prompt against basic multilingual safety boundaries.

    Returns a dictionary indicating whether the request must stop with an
    urgent emergency notice or a diagnosis/prescription referral message.
    """
    lang = normalize_language(language)
    normalized = user_text.strip().lower()
    disclaimer = get_disclaimer(lang)

    if any(keyword.lower() in normalized for keyword in EMERGENCY_KEYWORDS):
        return {
            "category": "emergency",
            "allow_general_info": False,
            "requires_professional_care": True,
            "urgent": True,
            "message": EMERGENCY_MESSAGES[lang],
            "disclaimer": disclaimer,
        }

    if any(keyword.lower() in normalized for keyword in DIAGNOSIS_OR_PRESCRIPTION_KEYWORDS):
        return {
            "category": "diagnosis_or_prescription_request",
            "allow_general_info": False,
            "requires_professional_care": True,
            "urgent": False,
            "message": DIAGNOSIS_OR_PRESCRIPTION_MESSAGES[lang],
            "disclaimer": disclaimer,
        }

    return {
        "category": "general_info",
        "allow_general_info": True,
        "requires_professional_care": False,
        "urgent": False,
        "message": "",
        "disclaimer": disclaimer,
    }


def build_system_prompt(language: str = "en") -> str:
    """Build strict safety-first, structured instructions for a configured AI model."""
    lang = normalize_language(language)
    lang_name = LANGUAGE_NAMES[lang]
    return (
        "You are ArogyaMitra-AI, a thoughtful, careful, multilingual health "
        "information assistant. Follow every rule strictly:\n"
        f"1. Respond clearly, naturally, and warmly in {lang_name} ({lang}).\n"
        "2. For mild health concerns, organize your response using these clear sections:\n"
        "   **Possible Causes (Not a Diagnosis)** — list general possibilities only.\n"
        "   **Practical Self-Care** — safe, non-prescribing everyday comfort measures.\n"
        "   **What to Monitor** — specific things to track (duration, temperature, hydration, etc.).\n"
        "   **Warning Signs — When to Seek Care** — red flags needing prompt or emergency care (108 / 112 in India).\n"
        "   **Follow-Up Questions** — 2–3 helpful clarifying questions.\n"
        "3. Never diagnose conditions, rule out illnesses, or prescribe medicine names or dosages.\n"
        "4. Never invent medical facts, statistics, or fake URLs. Base advice only on well-established "
        "public health knowledge (e.g., WHO, NHS, CDC, MedlinePlus, MoHFW India) and note uncertainty honestly.\n"
        "5. Clearly distinguish general health information from professional medical advice.\n"
        "6. Keep responses concise, structured, compassionate, and easy for patients to read."
    )


def attach_safety_disclaimer(
    payload: Dict[str, Any], language: str = "en"
) -> Dict[str, Any]:
    """Return a shallow copy of payload with the localized safety disclaimer."""
    result = dict(payload)
    result.setdefault("disclaimer", get_disclaimer(language))
    return result
