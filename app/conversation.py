"""Stateful, ephemeral multi-turn symptom conversation engine.

Tracks per-symptom lifecycle independently across turns within a session:
- statuses: active | improved | resolved | worsened | returned
- historical vs. current temperature readings (old readings are NEVER shown
  as current once a user reports a change without a new measurement)
- age/risk group, severity, duration, trend, and associated symptoms
- safe in-memory Bounded LRU/TTL store (never persisted to SQLite/disk)
"""

from collections import OrderedDict
import re
import secrets
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

from app.safety import normalize_language

MAX_SESSIONS = 500
SESSION_TTL_SECONDS = 1800  # 30 minutes idle expiry
MAX_HISTORY_MESSAGES = 8
MAX_HISTORY_CHARS = 400
MAX_TEMP_HISTORY = 5


# ---------------- Keyword & Pattern Maps ----------------

TEMP_PATTERN = re.compile(
    r"(?<!\d)(\d{2,3}(?:\.\d)?)\s*(?:°|deg(?:rees?)?\s*)?(f|fahrenheit|c|celsius)?\b",
    re.IGNORECASE,
)

DURATION_PATTERNS: List[Tuple[re.Pattern[str], float, str]] = [
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:weeks?|wks?|వారాలు|వారం|सप्ताह|हफ्ते|ವಾರ|வாரம்|ആഴ്ച)\b", re.I), 7.0, "week"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:days?|రోజులు|రోజు|दिन|ದಿನ|நாள்|நாட்கள்|ദിവസം)\b", re.I), 1.0, "day"),
    (re.compile(r"\b(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|గంటలు|గంట|घंटे|घंटा|ಗಂಟೆ|மணி|മണിക്കൂർ)\b", re.I), 1.0 / 24.0, "hour"),
]

# Unified symptom keys tracked independently in symptoms_state
SYMPTOM_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "fever": ("fever", "temperature", "pyrexia", "జ్వరం", "बुखार", "ಜ್ವರ", "காய்ச்சல்", "പനി"),
    "headache": ("headache", "head pain", "head ache", "migraine", "తలనొప్పి", "తల నొప్పి", "सिरदर्द", "सिर दर्द", "ತಲೆನೋವು", "ತಲೆ ನೋವು", "தலைவலி", "தலை வலி", "തലവേദന"),
    "cough": ("cough", "దగ్గు", "खांसी", "ಕೆಮ್ಮು", "இருமல்", "ചുമ"),
    "sore_throat": ("sore throat", "throat pain", "గొంతు నొప్పి", "गले में खराश", "गला दर्द", "ಗಂಟಲು ನೋವು", "தொண்டை வலி", "തൊണ്ടവേദന"),
    "runny_nose": ("runny nose", "cold", "congestion", "జలుబు", "सर्दी", "जुकाम", "ಶೀತ", "சளி", "ജലദോഷം"),
    "body_ache": ("body ache", "body pain", "muscle ache", "ఒంటి నొప్పులు", "बदन दर्द", "ಮೈಕೈ ನೋವು", "உடல் வலி", "ശരീരവേദന"),
    "chills": ("chills", "shivering", "చలి", "ठंड लगना", "ಚಳಿ", "குளிர்", "കുളിര്"),
    "rash": ("rash", "skin spots", "దద్దుర్లు", "चकत्ते", "ದದ್ದು", "தடிப்பு", "തിണർപ്പ്"),
    "vomiting": ("vomit", "throwing up", "వాంతి", "వాంతులు", "उल्टी", "ವಾಂತಿ", "வாந்தி", "ഛർദ്ദി"),
    "diarrhea": ("diarrhea", "loose motion", "loose stool", "విరేచనాలు", "दस्त", "ಭೇದಿ", "வயிற்றுப்போக்கு", "വയറിളക്കം"),
    "nausea": ("nausea", "వికారం", "जी मिचलाना", "ವಾಕರಿಕೆ", "குமட்டல்", "ഓക്കാനം"),
    "dizziness": ("dizziness", "dizzy", "lightheaded", "తలతిరగ", "चक्कर", "ತಲೆಸುತ್ತು", "தலைசுற்றல்", "തലകറക്കം"),
    "ear_pain": ("ear pain", "earache", "చెవి నొప్పి", "कान दर्द", "ಕಿವಿ ನೋವು", "காது வலி", "ചെവിവേദന"),
    "stiff_neck": ("stiff neck", "neck stiffness", "మెడ పట్టే", "गर्दन में अकड़न", "ಕುತ್ತಿಗೆ ಬಿಗಿತ", "கழுத்து இறுக்கம்", "കഴുത്ത് പിടുത്തം"),
    "fatigue": ("fatigue", "tired", "weakness", "అలసట", "थकान", "ಆಯಾಸ", "சோர்வு", "ക്ഷീണം"),
    "stomach_pain": ("stomach pain", "stomach upset", "abdominal pain", "belly pain", "acidity", "indigestion", "కడుపు నొప్పి", "కడుపు", "అసిడిటీ", "पेट दर्द", "एसिडिटी", "ಹೊಟ್ಟೆ ನೋವು", "வயிற்று வலி", "വയറുവേദന"),
}

# Map symptom keys back to curated guidance topics
SYMPTOM_TO_TOPIC: Dict[str, str] = {
    "fever": "fever",
    "headache": "headache",
    "cough": "cold_cough",
    "sore_throat": "cold_cough",
    "runny_nose": "cold_cough",
    "stomach_pain": "stomach",
    "nausea": "stomach",
    "vomiting": "stomach",
    "diarrhea": "stomach",
    "fatigue": "sleep",
}

CLAUSE_SPLIT_RE = re.compile(
    r"(?:,|;|\.|\n|।|\bbut\b|\bhowever\b|\bwhile\b|\byet\b|\band\b|"
    r"కానీ|మరియు|लेकिन|और|ಆದರೆ|ಮತ್ತು|ஆனால்|மற்றும்|പക്ഷേ|ഒപ്പം)",
    re.IGNORECASE,
)

# Negated improvement/resolution phrases MUST resolve to "ongoing", NOT "improved"/"resolved"
NEGATED_CHANGE_CUES: Tuple[str, ...] = (
    "not reduced", "hasn't reduced", "has not reduced", "didn't reduce",
    "not improved", "hasn't improved", "has not improved", "no improvement",
    "not better", "not gone", "hasn't gone", "didn't go away", "won't go away",
    "తగ్గలేదు", "పోలేదు", "कम नहीं हुआ", "ठीक नहीं हुआ", "ಕಡಿಮೆಯಾಗಿಲ್ಲ", "குறையவில்லை", "കുറഞ്ഞിട്ടില്ല",
)

STATUS_CUES: List[Tuple[str, Tuple[str, ...]]] = [
    (
        "returned",
        (
            "returned", "came back", "come back", "back again", "started again", "recurred", "recurring", "flared up",
            "మళ్ళీ వచ్చి", "మళ్లీ వచ్చి", "తిరిగి వచ్చి",
            "फिर आ ग", "वापस आ ग", "दोबारा आ ग", "लौट आय",
            "ಮತ್ತೆ ಬಂದಿ", "ತಿರುಗಿ ಬಂದಿ",
            "மீண்டும் வந்த", "திரும்ப வந்த",
            "വീണ്ടും വന്നു", "തിരികെ വന്നു",
        ),
    ),
    (
        "resolved",
        (
            "completely resolved", "fully resolved", "resolved", "completely gone", "all gone",
            "has gone", "is gone", "went away", "no more", "no longer", "cleared up",
            "stopped", "subsided", "recovered", "disappeared", "completely better", "completely fine",
            "పూర్తిగా తగ్గి", "తగ్గిపోయింది", "ఇప్పుడు లేదు", "పోయింది",
            "पूरी तरह ठीक", "ठीक हो ग", "खत्म हो ग", "अब नहीं है", "चला गया", "उतर चुका",
            "ಸಂಪೂರ್ಣ ಗುಣ", "ಹೋಗಿದೆ", "ಇಲ್ಲವಾಗಿದೆ", "ಸಂಪೂರ್ಣ ಕಡಿಮೆ",
            "முற்றிலும் குண", "போய்விட்டது", "இப்போது இல்லை", "நின்றுவிட்டது",
            "പൂർണ്ണമായി മാറി", "മാറിപ്പോയി", "ഇല്ലാതായി", "ഇപ്പോൾ ഇല്ല",
        ),
    ),
    (
        "worsened",
        (
            "worsened", "worsening", "getting worse", "got worse", "is worse", "worse now",
            "stronger", "more severe", "increased", "spiked", "intensified", "heavier", "much worse",
            "పెరిగింది", "ఎక్కువైంది", "మరింత తీవ్ర", "పెరుగుతోంది",
            "बढ़ गय", "तेज हो ग", "बिगड़ गय", "बढ़ रहा", "बढ़ रही",
            "ಹೆಚ್ಚಾಗಿದೆ", "ಜಾಸ್ತಿಯಾಗಿದೆ", "ಹೆಚ್ಚಾಗುತ್ತ",
            "அதிகரித்த", "மோசமான", "கூடியது",
            "കൂടി", "വഷളായി", "തീവ്രമായി",
        ),
    ),
    (
        "improved",
        (
            "reduced", "has reduced", "now reduced", "lowered", "come down", "came down",
            "decreased", "improved", "improving", "better now", "feels better", "feeling better",
            "eased", "lessened", "dropped", "milder now", "subsiding", "slightly better",
            "తగ్గింది", "కొంచెం తగ్గింది", "మెరుగైంది", "తగ్గుతోంది",
            "कम हो ग", "उतर गय", "हल्का हुआ", "बेहतर", "आराम मिल",
            "ಕಡಿಮೆಯಾಗಿದೆ", "ಇಳಿದಿದೆ", "ಉತ್ತಮವಾಗಿದೆ",
            "குறைந்தது", "குறைந்துள்ள", "நன்றாகியுள்ள",
            "കുറഞ്ഞു", "മെച്ചപ്പെട്ടു", "ആശ്വാസമുണ്ട്",
        ),
    ),
    (
        "ongoing",
        (
            "still there", "still have", "still present", "still experiencing", "persists", "persistent",
            "continuing", "continues", "remains", "same as before", "unchanged", "still hurting",
            "still", "has not gone", "not going away",
            "ఇంకా ఉంది", "కొనసాగుతోంది", "ఉంది",
            "अभी भी है", "बना हुआ", "बनी हुई", "जारी है", "अभी है",
            "ಇನ್ನೂ ಇದೆ", "ಮುಂದುವರೆದಿದೆ",
            "இன்னும் உள்ள", "தொடர்கிறது", "இன்னும் இருக்கிற",
            "ഇപ്പോഴും ഉണ്ട്", "തുടരുന്നു",
        ),
    ),
]

