import json

from openai import OpenAI

from gucci_sim.config import (
    LLM_API_KEY, LLM_BASE_URL,
    LLM_REASONING_API_KEY, LLM_REASONING_BASE_URL, LLM_REASONING_MODEL,
    LLM_CHAT_MODEL,
    COMPACTION_THRESHOLD, CONTEXT_LIMIT, RESERVED_OUTPUT, SAFETY_BUFFER,
)
from gucci_sim.llm_utils import extract_response_text, strip_thinking_tags


def _get_reasoning_client():
    return OpenAI(
        api_key=LLM_REASONING_API_KEY or LLM_API_KEY,
        base_url=LLM_REASONING_BASE_URL or LLM_BASE_URL,
    )


def _estimate_tokens(text: str) -> int:
    return len(text) // 4


def should_compact(messages: list[dict]) -> bool:
    if not messages:
        return False

    total = 0
    for msg in messages:
        text = ""
        if isinstance(msg.get("content"), str):
            text += msg["content"]
        if msg.get("tool_calls"):
            text += str(msg["tool_calls"])
        total += _estimate_tokens(text)

    usable = CONTEXT_LIMIT - RESERVED_OUTPUT - SAFETY_BUFFER
    ratio = total / usable
    return ratio >= COMPACTION_THRESHOLD


def compact_conversation(messages: list[dict]) -> dict | None:
    reasoning_model = LLM_REASONING_MODEL or LLM_CHAT_MODEL

    conversation_text = _format_messages_for_compaction(messages)
    prompt = f"""You are a memory compaction system for a corporate leadership simulation.

Analyze the conversation below and produce a structured summary in JSON format ONLY.

Fields:
- decisions_made: list of confirmed business decisions
- open_tensions: unresolved tensions (e.g. brand autonomy vs group mobility)
- pillars_referenced: competency pillars mentioned (Vision, Entrepreneurship, Passion, Trust)
- unresolved_threads: topics raised but not concluded
- rapport_state: the relationship trajectory (improving, stable, declining)
- summary: one-paragraph compression of key discussion points

Conversation:
{conversation_text}

JSON:"""

    try:
        client = _get_reasoning_client()
        resp = client.chat.completions.create(
            model=reasoning_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1024,
            response_format={"type": "json_object"},
        )
        content = extract_response_text(resp.choices[0].message) or "{}"
        content = strip_thinking_tags(content)
        return json.loads(content)
    except Exception:
        return None


def _format_messages_for_compaction(messages: list[dict]) -> str:
    lines = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if role == "system":
            continue
        if role == "tool":
            continue
        if msg.get("tool_calls"):
            content = content or "[called tool]"
        lines.append(f"{role}: {content[:300]}")
    return "\n".join(lines[-20:])


def apply_compaction(messages: list[dict], compacted: dict) -> list[dict]:
    if not compacted:
        return messages

    last_2 = [m for m in messages[-2:] if m.get("role") in ("user", "assistant")]

    summary_text = json.dumps(compacted, ensure_ascii=False)

    compacted_msg = {
        "role": "system",
        "content": (
            "The following is a compressed history of the conversation so far. "
            "Use it as context for the current turn. "
            "The last 2 turns are preserved verbatim after this block.\n\n"
            f"[COMPACTED HISTORY]: {summary_text}"
        ),
    }

    result = [compacted_msg] + last_2
    return result
