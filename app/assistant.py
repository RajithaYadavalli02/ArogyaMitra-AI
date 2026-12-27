"""Lightweight, stateful, context-aware AI assistant for ArogyaMitra-AI.

Safety & routing priority:
1. Multilingual emergency keyword detection (highest priority).
2. Explicit conversation reset ("Start a new conversation").
3. Diagnosis / prescription refusal (preserves earlier safe context).
4. Context-aware emergency escalation (e.g., infant <3m fever, >=40°C, stiff neck + fever/headache).
5. Direct conversation recall ("What did I previously say?").
6. Focused latest-message-aware status update when symptoms change/resolve/return/worsen.
7. Configured external AI provider call (receives per-symptom state + historical vs. current temp).
8. Curated, structured multilingual guidance fallback.
"""

import json
import logging
from typing import Any, Dict, List, Optional
from urllib import error, request
from urllib.parse import quote, urlparse

from app.config import Settings
from app.conversation import (
    build_context_follow_ups,
    build_recall_response,
    build_reset_response,
    evaluate_context_escalation,
    extract_slots,
    format_context_for_prompt,
    is_recall_request,
    is_reset_request,
    merge_session_state,
    session_store,
    summarize_context,
)
from app.health_guidance import (
    TRUSTED_SOURCES,
    build_status_update_response,
    build_structured_guidance,
    detect_health_topics,
)
from app.safety import (
    build_system_prompt,
    check_message_safety,
    get_disclaimer,
    normalize_language,
)

logger = logging.getLogger(__name__)


class AIProviderError(Exception):
    """Raised when an external AI provider call fails safely."""


def _validate_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise AIProviderError("Invalid AI base URL scheme or host.")
    return url


def _post_json(
    url: str,
    payload: Dict[str, Any],
    headers: Dict[str, str],
    timeout_seconds: float,
) -> Dict[str, Any]:
    safe_url = _validate_http_url(url)
    body = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json", **headers}
    req = request.Request(safe_url, data=body, headers=req_headers, method="POST")

    try:
        with request.urlopen(req, timeout=timeout_seconds) as resp:
            raw = resp.read().decode("utf-8")
    except error.HTTPError as exc:
        raise AIProviderError(f"Provider returned HTTP {exc.code}") from exc
    except (error.URLError, TimeoutError, OSError) as exc:
        raise AIProviderError("Provider network or timeout error") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIProviderError("Provider returned invalid JSON") from exc

    if not isinstance(data, dict):
        raise AIProviderError("Unexpected provider JSON structure")
    return data


def _build_full_system_prompt(language: str, context_summary: Dict[str, Any]) -> str:
    prompt = build_system_prompt(language)
    ctx_block = format_context_for_prompt(context_summary)
    if ctx_block:
        return f"{prompt}\n\n{ctx_block}"
    return prompt


def _call_openai_compatible(
    message: str,
    language: str,
    settings: Settings,
    context_summary: Dict[str, Any],
    history: List[Dict[str, str]],
) -> str:
    endpoint = f"{settings.resolved_ai_base_url}/chat/completions"
    headers: Dict[str, str] = {}
    if settings.has_api_key:
        headers["Authorization"] = f"Bearer {settings.ai_api_key.strip()}"

    messages: List[Dict[str, str]] = [
        {"role": "system", "content": _build_full_system_prompt(language, context_summary)},
    ]
    for item in history[-6:]:
        if item.get("role") in ("user", "assistant") and item.get("content"):
            messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": message})

    payload = {
        "model": settings.resolved_ai_model,
        "temperature": 0.2,
        "max_tokens": 700,
        "messages": messages,
    }

    data = _post_json(endpoint, payload, headers, settings.ai_timeout_seconds)
    choices = data.get("choices") or []
    if not choices or not isinstance(choices[0], dict):
        raise AIProviderError("No completion choices returned")

    content = (choices[0].get("message") or {}).get("content", "")
    if not isinstance(content, str) or not content.strip():
        raise AIProviderError("Empty completion content")
    return content.strip()


