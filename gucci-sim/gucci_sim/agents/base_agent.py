from pathlib import Path

from gucci_sim.config import PERSONA_FILES, SHARED_SKILLS, PERSONA_SKILLS


def read_file(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


class NPCAgent:
    def __init__(self, persona_id: str):
        self.persona_id = persona_id
        self.rapport_score = 50
        self.tools: dict[str, callable] = {}
        self.conversation_history: list[dict] = []
        self.last_tool_calls: list[dict] | None = None

    def load_skills(self) -> str:
        parts = []

        for skill_path in SHARED_SKILLS:
            parts.append(read_file(skill_path))

        persona_skills = PERSONA_SKILLS.get(self.persona_id, [])
        for skill_path in persona_skills:
            parts.append(read_file(skill_path))

        return "\n\n---\n\n".join(parts)

    def assemble_context(self, conversation_history: list[dict] | None = None) -> str:
        prompt = read_file(PERSONA_FILES[self.persona_id])
        skills = self.load_skills()
        rapport_line = (
            f"\n\n[Rapport: {self.rapport_score}/100 — "
            f"{'receptive' if self.rapport_score >= 60 else 'guarded' if self.rapport_score >= 35 else 'resistant'}]"
        )

        context = f"{prompt}\n\n{skills}{rapport_line}"

        if conversation_history:
            history_str = "\n".join(
                f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}"
                for m in conversation_history[-6:]
            )
            context += f"\n\n--- Recent conversation ---\n{history_str}"

        return context

    def update_rapport(self, delta: int):
        self.rapport_score = max(0, min(100, self.rapport_score + delta))

    def reset(self):
        self.rapport_score = 50
        self.conversation_history = []
        self.last_tool_calls = None

    def register_tool(self, name: str, fn: callable):
        self.tools[name] = fn

    def get_tool_schemas(self) -> list[dict]:
        return []
