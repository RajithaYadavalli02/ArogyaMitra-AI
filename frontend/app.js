/* ==========================================================================
   ArogyaMitra AI — Vanilla JavaScript Homepage Interactions
   Zero external packages. Prototype features are clearly marked in the UI.
   ========================================================================== */

const STORAGE_KEY = "arogyamitra_preferences_v1";

const LANGUAGE_META = {
  en: { label: "English", speechCode: "en-IN" },
  te: { label: "తెలుగు (Telugu)", speechCode: "te-IN" },
  hi: { label: "हिन्दी (Hindi)", speechCode: "hi-IN" },
  kn: { label: "ಕನ್ನಡ (Kannada)", speechCode: "kn-IN" },
  ta: { label: "தமிழ் (Tamil)", speechCode: "ta-IN" },
  ml: { label: "മലയാളം (Malayalam)", speechCode: "ml-IN" },
};

/* Core UI translations for English, Telugu, Hindi, Kannada, Tamil, Malayalam */
const TRANSLATIONS = {
  en: {
    skip_to_content: "Skip to main content",
    safety_label: "Medical Safety Notice:",
    safety_banner:
      "ArogyaMitra AI provides general health information only and does not independently diagnose conditions or prescribe medicines. In an emergency, call local emergency services immediately (e.g., 108 / 112).",
    tagline_short: "Multilingual Health Companion",
    nav_home: "Home",
    nav_assistant: "AI Health Assistant",
    nav_consultation: "Doctor Consultation",
    nav_accessibility: "Accessibility",
    nav_about: "About",
    select_language_label: "Select language",
    hero_eyebrow: "Patient-friendly • Multilingual • Safe-first",
    hero_title: "Trusted health guidance designed around every patient.",
    hero_tagline: "Your health, your language, your voice.",
    hero_description:
      "Explore clear, everyday health information in Telugu, English, Hindi, Kannada, Tamil, or Malayalam. Type a question, try voice input, or prepare a consultation request for a qualified doctor.",
    cta_text_assistant: "Start Text Assistant",
    cta_voice_assistant: "Try Voice Input",
    cta_consult_doctor: "Request Doctor Consultation",
    quick_start_title: "How ArogyaMitra Helps",
    highlight_1_title: "Plain-Language Guidance",
    highlight_1_desc: "Simple wellness and care information built for easy reading.",
    highlight_2_title: "Text & Voice Entry Points",
    highlight_2_desc: "Type questions or speak using your browser’s speech recognition.",
    highlight_3_title: "Safety First Always",
    highlight_3_desc:
      "Never diagnoses independently or prescribes medicines—always points to licensed clinicians.",
    backend_status_label: "API Status",
    status_not_checked: "Not checked yet",
    check_health_btn: "Check /health",
    assistant_heading: "AI Health Assistant",
    badge_prototype: "Interactive Prototype",
    badge_prototype_small: "Prototype preview",
    assistant_subtitle:
      "Ask a general health question using text or voice. Requests are checked by our FastAPI backend safety guard before returning safe general guidance or calling a configured AI provider.",
    text_mode_title: "Text Assistant",
    text_mode_desc:
      "Ask everyday wellness questions in plain text. Safety guards flag emergency signs and prescription requests.",
    voice_mode_title: "Voice Assistant",
    voice_mode_meta: "Browser speech prototype",
    voice_mode_desc:
      "Uses your browser’s built-in Speech Recognition API in the selected language when supported.",
    voice_start: "Start Voice Input",
    voice_stop: "Stop Listening",
    voice_idle: "Voice input is ready. Click “Start Voice Input” to speak.",
    voice_listening: "Listening… speak clearly into your microphone.",
    voice_unsupported:
      "Voice recognition is not supported in this browser. You can still type your question below.",
    read_aloud_btn: "Read Last Reply Aloud",
    chat_window_title: "Health Information Preview",
    active_language_label: "Active language:",
    clear_chat: "Clear",
    reminder_label: "Reminder:",
    assistant_safety_note:
      "General information only—no diagnosis or medicine prescriptions. Urgent symptoms are directed to emergency care.",
    chat_input_label: "Type your health question",
    chat_placeholder:
      "Ask a general health question (e.g., tips for hydration or sleep)...",
    send_btn: "Send",
    consult_heading: "Doctor Consultation",
    consult_subtitle:
      "For personal diagnosis, treatment plans, or medicine prescriptions, always speak with a qualified doctor. Submit a sample request below to preview how consultation intake will work.",
    step_1_title: "Share Your Concern",
    step_1_desc: "Note your symptoms, duration, and questions before your appointment.",
    step_2_title: "Choose Your Language",
    step_2_desc:
      "Select Telugu, English, Hindi, Kannada, Tamil, or Malayalam for comfort and clarity.",
    step_3_title: "Connect With a Clinician",
    step_3_desc:
      "Request a phone, video, or in-person clinic visit with a licensed healthcare professional.",
    emergency_title: "Medical Emergencies",
    emergency_desc:
      "Do not use this form for urgent symptoms like chest pain, trouble breathing, heavy bleeding, or unconsciousness. Call your local emergency service immediately (108 / 112 in India).",
    consult_form_title: "Request a Consultation",
    consult_prototype_notice:
      "Prototype notice: Submissions stay inside your browser only—no real appointment is scheduled yet.",
    label_name: "Full Name",
    label_pref_lang: "Preferred Language",
    label_consult_mode: "Consultation Mode",
    mode_video: "Video Call",
    mode_phone: "Phone Call",
    mode_in_person: "In-Person Clinic",
    label_time: "Preferred Time Window",
    time_morning: "Morning (9:00 AM – 12:00 PM)",
    time_afternoon: "Afternoon (12:00 PM – 4:00 PM)",
    time_evening: "Evening (4:00 PM – 8:00 PM)",
    label_reason: "Brief Reason for Consultation",
    label_consent:
      "I understand this is a prototype request form and not a real medical booking.",
    submit_consult_btn: "Submit Consultation Request (Prototype)",
    consult_confirm_title: "Prototype Request Saved Locally",
    new_request_btn: "Create Another Request",
    a11y_heading: "Accessibility Controls",
    a11y_subtitle:
      "Personalize your reading experience. Settings are saved automatically in your browser.",
    text_size_title: "Text Size",
    text_size_desc: "Adjust page font size for comfortable reading on any screen.",
    contrast_title: "High Contrast",
    contrast_desc:
      "Switch to a strong dark theme with sharp borders and brighter highlights.",
    contrast_enable: "Enable High Contrast",
    contrast_disable: "Disable High Contrast",
    readable_font_title: "Readable Font Mode",
    readable_font_desc:
      "Increase letter spacing, line height, and use a clear sans-serif font.",
    readable_font_enable: "Enable Readable Font",
    readable_font_disable: "Disable Readable Font",
    keyboard_title: "Keyboard-Friendly Navigation",
    keyboard_desc:
      "Use Tab and Shift+Tab to move between links, inputs, and controls. Press Enter or Space to activate buttons, Escape to close the mobile menu, and use the “Skip to main content” link at the top of the page.",
    reset_a11y: "Reset Display Settings",
    about_heading: "About ArogyaMitra AI",
    about_subtitle:
      "Built to make basic, trustworthy health literacy more approachable across Indian languages while keeping licensed doctors at the center of care.",
    about_safety_title: "Our Safety Commitment",
    about_safety_body:
      "ArogyaMitra AI is strictly a general health information companion. It does not independently diagnose illnesses, interpret emergency conditions, or prescribe medicines or dosages. Whenever symptoms persist, worsen, or feel urgent, please consult a qualified healthcare professional.",
    api_docs_link: "View FastAPI Docs (/docs)",
    health_json_link: "Open /health JSON",
    system_status_title: "Backend Connection",
    postgres_optional_note:
      "PostgreSQL is optional in this starter setup; the FastAPI backend runs independently without a database connection.",
    footer_disclaimer:
      "General health information only. Does not diagnose medical conditions or prescribe medicines. Prototype features are labeled clearly.",
    welcome_chat:
      "Hello! I am the ArogyaMitra AI health information assistant. Ask a general wellness question in Telugu, English, Hindi, Kannada, Tamil, or Malayalam. I provide general health information only—never independent diagnosis or medicine prescriptions.",
    disclaimer_short:
      "General health information only—please consult a qualified doctor for medical advice, diagnosis, or prescriptions.",
  },
  te: {
    skip_to_content: "ప్రధాన విషయానికి వెళ్ళండి",
    safety_label: "వైద్య భద్రతా గమనిక:",
    safety_banner:
      "ArogyaMitra AI సాధారణ ఆరోగ్య సమాచారాన్ని మాత్రమే అందిస్తుంది. ఇది స్వతంత్రంగా వ్యాధులను నిర్ధారించదు లేదా మందులను సూచించదు. అత్యవసర పరిస్థితుల్లో వెంటనే స్థానిక అత్యవసర సేవలను (108 / 112) సంప్రదించండి.",
    tagline_short: "బహుభాషా ఆరోగ్య సహాయకుడు",
    nav_home: "హోమ్",
    nav_assistant: "AI ఆరోగ్య సహాయకుడు",
    nav_consultation: "డాక్టర్ సంప్రదింపు",
    nav_accessibility: "యాక్సెసిబిలిటీ",
    nav_about: "గురించి",
    hero_eyebrow: "రోగులకు అనుకూలం • బహుభాషా • భద్రత ముందు",
    hero_title: "ప్రతి రోగి కోసం సులభమైన ఆరోగ్య మార్గదర్శనం.",
    hero_tagline: "మీ ఆరోగ్యం, మీ భాష, మీ గొంతు.",
    hero_description:
      "తెలుగు, ఇంగ్లీష్, హిందీ, కన్నడ, తమిళం లేదా మలయాళంలో సాధారణ ఆరోగ్య సమాచారాన్ని తెలుసుకోండి. టైప్ చేయండి, వాయిస్ ఇన్‌పుట్ ప్రయత్నించండి లేదా డాక్టర్ సంప్రదింపు అభ్యర్థనను సిద్ధం చేయండి.",
    cta_text_assistant: "టెక్స్ట్ సహాయకుడిని ప్రారంభించండి",
    cta_voice_assistant: "వాయిస్ ఇన్‌పుట్ ప్రయత్నించండి",
    cta_consult_doctor: "డాక్టర్ సంప్రదింపు కోరండి",
    quick_start_title: "ArogyaMitra ఎలా సహాయపడుతుంది",
    assistant_heading: "AI ఆరోగ్య సహాయకుడు",
    badge_prototype: "ఇంటరాక్టివ్ ప్రోటోటైప్",
    consult_heading: "డాక్టర్ సంప్రదింపు",
    consult_form_title: "సంప్రదింపు కోసం అభ్యర్థించండి",
    a11y_heading: "యాక్సెసిబిలిటీ నియంత్రణలు",
    about_heading: "ArogyaMitra AI గురించి",
    send_btn: "పంపండి",
    clear_chat: "క్లియర్",
    check_health_btn: "/health తనిఖీ",
    welcome_chat:
      "నమస్కారం! ఇది ArogyaMitra AI ప్రోటోటైప్ సహాయకుడు. సాధారణ ఆరోగ్య ప్రశ్న అడగండి లేదా వాయిస్ బటన్ ఉపయోగించండి. ఇది సాధారణ సమాచారం మాత్రమే—రోగ నిర్ధారణ లేదా మందుల సూచన కాదు.",
  },
  hi: {
    skip_to_content: "मुख्य सामग्री पर जाएं",
    safety_label: "चिकित्सा सुरक्षा सूचना:",
    safety_banner:
      "ArogyaMitra AI केवल सामान्य स्वास्थ्य जानकारी प्रदान करता है। यह स्वतंत्र रूप से रोग का निदान या दवाइयाँ निर्धारित नहीं करता है। आपात स्थिति में तुरंत आपातकालीन सेवाओं (108 / 112) को कॉल करें।",
    tagline_short: "बहुभाषी स्वास्थ्य साथी",
    nav_home: "होम",
    nav_assistant: "AI स्वास्थ्य सहायक",
    nav_consultation: "डॉक्टर परामर्श",
    nav_accessibility: "सुलभता",
    nav_about: "परिचय",
    hero_eyebrow: "रोगी-अनुकूल • बहुभाषी • सुरक्षा सर्वोपरि",
    hero_title: "हर रोगी के लिए सरल और भरोसेमंद स्वास्थ्य मार्गदर्शन।",
    hero_tagline: "आपका स्वास्थ्य, आपकी भाषा, आपकी आवाज़।",
    hero_description:
      "तेलुगु, अंग्रेज़ी, हिंदी, कन्नड़, तमिल या मलयालम में सामान्य स्वास्थ्य जानकारी देखें। प्रश्न लिखें, वॉइस इनपुट आज़माएं, या योग्य डॉक्टर से परामर्श का अनुरोध तैयार करें।",
    cta_text_assistant: "टेक्स्ट सहायक शुरू करें",
    cta_voice_assistant: "वॉइस इनपुट आज़माएं",
    cta_consult_doctor: "डॉक्टर परामर्श का अनुरोध करें",
    quick_start_title: "ArogyaMitra कैसे मदद करता है",
    assistant_heading: "AI स्वास्थ्य सहायक",
    badge_prototype: "इंटरैक्टिव प्रोटोटाइप",
    consult_heading: "डॉक्टर परामर्श",
    consult_form_title: "परामर्श का अनुरोध करें",
    a11y_heading: "सुलभता नियंत्रण",
    about_heading: "ArogyaMitra AI के बारे में",
    send_btn: "भेजें",
    clear_chat: "साफ़ करें",
    check_health_btn: "/health जाँचें",
    welcome_chat:
      "नमस्ते! यह ArogyaMitra AI प्रोटोटाइप सहायक है। कोई सामान्य स्वास्थ्य प्रश्न पूछें या वॉइस बटन आज़माएं। यहाँ केवल सामान्य जानकारी दी जाती है—निदान या दवाइयाँ नहीं।",
  },
  kn: {
    skip_to_content: "ಮುಖ್ಯ ವಿಷಯಕ್ಕೆ ತೆರಳಿ",
    safety_label: "ವೈದ್ಯಕೀಯ ಸುರಕ್ಷತಾ ಸೂಚನೆ:",
    safety_banner:
      "ArogyaMitra AI ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ಮಾತ್ರ ನೀಡುತ್ತದೆ. ಇದು ಸ್ವತಂತ್ರವಾಗಿ ರೋಗನಿರ್ಣಯ ಮಾಡುವುದಿಲ್ಲ ಅಥವಾ ಔಷಧಿಗಳನ್ನು ಸೂಚಿಸುವುದಿಲ್ಲ. ತುರ್ತು ಸಂದರ್ಭದಲ್ಲಿ ತಕ್ಷಣವೇ ತುರ್ತು ಸೇವೆಗಳಿಗೆ (108 / 112) ಕರೆ ಮಾಡಿ.",
    tagline_short: "ಬಹುಭಾಷಾ ಆರೋಗ್ಯ ಸಂಗಾತಿ",
    nav_home: "ಮುಖಪುಟ",
    nav_assistant: "AI ಆರೋಗ್ಯ ಸಹಾಯಕ",
    nav_consultation: "ವೈದ್ಯರ ಸಮಾಲೋಚನೆ",
    nav_accessibility: "ಪ್ರವೇಶಸಾಧ್ಯತೆ",
    nav_about: "ಬಗ್ಗೆ",
    hero_eyebrow: "ರೋಗಿ-ಸ್ನೇಹಿ • ಬಹುಭಾಷಾ • ಸುರಕ್ಷತೆ ಮೊದಲು",
    hero_title: "ಪ್ರತಿಯೊಬ್ಬ ರೋಗಿಗಾಗಿ ಸರಳ ಮತ್ತು ನಂಬಿಗಸ್ತ ಆರೋಗ್ಯ ಮಾರ್ಗದರ್ಶನ.",
    hero_tagline: "ನಿಮ್ಮ ಆರೋಗ್ಯ, ನಿಮ್ಮ ಭಾಷೆ, ನಿಮ್ಮ ಧ್ವನಿ.",
    hero_description:
      "ತೆಲುಗು, ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ, ಕನ್ನಡ, ತಮಿಳು ಅಥವಾ ಮಲಯಾಳಂನಲ್ಲಿ ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ಪಡೆಯಿರಿ. ಪ್ರಶ್ನೆ ಟೈಪ್ ಮಾಡಿ, ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಪ್ರಯತ್ನಿಸಿ ಅಥವಾ ವೈದ್ಯರ ಸಮಾಲೋಚನೆ ವಿನಂತಿಸಿ.",
    cta_text_assistant: "ಪಠ್ಯ ಸಹಾಯಕ ಪ್ರಾರಂಭಿಸಿ",
    cta_voice_assistant: "ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಪ್ರಯತ್ನಿಸಿ",
    cta_consult_doctor: "ವೈದ್ಯರ ಸಮಾಲೋಚನೆ ವಿನಂತಿಸಿ",
    quick_start_title: "ArogyaMitra ಹೇಗೆ ಸಹಾಯ ಮಾಡುತ್ತದೆ",
    assistant_heading: "AI ಆರೋಗ್ಯ ಸಹಾಯಕ",
    badge_prototype: "ಇಂಟರಾಕ್ಟಿವ್ ಪ್ರೋಟೋಟೈಪ್",
    consult_heading: "ವೈದ್ಯರ ಸಮಾಲೋಚನೆ",
    consult_form_title: "ಸಮಾಲೋಚನೆ ವಿನಂತಿಸಿ",
    a11y_heading: "ಪ್ರವೇಶಸಾಧ್ಯತೆ ನಿಯಂತ್ರಣಗಳು",
    about_heading: "ArogyaMitra AI ಬಗ್ಗೆ",
    send_btn: "ಕಳುಹಿಸಿ",
    clear_chat: "ಅಳಿಸಿ",
    check_health_btn: "/health ಪರಿಶೀಲಿಸಿ",
    welcome_chat:
      "ನಮಸ್ಕಾರ! ಇದು ArogyaMitra AI ಪ್ರೋಟೋಟೈಪ್ ಸಹಾಯಕ. ಸಾಮಾನ್ಯ ಆರೋಗ್ಯ ಪ್ರಶ್ನೆ ಕೇಳಿ ಅಥವಾ ಧ್ವನಿ ಬಟನ್ ಬಳಸಿ. ಇದು ಸಾಮಾನ್ಯ ಮಾಹಿತಿ ಮಾತ್ರ—ರೋಗನಿರ್ಣಯ ಅಥವಾ ಔಷಧಿ ಸೂಚನೆ ಅಲ್ಲ.",
  },
  ta: {
    skip_to_content: "முக்கிய உள்ளடக்கத்திற்குச் செல்லவும்",
    safety_label: "மருத்துவ பாதுகாப்பு அறிவிப்பு:",
    safety_banner:
      "ArogyaMitra AI பொதுவான ஆரோக்கியத் தகவல்களை மட்டுமே வழங்குகிறது. இது தானாக நோய் கண்டறியவோ மருந்துகளை பரிந்துரைக்கவோ செய்யாது. அவசர நிலையில் உடனடியாக 108 / 112 ஐ அழைக்கவும்.",
    tagline_short: "பன்மொழி ஆரோக்கியத் துணை",
    nav_home: "முகப்பு",
    nav_assistant: "AI ஆரோக்கிய உதவியாளர்",
    nav_consultation: "மருத்துவர் ஆலோசனை",
    nav_accessibility: "அணுகல்தன்மை",
    nav_about: "பற்றி",
    hero_eyebrow: "நோயாளி நட்பு • பன்மொழி • பாதுகாப்பு முதன்மை",
    hero_title: "ஒவ்வொரு நோயாளிக்கும் எளிய மற்றும் நம்பகமான ஆரோக்கிய வழிகாட்டல்.",
    hero_tagline: "உங்கள் ஆரோக்கியம், உங்கள் மொழி, உங்கள் குரல்.",
    hero_description:
      "தெலுங்கு, ஆங்கிலம், இந்தி, கன்னடம், தமிழ் அல்லது மலையாளத்தில் பொதுவான ஆரோக்கியத் தகவல்களை அறியுங்கள். கேள்வியை தட்டச்சு செய்யவும், குரல் உள்ளீட்டை முயற்சிக்கவும் அல்லது மருத்துவர் ஆலோசனைக்கு கோரிக்கை அனுப்பவும்.",
    cta_text_assistant: "உரை உதவியாளரைத் தொடங்கு",
    cta_voice_assistant: "குரல் உள்ளீட்டை முயற்சி செய்",
    cta_consult_doctor: "மருத்துவர் ஆலோசனை கோரு",
    quick_start_title: "ArogyaMitra எவ்வாறு உதவுகிறது",
    assistant_heading: "AI ஆரோக்கிய உதவியாளர்",
    badge_prototype: "செயல்முறை மாதிரி",
    consult_heading: "மருத்துவர் ஆலோசனை",
    consult_form_title: "ஆலோசனை கோரிக்கை",
    a11y_heading: "அணுகல்தன்மை கட்டுப்பாடுகள்",
    about_heading: "ArogyaMitra AI பற்றி",
    send_btn: "அனுப்பு",
    clear_chat: "அழி",
    check_health_btn: "/health சரிபார்",
    welcome_chat:
      "வணக்கம்! இது ArogyaMitra AI முன்மாதிரி உதவியாளர். பொதுவான ஆரோக்கியக் கேள்வியைக் கேளுங்கள் அல்லது குரல் பொத்தானை முயற்சிக்கவும். இது பொது தகவல் மட்டுமே—நோய் கண்டறிதல் அல்லது மருந்து பரிந்துரை அல்ல.",
  },
  ml: {
    skip_to_content: "പ്രധാന ഉള്ളടക്കത്തിലേക്ക് പോകുക",
    safety_label: "വൈദ്യ സുരക്ഷാ അറിയിപ്പ്:",
    safety_banner:
      "ArogyaMitra AI പൊതുവായ ആരോഗ്യ വിവരങ്ങൾ മാത്രമേ നൽകുന്നുള്ളൂ. ഇത് സ്വതന്ത്രമായി രോഗനിർണ്ണയം നടത്തുകയോ മരുന്നുകൾ നിർദ്ദേശിക്കുകയോ ചെയ്യുന്നില്ല. അടിയന്തര സാഹചര്യങ്ങളിൽ ഉടൻ 108 / 112 വിളിക്കുക.",
    tagline_short: "ബഹുഭാഷാ ആരോഗ്യ സഹായി",
    nav_home: "ഹോം",
    nav_assistant: "AI ആരോഗ്യ സഹായി",
    nav_consultation: "ഡോക്ടർ കൺസൾട്ടേഷൻ",
    nav_accessibility: "ആക്‌സസിബിലിറ്റി",
    nav_about: "കുറിച്ച്",
    hero_eyebrow: "രോഗി സൗഹൃദം • ബഹുഭാഷാ • സുരക്ഷയ്ക്ക് മുൻഗണന",
    hero_title: "ഓരോ രോഗിക്കും എളുപ്പവും വിശ്വസ്തവുമായ ആരോഗ്യ മാർഗ്ഗനിർദ്ദേശം.",
    hero_tagline: "നിങ്ങളുടെ ആരോഗ്യം, നിങ്ങളുടെ ഭാഷ, നിങ്ങളുടെ ശബ്ദം.",
    hero_description:
      "തെലുങ്ക്, ഇംഗ്ലീഷ്, ഹിന്ദി, കന്നഡ, തമിഴ്, മലയാളം ഭാഷകളിൽ പൊതുവായ ആരോഗ്യ വിവരങ്ങൾ അറിയുക. ചോദ്യം ടൈപ്പ് ചെയ്യുക, വോയ്സ് ഇൻപുട്ട് പരീക്ഷിക്കുക, അല്ലെങ്കിൽ ഡോക്ടർ കൺസൾട്ടേഷൻ അഭ്യർത്ഥന തയ്യാറാക്കുക.",
    cta_text_assistant: "ടെക്സ്റ്റ് സഹായി തുടങ്ങുക",
    cta_voice_assistant: "വോയ്സ് ഇൻപുട്ട് പരീക്ഷിക്കുക",
    cta_consult_doctor: "ഡോക്ടർ കൺസൾട്ടേഷൻ അഭ്യർത്ഥിക്കുക",
    quick_start_title: "ArogyaMitra എങ്ങനെ സഹായിക്കുന്നു",
    assistant_heading: "AI ആരോഗ്യ സഹായി",
    badge_prototype: "ഇന്ററാക്ടീവ് പ്രോട്ടോടൈപ്പ്",
    consult_heading: "ഡോക്ടർ കൺസൾട്ടേഷൻ",
    consult_form_title: "കൺസൾട്ടേഷൻ അഭ്യർത്ഥിക്കുക",
    a11y_heading: "ആക്‌സസിബിലിറ്റി നിയന്ത്രണങ്ങൾ",
    about_heading: "ArogyaMitra AI കുറിച്ച്",
    send_btn: "അയയ്ക്കുക",
    clear_chat: "മായ്ക്കുക",
    check_health_btn: "/health പരിശോധിക്കുക",
    welcome_chat:
      "നമസ്കാരം! ഇത് ArogyaMitra AI പ്രോട്ടോടൈപ്പ് സഹായിയാണ്. പൊതുവായ ആരോഗ്യ ചോദ്യം ചോദിക്കുക അല്ലെങ്കിൽ വോയ്സ് ബട്ടൺ ഉപയോഗിക്കുക. ഇത് പൊതുവിവരം മാത്രമാണ്—രോഗനിർണ്ണയമോ മരുന്ന് നിർദ്ദേശമോ അല്ല.",
  },
};

