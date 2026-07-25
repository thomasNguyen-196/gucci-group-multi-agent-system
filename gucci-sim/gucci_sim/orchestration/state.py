from typing import TypedDict, Any


class AgentState(TypedDict):
    user_input: str
    messages: list[dict]
    response: str
    tool_calls: list[dict] | None
    tool_results: list[dict]
    tools_invoked: list[dict]
    rapport_delta: int
    needs_memory: bool
    memory_retrieval_threshold: float
    memory_results: list[dict]
    flags: dict[str, bool]
    compacted: dict | None
    did_compact: bool
    did_prune: bool
    executed_tool_keys: list[str]
