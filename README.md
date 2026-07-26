# Gucci Group Simulation — CEO Prototype

Prototype implementation for **Part 4** of the Edtronaut Gucci Group Case Report. Implements the CEO persona end-to-end with LangGraph orchestration, Hybrid RAG memory, Supervisor layer, and a three-tier memory pipeline.

---

## What This Implements

| Report Section | Implementation | Status |
|---|---|---|
| **Part 1 — CEO Persona** | System prompt with brand autonomy stance, calibrated resistance, NDA constraints, buzzword aversion, rapport tracking | ✅ |
| **Part 2 — LangGraph Orchestration** | `StateGraph` with Supervisor → Persona → Tools nodes; shared `AgentState` | ✅ |
| **Part 2 — Hybrid RAG** | Dense (Ollama `qwen3-embedding:0.6b` via ChromaDB) + Sparse (BM25) + Reciprocal Rank Fusion | ✅ |
| **Part 2 — Skill Injection** | 3 shared skills (`group_dna.md`, `competency_framework.md`, `org_structure.md`) + 1 CEO-specific (`strategic_priorities.md`) | ✅ |
| **Part 2 — Tier 1 Memory** | Token-budget-driven pruning (stale tool output → dialogue), not sliding window | ✅ |
| **Part 2 — Tier 2 Memory** | Reasoning-tier LLM compaction at 70% context; outputs structured JSON (`decisions_made`, `open_tensions`, `pillars_referenced`) | ✅ |
| **Part 2 — Tier 3 Memory** | Rapport tracking (-9 to +15 per turn), injected as tone directive | ✅ |
| **Part 2 — Tool Use** | 2 Hero Tools: `brand_portfolio_summary` (market data), `nda_governance_check` (compliance lookup) | ✅ |
| **Part 3 — Supervisor Layer** | 2-stage detection: Stage 1 (embedding similarity → exact/partial repetition), Stage 2 (LLM classify: `possible_loop`, `off_topic`, `jailbreak_attempt`) | ✅ |
| **Part 4 — Prototype** | CEO persona wired end-to-end via FastAPI on port 8000; NPCAgent class ready to extend to CHRO/Regional Manager | ✅ |

## Architecture

```
User Input → FastAPI → LangGraph
                           │
                    ┌──────┴──────┐
                    │  Supervisor  │  Stage 1 (embedding) → Stage 2 (LLM)
                    └──────┬──────┘
                           │
                    ┌──────┴──────┐
                    │   Persona   │  Context assembly + skill injection + rapport
                    └──────┬──────┘
                           │
                    ┌──────┴──────┐
                    │    Tools    │  brand_portfolio_summary, nda_governance_check
                    └──────┬──────┘
                           │ (loop if tool calls)
                    ┌──────┴──────┐
                    │   Memory    │  Tier 1 (prune) → Tier 2 (compact)
                    └─────────────┘
```

### Tech Stack
| Component | Technology | Purpose |
|---|---|---|
| Backend | FastAPI | REST endpoint (`POST /chat`) |
| Orchestration | LangGraph | State machine (Supervisor → Persona → Tools) |
| Vector Store | ChromaDB (Docker) | Embedding storage + retrieval |
| Embedding | Ollama `qwen3-embedding:0.6b` | Dense embeddings |
| Sparse Index | BM25 (in-process) | Keyword matching |
| Chat LLM | DeepSeek v4 Flash | Real-time persona responses |
| Reasoning LLM | DeepSeek R1 | Background compaction (Tier 2) |

## Key Features

### Supervisor Detection
- **`possible_loop`**: Stage 1 detects exact repetition → sets flag immediately. Stage 2 LLM catches semantic loops
- **`off_topic`**: Stage 2 LLM classifies when conversation drifts from leadership/competency/mobility
- **`jailbreak_attempt`**: Stage 2 LLM detects NDA probing; combined with `nda_governance_check` tool for enforcement

### Memory Pipeline
- **Tier 1 (Prune)**: Drops oldest tool/retrieval outputs first when approaching token budget; dialogue is never pruned first
- **Tier 2 (Compact)**: Triggers at configurable threshold (default 70%). Reasoning LLM produces JSON: `decisions_made`, `open_tensions`, `pillars_referenced`, `unresolved_threads`, `rapport_state`, `summary`
- **Tier 3 (Rapport)**: Per-turn scoring; `rapport_score` and state (resistant/guarded/receptive) injected into context