const state = {
  lang: "en",
  textSize: "normal",
  contrast: "normal",
  readableFont: "off",
  lastAssistantReply: "",
  listening: false,
  recognition: null,
  sendingChat: false,
  maxMessageLength: 1000,
  chatSessionId: null,
};

/* Helper: safely look up translation with English fallback */
function t(key) {
  const dict = TRANSLATIONS[state.lang] || TRANSLATIONS.en;
  return dict[key] ?? TRANSLATIONS.en[key] ?? key;
}

function loadPreferences() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    if (saved.lang && LANGUAGE_META[saved.lang]) state.lang = saved.lang;
    if (["normal", "large", "xlarge"].includes(saved.textSize)) {
      state.textSize = saved.textSize;
    }
    if (["normal", "high"].includes(saved.contrast)) {
      state.contrast = saved.contrast;
    }
    if (["on", "off"].includes(saved.readableFont)) {
      state.readableFont = saved.readableFont;
    }
  } catch {
    // Ignore storage errors (e.g., restricted browser privacy modes).
  }
}

function savePreferences() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        lang: state.lang,
        textSize: state.textSize,
        contrast: state.contrast,
        readableFont: state.readableFont,
      })
    );
  } catch {
    // Ignore storage errors.
  }
}

/* ---------- Language Switching ---------- */
function applyLanguage(langCode) {
  if (!LANGUAGE_META[langCode]) langCode = "en";
  state.lang = langCode;
  document.documentElement.lang = langCode;

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    const key = el.getAttribute("data-i18n");
    el.textContent = t(key);
  });

  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
    const key = el.getAttribute("data-i18n-placeholder");
    el.setAttribute("placeholder", t(key));
  });

  // Always show the English tagline softly underneath when another language is active
  const echo = document.getElementById("english-tagline-echo");
  if (echo) echo.hidden = langCode === "en";

  const headerSelect = document.getElementById("language-select");
  if (headerSelect) headerSelect.value = langCode;

  const consultLangSelect = document.getElementById("consult-language");
  if (consultLangSelect) consultLangSelect.value = langCode;

  const registerLangSelect = document.getElementById("register-language");
  if (registerLangSelect) registerLangSelect.value = langCode;

  const activeLangName = document.getElementById("active-lang-name");
  if (activeLangName) activeLangName.textContent = LANGUAGE_META[langCode].label;

  document.querySelectorAll(".lang-pill").forEach((btn) => {
    const isActive = btn.dataset.lang === langCode;
    btn.classList.toggle("active", isActive);
    btn.setAttribute("aria-pressed", String(isActive));
  });

  updateAccessibilityLabels();
  savePreferences();
}

