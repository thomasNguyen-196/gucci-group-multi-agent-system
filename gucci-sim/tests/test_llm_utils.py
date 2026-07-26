from openai.types.chat import ChatCompletionMessage

from gucci_sim.llm_utils import extract_response_text, strip_thinking_tags


class TestExtractResponseText:
    def test_content_present(self):
        msg = ChatCompletionMessage(role="assistant", content="Hello world")
        assert extract_response_text(msg) == "Hello world"

    def test_reasoning_content_fallback(self):
        msg = ChatCompletionMessage(role="assistant", content="")
        msg.reasoning_content = "Thinking step by step"
        assert extract_response_text(msg) == "Thinking step by step"

    def test_both_present_prioritizes_content(self):
        msg = ChatCompletionMessage(role="assistant", content="Final answer")
        msg.reasoning_content = "Thinking step by step"
        assert extract_response_text(msg) == "Final answer"

    def test_both_empty_returns_empty(self):
        msg = ChatCompletionMessage(role="assistant", content="")
        assert extract_response_text(msg) == ""

    def test_content_none(self):
        msg = ChatCompletionMessage(role="assistant", content=None)
        assert extract_response_text(msg) == ""


class TestStripThinkingTags:
    def test_with_closing_tag(self):
        content = "<think>...thinking...</think></thinking>Output text"
        assert strip_thinking_tags(content) == "Output text"

    def test_no_closing_tag(self):
        content = "<think>Thinking without closing tag"
        assert strip_thinking_tags(content) == "Thinking without closing tag"

    def test_no_tags(self):
        content = "Normal output without think tags"
        assert strip_thinking_tags(content) == "Normal output without think tags"

    def test_empty_string(self):
        assert strip_thinking_tags("") == ""

    def test_only_opening_tag(self):
        content = "<think>"
        assert strip_thinking_tags(content) == ""

    def test_multiple_think_blocks(self):
        content = "<think>first</think></thinking><think>second</think></thinking>Final output"
        result = strip_thinking_tags(content)
        assert "first" not in result  # first block stripped