SYMPTOM_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "fever": "fever", "headache": "headache", "cough": "cough",
        "sore_throat": "sore throat", "runny_nose": "cold / runny nose",
        "body_ache": "body ache", "chills": "chills", "rash": "rash",
        "vomiting": "vomiting", "diarrhea": "loose stools", "nausea": "nausea",
        "dizziness": "dizziness", "ear_pain": "ear pain", "stiff_neck": "stiff neck",
        "fatigue": "fatigue", "stomach_pain": "stomach discomfort",
    },
    "te": {
        "fever": "జ్వరం", "headache": "తలనొప్పి", "cough": "దగ్గు",
        "sore_throat": "గొంతు నొప్పి", "runny_nose": "జలుబు",
        "body_ache": "ఒంటి నొప్పులు", "chills": "చలి", "rash": "దద్దుర్లు",
        "vomiting": "వాంతులు", "diarrhea": "విరేచనాలు", "nausea": "వికారం",
        "dizziness": "తలతిరగడం", "ear_pain": "చెవి నొప్పి", "stiff_neck": "మెడ పట్టేయడం",
        "fatigue": "అలసట", "stomach_pain": "కడుపు అసౌకర్యం",
    },
    "hi": {
        "fever": "बुखार", "headache": "सिरदर्द", "cough": "खांसी",
        "sore_throat": "गले में खराश", "runny_nose": "सर्दी / जुकाम",
        "body_ache": "बदन दर्द", "chills": "ठंड लगना", "rash": "चकत्ते",
        "vomiting": "उल्टी", "diarrhea": "दस्त", "nausea": "जी मिचलाना",
        "dizziness": "चक्कर", "ear_pain": "कान दर्द", "stiff_neck": "गर्दन में अकड़न",
        "fatigue": "थकान", "stomach_pain": "पेट की परेशानी",
    },
    "kn": {
        "fever": "ಜ್ವರ", "headache": "ತಲೆನೋವು", "cough": "ಕೆಮ್ಮು",
        "sore_throat": "ಗಂಟಲು ನೋವು", "runny_nose": "ಶೀತ",
        "body_ache": "ಮೈಕೈ ನೋವು", "chills": "ಚಳಿ", "rash": "ದದ್ದು",
        "vomiting": "ವಾಂತಿ", "diarrhea": "ಭೇದಿ", "nausea": "ವಾಕರಿಕೆ",
        "dizziness": "ತಲೆಸುತ್ತು", "ear_pain": "ಕಿವಿ ನೋವು", "stiff_neck": "ಕುತ್ತಿಗೆ ಬಿಗಿತ",
        "fatigue": "ಆಯಾಸ", "stomach_pain": "ಹೊಟ್ಟೆ ಅಸೌಕರ್ಯ",
    },
    "ta": {
        "fever": "காய்ச்சல்", "headache": "தலைவலி", "cough": "இருமல்",
        "sore_throat": "தொண்டை வலி", "runny_nose": "சளி",
        "body_ache": "உடல் வலி", "chills": "குளிர்", "rash": "தடிப்பு",
        "vomiting": "வாந்தி", "diarrhea": "வயிற்றுப்போக்கு", "nausea": "குமட்டல்",
        "dizziness": "தலைசுற்றல்", "ear_pain": "காது வலி", "stiff_neck": "கழுத்து இறுக்கம்",
        "fatigue": "சோர்வு", "stomach_pain": "வயிற்று அசௌகரியம்",
    },
    "ml": {
        "fever": "പനി", "headache": "തലവേദന", "cough": "ചുമ",
        "sore_throat": "തൊണ്ടവേദന", "runny_nose": "ജലദോഷം",
        "body_ache": "ശരീരവേദന", "chills": "കുളിര്", "rash": "തിണർപ്പ്",
        "vomiting": "ഛർദ്ദി", "diarrhea": "വയറിളക്കം", "nausea": "ഓക്കാനം",
        "dizziness": "തലകറക്കം", "ear_pain": "ചെവിവേദന", "stiff_neck": "കഴുത്ത് പിടുത്തം",
        "fatigue": "ക്ഷീണം", "stomach_pain": "വയറുവേദന",
    },
}

STATUS_LABELS: Dict[str, Dict[str, str]] = {
    "en": {"active": "active", "ongoing": "continuing / still present", "improved": "reduced / improved", "resolved": "resolved (reported by you)", "worsened": "worsened", "returned": "returned"},
    "te": {"active": "ఉంది", "ongoing": "ఇంకా కొనసాగుతోంది", "improved": "తగ్గింది / మెరుగైంది", "resolved": "పూర్తిగా తగ్గిపోయింది (మీరు తెలిపారు)", "worsened": "పెరిగింది", "returned": "మళ్ళీ వచ్చింది"},
    "hi": {"active": "मौजूद है", "ongoing": "अभी भी बना हुआ है", "improved": "कम हुआ / बेहतर", "resolved": "ठीक हो गया (आपके अनुसार)", "worsened": "बढ़ गया", "returned": "फिर से आ गया"},
    "kn": {"active": "ಇದೆ", "ongoing": "ಇನ್ನೂ ಮುಂದುವರಿದಿದೆ", "improved": "ಕಡಿಮೆಯಾಗಿದೆ", "resolved": "ಸಂಪೂರ್ಣ ಗುಣವಾಗಿದೆ (ನೀವು ತಿಳಿಸಿದಂತೆ)", "worsened": "ಹೆಚ್ಚಾಗಿದೆ", "returned": "ಮತ್ತೆ ಬಂದಿದೆ"},
    "ta": {"active": "உள்ளது", "ongoing": "தொடர்ந்து உள்ளது", "improved": "குறைந்துள்ளது", "resolved": "சரியாகிவிட்டது (நீங்கள் கூறியபடி)", "worsened": "அதிகரித்துள்ளது", "returned": "மீண்டும் வந்துள்ளது"},
    "ml": {"active": "ഉണ്ട്", "ongoing": "തുടരുന്നു", "improved": "കുറഞ്ഞു", "resolved": "മാറി (നിങ്ങൾ പറഞ്ഞത് പ്രകാരം)", "worsened": "കൂടി", "returned": "വീണ്ടും വന്നു"},
}

AGE_GROUP_LABELS_EN: Dict[str, str] = {
    "infant_under_3m": "infant under 3 months",
    "infant": "infant (3–11 months)",
    "child": "child",
    "pregnant": "pregnant",
    "older_adult": "older adult (65+)",
    "adult": "adult",
}


# ---------------- Extraction Functions ----------------

def extract_temperature(text: str) -> Optional[Tuple[float, str]]:
    """Parse a plausible body temperature and return (celsius, display_str)."""
    lower = text.lower()
    has_temp_hint = any(
        hint in lower
        for hint in ("temp", "fever", "°", "fahrenheit", "celsius", "జ్వరం", "बुखार", "ಜ್ವರ", "காய்ச்சல்", "പനി")
    )
    for match in TEMP_PATTERN.finditer(text):
        val_str, unit = match.group(1), (match.group(2) or "").lower()
        try:
            val = float(val_str)
        except ValueError:
            continue

        if unit in ("f", "fahrenheit"):
            if 95.0 <= val <= 110.0:
                c = round((val - 32.0) * 5.0 / 9.0, 1)
                return c, f"{c:.1f}°C ({val:.1f}°F)"
        elif unit in ("c", "celsius"):
            if 34.0 <= val <= 43.0:
                f = round(val * 9.0 / 5.0 + 32.0, 1)
                return round(val, 1), f"{val:.1f}°C ({f:.1f}°F)"
        elif has_temp_hint:
            if 95.0 <= val <= 108.0:
                c = round((val - 32.0) * 5.0 / 9.0, 1)
                return c, f"{c:.1f}°C ({val:.1f}°F)"
            if 35.0 <= val <= 42.5:
                f = round(val * 9.0 / 5.0 + 32.0, 1)
                return round(val, 1), f"{val:.1f}°C ({f:.1f}°F)"
    return None


def extract_age_group(text: str) -> Optional[str]:
    lower = text.lower()
    if any(k in lower for k in ("pregnant", "pregnancy", "గర్భిణీ", "गर्भवती", "ಗರ್ಭಿಣಿ", "கர்ப்பிணி", "ഗർഭിണി")):
        return "pregnant"
    if re.search(r"\b(newborn|neonate|[0-2]\s*(?:month|mo)s?\s*old|under\s*3\s*months?|less\s*than\s*3\s*months?)\b", lower):
        return "infant_under_3m"
    if re.search(r"\b([3-9]|1[0-1])\s*(?:month|mo)s?\s*old\b|\b(infant|baby)\b", lower) or any(
        k in lower for k in ("శిశువు", "నెలల బాబు", "नवजात", "शिशु", "ಶಿಶು", "கைக்குழந்தை", "കുഞ്ഞ്")
    ):
        return "infant"
    age_match = re.search(r"\b(?:i am|i'm|age|aged)?\s*(\d{1,3})\s*(?:years?\s*old|yrs?\s*old|yo)\b", lower)
    if age_match:
        years = int(age_match.group(1))
        if 0 <= years <= 17:
            return "child"
        if 65 <= years <= 120:
            return "older_adult"
        if 18 <= years <= 64:
            return "adult"
    if any(k in lower for k in ("older adult", "elderly", "senior citizen", "వృద్ధులు", "बुज़ुर्ग", "बुजुर्ग", "ಹಿರಿಯ", "முதியவர்", "മുതിർന്നവർ")):
        return "older_adult"
    if any(k in lower for k in ("child", "kid", "toddler", "boy", "girl", "పిల్లలు", "బాలుడు", "बच्चा", "बच्चे", "ಮಗು", "குழந்தை", "കുട്ടി")):
        return "child"
    if any(k in lower for k in ("adult", "పెద్దవారు", "वयस्क", "ವಯಸ್ಕ", "பெரியவர்", "മുതിർന്ന")):
        return "adult"
    return None


