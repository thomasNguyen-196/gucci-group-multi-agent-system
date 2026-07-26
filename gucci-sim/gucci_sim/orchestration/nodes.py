import json

from openai import OpenAI

from gucci_sim.config import LLM_API_KEY, LLM_BASE_URL, LLM_CHAT_MODEL
from gucci_sim.agents.base_agent import NPCAgent
from gucci_sim.llm_utils import extract_response_text
from gucci_sim.memory.retriever import MemoryRetriever
from gucci_sim.memory.compactor import should_compact, compact_conversation, apply_compaction
from gucci_sim.orchestration.context import prune_messages
from .state import AgentState


def build_persona_node(agent: NPCAgent, memory: MemoryRetriever | None = None):
    def get_client():
        return OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)

    def persona_node(state: AgentState) -> AgentState:
        context = agent.assemble_context()

        flags = state.get("flags", {})
        directive = flags.get("directive", "")
        if directive:
            context += f"\n\n[SUPERVISOR DIRECTIVE]: {directive}"

        messages = [{"role": "system", "content": context}]

        conv_messages = list(state.get("messages", []))

        # Apply pruning if needed (Tier 1 Stage 1)
        pruned = prune_messages(conv_messages)
        state["did_prune"] = len(pruned) < len(conv_messages)
        conv_messages = pruned

        # Apply compaction if needed (Tier 2)
        if should_compact(conv_messages) and not state.get("compacted"):
            compacted = compact_conversation(conv_messages)
            if compacted:
                conv_messages = apply_compaction(conv_messages, compacted)
                state["compacted"] = compacted
                state["did_compact"] = True

        for msg in conv_messages:
            messages.append(msg)

        has_tool_results = bool(state.get("tool_results"))
        if has_tool_results:
            for tr in state["tool_results"]:
                messages.append({
                    "role": "tool",
                    "tool_call_id": tr["tool_call_id"],
                    "content": json.dumps(tr["output"], ensure_ascii=False),
                })
            state["tool_results"] = []
        else:
            messages.append({"role": "user", "content": state["user_input"]})

        tool_schemas = agent.get_tool_schemas()
        kwargs = {}
        if tool_schemas:
            kwargs["tools"] = tool_schemas
            kwargs["tool_choice"] = "auto"

        client = get_client()
        resp = client.chat.completions.create(
            model=LLM_CHAT_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=4096,  # DeepSeek reasoning needs budget for thinking + output
            **kwargs,
        )

        choice = resp.choices[0]
        content = extract_response_text(choice.message)
        state["response"] = content

        assistant_msg = {"role": "assistant", "content": content or None}

        state["tool_calls"] = None
        if choice.message.tool_calls:
            parsed = []
            for tc in choice.message.tool_calls:
                entry = {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": json.loads(tc.function.arguments),
                }
                parsed.append(entry)

            state["tool_calls"] = parsed
            state.setdefault("tools_invoked", []).extend(
                {"name": p["name"], "arguments": p["arguments"]} for p in parsed
            )
            assistant_msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in choice.message.tool_calls
            ]

        state.setdefault("messages", [])
        if not has_tool_results:
            if not state.get("compacted"):
                state["messages"].append({"role": "user", "content": state["user_input"]})
            state["messages"].append(assistant_msg)

        if memory and not has_tool_results and not state.get("compacted"):
            threshold = state.get("memory_retrieval_threshold", 0.55)
            state["needs_memory"] = _should_retrieve(state["user_input"])
            if state["needs_memory"]:
                state["memory_results"] = memory.query(
                    state["user_input"], threshold=threshold,
                )

        if not has_tool_results:
            state["rapport_delta"] = _compute_rapport_delta(state["user_input"])

        return state

    return persona_node


def build_tool_node(agent: NPCAgent):
    def tool_node(state: AgentState) -> AgentState:
        if not state.get("tool_calls"):
            return state

        executed = set(state.get("executed_tool_keys", []))

        results = []
        for tc in state["tool_calls"]:
            signature = f"{tc['name']}:{json.dumps(tc['arguments'], sort_keys=True)}"
            if signature in executed:
                continue

            executed.add(signature)
            fn = agent.tools.get(tc["name"])
            if fn:
                try:
                    result = fn(**tc["arguments"])
                    results.append({
                        "tool_call_id": tc["id"],
                        "name": tc["name"],
                        "output": result,
                    })
                except Exception as e:
                    results.append({
                        "tool_call_id": tc["id"],
                        "name": tc["name"],
                        "output": {"status": "error", "message": str(e)},
                    })

        state["executed_tool_keys"] = list(executed)
        state["tool_results"] = results
        state["tool_calls"] = None
        return state

    return tool_node


def _should_retrieve(user_input: str) -> bool:
    uncertainty_keywords = [
        "earlier", "before", "previously", "you said", "we discussed",
        "you mentioned", "recall", "remember", "back to",
        "as I said", "as noted",
    ]
    return any(kw in user_input.lower() for kw in uncertainty_keywords)


def _compute_rapport_delta(user_input: str) -> int:
    positive = [
        "understand", "acumen", "market", "business", "practical",
        "brand-specific", "enabling", "mobility", "talent pipeline",
        "good point", "fair", "agree",
    ]
    negative = [
        "synergy", "leverage", "paradigm", "blue-sky", "one-size-fits-all",
        "just", "simply", "easy",
    ]
    text = user_input.lower()
    delta = sum(2 for kw in positive if kw in text)
    delta -= sum(3 for kw in negative if kw in text)
    return max(-15, min(15, delta))