/* ---------- Accessibility Controls ---------- */
function updateAccessibilityLabels() {
  const contrastBtn = document.getElementById("contrast-toggle-btn");
  if (contrastBtn) {
    const isHigh = state.contrast === "high";
    contrastBtn.setAttribute("aria-pressed", String(isHigh));
    contrastBtn.querySelector("span").textContent = isHigh
      ? t("contrast_disable")
      : t("contrast_enable");
  }

  const fontBtn = document.getElementById("readable-font-btn");
  if (fontBtn) {
    const isOn = state.readableFont === "on";
    fontBtn.setAttribute("aria-pressed", String(isOn));
    fontBtn.querySelector("span").textContent = isOn
      ? t("readable_font_disable")
      : t("readable_font_enable");
  }

  document.querySelectorAll("[data-text-size-btn]").forEach((btn) => {
    const active = btn.dataset.textSizeBtn === state.textSize;
    btn.classList.toggle("active", active);
    btn.setAttribute("aria-pressed", String(active));
  });
}

function applyAccessibility() {
  document.documentElement.dataset.textSize = state.textSize;
  document.documentElement.dataset.contrast = state.contrast;
  document.documentElement.dataset.readableFont = state.readableFont;
  updateAccessibilityLabels();
  savePreferences();
}

/* ---------- Mobile Menu & Active Nav Highlight ---------- */
function setupNavigation() {
  const menuToggle = document.getElementById("menu-toggle");
  const primaryNav = document.getElementById("primary-nav");

  if (menuToggle && primaryNav) {
    menuToggle.addEventListener("click", () => {
      const open = primaryNav.classList.toggle("open");
      menuToggle.setAttribute("aria-expanded", String(open));
    });

    primaryNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        primaryNav.classList.remove("open");
        menuToggle.setAttribute("aria-expanded", "false");
        primaryNav.querySelectorAll("a").forEach((l) => l.classList.remove("active"));
        link.classList.add("active");
      });
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && primaryNav.classList.contains("open")) {
        primaryNav.classList.remove("open");
        menuToggle.setAttribute("aria-expanded", "false");
        menuToggle.focus();
      }
    });
  }
}