def extract_duration(text: str) -> Optional[Tuple[float, str]]:
    lower = text.lower()
    for pattern, multiplier, unit in DURATION_PATTERNS:
        m = pattern.search(text)
        if m:
            num = float(m.group(1))
            if num <= 0 or num > 365:
                continue
            days = round(num * multiplier, 2)
            label_num = int(num) if num.is_integer() else num
            plural = "" if label_num == 1 else "s"
            return days, f"{label_num} {unit}{plural}"
    if any(k in lower for k in ("since yesterday", "from yesterday", "yesterday", "నిన్నటి నుండి", "నిన్న", "कल से", "ನಿನ್ನೆಯಿಂದ", "நேற்றிலிருந்து", "ഇന്നലെ മുതൽ")):
        return 1.0, "1 day"
    if any(k in lower for k in ("since today", "since morning", "today", "just started", "ఈరోజు", "ఉదయం నుండి", "आज से", "आज", "ಇಂದಿನಿಂದ", "இன்று", "ഇന്ന്")):
        return 0.5, "less than 1 day"
    return None


def extract_severity(text: str) -> Optional[str]:
    lower = text.lower()
    if any(k in lower for k in ("severe", "very bad", "unbearable", "intense", "extreme", "worst", "తీవ్ర", "చాలా ఎక్కువ", "गंभीर", "बहुत तेज", "असहनीय", "ತೀವ್ರ", "கடுமையான", "കടുത്ത")):
        return "severe"
    if any(k in lower for k in ("moderate", "medium", "manageable", "somewhat bad", "మధ్యస్థ", "मध्यम", "ಮಧ್ಯಮ", "மிதமான", "മിതമായ")):
        return "moderate"
    if any(k in lower for k in ("mild", "slight", "little", "low-grade", "light", "స్వల్ప", "కొంచెం", "हल्का", "हल्की", "ಸೌಮ್ಯ", "லேசான", "ചെറിയ")):
        return "mild"
    scale = re.search(r"\b(\d{1,2})\s*(?:/|out of)\s*10\b", lower)
    if scale:
        score = int(scale.group(1))
        if 1 <= score <= 3:
            return "mild"
        if 4 <= score <= 6:
            return "moderate"
        if 7 <= score <= 10:
            return "severe"
    return None


def extract_trend(text: str) -> Optional[str]:
    lower = text.lower()
    if any(k in lower for k in ("getting worse", "worsening", "worse", "increasing", "పెరుగు", "बढ़ रह", "ಹೆಚ್ಚಾಗುತ್ತ", "அதிகரிக்க", "കൂടുക")):
        return "worsening"
    if any(k in lower for k in ("getting better", "improving", "better now", "reducing", "reduced", "తగ్గు", "తగ్గింది", "आराम मिल", "कम हो ग", "ಕಡಿಮೆಯಾಗುತ್ತ", "குறைகிற", "കുറയുക")):
        return "improving"
    if any(k in lower for k in ("still there", "same", "unchanged", "no change", "అలాగే", "वैसे ही", "ಹಾಗೆಯೇ", "அப்படியே", "അതുപോലെ")):
        return "same"
    return None


def _detect_clause_status(clause: str) -> Optional[str]:
    lower = clause.strip().lower()
    if not lower:
        return None
    if any(neg in lower for neg in NEGATED_CHANGE_CUES):
        return "ongoing"
    for status, cues in STATUS_CUES:
        if any(cue.lower() in lower for cue in cues):
            return status
    return None


def _detect_clause_symptoms(clause: str) -> List[str]:
    lower = clause.strip().lower()
    found: List[str] = []
    for sym, keywords in SYMPTOM_KEYWORDS.items():
        if any(kw.lower() in lower for kw in keywords):
            found.append(sym)
    return found


def extract_symptom_updates(text: str) -> List[Dict[str, Optional[str]]]:
    """Parse clause-level symptom status changes from a user message.

    Example: 'My fever has now reduced, but my headache is still there.'
    -> [{'symptom': 'fever', 'status': 'improved'},
        {'symptom': 'headache', 'status': 'ongoing'}]
    """
    updates: List[Dict[str, Optional[str]]] = []
    seen_in_msg: Dict[str, int] = {}

    for clause in CLAUSE_SPLIT_RE.split(text):
        cleaned = clause.strip()
        if not cleaned:
            continue
        symptoms = _detect_clause_symptoms(cleaned)
        if not symptoms:
            continue
        status = _detect_clause_status(cleaned)
        for sym in symptoms:
            if sym in seen_in_msg:
                # Keep more specific status if found later in same message
                if status is not None:
                    updates[seen_in_msg[sym]]["status"] = status
            else:
                seen_in_msg[sym] = len(updates)
                updates.append({"symptom": sym, "status": status})

    return updates


def extract_slots(text: str) -> Dict[str, Any]:
    """Extract structured facts and clause-level symptom updates from one message."""
    age_group = extract_age_group(text)
    duration = extract_duration(text)
    temp = extract_temperature(text)
    severity = extract_severity(text)
    trend = extract_trend(text)
    symptom_updates = extract_symptom_updates(text)

    # Non-topic associated symptoms mentioned (keeps backward compatibility)
    assoc = [u["symptom"] for u in symptom_updates if u["symptom"] != "fever"]

    return {
        "age_group": age_group,
        "duration_days": duration[0] if duration else None,
        "duration_label": duration[1] if duration else None,
        "temperature_c": temp[0] if temp else None,
        "temperature_display": temp[1] if temp else None,
        "severity": severity,
        "trend": trend,
        "symptom_updates": symptom_updates,
        "associated_symptoms": assoc,
    }


