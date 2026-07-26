import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent.parent

PROMPTS_DIR = ROOT / "prompts"
SKILLS_DIR = ROOT / "skills"

PERSONA_FILES = {
    "ceo": PROMPTS_DIR / "gucci-ceo-system-prompt.md",
    "chro": PROMPTS_DIR / "gucci-chro-system-prompt.md",
    "regional_manager": PROMPTS_DIR / "gucci-regional-manager-system-prompt.md",
}

SHARED_SKILLS = [
    SKILLS_DIR / "group_dna.md",
    SKILLS_DIR / "competency_framework.md",
    SKILLS_DIR / "org_structure.md",
]

PERSONA_SKILLS = {
    "ceo": [SKILLS_DIR / "strategic_priorities.md"],
    "chro": [SKILLS_DIR / "hr_mandate_detail.md"],
    "regional_manager": [SKILLS_DIR / "rollout_case_context.md"],
}

CHROMA_HOST = os.getenv("CHROMA_HOST", "localhost")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8001"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "gucci_memory")

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "qwen3-embedding:0.6b")

LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_CHAT_MODEL = os.getenv("LLM_CHAT_MODEL", "gpt-4o-mini")
LLM_REASONING_API_KEY = os.getenv("LLM_REASONING_API_KEY", "")
LLM_REASONING_BASE_URL = os.getenv("LLM_REASONING_BASE_URL", "")
LLM_REASONING_MODEL = os.getenv("LLM_REASONING_MODEL", "")

COMPACTION_THRESHOLD = float(os.getenv("COMPACTION_THRESHOLD", "0.70"))
COMPACTION_INTERVAL = int(os.getenv("COMPACTION_INTERVAL", "10"))
CONTEXT_LIMIT = int(os.getenv("CONTEXT_LIMIT", "8192"))
RESERVED_OUTPUT = int(os.getenv("RESERVED_OUTPUT", "1024"))
SAFETY_BUFFER = int(os.getenv("SAFETY_BUFFER", "512"))

SUPERVISOR_SIMILARITY_THRESHOLD = float(os.getenv("SUPERVISOR_SIMILARITY_THRESHOLD", "0.85"))
