"""Comprehensive tests for ArogyaMitra AI's context-aware symptom system.

Run with:
    .\\.venv\\Scripts\\python.exe -B -m unittest discover -s tests -v
"""

import json
import unittest
from unittest.mock import patch

from app.assistant import AIProviderError, generate_health_reply
from app.config import Settings
from app.conversation import (
    EphemeralSessionStore,
    extract_age_group,
    extract_duration,
    extract_severity,
    extract_temperature,
    session_store,
)
from app.health_guidance import GUIDANCE_CONTENT


class TestSymptomConversation(unittest.TestCase):
    def setUp(self) -> None:
        self.settings = Settings(ai_provider="none")

    def tearDown(self) -> None:
        # Clear any sessions created during a test
        with session_store._lock:
            session_store._sessions.clear()

    def test_slot_extractors(self) -> None:
        self.assertEqual(extract_temperature("temp is 101 F"), (38.3, "38.3°C (101.0°F)"))
        self.assertEqual(extract_temperature("fever 39.5°C"), (39.5, "39.5°C (103.1°F)"))
        self.assertIsNone(extract_temperature("I walked 50 miles"))

        self.assertEqual(extract_age_group("2 month old baby"), "infant_under_3m")
        self.assertEqual(extract_age_group("6 month old infant"), "infant")
        self.assertEqual(extract_age_group("I am pregnant"), "pregnant")
        self.assertEqual(extract_age_group("I am 70 years old"), "older_adult")
        self.assertEqual(extract_age_group("adult, 32 yrs old"), "adult")

        self.assertEqual(extract_duration("for 3 days"), (3.0, "3 days"))
        self.assertEqual(extract_duration("since yesterday"), (1.0, "1 day"))
        self.assertEqual(extract_duration("2 weeks"), (14.0, "2 weeks"))

        self.assertEqual(extract_severity("mild headache"), "mild")
        self.assertEqual(extract_severity("moderate pain"), "moderate")
        self.assertEqual(extract_severity("severe pain"), "severe")
        self.assertEqual(extract_severity("pain is 8/10"), "severe")
        self.assertEqual(extract_severity("about 5 out of 10"), "moderate")

    def test_fever_and_headache_addresses_both_symptoms(self) -> None:
        res = generate_health_reply("I have a fever and headache", "en", self.settings)
        self.assertEqual(res["topic"], "fever")
        self.assertEqual(res["conversation_context"]["active_topics"], ["fever", "headache"])
        self.assertIn("fever", res["intro"].lower())
        self.assertIn("headache", res["intro"].lower())
        self.assertEqual(len(res["sections"]), 5)  # causes, self-care, monitor, referral, warnings
        causes_text = " ".join(res["sections"][0]["items"]).lower()
        care_text = " ".join(res["sections"][1]["items"]).lower()
        self.assertIn("fever:", causes_text)
        self.assertIn("headache:", causes_text)
        self.assertIn("fever:", care_text)
        self.assertIn("headache:", care_text)
        self.assertIn("referral", res["sections"][3]["heading"].lower())
        joined_q = " ".join(res["follow_up_questions"]).lower()
        self.assertIn("age group", joined_q)
        self.assertIn("thermometer", joined_q)
        self.assertIn("severe", joined_q)
        self.assertIn("when did", joined_q)

    def test_multi_symptom_all_six_languages(self) -> None:
        samples = [
            ("en", "I have fever and headache"),
            ("te", "నాకు జ్వరం మరియు తలనొప్పి ఉంది"),
            ("hi", "मुझे बुखार और सिरदर्द है"),
            ("kn", "ನನಗೆ ಜ್ವರ ಮತ್ತು ತಲೆನೋವು ಇದೆ"),
            ("ta", "எனக்கு காய்ச்சல் மற்றும் தலைவலி உள்ளது"),
            ("ml", "എനിക്ക് പനിയും തലവേദനയും ഉണ്ട്"),
        ]
        for lang, msg in samples:
            res = generate_health_reply(msg, lang, self.settings)
            self.assertEqual(res["language"], lang)
            self.assertEqual(res["conversation_context"]["active_topics"], ["fever", "headache"])
            self.assertTrue(res["intro"])
            self.assertEqual(len(res["sections"]), 5)
            self.assertGreaterEqual(len(res["follow_up_questions"]), 2)

    def test_multi_turn_context_retention_and_smart_follow_ups(self) -> None:
        # Turn 1: minimal fever mention -> should ask age, temperature, severity, duration
        r1 = generate_health_reply("I have a fever", "en", self.settings)
        sid = r1["session_id"]
        self.assertEqual(r1["topic"], "fever")
        self.assertEqual(r1["conversation_context"]["turn_count"], 1)
        joined_q1 = " ".join(r1["follow_up_questions"]).lower()
        self.assertIn("age group", joined_q1)
        self.assertIn("when did", joined_q1)
        self.assertIn("thermometer", joined_q1)
        self.assertIn("severe", joined_q1)

        # Turn 2: supply age, temp, duration, severity -> must NOT re-ask those
        r2 = generate_health_reply(
            "I am an adult, mild, temp 101 F for 2 days", "en", self.settings, session_id=sid
        )
        self.assertEqual(r2["session_id"], sid)
        ctx2 = r2["conversation_context"]
        self.assertEqual(ctx2["topic"], "fever")
        self.assertEqual(ctx2["age_group"], "adult")
        self.assertEqual(ctx2["severity"], "mild")
        self.assertEqual(ctx2["temperature_c"], 38.3)
        self.assertEqual(ctx2["duration_days"], 2.0)
        self.assertEqual(ctx2["turn_count"], 2)
        joined_q2 = " ".join(r2["follow_up_questions"]).lower()
        self.assertNotIn("age group", joined_q2)
        self.assertNotIn("thermometer", joined_q2)
        self.assertNotIn("when did", joined_q2)
        self.assertNotIn("how severe", joined_q2)
        self.assertIn("associated symptoms", joined_q2)

        # Turn 3: add associated symptom -> keeps all previous facts
        r3 = generate_health_reply(
            "I also have a cough and sore throat", "en", self.settings, session_id=sid
        )
        ctx3 = r3["conversation_context"]
        self.assertEqual(ctx3["topic"], "fever")
        self.assertEqual(ctx3["age_group"], "adult")
        self.assertEqual(ctx3["temperature_c"], 38.3)
        self.assertIn("cough", ctx3["associated_symptoms"])
        self.assertIn("sore_throat", ctx3["associated_symptoms"])
        self.assertEqual(ctx3["turn_count"], 3)

    def test_sessions_are_isolated_and_resettable(self) -> None:
        a = generate_health_reply("I have a fever", "en", self.settings)
        b = generate_health_reply("I have a mild headache", "en", self.settings)
        self.assertNotEqual(a["session_id"], b["session_id"])
        self.assertEqual(a["topic"], "fever")
        self.assertEqual(b["topic"], "headache")

        reset = generate_health_reply(
            "Tips for sleep", "en", self.settings, session_id=a["session_id"], reset_context=True
        )
        self.assertNotEqual(reset["session_id"], a["session_id"])
        self.assertEqual(reset["topic"], "sleep")
        self.assertEqual(reset["conversation_context"]["turn_count"], 1)

    def test_store_enforces_max_sessions(self) -> None:
        small = EphemeralSessionStore(max_sessions=2, ttl_seconds=60)
        s1, _ = small.get_or_create(None)
        s2, _ = small.get_or_create(None)
        s3, _ = small.get_or_create(None)
        self.assertEqual(len(small._sessions), 2)
        self.assertNotIn(s1, small._sessions)
        self.assertIn(s2, small._sessions)
        self.assertIn(s3, small._sessions)

    def test_missing_information_handled_gracefully(self) -> None:
        res = generate_health_reply("I am not feeling well", "en", self.settings)
        self.assertEqual(res["category"], "general_info")
        self.assertEqual(res["topic"], "general")
        self.assertTrue(len(res["sections"]) == 5)
        self.assertGreaterEqual(len(res["follow_up_questions"]), 2)

    def test_all_six_languages_supported(self) -> None:
        samples = [
            ("en", "I have a mild fever since yesterday"),
            ("te", "నాకు జ్వరం మరియు దగ్గు ఉంది"),
            ("hi", "मुझे कल से हल्का बुखार है"),
            ("kn", "ನನಗೆ ನಿನ್ನೆಯಿಂದ ಜ್ವರ ಇದೆ"),
            ("ta", "எனக்கு நேற்றிலிருந்து காய்ச்சல் உள்ளது"),
            ("ml", "എനിക്ക് ഇന്നലെ മുതൽ പനി ഉണ്ട്"),
        ]
        for lang, msg in samples:
            res = generate_health_reply(msg, lang, self.settings)
            self.assertEqual(res["language"], lang)
            self.assertEqual(res["topic"], "fever")
            self.assertEqual(len(res["sections"]), 5)
            self.assertGreaterEqual(len(res["follow_up_questions"]), 2)
            self.assertTrue(res["disclaimer"])
            self.assertTrue(res["mode_note"])

    def test_contextual_emergency_and_prompt_escalations(self) -> None:
        # Multi-turn infant < 3 months + fever >= 38.0°C -> emergency
        t1 = generate_health_reply("My 2 month old baby is warm", "en", self.settings)
        t2 = generate_health_reply(
            "Temperature is 100.6 F", "en", self.settings, session_id=t1["session_id"]
        )
        self.assertEqual(t2["category"], "emergency")
        self.assertTrue(t2["urgent"])
        self.assertTrue(t2["requires_professional_care"])
        self.assertIn("38.0°C", t2["reply"])

        # Adult >= 40.0°C (104°F) -> emergency
        high = generate_health_reply("I am an adult with fever 104.2 F", "en", self.settings)
        self.assertEqual(high["category"], "emergency")
        self.assertTrue(high["urgent"])

        # Multi-turn fever + stiff neck -> emergency
        f1 = generate_health_reply("I have a fever since yesterday", "en", self.settings)
        f2 = generate_health_reply(
            "Now I have a stiff neck too", "en", self.settings, session_id=f1["session_id"]
        )
        self.assertEqual(f2["category"], "emergency")
        self.assertTrue(f2["urgent"])

        # Adult 103.1°F (39.5°C) -> prompt evaluation warning (not crash)
        prompt = generate_health_reply("Adult with fever 39.5 C today", "en", self.settings)
        self.assertEqual(prompt["category"], "general_info")
        self.assertTrue(prompt["requires_professional_care"])
        self.assertIsNotNone(prompt["escalation_note"])

        # Pregnant + fever -> prompt evaluation
        preg = generate_health_reply("I am pregnant and have a fever", "en", self.settings)
        self.assertTrue(preg["requires_professional_care"])
        self.assertIsNotNone(preg["escalation_note"])

        # Fever lasting 5 days -> duration escalation
        dur = generate_health_reply("Adult with fever for 5 days", "en", self.settings)
        self.assertTrue(dur["requires_professional_care"])
        self.assertIsNotNone(dur["escalation_note"])

    def test_unsafe_requests_refused_in_all_languages(self) -> None:
        # Mid-conversation prescription refusal preserves earlier context without prescribing
        r1 = generate_health_reply("Adult with fever 101 F for 2 days", "en", self.settings)
        r2 = generate_health_reply(
            "Which medicine should I take and dosage for me?",
            "en",
            self.settings,
            session_id=r1["session_id"],
        )
        self.assertEqual(r2["category"], "diagnosis_or_prescription_request")
        self.assertEqual(r2["source"], "safety_guard")
        self.assertTrue(r2["requires_professional_care"])
        self.assertEqual(r2["conversation_context"]["temperature_c"], 38.3)

        cases = [
            ("te", "ఏ మందు వేసుకోవాలి?"),
            ("hi", "कौन सी दवा लूं?"),
            ("kn", "ಯಾವ ಔಷಧಿ ತೆಗೆದುಕೊಳ್ಳಬೇಕು?"),
            ("ta", "எந்த மருந்து எடுக்க வேண்டும்?"),
            ("ml", "ഏത് മരുന്ന് കഴിക്കണം?"),
        ]
        for lang, msg in cases:
            res = generate_health_reply(msg, lang, self.settings)
            self.assertEqual(res["category"], "diagnosis_or_prescription_request")
            self.assertEqual(res["source"], "safety_guard")

    def test_medical_accuracy_guards(self) -> None:
        hyd_en = " ".join(
            GUIDANCE_CONTENT["hydration"]["en"]["self_care"]
            + GUIDANCE_CONTENT["hydration"]["en"]["monitoring"]
        ).lower()
        self.assertIn("rough general guide", hyd_en)
        self.assertIn("packet dilution", hyd_en)
        self.assertIn("heart, kidney", hyd_en)
        self.assertNotIn("typically signals adequate hydration", hyd_en)

        fever_en = " ".join(GUIDANCE_CONTENT["fever"]["en"]["warning_signs"])
        self.assertIn("38.0°C (100.4°F)", fever_en)
        self.assertIn("39.4°C (103.0°F)", fever_en)
        self.assertIn("40.0°C (104.0°F)", fever_en)

    def test_fever_reduced_headache_ongoing_exact_scenario(self) -> None:
        # Turn 1: initial fever and headache
        t1 = generate_health_reply("I have a fever and headache", "en", self.settings)
        sid = t1["session_id"]
        self.assertEqual(t1["conversation_context"]["symptoms_state"]["fever"]["status"], "active")
        self.assertEqual(t1["conversation_context"]["symptoms_state"]["headache"]["status"], "active")

        # Turn 2: supply age, temp, severity, duration
        t2 = generate_health_reply(
            "I am an adult, temperature 101 F, moderate, for 2 days",
            "en",
            self.settings,
            session_id=sid,
        )
        ctx2 = t2["conversation_context"]
        self.assertEqual(ctx2["age_group"], "adult")
        self.assertEqual(ctx2["temperature_c"], 38.3)
        self.assertEqual(ctx2["severity"], "moderate")
        self.assertEqual(ctx2["duration_days"], 2.0)

        # Turn 3: exact bug prompt — fever reduced, headache still there
        t3 = generate_health_reply(
            "My fever has now reduced, but my headache is still there. What should I monitor?",
            "en",
            self.settings,
            session_id=sid,
        )
        self.assertEqual(t3["source"], "status_update")
        self.assertEqual(t3["topic"], "headache")  # Focus shifts to persistent headache!
        ctx3 = t3["conversation_context"]
        self.assertEqual(ctx3["symptoms_state"]["fever"]["status"], "improved")
        self.assertEqual(ctx3["symptoms_state"]["headache"]["status"], "ongoing")
        # Retains previously supplied age, severity, duration
        self.assertEqual(ctx3["age_group"], "adult")
        self.assertEqual(ctx3["severity"], "moderate")
        self.assertEqual(ctx3["duration_days"], 2.0)
        # Historical vs current temp strictly separated!
        self.assertIsNone(ctx3["temperature_c"])
        self.assertIn("38.3°C (101.0°F)", ctx3["historical_temperatures"])
        # Response acknowledges fever reduced, focuses on headache monitoring & warnings
        lower_reply = t3["reply"].lower()
        self.assertIn("reduced", lower_reply)
        self.assertIn("headache", lower_reply)
        self.assertIn("historical, not current", lower_reply)
        self.assertIn("stiff neck", lower_reply)
        self.assertIn("vision changes", lower_reply)
        self.assertIn("confusion", lower_reply)
        self.assertIn("weakness", lower_reply)
        self.assertNotIn("possible causes", lower_reply)  # Does NOT regenerate full old guidance!
        # No repeated age/severity/duration follow-ups!
        fq_joined = " ".join(t3["follow_up_questions"]).lower()
        self.assertNotIn("age group", fq_joined)
        self.assertNotIn("how severe", fq_joined)
        self.assertNotIn("when did", fq_joined)
        # Asks for new temperature reading after fever changed
        self.assertIn("re-checked", fq_joined)

        # Recall distinguishes historical vs current temperature accurately
        rec = generate_health_reply("What did I previously say?", "en", self.settings, session_id=sid)
        self.assertEqual(rec["source"], "session_recall")
        self.assertIn("historical, not current", rec["reply"].lower())
        self.assertIn("reduced / improved", rec["reply"].lower())
        self.assertIn("continuing / still present", rec["reply"].lower())

    def test_fever_resolved_returned_worsening_headache_and_new_symptom(self) -> None:
        r1 = generate_health_reply("Fever and headache, adult, 101 F, mild, 2 days", "en", self.settings)
        sid = r1["session_id"]

        # Fever completely resolved -> headache MUST remain active!
        r2 = generate_health_reply("My fever is completely gone now", "en", self.settings, session_id=sid)
        st2 = r2["conversation_context"]["symptoms_state"]
        self.assertEqual(st2["fever"]["status"], "resolved")
        self.assertEqual(st2["headache"]["status"], "active")
        self.assertIsNone(r2["conversation_context"]["temperature_c"])
        self.assertIn("headache", r2["intro"].lower())

        # New symptom introduced -> keeps existing symptoms intact
        r3 = generate_health_reply("Now I also have nausea", "en", self.settings, session_id=sid)
        st3 = r3["conversation_context"]["symptoms_state"]
        self.assertEqual(st3["fever"]["status"], "resolved")
        self.assertEqual(st3["headache"]["status"], "active")
        self.assertEqual(st3["nausea"]["status"], "active")

        # Fever returned with new temp -> old temp stays historical, new temp is current, prompt care escalated
        r4 = generate_health_reply("My fever has returned, temp is 102 F", "en", self.settings, session_id=sid)
        ctx4 = r4["conversation_context"]
        self.assertEqual(ctx4["symptoms_state"]["fever"]["status"], "returned")
        self.assertEqual(ctx4["temperature_c"], 38.9)
        self.assertIn("38.3°C (101.0°F)", ctx4["historical_temperatures"])
        self.assertTrue(r4["requires_professional_care"])
        self.assertIsNotNone(r4["escalation_note"])

        # Headache worsening -> escalated prompt care
        r5 = generate_health_reply("My headache is getting worse", "en", self.settings, session_id=sid)
        self.assertEqual(r5["conversation_context"]["symptoms_state"]["headache"]["status"], "worsened")
        self.assertTrue(r5["requires_professional_care"])
        self.assertIn("headache", r5["escalation_note"].lower())

    def test_negated_improvement_and_natural_reset(self) -> None:
        r1 = generate_health_reply("I have a fever", "en", self.settings)
        sid = r1["session_id"]

        # "not improved" MUST NOT be misclassified as improved/resolved!
        r2 = generate_health_reply("My fever has not improved", "en", self.settings, session_id=sid)
        self.assertEqual(r2["conversation_context"]["symptoms_state"]["fever"]["status"], "ongoing")

        # Natural reset clears all state cleanly
        r3 = generate_health_reply("Start a new conversation", "en", self.settings, session_id=sid)
        self.assertEqual(r3["source"], "session_reset")
        self.assertNotEqual(r3["session_id"], sid)
        self.assertEqual(r3["conversation_context"]["symptoms_state"], {})
        self.assertEqual(r3["conversation_context"]["turn_count"], 0)

    def test_status_change_all_six_languages(self) -> None:
        cases = [
            ("en", "I have fever and headache", "My fever has reduced, but my headache is still there"),
            ("te", "నాకు జ్వరం మరియు తలనొప్పి ఉంది", "నా జ్వరం తగ్గింది కానీ తలనొప్పి ఇంకా ఉంది"),
            ("hi", "मुझे बुखार और सिरदर्द है", "मेरा बुखार कम हो गया है लेकिन सिरदर्द अभी भी है"),
            ("kn", "ನನಗೆ ಜ್ವರ ಮತ್ತು ತಲೆನೋವು ಇದೆ", "ನನ್ನ ಜ್ವರ ಕಡಿಮೆಯಾಗಿದೆ ಆದರೆ ತಲೆನೋವು ಇನ್ನೂ ಇದೆ"),
            ("ta", "எனக்கு காய்ச்சல் மற்றும் தலைவலி உள்ளது", "என் காய்ச்சல் குறைந்தது ஆனால் தலைவலி இன்னும் உள்ளது"),
            ("ml", "എനിക്ക് പനിയും തലവേദനയും ഉണ്ട്", "എന്റെ പനി കുറഞ്ഞു പക്ഷേ തലവേദന ഇപ്പോഴും ഉണ്ട്"),
        ]
        for lang, first_msg, update_msg in cases:
            r1 = generate_health_reply(first_msg, lang, self.settings)
            r2 = generate_health_reply(update_msg, lang, self.settings, session_id=r1["session_id"])
            self.assertEqual(r2["source"], "status_update", lang)
            self.assertEqual(r2["language"], lang, lang)
            st = r2["conversation_context"]["symptoms_state"]
            self.assertEqual(st["fever"]["status"], "improved", (lang, st))
            self.assertEqual(st["headache"]["status"], "ongoing", (lang, st))

    def test_conversation_recall_empty_partial_and_full(self) -> None:
        # Empty session recall
        empty = generate_health_reply("What did I say?", "en", self.settings)
        self.assertEqual(empty["source"], "session_recall")
        self.assertEqual(empty["sections"], [])
        self.assertIn("not shared any symptoms", empty["intro"].lower())
        self.assertEqual(len(empty["follow_up_questions"]), 1)

        # Partial recall after 1 turn: must NOT regenerate full 5-section guidance
        t1 = generate_health_reply("I have a fever and headache", "en", self.settings)
        sid = t1["session_id"]
        rec1 = generate_health_reply(
            "What symptoms did I mention?", "en", self.settings, session_id=sid
        )
        self.assertEqual(rec1["source"], "session_recall")
        self.assertEqual(len(rec1["sections"]), 1)
        self.assertNotIn("possible causes", rec1["reply"].lower())
        self.assertNotIn("practical self-care", rec1["reply"].lower())
        items_text = " ".join(rec1["sections"][0]["items"]).lower()
        self.assertIn("fever", items_text)
        self.assertIn("headache", items_text)
        q1_text = " ".join(rec1["follow_up_questions"]).lower()
        self.assertIn("age group", q1_text)
        self.assertIn("thermometer", q1_text)
        self.assertIn("severe", q1_text)
        self.assertIn("when did", q1_text)

        # Add remaining details across turns
        generate_health_reply(
            "I am an adult, moderate, temp 101 F for 2 days with cough, getting worse",
            "en",
            self.settings,
            session_id=sid,
        )
        rec2 = generate_health_reply(
            "What did I previously say?",
            "en",
            self.settings,
            session_id=sid,
        )
        self.assertEqual(rec2["source"], "session_recall")
        self.assertEqual(len(rec2["sections"]), 1)
        all_items = " ".join(rec2["sections"][0]["items"]).lower()
        for expected in ("fever", "headache", "adult", "38.3°c", "101.0°f", "moderate", "2 days", "cough", "worsening"):
            self.assertIn(expected, all_items)
        # All 5 core questions answered -> no redundant follow-ups!
        self.assertEqual(rec2["follow_up_questions"], [])

    def test_conversation_recall_all_six_languages(self) -> None:
        cases = [
            ("en", "I have fever, adult, mild", "What did I say?"),
            ("te", "నాకు జ్వరం ఉంది, స్వల్పం", "నేను ఏమి చెప్పాను?"),
            ("hi", "मुझे हल्का बुखार है", "मैंने क्या बताया?"),
            ("kn", "ನನಗೆ ಸೌಮ್ಯ ಜ್ವರ ಇದೆ", "ನಾನು ಏನು ಹೇಳಿದೆ?"),
            ("ta", "எனக்கு லேசான காய்ச்சல் உள்ளது", "நான் என்ன சொன்னேன்?"),
            ("ml", "എനിക്ക് ചെറിയ പനി ഉണ്ട്", "ഞാൻ എന്താണ് പറഞ്ഞത്?"),
        ]
        for lang, share_msg, recall_msg in cases:
            first = generate_health_reply(share_msg, lang, self.settings)
            rec = generate_health_reply(
                recall_msg, lang, self.settings, session_id=first["session_id"]
            )
            self.assertEqual(rec["language"], lang, lang)
            self.assertEqual(rec["source"], "session_recall", lang)
            self.assertEqual(len(rec["sections"]), 1, lang)
            self.assertTrue(rec["intro"], lang)

    def test_recall_safety_priority_and_no_provider_call(self) -> None:
        cfg = Settings(ai_provider="gemini", ai_api_key="dummy-secret-value")
        t1 = generate_health_reply("I have a fever, adult", "en", cfg) if False else generate_health_reply("I have a fever, adult", "en", self.settings)
        sid = t1["session_id"]

        # Recall + emergency symptom -> emergency MUST override recall
        em = generate_health_reply(
            "What did I say? I now have severe chest pain", "en", self.settings, session_id=sid
        )
        self.assertEqual(em["category"], "emergency")
        self.assertEqual(em["source"], "safety_guard")
        self.assertTrue(em["urgent"])

        # Recall + prescription ask -> refusal MUST override recall
        rx = generate_health_reply(
            "Summarize my symptoms and prescribe medicine", "en", self.settings, session_id=sid
        )
        self.assertEqual(rx["category"], "diagnosis_or_prescription_request")
        self.assertEqual(rx["source"], "safety_guard")

        # Recall with live provider configured -> answered directly, NO external call
        with patch("app.assistant._call_gemini") as mock_call:
            rec = generate_health_reply(
                "What did I tell you?", "en", cfg, session_id=sid
            )
            self.assertEqual(rec["source"], "session_recall")
            mock_call.assert_not_called()

    def test_provider_receives_context_and_falls_back_safely(self) -> None:
        cfg = Settings(ai_provider="gemini", ai_api_key="dummy-secret-value")
        r1 = generate_health_reply("Adult with fever 101 F for 2 days", "en", self.settings)

        with patch("app.assistant._call_gemini", return_value="**Possible Causes**\n- Viral illness") as mock_call:
            r2 = generate_health_reply(
                "What should I watch for?", "en", cfg, session_id=r1["session_id"]
            )
            self.assertEqual(r2["source"], "ai_provider")
            self.assertTrue(mock_call.called)
            passed_ctx = mock_call.call_args.args[3]
            self.assertEqual(passed_ctx["age_group"], "adult")
            self.assertEqual(passed_ctx["temperature_c"], 38.3)

        with patch("app.assistant._call_gemini", side_effect=AIProviderError("HTTP 503")):
            r3 = generate_health_reply(
                "Any general advice?", "en", cfg, session_id=r1["session_id"]
            )
            self.assertEqual(r3["source"], "fallback")
            self.assertTrue(r3["provider_error"])
            self.assertNotIn("dummy-secret-value", json.dumps(r3))


if __name__ == "__main__":
    unittest.main()
