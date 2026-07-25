import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


class FakeMemory:
    def query(self, text, n_results=3, threshold=0.85):
        return []

    def store(self, text, metadata=None):
        pass


@pytest.fixture
def fake_memory():
    return FakeMemory()


@pytest.fixture
def mock_openai():
    with patch("gucci_sim.orchestration.supervisor.OpenAI") as p:
        mock_instance = MagicMock()
        p.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_openai_compactor():
    with patch("gucci_sim.memory.compactor.OpenAI") as p:
        mock_instance = MagicMock()
        p.return_value = mock_instance
        yield mock_instance