/* ---------- AI Health Assistant Chat (Connected to FastAPI POST /api/chat) ---------- */
function getSourceLabel(source, category) {
  if (source === "safety_guard" && category === "emergency") {
    return "ArogyaMitra AI • Urgent Safety Alert";
  }
  if (source === "safety_guard") {
    return "ArogyaMitra AI • Safety Guard";
  }
  if (source === "session_recall") {
    return "ArogyaMitra AI • Conversation Summary";
  }
  if (source === "status_update") {
    return "ArogyaMitra AI • Symptom Update";
  }
  if (source === "session_reset") {
    return "ArogyaMitra AI • New Conversation";
  }
  if (source === "ai_provider") {
    return "ArogyaMitra AI • General Health Info";
  }
  if (source === "fallback") {
    return "ArogyaMitra AI • Safe Fallback";
  }
  return "ArogyaMitra AI";
}

function appendFormattedText(container, text) {
  // Safe DOM formatter (no innerHTML): renders **Headings**, - bullets, and paragraphs.
  const lines = String(text || "").split(/\r?\n/);
  let currentList = null;

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      currentList = null;
      continue;
    }

    const bulletMatch = line.match(/^[-•*]\s+(.+)/);
    if (bulletMatch) {
      if (!currentList) {
        currentList = document.createElement("ul");
        currentList.className = "structured-list";
        container.appendChild(currentList);
      }
      const li = document.createElement("li");
      li.textContent = bulletMatch[1].replace(/\*\*/g, "");
      currentList.appendChild(li);
      continue;
    }

    currentList = null;
    const headingMatch = line.match(/^\*\*(.+)\*\*$/);
    if (headingMatch) {
      const h = document.createElement("h4");
      h.className = "structured-heading";
      h.textContent = headingMatch[1];
      container.appendChild(h);
      continue;
    }

    const p = document.createElement("p");
    p.textContent = line.replace(/\*\*/g, "");
    container.appendChild(p);
  }
}

