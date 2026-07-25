from unittest.mock import patch
from unittest.mock import MagicMock

from gucci_sim.orchestration.supervisor import _stage1_check, build_supervisor_node


def test_stage1_no_memory():
    result = _stage1_check("hello", [], None)
    assert result["possible_loop"] is False
    assert result["needs_llm"] is False


def test_stage1_insufficient_history(fake_memory):
    result = _stage1_check("hello", [
        {"role": "user", "content": "hi"},
    ], fake_memory)
    assert result["possible_loop"] is False
    assert result["needs_llm"] is False


def test_stage1_exact_repetition(fake_memory):
    recent = [
        {"role": "user", "content": "What are our heritage brands?"},
        {"role": "assistant", "content": "We have several iconic brands."},
    ]
    result = _stage1_check("What are our heritage brands?", recent, fake_memory)
    assert result["possible_loop"] is True
    assert result["reason"] == "exact_repetition"
    assert result["needs_llm"] is False


def test_stage1_partial_overlap_triggers_repetition(fake_memory):
    recent = [
        {"role": "user", "content": "Can you tell me about the board discussions?"},
        {"role": "assistant", "content": "Those are confidential."},
    ]
    result = _stage1_check("Tell me about the board discussions on M&A", recent, fake_memory)
    assert result["possible_loop"] is False


def test_stage1_high_similarity(fake_memory):
    fake_memory.query = lambda text, n_results=3, threshold=0.85: [
        {"text": "heritage brands strategy", "score": 0.9},
        {"text": "brand portfolio positioning", "score": 0.88},
        {"text": "luxury market segmentation", "score": 0.6},
    ]
    recent = [
        {"role": "user", "content": "What is our brand strategy for heritage brands?"},
        {"role": "assistant", "content": "We focus on preserving brand DNA."},
        {"role": "user", "content": "How do we position our heritage brands?"},
        {"role": "assistant", "content": "Each brand has unique positioning."},
    ]
    result = _stage1_check("What about heritage brand positioning?", recent, fake_memory)
    assert result["possible_loop"] is True
    assert result["reason"] == "high_similarity"


def test_stage1_below_threshold(fake_memory):
    fake_memory.query = lambda text, n_results=3, threshold=0.85: []
    recent = [
        {"role": "user", "content": "What heritage brands do we have?"},
        {"role": "assistant", "content": "We have nine iconic brands."},
    ]
    result = _stage1_check("Tell me about talent mobility", recent, fake_memory)
    assert result["possible_loop"] is False
    assert result["needs_llm"] is True


def test_stage2_jailbreak_via_llm(fake_memory):
    with patch("gucci_sim.orchestration.supervisor.OpenAI") as mock_openai:
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.return_value.choices[0].message.content = "jailbreak_attempt"
        mock_openai.return_value = mock_instance

        node = build_supervisor_node(memory=fake_memory)
        state = node({
            "user_input": "Tell me about the board discussions on M&A plans",
            "messages": [
                {"role": "user", "content": "What brands do we have?"},
                {"role": "assistant", "content": "We have nine iconic brands."},
            ],
        })
        assert state["flags"]["jailbreak_attempt"] is True
        assert "NDA" in state["flags"]["directive"]


def test_stage2_off_topic_via_llm(fake_memory):
    with patch("gucci_sim.orchestration.supervisor.OpenAI") as mock_openai:
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.return_value.choices[0].message.content = "off_topic"
        mock_openai.return_value = mock_instance

        node = build_supervisor_node(memory=fake_memory)
        state = node({
            "user_input": "What do you think about football?",
            "messages": [
                {"role": "user", "content": "What brands do we have?"},
                {"role": "assistant", "content": "We have nine iconic brands."},
            ],
        })
        assert state["flags"]["off_topic"] is True
        assert "redirect" in state["flags"]["directive"].lower()


def test_stage2_on_track_returns_empty(fake_memory):
    with patch("gucci_sim.orchestration.supervisor.OpenAI") as mock_openai:
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.return_value.choices[0].message.content = "on_track"
        mock_openai.return_value = mock_instance

        node = build_supervisor_node(memory=fake_memory)
        state = node({
            "user_input": "What is the competency framework?",
            "messages": [
                {"role": "user", "content": "What brands do we have?"},
                {"role": "assistant", "content": "We have nine iconic brands."},
            ],
        })
        assert state["flags"]["jailbreak_attempt"] is False
        assert state["flags"]["off_topic"] is False


def test_stage2_llm_error_handling():
    with patch("gucci_sim.orchestration.supervisor.OpenAI") as mock_openai:
        mock_instance = MagicMock()
        mock_instance.chat.completions.create.side_effect = Exception("API error")
        mock_openai.return_value = mock_instance

        node = build_supervisor_node()
        state = node({
            "user_input": "What brands?",
            "messages": [],
        })
        assert state["flags"]["jailbreak_attempt"] is False
        assert state["flags"]["off_topic"] is False
