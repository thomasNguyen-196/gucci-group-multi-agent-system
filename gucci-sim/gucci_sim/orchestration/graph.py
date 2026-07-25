from langgraph.graph import StateGraph, END

from gucci_sim.agents.base_agent import NPCAgent
from gucci_sim.memory.retriever import MemoryRetriever
from .state import AgentState
from .nodes import build_persona_node, build_tool_node
from .supervisor import build_supervisor_node


NORMAL_THRESHOLD = 0.55
LOWERED_THRESHOLD = 0.35


def build_graph(agent: NPCAgent, memory: MemoryRetriever | None = None):
    workflow = StateGraph(AgentState)

    supervisor_node = build_supervisor_node(memory)
    persona_node = build_persona_node(agent, memory)
    tool_node = build_tool_node(agent)

    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("persona", persona_node)
    workflow.add_node("tools", tool_node)

    workflow.set_entry_point("supervisor")

    def after_supervisor(state: AgentState) -> str:
        flags = state.get("flags", {})

        if flags.get("possible_loop"):
            state["memory_retrieval_threshold"] = LOWERED_THRESHOLD
        else:
            state["memory_retrieval_threshold"] = NORMAL_THRESHOLD

        return "persona"

    def after_persona(state: AgentState) -> str:
        if state.get("tool_calls"):
            return "tools"
        return END

    workflow.add_edge("supervisor", "persona")
    workflow.add_conditional_edges("persona", after_persona)
    workflow.add_edge("tools", "persona")

    return workflow.compile()