function updateContextBar(ctx) {
  const bar = document.getElementById("context-bar");
  if (!bar) return;

  if (!ctx || typeof ctx !== "object") {
    bar.hidden = true;
    bar.textContent = "";
    return;
  }

  const parts = [];
  const states = ctx.symptoms_state;
  if (states && typeof states === "object" && Object.keys(states).length > 0) {
    const symList = Object.entries(states).map(([sym, info]) => `${sym}: ${info.status}`);
    parts.push(`Symptoms: ${symList.join(", ")}`);
  } else if (Array.isArray(ctx.active_topics) && ctx.active_topics.length > 0) {
    parts.push(`Topics: ${ctx.active_topics.join(", ")}`);
  } else if (ctx.topic && ctx.topic !== "general") {
    parts.push(`Topic: ${ctx.topic}`);
  }
  if (ctx.age_group_label) parts.push(`Age: ${ctx.age_group_label}`);
  if (ctx.severity) parts.push(`Severity: ${ctx.severity}`);
  if (ctx.duration_label) parts.push(`Duration: ${ctx.duration_label}`);
  if (ctx.temperature_display) {
    parts.push(`Current temp: ${ctx.temperature_display}`);
  } else if (Array.isArray(ctx.historical_temperatures) && ctx.historical_temperatures.length > 0) {
    const prev = ctx.historical_temperatures[ctx.historical_temperatures.length - 1];
    parts.push(`Previous temp (historical): ${prev}`);
  }

  if (parts.length === 0) {
    bar.hidden = true;
    bar.textContent = "";
    return;
  }

  bar.textContent = `Session context (${ctx.turn_count || 1} turn${ctx.turn_count === 1 ? "" : "s"}): ${parts.join(" • ")}`;
  bar.hidden = false;
}

function appendMessage({
  role,
  text,
  tone = "normal",
  metaLabel = "",
  disclaimerText = "",
  introText = "",
  modeNote = "",
  escalationNote = "",
  sections = [],
  followUpQuestions = [],
  trustedSources = [],
}) {
  const container = document.getElementById("chat-messages");
  if (!container) return;

  const wrapper = document.createElement("div");
  wrapper.className = "message";

  if (role === "user") {
    wrapper.classList.add("message-user");
  } else if (tone === "emergency") {
    wrapper.classList.add("message-emergency");
  } else if (tone === "warning") {
    wrapper.classList.add("message-warning");
  } else {
    wrapper.classList.add("message-assistant");
  }

  const meta = document.createElement("span");
  meta.className = "message-meta";
  meta.textContent = role === "user" ? "You" : metaLabel || "ArogyaMitra AI";
  wrapper.appendChild(meta);

  if (escalationNote && tone !== "emergency") {
    const esc = document.createElement("p");
    esc.className = "message-escalation";
    esc.textContent = escalationNote;
    wrapper.appendChild(esc);
  }

  if (modeNote) {
    const noteEl = document.createElement("p");
    noteEl.className = "message-mode-note";
    noteEl.textContent = modeNote;
    wrapper.appendChild(noteEl);
  }

  if (introText) {
    const introEl = document.createElement("p");
    introEl.className = "message-intro";
    introEl.textContent = introText;
    wrapper.appendChild(introEl);
  }

  if (Array.isArray(sections) && sections.length > 0) {
    sections.forEach((section, index) => {
      const box = document.createElement("div");
      box.className = "structured-section";
      // Highlight the Warning Signs section cleanly for quick patient scanning
      if (index === sections.length - 1 && sections.length >= 4) {
        box.classList.add("structured-section-warning");
      }

      const heading = document.createElement("h4");
      heading.className = "structured-heading";
      heading.textContent = section.heading;
      box.appendChild(heading);

      if (Array.isArray(section.items) && section.items.length > 0) {
        const ul = document.createElement("ul");
        ul.className = "structured-list";
        section.items.forEach((item) => {
          const li = document.createElement("li");
          li.textContent = item;
          ul.appendChild(li);
        });
        box.appendChild(ul);
      }

      wrapper.appendChild(box);
    });
  } else {
    appendFormattedText(wrapper, text);
  }

  if (Array.isArray(followUpQuestions) && followUpQuestions.length > 0) {
    const fqBlock = document.createElement("div");
    fqBlock.className = "follow-up-block";

    const fqHead = document.createElement("p");
    fqHead.className = "follow-up-heading";
    fqHead.textContent = "Helpful follow-up questions (click to add to your message):";
    fqBlock.appendChild(fqHead);

    const chips = document.createElement("div");
    chips.className = "follow-up-chips";
    followUpQuestions.forEach((q) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "follow-up-chip";
      btn.textContent = q;
      btn.addEventListener("click", () => {
        const input = document.getElementById("chat-input");
        if (input) {
          input.value = q;
          updateCharCount();
          input.focus();
        }
      });
      chips.appendChild(btn);
    });
    fqBlock.appendChild(chips);
    wrapper.appendChild(fqBlock);
  }

  if (Array.isArray(trustedSources) && trustedSources.length > 0) {
    const src = document.createElement("p");
    src.className = "message-sources";
    src.textContent = `General references: ${trustedSources.join(" • ")}`;
    wrapper.appendChild(src);
  }

  if (disclaimerText) {
    const disc = document.createElement("p");
    disc.className = "message-disclaimer";
    disc.textContent = disclaimerText;
    wrapper.appendChild(disc);
  }

  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;

  if (role === "assistant") {
    state.lastAssistantReply = text;
  }
}