def _call_gemini(
    message: str,
    language: str,
    settings: Settings,
    context_summary: Dict[str, Any],
    history: List[Dict[str, str]],
) -> str:
    if not settings.has_api_key:
        raise AIProviderError("Gemini API key is missing")

    model = quote(settings.resolved_ai_model, safe="-_.")
    endpoint = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    )
    headers = {"x-goog-api-key": settings.ai_api_key.strip()}

    contents: List[Dict[str, Any]] = []
    for item in history[-6:]:
        if item.get("role") in ("user", "assistant") and item.get("content"):
            role = "model" if item["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [{"text": item["content"]}]})
    contents.append({"role": "user", "parts": [{"text": message}]})

    payload = {
        "systemInstruction": {
            "parts": [{"text": _build_full_system_prompt(language, context_summary)}]
        },
        "contents": contents,
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 700},
    }

    data = _post_json(endpoint, payload, headers, settings.ai_timeout_seconds)
    candidates = data.get("candidates") or []
    if not candidates or not isinstance(candidates[0], dict):
        raise AIProviderError("No Gemini candidates returned")

    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
    if not text:
        raise AIProviderError("Empty Gemini response text")
    return text


def generate_health_reply(
    message: str,
    language: str,
    settings: Settings,
    session_id: Optional[str] = None,
    reset_context: bool = False,
) -> Dict[str, Any]:
    """Run safety guards, update per-symptom state, and return a focused reply."""
    lang = normalize_language(language)
    safety = check_message_safety(message, lang)
    disclaimer = safety["disclaimer"]
    provider = settings.normalized_ai_provider
    configured = settings.ai_configured

    # Explicit reset via flag OR natural text (unless message has an emergency!)
    if (reset_context or is_reset_request(message)) and safety["category"] != "emergency":
        if session_id:
            session_store.clear(session_id)
        new_id, _ = session_store.get_or_create(None)
        if is_reset_request(message) and not reset_context:
            reset_body = build_reset_response(lang)
            return {
                "session_id": new_id,
                "language": lang,
                "category": "general_info",
                "source": "session_reset",
                "urgent": False,
                "requires_professional_care": False,
                "provider": provider,
                "provider_configured": configured,
                "provider_error": False,
                "topic": None,
                "mode_note": None,
                "escalation_note": None,
                "trusted_sources": [],
                "conversation_context": summarize_context({}, 0),
                "disclaimer": disclaimer,
                "safety_policy": {
                    "independent_diagnosis_allowed": False,
                    "medicine_prescription_allowed": False,
                },
                **reset_body,
            }
        session_id = new_id

    active_session_id, session_data = session_store.get_or_create(session_id)
    prev_turn_count = session_data["turn_count"]
    history = session_data["history"]

    detected_topics = detect_health_topics(message)
    new_slots = extract_slots(message)
    merged_slots, turn_changes = merge_session_state(
        session_data["slots"],
        new_slots,
        prev_turn_count + 1,
        detected_topics,
        message,
    )

    base_meta: Dict[str, Any] = {
        "session_id": active_session_id,
        "language": lang,
        "disclaimer": disclaimer,
        "provider": provider,
        "provider_configured": configured,
        "provider_error": False,
        "topic": merged_slots.get("topic"),
        "intro": None,
        "mode_note": None,
        "escalation_note": None,
        "sections": [],
        "follow_up_questions": [],
        "trusted_sources": [],
        "safety_policy": {
            "independent_diagnosis_allowed": False,
            "medicine_prescription_allowed": False,
        },
    }

    # 1. Highest priority: deterministic emergency keyword guard.
    if safety["category"] == "emergency":
        turn_count = session_store.save_turn(
            active_session_id, merged_slots, message, safety["message"]
        )
        return {
            **base_meta,
            "category": "emergency",
            "source": "safety_guard",
            "urgent": True,
            "requires_professional_care": True,
            "escalation_note": safety["message"],
            "trusted_sources": [
                "Emergency Medical Services (108 / 112 in India)",
                "World Health Organization (WHO)",
            ],
            "conversation_context": summarize_context(merged_slots, turn_count),
            "reply": safety["message"],
        }

    # 2. Diagnosis / prescription refusal guard (preserves earlier safe context).
    if safety["category"] == "diagnosis_or_prescription_request":
        turn_count = session_store.save_turn(
            active_session_id, session_data["slots"], message, safety["message"]
        )
        return {
            **base_meta,
            "category": "diagnosis_or_prescription_request",
            "source": "safety_guard",
            "urgent": False,
            "requires_professional_care": True,
            "trusted_sources": list(TRUSTED_SOURCES[:3]),
            "conversation_context": summarize_context(session_data["slots"], turn_count),
            "reply": safety["message"],
        }

    # 3. Context-aware emergency escalation.
    escalation = evaluate_context_escalation(merged_slots, lang)
    if escalation and escalation["level"] == "emergency":
        turn_count = session_store.save_turn(
            active_session_id, merged_slots, message, escalation["message"]
        )
        return {
            **base_meta,
            "category": "emergency",
            "source": "safety_guard",
            "urgent": True,
            "requires_professional_care": True,
            "escalation_note": escalation["message"],
            "trusted_sources": [
                "Emergency Medical Services (108 / 112 in India)",
                "American Academy of Pediatrics — HealthyChildren",
                "NHS Health A to Z",
            ],
            "conversation_context": summarize_context(merged_slots, turn_count),
            "reply": escalation["message"],
        }

    escalation_note = escalation["message"] if escalation else None
    requires_care = bool(escalation and escalation["requires_professional_care"])

    # 4. Direct conversation recall (does not regenerate guidance).
    if is_recall_request(message):
        recall = build_recall_response(merged_slots, lang)
        turn_count = session_store.save_turn(
            active_session_id, merged_slots, message, recall["reply"]
        )
        return {
            **base_meta,
            **recall,
            "topic": merged_slots.get("topic"),
            "category": "general_info",
            "source": "session_recall",
            "urgent": False,
            "requires_professional_care": requires_care,
            "escalation_note": escalation_note,
            "conversation_context": summarize_context(merged_slots, turn_count),
        }

    has_status_change = prev_turn_count >= 1 and any(
        c.get("has_explicit_change") for c in turn_changes
    )
    context_follow_ups = build_context_follow_ups(
        merged_slots, lang, is_status_update=has_status_change
    )
    prelim_summary = summarize_context(merged_slots, prev_turn_count + 1)

    # 5. External AI provider (if configured) receives full per-symptom state.
    if configured:
        try:
            if provider == "gemini":
                reply_text = _call_gemini(message, lang, settings, prelim_summary, history)
            elif provider == "openai_compatible":
                reply_text = _call_openai_compatible(
                    message, lang, settings, prelim_summary, history
                )
            else:
                raise AIProviderError("Unsupported AI provider")

            turn_count = session_store.save_turn(
                active_session_id, merged_slots, message, reply_text
            )
            return {
                **base_meta,
                "category": "general_info",
                "source": "ai_provider",
                "urgent": False,
                "requires_professional_care": requires_care,
                "escalation_note": escalation_note,
                "follow_up_questions": context_follow_ups,
                "trusted_sources": list(TRUSTED_SOURCES),
                "conversation_context": summarize_context(merged_slots, turn_count),
                "reply": reply_text,
            }
        except AIProviderError as exc:
            logger.warning("AI provider call failed (%s): %s", provider, exc)
            provider_err = True
    else:
        provider_err = False

    # 6. Offline / fallback mode: focused status update when symptoms changed!
    if has_status_change:
        status_resp = build_status_update_response(
            merged_slots, turn_changes, lang, follow_ups=context_follow_ups
        )
        turn_count = session_store.save_turn(
            active_session_id, merged_slots, message, status_resp["reply"]
        )
        return {
            **base_meta,
            **status_resp,
            "topic": merged_slots.get("topic"),
            "category": "general_info",
            "source": "status_update",
            "provider_error": provider_err,
            "urgent": False,
            "requires_professional_care": requires_care,
            "escalation_note": escalation_note,
            "conversation_context": summarize_context(merged_slots, turn_count),
            "disclaimer": get_disclaimer(lang),
        }

    # 7. Default structured multi-symptom guidance for initial/general turns.
    guidance = build_structured_guidance(
        message,
        lang,
        reason="provider_error" if provider_err else "not_configured",
        topic_override=merged_slots.get("topic"),
        active_topics=merged_slots.get("active_topics"),
        context_follow_ups=context_follow_ups,
    )
    turn_count = session_store.save_turn(
        active_session_id, merged_slots, message, guidance["reply"]
    )
    return {
        **base_meta,
        **guidance,
        "topic": merged_slots.get("topic") or guidance["topic"],
        "category": "general_info",
        "source": "fallback",
        "provider_error": provider_err,
        "urgent": False,
        "requires_professional_care": requires_care,
        "escalation_note": escalation_note,
        "conversation_context": summarize_context(merged_slots, turn_count),
        "disclaimer": get_disclaimer(lang),
    }