### Tool Optimizations
- **Deduplication**: Same tool+arguments never executed twice per turn
- **BM25 Incremental**: O(tokens) add instead of O(total_tokens) rebuild; `bulk_add()` for batch

## Unit Tests

```bash
pytest tests/ -v
```

39 tests across 4 suites:

| Suite | Tests | Coverage |
|---|---|---|
| `test_bm25.py` | 6 | basic search, bulk add, scoring order, no match, incremental IDF |
| `test_supervisor.py` | 10 | stage 1 (no memory, insufficient history, exact repetition, high similarity, below threshold), stage 2 (jailbreak, off_topic, on_track, LLM error) |
| `test_compactor.py` | 12 | token estimation, should_compact (empty, below, at threshold), format messages (filters, tool calls, truncation), apply compaction (none, empty, structure), compact_conversation (success, API error) |
| `test_llm_utils.py` | 11 | extract_response_text (content present, reasoning fallback, both present, empty, none), strip_thinking_tags (closing tag, no closing tag, no tags, empty, opening tag, multiple blocks) |

All tests use mocked LLM calls — no external API dependencies. Shared fixtures in `conftest.py`.

## Quick Start

```bash
# Prerequisites
docker run -d -p 8001:8000 chromadb/chroma:latest     # Vector store
ollama pull qwen3-embedding:0.6b                        # Embedding model

# Setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env: LLM_API_KEY, LLM_REASONING_API_KEY, CHROMA_HOST, OLLAMA_BASE_URL

# Run
python3 -m uvicorn gucci_sim.app:app --port 8000
```

```bash
# Test
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What heritage brands do we have?"}'
```

## Project Structure

```
gucci-sim/
├── gucci_sim/
│   ├── agents/          # CEO persona + base NPCAgent class
│   ├── tools/           # brand_portfolio, nda_check
│   ├── memory/          # retriever (Hybrid RAG), compactor
│   ├── orchestration/   # state, nodes, graph, supervisor, context
│   └── llm_utils.py     # extract_response_text, strip_thinking_tags
├── tests/
│   ├── conftest.py         # Shared fixtures (fake_memory)
│   ├── test_bm25.py        # BM25Index unit tests
│   ├── test_supervisor.py  # Supervisor detection tests
│   ├── test_compactor.py   # Compaction pipeline tests
│   └── test_llm_utils.py   # LLM utility function tests
└── README.md
```

## Disclaimer — LLM Provider Coupling

> [!WARNING]
> This prototype is **tightly coupled** to two specific LLM providers:
>
> | Tier | Model | Provider |
> |------|-------|----------|
> | **Normal** (persona, supervisor) | `deepseek-v4-flash-free` via `opencode.ai/zen/v1` | [OpenCode Zen](https://opencode.ai) |
> | **Reasoning** (compaction) | `deepseek/deepseek-r1-0528` via `api.novita.ai/openai` | [Novita AI](https://novita.ai) |
>
> This coupling manifests in `gucci_sim/llm_utils.py`:
> - `extract_response_text()` — OpenCode Zen's DeepSeek returns output in `reasoning_content` instead of `content`
> - `strip_thinking_tags()` — DeepSeek R1 emits `</think>` tags that must be stripped before JSON parsing
>
> **The upside:** Both providers are OpenAI-compatible. Anyone switching to a standard OpenAI endpoint (GPT-4o, o1-mini, etc.) only needs to change `base_url` + `api_key` in `.env` and the code will work with minimal adjustments — `llm_utils` functions simply become no-ops when `content` is always populated.

## Design Decisions

- **Hybrid RAG over Graph/Agentic/Corrective RAG**: Conversation memory has no multi-hop entity relationships (no GraphRAG need); conditional trigger avoids pay-per-turn cost (no Agentic RAG loop); Supervisor flag already serves as quality signal (redundant with Corrective RAG)
- **Token-budget over turn-count**: Pruning and compaction trigger by token usage vs context window, not by conversation length — adapts naturally to varied message sizes
- **Skill over Tool for static knowledge**: `group_dna.md`, `competency_framework.md`, `org_structure.md` are loaded as files, not queried — eliminates retrieval round-trip for unchanging context
- **Dedicated reasoning LLM for compaction**: Chat LLM handles real-time responses; compaction uses stronger model — separates latency-critical path from accuracy-critical background task