function setChatSendingState(isSending) {
  state.sendingChat = isSending;
  const sendBtn = document.getElementById("send-chat-btn");
  const sendLabel = document.getElementById("send-btn-label");
  const chatInput = document.getElementById("chat-input");

  if (sendBtn) sendBtn.disabled = isSending;
  if (chatInput) chatInput.disabled = isSending;
  if (sendLabel) sendLabel.textContent = isSending ? "Sending…" : t("send_btn");
}

function updateCharCount() {
  const input = document.getElementById("chat-input");
  const counter = document.getElementById("chat-char-count");
  if (!input || !counter) return;
  counter.textContent = `${input.value.length} / ${state.maxMessageLength}`;
}

async function loadAssistantInfo() {
  const badge = document.getElementById("assistant-mode-badge");
  const input = document.getElementById("chat-input");

  try {
    const response = await fetch("/api/assistant/info");
    if (!response.ok) return;
    const data = await response.json();

    if (typeof data.max_message_length === "number") {
      state.maxMessageLength = data.max_message_length;
      if (input) input.setAttribute("maxlength", String(state.maxMessageLength));
      updateCharCount();
    }

    if (badge) {
      badge.classList.remove("badge-prototype", "badge-live", "badge-fallback");
      if (data.configured) {
        badge.classList.add("badge-live");
        badge.textContent = `Live AI Connected (${data.provider})`;
      } else {
        badge.classList.add("badge-fallback");
        badge.textContent = "Safe Fallback Mode";
      }
    }
  } catch {
    if (badge) {
      badge.classList.remove("badge-live", "badge-fallback");
      badge.classList.add("badge-prototype");
      badge.textContent = "Backend Unreachable";
    }
  }
}

async function handleChatSubmit(rawText) {
  if (state.sendingChat) return;

  const text = rawText.trim();
  if (!text) {
    appendMessage({
      role: "assistant",
      tone: "warning",
      metaLabel: "Input Required",
      text: "Please enter a health question before sending.",
    });
    return;
  }

  if (text.length > state.maxMessageLength) {
    appendMessage({
      role: "assistant",
      tone: "warning",
      metaLabel: "Message Too Long",
      text: `Please keep your question within ${state.maxMessageLength} characters.`,
    });
    return;
  }

  appendMessage({ role: "user", text });
  const input = document.getElementById("chat-input");
  if (input) {
    input.value = "";
    updateCharCount();
  }

  setChatSendingState(true);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        language: state.lang,
        session_id: state.chatSessionId,
      }),
    });

    if (!response.ok) {
      let detail = `Request failed (HTTP ${response.status}).`;
      try {
        const errBody = await response.json();
        if (Array.isArray(errBody.detail) && errBody.detail[0]?.msg) {
          detail = errBody.detail[0].msg;
        } else if (typeof errBody.detail === "string") {
          detail = errBody.detail;
        }
      } catch {
        // Keep generic HTTP message if JSON body isn't available.
      }
      appendMessage({
        role: "assistant",
        tone: "warning",
        metaLabel: "Validation / API Notice",
        text: detail,
        disclaimerText: t("disclaimer_short"),
      });
      return;
    }

    const data = await response.json();
    if (data.session_id) {
      state.chatSessionId = data.session_id;
    }
    updateContextBar(data.conversation_context);

    let tone = "normal";
    if (data.urgent || data.category === "emergency") {
      tone = "emergency";
    } else if (data.category === "diagnosis_or_prescription_request" || data.escalation_note) {
      tone = "warning";
    }

    appendMessage({
      role: "assistant",
      tone,
      metaLabel: getSourceLabel(data.source, data.category),
      text: data.reply,
      introText: data.intro || "",
      modeNote: data.mode_note || "",
      escalationNote: data.escalation_note || "",
      sections: data.sections || [],
      followUpQuestions: data.follow_up_questions || [],
      trustedSources: data.trusted_sources || [],
      disclaimerText: data.disclaimer || t("disclaimer_short"),
    });
  } catch (error) {
    appendMessage({
      role: "assistant",
      tone: "warning",
      metaLabel: "Connection Notice",
      text: `Could not reach the ArogyaMitra backend (${error.message}). Please make sure the FastAPI server is running and try again. For urgent symptoms, seek immediate emergency medical care (108 / 112).`,
      disclaimerText: t("disclaimer_short"),
    });
  } finally {
    setChatSendingState(false);
    if (input) input.focus();
  }
}

function resetChat() {
  if (state.chatSessionId) {
    const sid = encodeURIComponent(state.chatSessionId);
    fetch(`/api/chat/session/${sid}`, { method: "DELETE" }).catch(() => {});
    state.chatSessionId = null;
  }
  updateContextBar(null);
  const container = document.getElementById("chat-messages");
  if (!container) return;
  container.innerHTML = "";
  appendMessage({
    role: "assistant",
    metaLabel: "ArogyaMitra AI • Welcome",
    text: t("welcome_chat"),
    tone: "normal",
    disclaimerText: t("disclaimer_short"),
  });
}

/* ---------- Prototype Voice Assistant (Web Speech API) ---------- */
function setVoiceStatus(message, isListening = false) {
  const statusEl = document.getElementById("voice-status");
  const toggleBtn = document.getElementById("voice-toggle-btn");
  const inlineMic = document.getElementById("inline-mic-btn");
  const labelEl = document.getElementById("voice-btn-label");

  state.listening = isListening;
  if (statusEl) statusEl.textContent = message;
  if (labelEl) labelEl.textContent = isListening ? t("voice_stop") : t("voice_start");
  if (toggleBtn) toggleBtn.classList.toggle("listening", isListening);
  if (inlineMic) inlineMic.classList.toggle("listening", isListening);
}

