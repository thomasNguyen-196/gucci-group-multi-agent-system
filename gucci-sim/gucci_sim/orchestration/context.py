from gucci_sim.config import CONTEXT_LIMIT, RESERVED_OUTPUT, SAFETY_BUFFER


def _estimate_tokens(text: str) -> int:
    return len(text) // 4


def _count_messages_tokens(messages: list[dict]) -> int:
    total = 0
    for msg in messages:
        text = ""
        if isinstance(msg.get("content"), str):
            text += msg["content"]
        if msg.get("tool_calls"):
            for tc in msg["tool_calls"]:
                text += tc.get("function", {}).get("arguments", "")
        total += _estimate_tokens(text)
    return total


def should_prune_messages(messages: list[dict]) -> bool:
    if not messages:
        return False
    usable = CONTEXT_LIMIT - RESERVED_OUTPUT - SAFETY_BUFFER
    current = _count_messages_tokens(messages)
    return current >= usable


def prune_messages(messages: list[dict], keep_last_n: int = 2) -> list[dict]:
    if not should_prune_messages(messages):
        return messages

    tool_result_indices = [
        i for i, m in enumerate(messages) if m.get("role") in ("tool",)
    ]

    tool_assistant_indices = [
        i for i, m in enumerate(messages)
        if m.get("role") == "assistant" and m.get("tool_calls")
    ]

    indices_to_drop = set()

    # Stage 1: Drop oldest tool results and their immediate assistant tool calls
    for idx in tool_result_indices[:max(1, len(tool_result_indices) // 2)]:
        indices_to_drop.add(idx)

    remaining = [
        m for i, m in enumerate(messages) if i not in indices_to_drop
    ]

    if should_prune_messages(remaining):
        # Stage 2: Drop oldest assistant tool calls
        for idx in tool_assistant_indices[:max(1, len(tool_assistant_indices) // 2)]:
            if idx not in indices_to_drop:
                indices_to_drop.add(idx)

        remaining = [
            m for i, m in enumerate(messages) if i not in indices_to_drop
        ]

    return remaining