def merge_session_state(
    existing: Dict[str, Any],
    new_slots: Dict[str, Any],
    turn_number: int,
    new_topics: List[str],
    user_text: str = "",
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Update per-symptom state, historical vs. current temp, and scalar slots.

    Returns (updated_slots, turn_changes) where turn_changes lists every
    symptom introduced or status-updated in this turn.
    """
    symptoms_state: Dict[str, Dict[str, Any]] = {
        k: dict(v) for k, v in (existing.get("symptoms_state") or {}).items()
    }
    temp_history: List[Dict[str, Any]] = [
        dict(entry) for entry in (existing.get("temperature_history") or [])
    ]

    merged: Dict[str, Any] = {
        "topic": existing.get("topic"),
        "active_topics": list(existing.get("active_topics") or []),
        "symptoms_state": symptoms_state,
        "age_group": existing.get("age_group"),
        "duration_days": existing.get("duration_days"),
        "duration_label": existing.get("duration_label"),
        "current_temperature_c": existing.get("current_temperature_c"),
        "current_temperature_display": existing.get("current_temperature_display"),
        "temperature_history": temp_history,
        "severity": existing.get("severity"),
        "trend": existing.get("trend"),
        "associated_symptoms": list(existing.get("associated_symptoms") or []),
    }

    turn_changes: List[Dict[str, Any]] = []
    fever_status_changed_without_temp = False

    # 1. Apply clause-level symptom status updates independently per symptom
    for upd in new_slots.get("symptom_updates") or []:
        sym = upd["symptom"]
        explicit_status = upd["status"]
        if not sym:
            continue

        if sym not in symptoms_state:
            initial_status = explicit_status or "active"
            symptoms_state[sym] = {
                "status": initial_status,
                "previous_status": None,
                "updated_turn": turn_number,
            }
            turn_changes.append({
                "symptom": sym,
                "status": initial_status,
                "previous_status": None,
                "is_new": True,
                "has_explicit_change": explicit_status is not None or turn_number > 1,
            })
        else:
            prev_status = symptoms_state[sym]["status"]
            if explicit_status is not None:
                symptoms_state[sym]["previous_status"] = prev_status
                symptoms_state[sym]["status"] = explicit_status
                symptoms_state[sym]["updated_turn"] = turn_number
                turn_changes.append({
                    "symptom": sym,
                    "status": explicit_status,
                    "previous_status": prev_status,
                    "is_new": False,
                    "has_explicit_change": True,
                })
                if sym == "fever" and explicit_status in ("improved", "resolved", "returned", "worsened"):
                    fever_status_changed_without_temp = True

    # 2. Historical vs. Current temperature handling
    new_temp_c = new_slots.get("temperature_c")
    new_temp_disp = new_slots.get("temperature_display")
    if new_temp_c is not None and new_temp_disp:
        # Preserve prior current reading in history before updating
        if merged["current_temperature_c"] is not None:
            if not temp_history or temp_history[-1]["display"] != merged["current_temperature_display"]:
                temp_history.append({
                    "celsius": merged["current_temperature_c"],
                    "display": merged["current_temperature_display"],
                    "turn": turn_number - 1,
                    "kind": "historical",
                })
        # Record new reading as current
        merged["current_temperature_c"] = new_temp_c
        merged["current_temperature_display"] = new_temp_disp
        temp_history.append({
            "celsius": new_temp_c,
            "display": new_temp_disp,
            "turn": turn_number,
            "kind": "current",
        })
        if len(temp_history) > MAX_TEMP_HISTORY:
            temp_history[:] = temp_history[-MAX_TEMP_HISTORY:]
    elif fever_status_changed_without_temp and merged["current_temperature_c"] is not None:
        # CRITICAL: old reading is no longer current once fever status changes without a new measurement!
        for entry in temp_history:
            entry["kind"] = "historical"
        if not temp_history or temp_history[-1]["display"] != merged["current_temperature_display"]:
            temp_history.append({
                "celsius": merged["current_temperature_c"],
                "display": merged["current_temperature_display"],
                "turn": max(1, turn_number - 1),
                "kind": "historical",
            })
        merged["current_temperature_c"] = None
        merged["current_temperature_display"] = None

    # 3. Keep active_topics and primary topic aligned with UNRESOLVED symptoms
    active_topics: List[str] = []
    for sym, info in symptoms_state.items():
        if info["status"] != "resolved":
            topic_name = SYMPTOM_TO_TOPIC.get(sym)
            if topic_name and topic_name not in active_topics:
                active_topics.append(topic_name)
    for t_name in new_topics:
        if t_name != "general" and t_name not in active_topics:
            # Do not re-add fever if explicitly marked resolved this turn
            if t_name == "fever" and symptoms_state.get("fever", {}).get("status") == "resolved":
                continue
            active_topics.append(t_name)

    merged["active_topics"] = active_topics
    if active_topics:
        # Prioritize ongoing/worsened/returned symptoms over improved ones
        prioritized = [
            SYMPTOM_TO_TOPIC[s]
            for s, info in symptoms_state.items()
            if info["status"] in ("worsened", "returned", "ongoing", "active") and s in SYMPTOM_TO_TOPIC
        ]
        if prioritized:
            merged["topic"] = prioritized[0]
        else:
            merged["topic"] = active_topics[0]
    elif not merged["topic"]:
        merged["topic"] = "general"

    # 4. Preserve previously provided age/severity/duration unless user corrects them
    for key in ("age_group", "duration_days", "duration_label", "severity"):
        if new_slots.get(key) is not None:
            merged[key] = new_slots[key]

    # Update trend only when no contradictory multi-symptom split is active
    if new_slots.get("trend") is not None:
        statuses_this_turn = {c["status"] for c in turn_changes}
        if not ("improved" in statuses_this_turn and ("ongoing" in statuses_this_turn or "worsened" in statuses_this_turn)):
            merged["trend"] = new_slots["trend"]
        else:
            merged["trend"] = "mixed"

    # 5. Keep associated symptoms list reflecting non-fever non-resolved symptoms
    merged["associated_symptoms"] = [
        sym for sym, info in symptoms_state.items()
        if sym != "fever" and info["status"] != "resolved"
    ]

    return merged, turn_changes


# ---------------- Reset & Recall Detection ----------------

_RESET_PATTERNS: Tuple[str, ...] = (
    "start a new conversation",
    "new conversation",
    "reset conversation",
    "restart conversation",
    "start over",
    "clear conversation",
    "clear chat",
    "reset chat",
    "forget everything",
    "fresh start",
    "కొత్త సంభాషణ",
    "మళ్లీ ప్రారంభించండి",
    "नई बातचीत",
    "नया सत्र",
    "फिर से शुरू",
    "ಹೊಸ ಸಂಭಾಷಣೆ",
    "ಮತ್ತೆ ಪ್ರಾರಂಭಿಸಿ",
    "புதிய உரையாடல்",
    "மீண்டும் தொடங்கு",
    "പുതിയ സംഭാഷണം",
    "വീണ്ടും തുടങ്ങുക",
)

_RESET_MESSAGES: Dict[str, Tuple[str, str]] = {
    "en": ("Started a fresh conversation. All previous symptom details from this session have been cleared.", "What symptom or health question would you like to share?"),
    "te": ("కొత్త సంభాషణ ప్రారంభించబడింది. మునుపటి వివరాలు అన్నీ తొలగించబడ్డాయి.", "మీరు ఏ లక్షణం లేదా ఆరోగ్య ప్రశ్న గురించి మాట్లాడాలనుకుంటున్నారు?"),
    "hi": ("नई बातचीत शुरू हो गई है। पिछले सभी विवरण हटा दिए गए हैं।", "आप किस लक्षण या स्वास्थ्य प्रश्न के बारे में जानकारी चाहते हैं?"),
    "kn": ("ಹೊಸ ಸಂಭಾಷಣೆ ಪ್ರಾರಂಭವಾಗಿದೆ. ಹಿಂದಿನ ಎಲ್ಲಾ ವಿವರಗಳನ್ನು ಅಳಿಸಲಾಗಿದೆ.", "ನೀವು ಯಾವ ಲಕ್ಷಣ ಅಥವಾ ಆರೋಗ್ಯ ಪ್ರಶ್ನೆಯನ್ನು ಹಂಚಿಕೊಳ್ಳಲು ಬಯಸುತ್ತೀರಿ?"),
    "ta": ("புதிய உரையாடல் தொடங்கப்பட்டது. முந்தைய விவரங்கள் அனைத்தும் அழிக்கப்பட்டன.", "எந்த அறிகுறி அல்லது ஆரோக்கியக் கேள்வியைப் பகிர விரும்புகிறீர்கள்?"),
    "ml": ("പുതിയ സംഭാഷണം ആരംഭിച്ചു. മുൻപത്തെ എല്ലാ വിവരങ്ങളും മായ്ച്ചു.", "ഏത് ലക്ഷണം അല്ലെങ്കിൽ ആരോഗ്യ ചോദ്യമാണ് പങ്കുവെക്കേണ്ടത്?"),
}


def is_reset_request(user_text: str) -> bool:
    """Return True if the user asks to start a fresh conversation."""
    normalized = user_text.strip().lower()
    return any(p.lower() in normalized for p in _RESET_PATTERNS)


def build_reset_response(language: str = "en") -> Dict[str, Any]:
    lang = normalize_language(language)
    intro, q = _RESET_MESSAGES[lang]
    return {
        "intro": intro,
        "sections": [],
        "follow_up_questions": [q],
        "reply": f"{intro}\n\n- {q}",
    }


_RECALL_PATTERNS: Tuple[str, ...] = (
    "what did i say", "what did i tell", "what have i told", "what have i shared",
    "what did i mention", "what symptoms did i", "what symptoms have i",
    "summarize what i", "summarise what i", "summary of what i", "summary of my symptoms",
    "repeat what i", "repeat my symptoms", "remember what i", "do you remember",
    "what do you remember", "what details did i", "what i said before", "previously said", "recap",
    "నేను ఏమి చెప్పాను", "నేను ఏం చెప్పాను", "నా లక్షణాలు ఏమిటి", "నేను చెప్పినవి", "సారాంశం", "గుర్తుందా",
    "मैंने क्या कहा", "मैंने क्या बताया", "मैंने कौन से लक्षण", "सारांश", "क्या याद है",
    "ನಾನು ಏನು ಹೇಳಿದೆ", "ನಾನು ಏನು ತಿಳಿಸಿದೆ", "ನನ್ನ ಲಕ್ಷಣಗಳು", "ಸಾರಾಂಶ",
    "நான் என்ன சொன்னேன்", "நான் என்ன கூறினேன்", "என் அறிகுறிகள்", "சுருக்கம்",
    "ഞാൻ എന്താണ് പറഞ്ഞത്", "ഞാൻ എന്ത് പറഞ്ഞു", "എന്റെ ലക്ഷണങ്ങൾ", "ചുരുക്കം",
)

_RECALL_FLEX_REGEX = re.compile(
    r"\bwhat\s+(?:did|have)\s+i\s+(?:\w+\s+){0,2}"
    r"(?:say|said|tell|told|mention|mentioned|share|shared|report|reported)\b",
    re.IGNORECASE,
)


def is_recall_request(user_text: str) -> bool:
    normalized = user_text.strip().lower()
    if _RECALL_FLEX_REGEX.search(normalized):
        return True
    return any(p.lower() in normalized for p in _RECALL_PATTERNS)


# ---------------- Localized Context Escalation ----------------

_ESCALATION_TEXT: Dict[str, Dict[str, str]] = {
    "infant_under_3m_fever": {
        "en": "URGENT CARE ADVISED: A fever (38.0°C / 100.4°F or higher) or active fever in an infant under 3 months old requires immediate medical evaluation—do not wait at home. Contact a pediatrician or emergency department right away (108 / 112 in India).",
        "te": "అత్యవసర వైద్య సహాయం అవసరం: 3 నెలల లోపు శిశువుకు జ్వరం (38.0°C / 100.4°F లేదా ఎక్కువ) ఉంటే వెంటనే డాక్టర్ లేదా అత్యవసర విభాగానికి తీసుకెళ్లండి (108 / 112).",
        "hi": "तुरंत चिकित्सा सहायता आवश्यक: 3 महीने से कम शिशु में बुखार (38.0°C / 100.4°F या अधिक) हो तो तुरंत डॉक्टर या आपातकालीन विभाग जाएं (108 / 112)।",
        "kn": "ತುರ್ತು ವೈದ್ಯಕೀಯ ಮೌಲ್ಯಮಾಪನ ಅಗತ್ಯ: 3 ತಿಂಗಳಿಗಿಂತ ಕಡಿಮೆ ಶಿಶುವಿನಲ್ಲಿ ಜ್ವರ (38.0°C / 100.4°F ಅಥವಾ ಹೆಚ್ಚು) ಇದ್ದರೆ ತಕ್ಷಣ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ (108 / 112).",
        "ta": "அவசர மருத்துவ ஆலோசனை தேவை: 3 மாதங்களுக்குட்பட்ட குழந்தைக்கு காய்ச்சல் (38.0°C / 100.4°F அல்லது மேல்) இருந்தால் உடனடியாக மருத்துவரை அணுகவும் (108 / 112).",
        "ml": "അടിയന്തര വൈദ്യപരിശോധന ആവശ്യമാണ്: 3 മാസത്തിൽ താഴെയുള്ള കുഞ്ഞിന് പനി (38.0°C / 100.4°F അല്ലെങ്കിൽ കൂടുതൽ) ഉണ്ടെങ്കിൽ ഉടൻ ഡോക്ടറെ കാണുക (108 / 112).",
    },
    "very_high_temp": {
        "en": "URGENT CARE ADVISED: A measured temperature of 40.0°C (104.0°F) or higher is a serious warning sign. Please seek urgent medical evaluation immediately or call emergency services (108 / 112 in India).",
        "te": "అత్యవసర వైద్య సహాయం అవసరం: 40.0°C (104.0°F) లేదా ఎక్కువ ఉష్ణోగ్రత తీవ్రమైన హెచ్చరిక సంకేతం. వెంటనే 108 / 112 కు కాల్ చేయండి.",
        "hi": "तुरंत चिकित्सा सहायता आवश्यक: 40.0°C (104.0°F) या अधिक तापमान गंभीर चेतावनी संकेत है। तुरंत 108 / 112 सहायता लें।",
        "kn": "ತುರ್ತು ವೈದ್ಯಕೀಯ ಸಹಾಯ ಅಗತ್ಯ: 40.0°C (104.0°F) ಅಥವಾ ಹೆಚ್ಚು ಉಷ್ಣಾಂಶ ಗಂಭೀರ ಎಚ್ಚರಿಕೆ. ತಕ್ಷಣ 108 / 112 ಸಂಪರ್ಕಿಸಿ.",
        "ta": "அவசர மருத்துவ உதவி தேவை: 40.0°C (104.0°F) அல்லது மேல் வெப்பநிலை தீவிர எச்சரிக்கை. உடனே 108 / 112 அழைக்கவும்.",
        "ml": "അടിയന്തര വൈദ്യസഹായം ആവശ്യമാണ്: 40.0°C (104.0°F) അല്ലെങ്കിൽ കൂടുതൽ താപനില ഗുരുതര മുന്നറിയിപ്പാണ്. ഉടൻ 108 / 112 വിളിക്കുക.",
    },
    "stiff_neck_red_flag": {
        "en": "URGENT CARE ADVISED: A stiff neck together with fever or headache can be a warning sign of a serious infection requiring urgent evaluation. Please go to the nearest emergency department or call 108 / 112 immediately.",
        "te": "అత్యవసర వైద్య సహాయం అవసరం: జ్వరం లేదా తలనొప్పితో పాటు మెడ పట్టేయడం తీవ్రమైన హెచ్చరిక సంకేతం కావచ్చు. వెంటనే 108 / 112 కు కాల్ చేయండి.",
        "hi": "तुरंत चिकित्सा सहायता आवश्यक: बुखार या सिरदर्द के साथ गर्दन में अकड़न गंभीर चेतावनी संकेत हो सकती है। तुरंत 108 / 112 पर कॉल करें।",
        "kn": "ತುರ್ತು ವೈದ್ಯಕೀಯ ಸಹಾಯ ಅಗತ್ಯ: ಜ್ವರ ಅಥವಾ ತಲೆನೋವಿನೊಂದಿಗೆ ಕುತ್ತಿಗೆ ಬಿಗಿತ ಗಂಭೀರ ಎಚ್ಚರಿಕೆ ಸಂಕೇತ. ತಕ್ಷಣ 108 / 112 ಸಂಪರ್ಕಿಸಿ.",
        "ta": "அவசர மருத்துவ உதவி தேவை: காய்ச்சல் அல்லது தலைவலியுடன் கழுத்து இறுக்கம் தீவிர எச்சரிக்கை. உடனே 108 / 112 அழைக்கவும்.",
        "ml": "അടിയന്തര വൈദ്യസഹായം ആവശ്യമാണ്: പനിയോ തലവേദനയോടൊപ്പമുള്ള കഴുത്ത് പിടുത്തം ഗുരുതര മുന്നറിയിപ്പാണ്. ഉടൻ 108 / 112 വിളിക്കുക.",
    },
    "high_temp_prompt": {
        "en": "Prompt medical evaluation recommended: Your current measured temperature is elevated ({temp}). For adults, fever at or above 39.4°C (103.0°F)—and for older infants, 39.0°C (102.2°F)—should be checked promptly by a doctor.",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: ప్రస్తుత ఉష్ణోగ్రత ({temp}) ఎక్కువగా ఉంది. పెద్దవారిలో ≥ 39.4°C (103.0°F) ఉంటే డాక్టర్‌ను కలవండి.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: वर्तमान तापमान ({temp}) अधिक है। वयस्कों में ≥ 39.4°C (103.0°F) होने पर जल्द डॉक्टर से मिलें।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ಪ್ರಸ್ತುತ ಉಷ್ಣಾಂಶ ({temp}) ಹೆಚ್ಚಾಗಿದೆ. ವಯಸ್ಕರಲ್ಲಿ ≥ 39.4°C (103.0°F) ಇದ್ದರೆ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: தற்போதைய வெப்பநிலை ({temp}) அதிகமாக உள்ளது. பெரியவர்களில் ≥ 39.4°C (103.0°F) இருந்தால் மருத்துவரை அணுகவும்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: ഇപ്പോഴത്തെ താപനില ({temp}) കൂടുതലാണ്. മുതിർന്നവരിൽ ≥ 39.4°C (103.0°F) ആണെങ്കിൽ ഡോക്ടറെ കാണുക.",
    },
    "pregnant_fever": {
        "en": "Prompt medical evaluation recommended: Fever during pregnancy (38.0°C / 100.4°F or higher) should be evaluated promptly by a doctor or obstetric care provider.",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: గర్భధారణ సమయంలో జ్వరం (38.0°C / 100.4°F లేదా ఎక్కువ) ఉంటే త్వరగా వైద్యుడిని సంప్రదించండి.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: गर्भावस्था में बुखार (38.0°C / 100.4°F या अधिक) होने पर तुरंत डॉक्टर से परामर्श लें।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ಗರ್ಭಧಾರಣೆಯಲ್ಲಿ ಜ್ವರ (38.0°C / 100.4°F ಅಥವಾ ಹೆಚ್ಚು) ಇದ್ದರೆ ವೈದ್ಯರನ್ನು ಸಂಪರ್ಕಿಸಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: கர்ப்ப காலத்தில் காய்ச்சல் (38.0°C / 100.4°F அல்லது மேல்) இருந்தால் மருத்துவரை அணுகவும்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: ഗർഭകാലത്തെ പനി (38.0°C / 100.4°F അല്ലെങ്കിൽ കൂടുതൽ) ഉടൻ ഡോക്ടറെ കാണിക്കണം.",
    },
    "fever_returned_prompt": {
        "en": "Prompt medical evaluation recommended: When a fever returns after improving, a doctor should check for an ongoing or secondary infection.",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: తగ్గిన తర్వాత జ్వరం మళ్ళీ వస్తే డాక్టర్ పరీక్ష చేయించుకోవడం ముఖ్యం.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: कम होने के बाद बुखार वापस आए तो किसी डॉक्टर से जांच कराना जरूरी है।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ಕಡಿಮೆಯಾದ ನಂತರ ಜ್ವರ ಮತ್ತೆ ಬಂದರೆ ವೈದ್ಯರಿಂದ ಪರೀಕ್ಷಿಸಿಕೊಳ್ಳಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: குறைந்த பிறகு காய்ச்சல் மீண்டும் வந்தால் மருத்துவரை அணுகவும்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: കുറഞ്ഞ ശേഷം പനി വീണ്ടും വന്നാൽ ഡോക്ടറെ കാണിക്കുന്നത് പ്രധാനമാണ്.",
    },
    "worsening_headache_prompt": {
        "en": "Prompt medical evaluation recommended: A worsening headache—especially after or alongside fever—should be checked by a doctor. If it becomes sudden and severe, or comes with stiff neck, confusion, weakness, or vision changes, seek emergency care immediately (108 / 112).",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: తలనొప్పి పెరుగుతుంటే డాక్టర్‌ను సంప్రదించండి. మెడ పట్టేయడం, గందరగోళం, బలహీనత లేదా చూపులో మార్పులు ఉంటే వెంటనే 108 / 112 కాల్ చేయండి.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: बढ़ता हुआ सिरदर्द डॉक्टर को दिखाएं। गर्दन में अकड़न, भ्रम, कमजोरी या दृष्टि में बदलाव हो तो तुरंत 108 / 112 पर कॉल करें।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ತಲೆನೋವು ಹೆಚ್ಚಾಗುತ್ತಿದ್ದರೆ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ. ಕುತ್ತಿಗೆ ಬಿಗಿತ, ಗೊಂದಲ, ದೌರ್ಬಲ್ಯ ಅಥವಾ ದೃಷ್ಟಿ ಬದಲಾವಣೆಯಿದ್ದರೆ 108 / 112 ಸಂಪರ್ಕಿಸಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: தலைவலி அதிகரித்தால் மருத்துவரை அணுகவும். கழுத்து இறுக்கம், குழப்பம், பலவீனம் அல்லது பார்வை மாற்றம் இருந்தால் 108 / 112 அழைக்கவும்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: തലവേദന കൂടുകയാണെങ്കിൽ ഡോക്ടറെ കാണുക. കഴുത്ത് പിടുത്തം, ആശയക്കുഴപ്പം, ബലഹീനത, കാഴ്ച മാറ്റം എന്നിവയുണ്ടെങ്കിൽ 108 / 112 വിളിക്കുക.",
    },
    "duration_prompt": {
        "en": "Prompt medical evaluation recommended: Based on the duration you mentioned ({duration}), persistent symptoms should be assessed by a qualified healthcare professional.",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: మీరు తెలిపిన సమయం ({duration}) ప్రకారం కొనసాగుతున్న లక్షణాలను డాక్టర్‌తో పరీక్ష చేయించుకోండి.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: आपके बताए अनुसार लक्षण ({duration}) से बने हुए हैं, इसलिए योग्य डॉक्टर से जांच कराएं।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ನೀವು ತಿಳಿಸಿದ ಅವಧಿ ({duration}) ಪ್ರಕಾರ ಮುಂದುವರಿದ ಲಕ್ಷಣಗಳನ್ನು ವೈದ್ಯರಲ್ಲಿ ಪರೀಕ್ಷಿಸಿಕೊಳ್ಳಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: நீங்கள் குறிப்பிட்ட காலம் ({duration}) தொடரும் அறிகுறிகளை மருத்துவரிடம் காட்டுங்கள்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: നിങ്ങൾ പറഞ്ഞ കാലയളവ് ({duration}) പ്രകാരം തുടരുന്ന ലക്ഷണങ്ങൾ ഡോക്ടറെ കാണിക്കുക.",
    },
    "fever_rash_prompt": {
        "en": "Prompt medical evaluation recommended: A rash together with fever should be assessed by a doctor. If it spreads quickly or does not fade under a clear glass, seek emergency care immediately (108 / 112).",
        "te": "త్వరగా డాక్టర్ పరీక్ష సూచించబడుతోంది: జ్వరంతో పాటు దద్దుర్లు ఉంటే డాక్టర్‌ను సంప్రదించండి. వేగంగా వ్యాపిస్తే వెంటనే 108 / 112 తీసుకోండి.",
        "hi": "शीघ्र डॉक्टर से जांच की सलाह: बुखार के साथ चकत्ते हों तो डॉक्टर को दिखाएं। तेजी से फैलें तो तुरंत 108 / 112 सहायता लें।",
        "kn": "ಶೀಘ್ರ ವೈದ್ಯರ ಪರೀಕ್ಷೆ ಸೂಚಿಸಲಾಗುತ್ತದೆ: ಜ್ವರದೊಂದಿಗೆ ದದ್ದುಗಳಿದ್ದರೆ ವೈದ್ಯರನ್ನು ಭೇಟಿ ಮಾಡಿ. ವೇಗವಾಗಿ ಹರಡಿದರೆ 108 / 112 ಸಂಪರ್ಕಿಸಿ.",
        "ta": "விரைவான மருத்துவர் பரிசோதனை தேவை: காய்ச்சலுடன் தடிப்புகள் இருந்தால் மருத்துவரை அணுகவும். வேகமாகப் பரவினால் 108 / 112 அழைக்கவும்.",
        "ml": "വേഗത്തിലുള്ള വൈദ്യപരിശോധന നിർദ്ദേശിക്കുന്നു: പനിയോടൊപ്പം തിണർപ്പുണ്ടെങ്കിൽ ഡോക്ടറെ കാണുക. വേഗത്തിൽ പടർന്നാൽ 108 / 112 വിളിക്കുക.",
    },
}


def evaluate_context_escalation(
    slots: Dict[str, Any], language: str = "en"
) -> Optional[Dict[str, Any]]:
    """Check current symptom states and current (NOT stale) temperature thresholds."""
    lang = normalize_language(language)
    age = slots.get("age_group")
    current_temp_c = slots.get("current_temperature_c")
    current_temp_disp = slots.get("current_temperature_display") or ""
    duration_days = slots.get("duration_days")
    duration_label = slots.get("duration_label") or ""
    states = slots.get("symptoms_state") or {}
    fever_status = (states.get("fever") or {}).get("status")
    headache_status = (states.get("headache") or {}).get("status")
    stiff_neck_active = (states.get("stiff_neck") or {}).get("status") not in (None, "resolved")
    rash_active = (states.get("rash") or {}).get("status") not in (None, "resolved")
    fever_active = fever_status not in (None, "resolved", "improved") or (current_temp_c is not None and current_temp_c >= 38.0)

    # Urgent / Emergency escalations (highest priority)
    if age == "infant_under_3m" and (fever_active or (current_temp_c is not None and current_temp_c >= 38.0)):
        return {"level": "emergency", "urgent": True, "requires_professional_care": True, "message": _ESCALATION_TEXT["infant_under_3m_fever"][lang]}

    if current_temp_c is not None and current_temp_c >= 40.0:
        return {"level": "emergency", "urgent": True, "requires_professional_care": True, "message": _ESCALATION_TEXT["very_high_temp"][lang]}

    if stiff_neck_active and (fever_status not in (None, "resolved") or headache_status not in (None, "resolved")):
        return {"level": "emergency", "urgent": True, "requires_professional_care": True, "message": _ESCALATION_TEXT["stiff_neck_red_flag"][lang]}

    prompt_notes: List[str] = []

    if age == "pregnant" and fever_active:
        prompt_notes.append(_ESCALATION_TEXT["pregnant_fever"][lang])

    if current_temp_c is not None and ((age == "infant" and current_temp_c >= 39.0) or current_temp_c >= 39.4):
        prompt_notes.append(_ESCALATION_TEXT["high_temp_prompt"][lang].format(temp=current_temp_disp))

    if headache_status == "worsened":
        prompt_notes.append(_ESCALATION_TEXT["worsening_headache_prompt"][lang])

    if fever_status == "returned":
        prompt_notes.append(_ESCALATION_TEXT["fever_returned_prompt"][lang])

    if rash_active and fever_status not in (None, "resolved"):
        prompt_notes.append(_ESCALATION_TEXT["fever_rash_prompt"][lang])

    if duration_days is not None and not prompt_notes:
        if (fever_active and duration_days > 3.0) or (
            slots.get("topic") == "cold_cough" and duration_days >= 10.0
        ) or (slots.get("topic") == "stomach" and duration_days >= 3.0):
            prompt_notes.append(_ESCALATION_TEXT["duration_prompt"][lang].format(duration=duration_label))

    if prompt_notes:
        return {"level": "prompt_care", "urgent": False, "requires_professional_care": True, "message": " ".join(prompt_notes)}

    return None


# ---------------- Context-Aware Follow-Up Questions ----------------

_FOLLOW_UP_TEMPLATES: Dict[str, Dict[str, str]] = {
    "ask_age": {
        "en": "Which age group is this for (infant under 3 months, child, adult, older adult, or pregnant)?",
        "te": "ఇది ఏ వయస్సు వారికి సంబంధించినది (3 నెలల లోపు శిశువు, పిల్లలు, పెద్దవారు, వృద్ధులు లేదా గర్భిణీ)?",
        "hi": "यह किस आयु वर्ग के लिए है (3 महीने से कम शिशु, बच्चा, वयस्क, बुज़ुर्ग या गर्भवती)?",
        "kn": "ಇದು ಯಾವ ವಯೋಮಾನದವರಿಗೆ (3 ತಿಂಗಳ ಒಳಗಿನ ಶಿಶು, ಮಗು, ವಯಸ್ಕರು, ಹಿರಿಯರು ಅಥವಾ ಗರ್ಭಿಣಿ)?",
        "ta": "இது எந்த வயதினருக்கானது (3 மாதத்திற்குட்பட்ட குழந்தை, சிறுவர், பெரியவர், முதியவர் அல்லது கர்ப்பிணி)?",
        "ml": "ഇത് ഏത് പ്രായവിഭാഗത്തിനുള്ളതാണ് (3 മാസത്തിൽ താഴെയുള്ള കുഞ്ഞ്, കുട്ടി, മുതിർന്നവർ, വയോജനങ്ങൾ അല്ലെങ്കിൽ ഗർഭിണി)?",
    },
    "ask_temp": {
        "en": "Have you measured the current temperature with a thermometer (in °C or °F)?",
        "te": "ప్రస్తుత ఉష్ణోగ్రతను థర్మామీటర్‌తో (°C లేదా °F లో) చూసారా?",
        "hi": "क्या आपने थर्मामीटर से वर्तमान तापमान (°C या °F में) मापा है?",
        "kn": "ಪ್ರಸ್ತುತ ಉಷ್ಣಾಂಶವನ್ನು ಥರ್ಮಾಮೀಟರ್‌ನಿಂದ (°C ಅಥವಾ °F) ಅಳೆದಿದ್ದೀರಾ?",
        "ta": "தற்போதைய வெப்பநிலையை தெர்மாமீட்டரில் (°C அல்லது °F) அளந்தீர்களா?",
        "ml": "ഇപ്പോഴത്തെ താപനില തെർമോമീറ്ററിൽ (°C അല്ലെങ്കിൽ °F) അളന്നിട്ടുണ്ടോ?",
    },
    "ask_new_temp": {
        "en": "Have you re-checked your temperature since your fever changed?",
        "te": "జ్వరం మారిన తర్వాత ఉష్ణోగ్రతను మళ్లీ కొలిచారా?",
        "hi": "बुखार बदलने के बाद क्या आपने दोबारा तापमान मापा है?",
        "kn": "ಜ್ವರ ಬದಲಾದ ನಂತರ ಉಷ್ಣಾಂಶವನ್ನು ಮತ್ತೆ ಅಳೆದಿದ್ದೀರಾ?",
        "ta": "காய்ச்சல் மாறிய பிறகு வெப்பநிலையை மீண்டும் அளந்தீர்களா?",
        "ml": "പനി മാറിയ ശേഷം താപനില വീണ്ടും അളന്നിട്ടുണ്ടോ?",
    },
    "ask_severity": {
        "en": "How severe do the symptoms feel (mild, moderate, or severe — or a 1–10 scale)?",
        "te": "లక్షణాల తీవ్రత ఎంత ఉంది (స్వల్పం, మధ్యస్థం లేదా తీవ్రంగా — లేక 1–10 స్కేలులో)?",
        "hi": "लक्षण कितने गंभीर हैं (हल्के, मध्यम या तेज़ — या 1–10 के पैमाने पर)?",
        "kn": "ಲಕ್ಷಣಗಳ ತೀವ್ರತೆ ಎಷ್ಟಿದೆ (ಸೌಮ್ಯ, ಮಧ್ಯಮ ಅಥವಾ ತೀವ್ರ — 1–10 ರಲ್ಲಿ)?",
        "ta": "அறிகுறிகள் எவ்வளவு தீவிரமாக உள்ளன (லேசான, மிதமான அல்லது கடுமையான — 1–10 அளவில்)?",
        "ml": "ലക്ഷണങ്ങളുടെ തീവ്രത എത്രയുണ്ട് (ചെറുത്, മിതമായത് അല്ലെങ്കിൽ കടുത്തത് — 1–10 സ്കെയിലിൽ)?",
    },
    "ask_duration": {
        "en": "When did the symptoms start, and are they getting better, staying the same, or worsening?",
        "te": "లక్షణాలు ఎప్పుడు మొదలయ్యాయి, అవి తగ్గుతున్నాయా లేక పెరుగుతున్నాయా?",
        "hi": "लक्षण कब शुरू हुए, और क्या वे घट रहे हैं, वैसे ही हैं या बढ़ रहे हैं?",
        "kn": "ಲಕ್ಷಣಗಳು ಯಾವಾಗ ಪ್ರಾರಂಭವಾದವು, ಅವು ಕಡಿಮೆಯಾಗುತ್ತಿವೆಯೇ ಅಥವಾ ಹೆಚ್ಚುತ್ತಿವೆಯೇ?",
        "ta": "அறிகுறிகள் எப்போது தொடங்கின, குறைகின்றனவா அல்லது அதிகரிக்கின்றனவா?",
        "ml": "ലക്ഷണങ്ങൾ എപ്പോഴാണ് തുടങ്ങിയത്, അവ കുറയുകയാണോ കൂടുകയാണോ?",
    },
    "ask_symptoms": {
        "en": "Are there any other associated symptoms (such as cough, sore throat, rash, vomiting, or body aches)?",
        "te": "దగ్గు, గొంతు నొప్పి, దద్దుర్లు, వాంతులు లేదా ఒంటి నొప్పులు వంటి ఇతర లక్షణాలు ఉన్నాయా?",
        "hi": "क्या खांसी, गले में खराश, चकत्ते, उल्टी या बदन दर्द जैसे अन्य लक्षण भी हैं?",
        "kn": "ಕೆಮ್ಮು, ಗಂಟಲು ನೋವು, ದದ್ದು, ವಾಂತಿ ಅಥವಾ ಮೈಕೈ ನೋವಿನಂತಹ ಇತರ ಲಕ್ಷಣಗಳಿವೆಯೇ?",
        "ta": "இருமல், தொண்டை வலி, தடிப்பு, வாந்தி அல்லது உடல் வலி போன்ற பிற அறிகுறிகள் உள்ளனவா?",
        "ml": "ചുമ, തൊണ്ടവേദന, തിണർപ്പ്, ഛർദ്ദി അല്ലെങ്കിൽ ശരീരവേദന പോലുള്ള മറ്റ് ലക്ഷണങ്ങൾ ഉണ്ടോ?",
    },
    "ask_new_headache_details": {
        "en": "Is the headache improving, staying the same, or worsening compared to earlier?",
        "te": "తలనొప్పి ముందుకంటే తగ్గుతోందా, అలాగే ఉందా లేక పెరుగుతోందా?",
        "hi": "पहले की तुलना में क्या सिरदर्द कम हो रहा है, वैसा ही है या बढ़ रहा है?",
        "kn": "ಮೊದಲಿಗಿಂತ ತಲೆನೋವು ಕಡಿಮೆಯಾಗುತ್ತಿದೆಯೇ, ಹಾಗೆಯೇ ಇದೆಯೇ ಅಥವಾ ಹೆಚ್ಚಾಗುತ್ತಿದೆಯೇ?",
        "ta": "முன்பை விட தலைவலி குறைகிறதா, அப்படியே உள்ளதா அல்லது அதிகரிக்கிறதா?",
        "ml": "മുൻപത്തേക്കാൾ തലവേദന കുറയുന്നുണ്ടോ, അതുപോലെയാണോ അതോ കൂടുകയാണോ?",
    },
}


def build_context_follow_ups(
    slots: Dict[str, Any], language: str = "en", is_status_update: bool = False
) -> List[str]:
    """Generate targeted follow-up questions strictly for unanswered details."""
    lang = normalize_language(language)
    states = slots.get("symptoms_state") or {}
    active_syms = {s for s, info in states.items() if info["status"] != "resolved"}
    has_fever = "fever" in states and states["fever"]["status"] != "resolved"
    has_history_temp = bool(slots.get("temperature_history"))

    questions: List[str] = []

    if not slots.get("age_group"):
        questions.append(_FOLLOW_UP_TEMPLATES["ask_age"][lang])

    if slots.get("current_temperature_c") is None and has_fever:
        if has_history_temp and is_status_update:
            questions.append(_FOLLOW_UP_TEMPLATES["ask_new_temp"][lang])
        else:
            questions.append(_FOLLOW_UP_TEMPLATES["ask_temp"][lang])

    if not slots.get("severity"):
        questions.append(_FOLLOW_UP_TEMPLATES["ask_severity"][lang])

    if slots.get("duration_days") is None:
        questions.append(_FOLLOW_UP_TEMPLATES["ask_duration"][lang])

    if not [s for s in active_syms if s != "fever"]:
        questions.append(_FOLLOW_UP_TEMPLATES["ask_symptoms"][lang])

    # On a status update where core details were already supplied, ask only what's newly relevant
    if is_status_update and not questions:
        h_status = (states.get("headache") or {}).get("status")
        if h_status in ("ongoing", "active"):
            questions.append(_FOLLOW_UP_TEMPLATES["ask_new_headache_details"][lang])

    return questions[:4]


# ---------------- Context Summary & Recall ----------------

_RECALL_STRINGS: Dict[str, Dict[str, str]] = {
    "en": {
        "intro": "Here is an accurate summary of what you have shared so far in this conversation:",
        "empty_intro": "You have not shared any symptoms or health details yet in this session.",
        "empty_q": "What symptom or health question would you like to share?",
        "heading": "Summary of Details You Shared",
        "symptom_status": "Reported Symptoms & Current Status",
        "age": "Age / Risk Group",
        "temp_current": "Current Temperature",
        "temp_prev": "Previous Temperature (historical, not current)",
        "severity": "Severity",
        "duration": "Duration",
        "trend": "Trend",
        "follow_up_heading": "Still Helpful to Know",
    },
    "te": {
        "intro": "ఈ సంభాషణలో ఇప్పటివరకు మీరు పంచుకున్న వివరాల సారాంశం ఇక్కడ ఉంది:",
        "empty_intro": "ఈ సెషన్‌లో మీరు ఇంకా ఎలాంటి లక్షణాలు లేదా వివరాలు పంచుకోలేదు.",
        "empty_q": "మీరు ఏ లక్షణం లేదా ఆరోగ్య ప్రశ్న గురించి మాట్లాడాలనుకుంటున్నారు?",
        "heading": "మీరు పంచుకున్న వివరాల సారాంశం",
        "symptom_status": "లక్షణాలు & ప్రస్తుత స్థితి",
        "age": "వయస్సు / వర్గం",
        "temp_current": "ప్రస్తుత ఉష్ణోగ్రత",
        "temp_prev": "మునుపటి ఉష్ణోగ్రత (గత రీడింగ్, ప్రస్తుతది కాదు)",
        "severity": "తీవ్రత",
        "duration": "సమయం / వ్యవధి",
        "follow_up_heading": "ఇంకా తెలుసుకోవాల్సిన వివరాలు",
    },
    "hi": {
        "intro": "इस बातचीत में आपने अब तक जो जानकारी साझा की है, उसका सटीक सारांश नीचे है:",
        "empty_intro": "इस सत्र में आपने अभी तक कोई लक्षण या विवरण साझा नहीं किया है।",
        "empty_q": "आप किस लक्षण या स्वास्थ्य प्रश्न के बारे में जानकारी चाहते हैं?",
        "heading": "आपके द्वारा साझा विवरण",
        "symptom_status": "बताए गए लक्षण और वर्तमान स्थिति",
        "age": "आयु / वर्ग",
        "temp_current": "वर्तमान तापमान",
        "temp_prev": "पिछला तापमान (पुराना रीडिंग, वर्तमान नहीं)",
        "severity": "गंभीरता",
        "duration": "अवधि",
        "follow_up_heading": "अन्य उपयोगी प्रश्न",
    },
    "kn": {
        "intro": "ಈ ಸಂಭಾಷಣೆಯಲ್ಲಿ ನೀವು ಇಲ್ಲಿಯವರೆಗೆ ಹಂಚಿಕೊಂಡ ವಿವರಗಳ ಸಾರಾಂಶ ಇಲ್ಲಿದೆ:",
        "empty_intro": "ಈ ಅವಧಿಯಲ್ಲಿ ನೀವು ಇನ್ನೂ ಯಾವುದೇ ಲಕ್ಷಣಗಳು ಅಥವಾ ವಿವರಗಳನ್ನು ಹಂಚಿಕೊಂಡಿಲ್ಲ.",
        "empty_q": "ನೀವು ಯಾವ ಲಕ್ಷಣ ಅಥವಾ ಆರೋಗ್ಯ ಪ್ರಶ್ನೆಯನ್ನು ಹಂಚಿಕೊಳ್ಳಲು ಬಯಸುತ್ತೀರಿ?",
        "heading": "ನೀವು ಹಂಚಿಕೊಂಡ ವಿವರಗಳು",
        "symptom_status": "ತಿಳಿಸಿದ ಲಕ್ಷಣಗಳು ಮತ್ತು ಪ್ರಸ್ತುತ ಸ್ಥಿತಿ",
        "age": "ವಯಸ್ಸು / ವರ್ಗ",
        "temp_current": "ಪ್ರಸ್ತುತ ಉಷ್ಣಾಂಶ",
        "temp_prev": "ಹಿಂದಿನ ಉಷ್ಣಾಂಶ (ಹಳೆಯ ರೀಡಿಂಗ್, ಪ್ರಸ್ತುತವಲ್ಲ)",
        "severity": "ತೀವ್ರತೆ",
        "duration": "ಅವಧಿ",
        "follow_up_heading": "ಇನ್ನೂ ತಿಳಿದುಕೊಳ್ಳಬೇಕಾದದ್ದು",
    },
    "ta": {
        "intro": "இந்த உரையாடலில் இதுவரை நீங்கள் பகிர்ந்த விவரங்களின் துல்லியமான சுருக்கம் இதோ:",
        "empty_intro": "இந்த அமர்வில் நீங்கள் இன்னும் எந்த அறிகுறிகளையும் பகிரவில்லை.",
        "empty_q": "எந்த அறிகுறி அல்லது ஆரோக்கியக் கேள்வியைப் பகிர விரும்புகிறீர்கள்?",
        "heading": "நீங்கள் பகிர்ந்த விவரங்கள்",
        "symptom_status": "தெரிவித்த அறிகுறிகள் & தற்போதைய நிலை",
        "age": "வயது / பிரிவு",
        "temp_current": "தற்போதைய வெப்பநிலை",
        "temp_prev": "முந்தைய வெப்பநிலை (பழைய அளவு, தற்போதையது அல்ல)",
        "severity": "தீவிரம்",
        "duration": "கால அளவு",
        "follow_up_heading": "மேலும் அறிய வேண்டியவை",
    },
    "ml": {
        "intro": "ഈ സംഭാഷണത്തിൽ ഇതുവരെ നിങ്ങൾ പങ്കുവെച്ച വിവരങ്ങളുടെ ചുരുക്കം ഇതാ:",
        "empty_intro": "ഈ സെഷനിൽ നിങ്ങൾ ഇതുവരെ ലക്ഷണങ്ങളോ വിവരങ്ങളോ പങ്കുവെച്ചിട്ടില്ല.",
        "empty_q": "ഏത് ലക്ഷണം അല്ലെങ്കിൽ ആരോഗ്യ ചോദ്യമാണ് നിങ്ങൾ പങ്കുവെക്കാൻ ആഗ്രഹിക്കുന്നത്?",
        "heading": "നിങ്ങൾ പങ്കുവെച്ച വിവരങ്ങൾ",
        "symptom_status": "ലക്ഷണങ്ങളും ഇപ്പോഴത്തെ നിലയും",
        "age": "പ്രായം / വിഭാഗം",
        "temp_current": "ഇപ്പോഴത്തെ താപനില",
        "temp_prev": "മുൻപത്തെ താപനില (പഴയ അളവ്, ഇപ്പോഴത്തേതല്ല)",
        "severity": "തീവ്രത",
        "duration": "കാലയളവ്",
        "follow_up_heading": "ഇനിയും അറിയേണ്ടവ",
    },
}

_LOCALIZED_AGE: Dict[str, Dict[str, str]] = {
    "en": AGE_GROUP_LABELS_EN,
    "te": {"infant_under_3m": "3 నెలల లోపు శిశువు", "infant": "శిశువు (3–11 నెలలు)", "child": "పిల్లలు", "pregnant": "గర్భిణీ", "older_adult": "వృద్ధులు (65+)", "adult": "పెద్దవారు"},
    "hi": {"infant_under_3m": "3 महीने से कम शिशु", "infant": "शिशु (3–11 महीने)", "child": "बच्चा", "pregnant": "गर्भवती", "older_adult": "बुज़ुर्ग (65+)", "adult": "वयस्क"},
    "kn": {"infant_under_3m": "3 ತಿಂಗಳ ಒಳಗಿನ ಶಿಶು", "infant": "ಶಿಶು (3–11 ತಿಂಗಳು)", "child": "ಮಗು", "pregnant": "ಗರ್ಭಿಣಿ", "older_adult": "ಹಿರಿಯರು (65+)", "adult": "ವಯಸ್ಕರು"},
    "ta": {"infant_under_3m": "3 மாதத்திற்குட்பட்ட குழந்தை", "infant": "குழந்தை (3–11 மாதம்)", "child": "சிறுவர்", "pregnant": "கர்ப்பிணி", "older_adult": "முதியவர் (65+)", "adult": "பெரியவர்"},
    "ml": {"infant_under_3m": "3 മാസത്തിൽ താഴെയുള്ള കുഞ്ഞ്", "infant": "കുഞ്ഞ് (3–11 മാസം)", "child": "കുട്ടി", "pregnant": "ഗർഭിണി", "older_adult": "വയോജനങ്ങൾ (65+)", "adult": "മുതിർന്നവർ"},
}

_LOCALIZED_SEVERITY: Dict[str, Dict[str, str]] = {
    "en": {"mild": "mild", "moderate": "moderate", "severe": "severe"},
    "te": {"mild": "స్వల్పం", "moderate": "మధ్యస్థం", "severe": "తీవ్రం"},
    "hi": {"mild": "हल्का", "moderate": "मध्यम", "severe": "गंभीर"},
    "kn": {"mild": "ಸೌಮ್ಯ", "moderate": "ಮಧ್ಯಮ", "severe": "ತೀವ್ರ"},
    "ta": {"mild": "லேசானது", "moderate": "மிதமானது", "severe": "கடுமையானது"},
    "ml": {"mild": "ചെറുത്", "moderate": "മിതമായത്", "severe": "കടുത്തത്"},
}


def build_recall_response(slots: Dict[str, Any], language: str = "en") -> Dict[str, Any]:
    """Return an accurate summary distinguishing historical vs. current readings."""
    lang = normalize_language(language)
    labels = _RECALL_STRINGS[lang]
    sym_labels = SYMPTOM_LABELS[lang]
    st_labels = STATUS_LABELS[lang]
    age_labels = _LOCALIZED_AGE[lang]
    sev_labels = _LOCALIZED_SEVERITY[lang]

    states = slots.get("symptoms_state") or {}
    items: List[str] = []

    if states:
        formatted_syms = [
            f"{sym_labels.get(sym, sym)} ({st_labels.get(info['status'], info['status'])})"
            for sym, info in states.items()
        ]
        items.append(f"{labels['symptom_status']}: {', '.join(formatted_syms)}")

    if slots.get("age_group"):
        items.append(f"{labels['age']}: {age_labels.get(slots['age_group'], slots['age_group'])}")

    if slots.get("current_temperature_display"):
        items.append(f"{labels['temp_current']}: {slots['current_temperature_display']}")

    historical = [
        h["display"] for h in (slots.get("temperature_history") or [])
        if h.get("kind") == "historical"
    ]
    if historical:
        items.append(f"{labels['temp_prev']}: {historical[-1]}")

    if slots.get("severity"):
        items.append(f"{labels['severity']}: {sev_labels.get(slots['severity'], slots['severity'])}")

    if slots.get("duration_label"):
        items.append(f"{labels['duration']}: {slots['duration_label']}")

    if slots.get("trend"):
        trend_label = labels.get("trend", "Trend")
        items.append(f"{trend_label}: {slots['trend']}")

    if not items:
        return {
            "intro": labels["empty_intro"],
            "sections": [],
            "follow_up_questions": [labels["empty_q"]],
            "reply": f"{labels['empty_intro']}\n\n- {labels['empty_q']}",
        }

    follow_ups = build_context_follow_ups(slots, lang, is_status_update=False)
    sections = [{"heading": labels["heading"], "items": items}]
    lines = [labels["intro"], "", f"**{labels['heading']}**"]
    lines.extend(f"- {item}" for item in items)
    if follow_ups:
        lines.extend(["", f"**{labels['follow_up_heading']}**"])
        lines.extend(f"- {q}" for q in follow_ups)

    return {
        "intro": labels["intro"],
        "sections": sections,
        "follow_up_questions": follow_ups,
        "reply": "\n".join(lines).strip(),
    }


def summarize_context(slots: Dict[str, Any], turn_count: int) -> Dict[str, Any]:
    """Return a clean, accurate, backward-compatible summary of session state."""
    states = slots.get("symptoms_state") or {}
    history = list(slots.get("temperature_history") or [])
    historical_displays = [h["display"] for h in history if h.get("kind") == "historical"]
    last_known_temp = (
        slots.get("current_temperature_display")
        or (historical_displays[-1] if historical_displays else None)
    )
    return {
        "topic": slots.get("topic"),
        "active_topics": list(slots.get("active_topics") or []),
        "symptoms_state": {k: dict(v) for k, v in states.items()},
        "age_group": slots.get("age_group"),
        "age_group_label": AGE_GROUP_LABELS_EN.get(slots.get("age_group") or "", None),
        "duration_days": slots.get("duration_days"),
        "duration_label": slots.get("duration_label"),
        # Current temperature ONLY (None once demoted to historical!)
        "temperature_c": slots.get("current_temperature_c"),
        "temperature_display": slots.get("current_temperature_display"),
        "historical_temperatures": historical_displays,
        "last_known_temperature_display": last_known_temp,
        "severity": slots.get("severity"),
        "trend": slots.get("trend"),
        "associated_symptoms": list(slots.get("associated_symptoms") or []),
        "associated_symptom_labels": [
            SYMPTOM_LABELS["en"].get(s, s) for s in (slots.get("associated_symptoms") or [])
        ],
        "turn_count": turn_count,
    }


def format_context_for_prompt(summary: Dict[str, Any]) -> str:
    """Build a compact plain-text context block for an external AI provider."""
    parts: List[str] = []
    states = summary.get("symptoms_state") or {}
    if states:
        status_str = ", ".join(f"{k}: {v['status']}" for k, v in states.items())
        parts.append(f"Per-symptom status: {status_str}")
    if summary.get("age_group_label"):
        parts.append(f"Age/risk group: {summary['age_group_label']}")
    if summary.get("severity"):
        parts.append(f"Severity: {summary['severity']}")
    if summary.get("duration_label"):
        parts.append(f"Duration: {summary['duration_label']}")
    if summary.get("temperature_display"):
        parts.append(f"Current measured temperature: {summary['temperature_display']}")
    if summary.get("historical_temperatures"):
        parts.append(
            "Historical temperature (DO NOT present as current): "
            + ", ".join(summary["historical_temperatures"])
        )
    if not parts:
        return ""
    return "Known session context (do not re-ask answered items):\n- " + "\n- ".join(parts)


# ---------------- Thread-Safe Ephemeral Session Store ----------------

class EphemeralSessionStore:
    """Bounded in-memory conversation store with TTL expiry."""

    def __init__(
        self, max_sessions: int = MAX_SESSIONS, ttl_seconds: int = SESSION_TTL_SECONDS
    ) -> None:
        self._max_sessions = max_sessions
        self._ttl_seconds = ttl_seconds
        self._sessions: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._lock = threading.Lock()

    def _prune_expired_unlocked(self, now: float) -> None:
        expired = [
            sid for sid, data in self._sessions.items()
            if now - data["updated_at"] > self._ttl_seconds
        ]
        for sid in expired:
            self._sessions.pop(sid, None)

    def get_or_create(self, session_id: Optional[str]) -> Tuple[str, Dict[str, Any]]:
        now = time.monotonic()
        with self._lock:
            self._prune_expired_unlocked(now)
            if session_id and session_id in self._sessions:
                entry = self._sessions.pop(session_id)
                entry["updated_at"] = now
                self._sessions[session_id] = entry
                return session_id, {
                    "slots": dict(entry["slots"]),
                    "history": list(entry["history"]),
                    "turn_count": entry["turn_count"],
                }

            new_id = secrets.token_urlsafe(16)
            while len(self._sessions) >= self._max_sessions:
                self._sessions.popitem(last=False)

            entry = {"slots": {}, "history": [], "turn_count": 0, "updated_at": now}
            self._sessions[new_id] = entry
            return new_id, {"slots": {}, "history": [], "turn_count": 0}

    def save_turn(
        self,
        session_id: str,
        slots: Dict[str, Any],
        user_message: str,
        assistant_summary: str,
    ) -> int:
        now = time.monotonic()
        with self._lock:
            self._prune_expired_unlocked(now)
            entry = self._sessions.pop(
                session_id,
                {"slots": {}, "history": [], "turn_count": 0, "updated_at": now},
            )
            entry["slots"] = slots
            entry["turn_count"] += 1
            entry["updated_at"] = now
            entry["history"].append({"role": "user", "content": user_message[:MAX_HISTORY_CHARS]})
            entry["history"].append({"role": "assistant", "content": assistant_summary[:MAX_HISTORY_CHARS]})
            if len(entry["history"]) > MAX_HISTORY_MESSAGES:
                entry["history"] = entry["history"][-MAX_HISTORY_MESSAGES:]
            self._sessions[session_id] = entry
            return entry["turn_count"]

    def clear(self, session_id: str) -> bool:
        with self._lock:
            return self._sessions.pop(session_id, None) is not None


session_store = EphemeralSessionStore()