function toggleVoiceInput() {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  if (!SpeechRecognition) {
    setVoiceStatus(t("voice_unsupported"), false);
    return;
  }

  if (state.listening && state.recognition) {
    state.recognition.stop();
    setVoiceStatus(t("voice_idle"), false);
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = LANGUAGE_META[state.lang].speechCode;
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  state.recognition = recognition;
  setVoiceStatus(t("voice_listening"), true);

  recognition.onresult = (event) => {
    const transcript = event.results?.[0]?.[0]?.transcript || "";
    const input = document.getElementById("chat-input");
    if (input && transcript) {
      input.value = transcript;
      input.focus();
      setVoiceStatus(`Captured (${LANGUAGE_META[state.lang].label}): "${transcript}"`, false);
    } else {
      setVoiceStatus("No speech captured. Please try again or type your question.", false);
    }
  };

  recognition.onerror = (event) => {
    const reason = event?.error ? ` (${event.error})` : "";
    setVoiceStatus(
      `Voice input could not start${reason}. Check microphone permission or type instead.`,
      false
    );
  };

  recognition.onend = () => {
    if (state.listening) {
      setVoiceStatus(t("voice_idle"), false);
    }
  };

  try {
    recognition.start();
  } catch {
    setVoiceStatus("Microphone is unavailable right now. Please type your question.", false);
  }
}

function readLastReplyAloud() {
  const statusEl = document.getElementById("voice-status");
  if (!("speechSynthesis" in window)) {
    if (statusEl) statusEl.textContent = "Read-aloud is not supported in this browser.";
    return;
  }
  if (!state.lastAssistantReply) return;

  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(state.lastAssistantReply);
  utterance.lang = LANGUAGE_META[state.lang].speechCode;
  window.speechSynthesis.speak(utterance);
  if (statusEl) statusEl.textContent = "Reading the latest prototype reply aloud…";
}

/* ---------- Prototype Doctor Consultation Form ---------- */
function setupConsultationForm() {
  const form = document.getElementById("consult-form");
  const errorEl = document.getElementById("consult-error");
  const confirmBox = document.getElementById("consult-confirmation");
  const confirmDetails = document.getElementById("consult-confirm-details");
  const resetBtn = document.getElementById("consult-reset-btn");

  if (!form || !errorEl || !confirmBox || !confirmDetails) return;

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    errorEl.hidden = true;

    const name = document.getElementById("patient-name").value.trim();
    const lang = document.getElementById("consult-language").value;
    const modeSelect = document.getElementById("consult-mode");
    const modeLabel = modeSelect.options[modeSelect.selectedIndex].text;
    const timeSelect = document.getElementById("consult-time");
    const timeLabel = timeSelect.options[timeSelect.selectedIndex].text;
    const reason = document.getElementById("consult-reason").value.trim();
    const consent = document.getElementById("consult-consent").checked;

    if (!name || !reason) {
      errorEl.textContent = "Please enter your name and a brief reason for the consultation.";
      errorEl.hidden = false;
      return;
    }

    if (!consent) {
      errorEl.textContent = "Please confirm that you understand this is a prototype form.";
      errorEl.hidden = false;
      return;
    }

    const refId = `AM-${Math.floor(1000 + Math.random() * 9000)}`;
    confirmDetails.textContent = `Reference ${refId}: ${name} requested a ${modeLabel} consultation in ${LANGUAGE_META[lang].label} (${timeLabel}). This prototype stays in your browser and is not sent to a real clinic.`;
    confirmBox.hidden = false;
    form.hidden = true;
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      form.reset();
      document.getElementById("consult-language").value = state.lang;
      confirmBox.hidden = true;
      errorEl.hidden = true;
      form.hidden = false;
    });
  }
}

/* ---------- Patient Account (Register, Login, Logout & Protected Dashboard) ---------- */
function setAuthTab(mode) {
  const isLogin = mode === "login";
  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");
  const feedback = document.getElementById("auth-feedback");

  if (tabLogin) {
    tabLogin.classList.toggle("active", isLogin);
    tabLogin.setAttribute("aria-selected", String(isLogin));
  }
  if (tabRegister) {
    tabRegister.classList.toggle("active", !isLogin);
    tabRegister.setAttribute("aria-selected", String(!isLogin));
  }
  if (loginForm) loginForm.hidden = !isLogin;
  if (registerForm) registerForm.hidden = isLogin;
  if (feedback) {
    feedback.hidden = true;
    feedback.textContent = "";
  }
}

function showAuthError(message) {
  const feedback = document.getElementById("auth-feedback");
  if (!feedback) return;
  feedback.textContent = message;
  feedback.hidden = false;
}

function formatIsoDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString();
}

function renderSignedOutState() {
  const authPanel = document.getElementById("auth-panel");
  const dashboardPanel = document.getElementById("dashboard-panel");
  const badge = document.getElementById("account-status-badge");
  const navLink = document.getElementById("nav-account-link");

  if (authPanel) authPanel.hidden = false;
  if (dashboardPanel) dashboardPanel.hidden = true;
  if (badge) {
    badge.className = "badge badge-prototype";
    badge.textContent = "Signed Out";
  }
  if (navLink) navLink.textContent = "Account";
}

function renderDashboard(data) {
  const authPanel = document.getElementById("auth-panel");
  const dashboardPanel = document.getElementById("dashboard-panel");
  const badge = document.getElementById("account-status-badge");
  const navLink = document.getElementById("nav-account-link");
  const patient = data.patient;

  if (authPanel) authPanel.hidden = true;
  if (dashboardPanel) dashboardPanel.hidden = false;
  if (badge) {
    badge.className = "badge badge-live";
    badge.textContent = "Signed In";
  }
  if (navLink) navLink.textContent = "Dashboard";

  const greeting = document.getElementById("dashboard-greeting");
  const emailEl = document.getElementById("dashboard-email");
  const prefName = document.getElementById("pref-full-name");
  const prefLang = document.getElementById("pref-language");
  const createdAt = document.getElementById("dashboard-created-at");
  const expiresAt = document.getElementById("dashboard-session-expires");
  const assistantMode = document.getElementById("dashboard-assistant-mode");
  const privacyNote = document.getElementById("dashboard-privacy-note");

  if (greeting) greeting.textContent = `Welcome, ${patient.full_name}`;
  if (emailEl) emailEl.textContent = patient.email;
  if (prefName) prefName.value = patient.full_name;
  if (prefLang) prefLang.value = patient.preferred_language;
  if (createdAt) createdAt.textContent = formatIsoDate(patient.created_at);
  if (expiresAt) expiresAt.textContent = formatIsoDate(data.session_expires_at);
  if (assistantMode) {
    assistantMode.textContent = data.assistant?.configured
      ? `Live AI (${data.assistant.provider})`
      : "Safe Fallback Mode";
  }
  if (privacyNote && data.privacy_notice) privacyNote.textContent = data.privacy_notice;
}

async function loadProtectedDashboard() {
  const resp = await fetch("/api/dashboard", { credentials: "same-origin" });
  if (!resp.ok) {
    renderSignedOutState();
    return false;
  }
  const data = await resp.json();
  renderDashboard(data);
  if (data.patient?.preferred_language) {
    applyLanguage(data.patient.preferred_language);
  }
  return true;
}

async function checkInitialSession() {
  try {
    const resp = await fetch("/api/auth/session", { credentials: "same-origin" });
    if (!resp.ok) {
      renderSignedOutState();
      return;
    }
    const data = await resp.json();
    if (data.authenticated) {
      await loadProtectedDashboard();
    } else {
      renderSignedOutState();
    }
  } catch {
    renderSignedOutState();
  }
}

function extractApiError(errBody, fallbackMsg) {
  if (Array.isArray(errBody?.detail) && errBody.detail[0]?.msg) {
    return errBody.detail[0].msg.replace(/^Value error,\s*/i, "");
  }
  if (typeof errBody?.detail === "string") return errBody.detail;
  return fallbackMsg;
}

