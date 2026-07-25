import argparse

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import openai

from gucci_sim.agents.ceo_agent import CEOPersona
from gucci_sim.memory.retriever import MemoryRetriever
from gucci_sim.orchestration.graph import build_graph

app = FastAPI(title="Gucci Group Simulation — CEO Prototype")

ceo = CEOPersona()
memory = MemoryRetriever()
graph = build_graph(ceo, memory)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    response: str
    rapport_score: int
    tool_calls_used: list[dict] | None = None
    memory_hit: bool = False
    supervisor_flags: dict | None = None
    did_compact: bool = False
    did_prune: bool = False


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    initial_state: dict = {
        "user_input": req.message.strip(),
        "messages": list(ceo.conversation_history),
        "response": "",
        "tool_calls": None,
        "tool_results": [],
        "tools_invoked": [],
        "rapport_delta": 0,
        "needs_memory": False,
        "memory_retrieval_threshold": 0.55,
        "memory_results": [],
        "flags": {},
        "compacted": None,
        "did_compact": False,
        "did_prune": False,
        "executed_tool_keys": [],
    }

    try:
        result = graph.invoke(initial_state)
    except openai.OpenAIError as e:
        raise HTTPException(
            status_code=503,
            detail=f"LLM unavailable: {e}",
        )

    ceo.update_rapport(result.get("rapport_delta", 0))
    ceo.conversation_history = result.get("messages", [])[-20:]

    flags = result.get("flags", {})

    # Store key points in memory
    response_text = result.get("response", "")
    if len(response_text) > 20:
        meta = {
            "persona": "ceo",
            "user_input": req.message.strip()[:100],
        }
        if flags.get("possible_loop"):
            meta["supervisor_event"] = "possible_loop"
        if flags.get("off_topic"):
            meta["supervisor_event"] = "off_topic"
        memory.store(f"CEO said: {response_text[:200]}", meta)

    return ChatResponse(
        response=result.get("response", ""),
        rapport_score=ceo.rapport_score,
        tool_calls_used=result.get("tools_invoked") or None,
        memory_hit=bool(result.get("memory_results")),
        supervisor_flags={
            k: v for k, v in flags.items() if v and k != "directive"
        } or None,
        did_compact=result.get("did_compact", False),
        did_prune=result.get("did_prune", False),
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "persona": "ceo",
        "rapport_score": ceo.rapport_score,
        "memory_count": memory.count(),
    }


@app.get("/rapport")
def get_rapport():
    return {"rapport_score": ceo.rapport_score, "state": _rapport_state()}


@app.post("/reset")
def reset():
    global ceo, graph
    ceo = CEOPersona()
    graph = build_graph(ceo, memory)
    return {"status": "reset", "rapport_score": ceo.rapport_score, "history_cleared": True}


def _rapport_state() -> str:
    if ceo.rapport_score >= 60:
        return "receptive"
    elif ceo.rapport_score >= 35:
        return "guarded"
    return "resistant"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    uvicorn.run("gucci_sim.app:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
