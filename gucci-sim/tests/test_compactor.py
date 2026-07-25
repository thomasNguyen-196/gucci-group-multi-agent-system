import json
from unittest.mock import MagicMock, patch

from gucci_sim.memory.compactor import (
    should_compact,
    compact_conversation,
    apply_compaction,
    _format_messages_for_compaction,
    _estimate_tokens,
)


def test_estimate_tokens():
    assert _estimate_tokens("hello world") == 2
    assert _estimate_tokens("") == 0


def test_should_compact_empty():
    assert should_compact([]) is False


def test_should_compact_below_threshold():
    msgs = [{"role": "user", "content": "hello"}]
    assert should_compact(msgs) is False


def test_should_compact_at_threshold():
    from gucci_sim.config import COMPACTION_THRESHOLD, CONTEXT_LIMIT, RESERVED_OUTPUT, SAFETY_BUFFER
    usable = CONTEXT_LIMIT - RESERVED_OUTPUT - SAFETY_BUFFER
    target = int(usable * (COMPACTION_THRESHOLD + 0.05)) * 4
    msgs = [{"role": "user", "content": "x" * target}]
    assert should_compact(msgs) is True


def test_format_messages_filters_system_and_tool():
    msgs = [
        {"role": "system", "content": "You are a simulation."},
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi there"},
        {"role": "tool", "content": '{"result": "ok"}'},
    ]
    result = _format_messages_for_compaction(msgs)
    assert "system:" not in result
    assert "tool:" not in result
    assert "user: Hello" in result
    assert "assistant: Hi there" in result


def test_format_messages_with_tool_calls():
    msgs = [
        {"role": "assistant", "content": "", "tool_calls": [{"id": "1"}]},
        {"role": "user", "content": "Hello"},
    ]
    result = _format_messages_for_compaction(msgs)
    assert "[called tool]" in result


def test_format_messages_truncates_long():
    msgs = [{"role": "user", "content": "x" * 500}]
    result = _format_messages_for_compaction(msgs)
    assert len(result) < 350


def test_apply_compaction_none():
    msgs = [{"role": "user", "content": "hello"}]
    assert apply_compaction(msgs, None) is msgs


def test_apply_compaction_empty():
    msgs = [{"role": "user", "content": "hello"}]
    assert apply_compaction(msgs, {}) is msgs


def test_apply_compaction_structure():
    compacted = {
        "decisions_made": ["Focus on brand DNA"],
        "open_tensions": ["Brand autonomy vs group mobility"],
        "pillars_referenced": ["Vision", "Trust"],
        "unresolved_threads": ["Talent pipeline"],
        "rapport_state": "improving",
        "summary": "Discussed brand strategy.",
    }
    msgs = [
        {"role": "user", "content": "Tell me about heritage brands"},
        {"role": "assistant", "content": "We have several luxury houses."},
    ]
    result = apply_compaction(msgs, compacted)
    assert len(result) == 3
    assert result[0]["role"] == "system"
    assert "[COMPACTED HISTORY]" in result[0]["content"]
    assert json.dumps(compacted, ensure_ascii=False) in result[0]["content"]


def test_compact_conversation_success():
    with patch("gucci_sim.memory.compactor.OpenAI") as mock_openai:
        expected = {
            "decisions_made": ["Test decision"],
            "open_tensions": [],
            "pillars_referenced": [],
            "unresolved_threads": [],
            "rapport_state": "stable",
            "summary": "Test conversation.",
        }
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.return_value.choices[0].message.content = json.dumps(expected)
        mock_openai.return_value = mock_instance

        msgs = [
            {"role": "user", "content": "What is our strategy?"},
            {"role": "assistant", "content": "We focus on heritage."},
        ]
        result = compact_conversation(msgs)
        assert result == expected


def test_compact_conversation_api_error():
    with patch("gucci_sim.memory.compactor.OpenAI") as mock_openai:
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.side_effect = Exception("API error")
        mock_openai.return_value = mock_instance

        msgs = [{"role": "user", "content": "hello"}]
        result = compact_conversation(msgs)
        assert result is None