function setupPatientAccount() {
  const tabLogin = document.getElementById("tab-login");
  const tabRegister = document.getElementById("tab-register");
  const loginForm = document.getElementById("login-form");
  const registerForm = document.getElementById("register-form");
  const logoutBtn = document.getElementById("logout-btn");
  const prefsForm = document.getElementById("preferences-form");

  if (tabLogin) tabLogin.addEventListener("click", () => setAuthTab("login"));
  if (tabRegister) tabRegister.addEventListener("click", () => setAuthTab("register"));

  if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;
      const btn = document.getElementById("login-submit-btn");

      if (!email || !password) {
        showAuthError("Please enter both your email address and password.");
        return;
      }

      if (btn) btn.disabled = true;
      try {
        const resp = await fetch("/api/auth/login", {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ email, password }),
        });
        const body = await resp.json();
        if (!resp.ok) {
          showAuthError(extractApiError(body, "Sign in failed. Please check your credentials."));
          return;
        }
        loginForm.reset();
        const feedback = document.getElementById("auth-feedback");
        if (feedback) feedback.hidden = true;
        await loadProtectedDashboard();
      } catch (error) {
        showAuthError(`Could not reach backend: ${error.message}`);
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  }

  if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const full_name = document.getElementById("register-name").value.trim();
      const email = document.getElementById("register-email").value.trim();
      const password = document.getElementById("register-password").value;
      const preferred_language = document.getElementById("register-language").value;
      const btn = document.getElementById("register-submit-btn");

      if (full_name.length < 2) {
        showAuthError("Please enter your full name (at least 2 characters).");
        return;
      }
      if (!email) {
        showAuthError("Please enter a valid email address.");
        return;
      }
      if (password.length < 8) {
        showAuthError("Password must be at least 8 characters with a letter and a number.");
        return;
      }

      if (btn) btn.disabled = true;
      try {
        const resp = await fetch("/api/auth/register", {
          method: "POST",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ full_name, email, password, preferred_language }),
        });
        const body = await resp.json();
        if (!resp.ok) {
          showAuthError(extractApiError(body, "Could not create account."));
          return;
        }
        registerForm.reset();
        const feedback = document.getElementById("auth-feedback");
        if (feedback) feedback.hidden = true;
        await loadProtectedDashboard();
      } catch (error) {
        showAuthError(`Could not reach backend: ${error.message}`);
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  }

  if (logoutBtn) {
    logoutBtn.addEventListener("click", async () => {
      logoutBtn.disabled = true;
      try {
        await fetch("/api/auth/logout", {
          method: "POST",
          credentials: "same-origin",
        });
      } finally {
        logoutBtn.disabled = false;
        renderSignedOutState();
        setAuthTab("login");
      }
    });
  }

  if (prefsForm) {
    prefsForm.addEventListener("submit", async (event) => {
      event.preventDefault();
      const full_name = document.getElementById("pref-full-name").value.trim();
      const preferred_language = document.getElementById("pref-language").value;
      const msgBox = document.getElementById("dashboard-feedback");
      const btn = document.getElementById("save-prefs-btn");

      if (btn) btn.disabled = true;
      if (msgBox) msgBox.hidden = true;
      try {
        const resp = await fetch("/api/dashboard/preferences", {
          method: "PATCH",
          credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ full_name, preferred_language }),
        });
        const body = await resp.json();
        if (!resp.ok) {
          if (msgBox) {
            msgBox.className = "form-error";
            msgBox.textContent = extractApiError(body, "Could not update preferences.");
            msgBox.hidden = false;
          }
          if (resp.status === 401) renderSignedOutState();
          return;
        }
        applyLanguage(body.preferred_language);
        const greeting = document.getElementById("dashboard-greeting");
        if (greeting) greeting.textContent = `Welcome, ${body.full_name}`;
        if (msgBox) {
          msgBox.className = "form-success";
          msgBox.textContent = "Preferences saved.";
          msgBox.hidden = false;
        }
      } catch (error) {
        if (msgBox) {
          msgBox.className = "form-error";
          msgBox.textContent = `Could not reach backend: ${error.message}`;
          msgBox.hidden = false;
        }
      } finally {
        if (btn) btn.disabled = false;
      }
    });
  }
}

/* ---------- Backend /health Check (Existing FastAPI Endpoint) ---------- */
async function checkBackendHealth() {
  const heroSummary = document.getElementById("hero-health-summary");
  const statusText = document.getElementById("status-text");
  const healthOutput = document.getElementById("health-output");

  if (heroSummary) heroSummary.textContent = "Checking…";
  if (statusText) statusText.textContent = "Checking backend…";
  if (healthOutput) healthOutput.hidden = true;

  try {
    const response = await fetch("/health");
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();
    const summary = `Online (${data.status})`;
    if (heroSummary) heroSummary.textContent = summary;
    if (statusText) statusText.textContent = `Backend status: ${data.status} • DB configured: ${data.database_configured}`;
    if (healthOutput) {
      healthOutput.textContent = JSON.stringify(data, null, 2);
      healthOutput.hidden = false;
    }
  } catch (error) {
    if (heroSummary) heroSummary.textContent = "Unreachable";
    if (statusText) statusText.textContent = `Could not reach /health: ${error.message}`;
  }
}

/* ---------- Wire Up Event Listeners ---------- */
document.addEventListener("DOMContentLoaded", () => {
  loadPreferences();
  applyLanguage(state.lang);
  applyAccessibility();
  setupNavigation();
  setupConsultationForm();
  setupPatientAccount();
  resetChat();
  loadAssistantInfo();
  checkInitialSession();
  updateCharCount();

  // Language selectors
  const headerLangSelect = document.getElementById("language-select");
  if (headerLangSelect) {
    headerLangSelect.addEventListener("change", (e) => applyLanguage(e.target.value));
  }

  document.querySelectorAll(".lang-pill").forEach((pill) => {
    pill.addEventListener("click", () => applyLanguage(pill.dataset.lang));
  });

  // Accessibility controls
  document.querySelectorAll("[data-text-size-btn]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.textSize = btn.dataset.textSizeBtn;
      applyAccessibility();
    });
  });

  const contrastBtn = document.getElementById("contrast-toggle-btn");
  if (contrastBtn) {
    contrastBtn.addEventListener("click", () => {
      state.contrast = state.contrast === "high" ? "normal" : "high";
      applyAccessibility();
    });
  }

  const fontBtn = document.getElementById("readable-font-btn");
  if (fontBtn) {
    fontBtn.addEventListener("click", () => {
      state.readableFont = state.readableFont === "on" ? "off" : "on";
      applyAccessibility();
    });
  }

  const resetA11yBtn = document.getElementById("reset-a11y-btn");
  if (resetA11yBtn) {
    resetA11yBtn.addEventListener("click", () => {
      state.textSize = "normal";
      state.contrast = "normal";
      state.readableFont = "off";
      applyAccessibility();
    });
  }

  // Chat interactions
  const chatForm = document.getElementById("chat-form");
  const chatInput = document.getElementById("chat-input");
  if (chatForm && chatInput) {
    chatInput.addEventListener("input", updateCharCount);

    chatForm.addEventListener("submit", (e) => {
      e.preventDefault();
      handleChatSubmit(chatInput.value);
    });

    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleChatSubmit(chatInput.value);
      }
    });
  }

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      handleChatSubmit(chip.dataset.prompt || chip.textContent);
    });
  });

  const clearChatBtn = document.getElementById("clear-chat-btn");
  if (clearChatBtn) clearChatBtn.addEventListener("click", resetChat);

  // Voice entry points
  const voiceToggleBtn = document.getElementById("voice-toggle-btn");
  if (voiceToggleBtn) voiceToggleBtn.addEventListener("click", toggleVoiceInput);

  const inlineMicBtn = document.getElementById("inline-mic-btn");
  if (inlineMicBtn) inlineMicBtn.addEventListener("click", toggleVoiceInput);

  const heroVoiceBtn = document.getElementById("hero-voice-btn");
  if (heroVoiceBtn) {
    heroVoiceBtn.addEventListener("click", () => {
      const section = document.getElementById("assistant");
      if (section) section.scrollIntoView({ behavior: "smooth" });
      setTimeout(toggleVoiceInput, 250);
    });
  }

  const readAloudBtn = document.getElementById("read-aloud-btn");
  if (readAloudBtn) readAloudBtn.addEventListener("click", readLastReplyAloud);

  // Backend health buttons
  const checkHealthBtn = document.getElementById("check-health-btn");
  if (checkHealthBtn) checkHealthBtn.addEventListener("click", checkBackendHealth);

  const aboutHealthBtn = document.getElementById("about-health-btn");
  if (aboutHealthBtn) aboutHealthBtn.addEventListener("click", checkBackendHealth);
});
