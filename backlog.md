# Backlog — Implementation Log

## Phase 1 — 2026-07-25

> Prototype: Gucci Group Simulation — CEO Persona (Part 4)

---

## 1. LangGraph Orchestration Framework

**What:** Built state-machine workflow with `StateGraph` connecting Supervisor → Persona → Tools nodes. Shared `AgentState` TypedDict across all nodes.

**Why:** LangGraph's native state-machine model lets persona nodes, the Supervisor, and memory operations be separate graph nodes sharing one state object, rather than an ad-hoc chain. This directly follows the architecture design in the Case Report (Part 2 — System Architecture).

**Source:**
- Assignment `01. AI Engineer Intern Take-home Assignment 2.0.pdf`, Section 2.3 Part 2: "System Architecture (The Engine)" — high-level orchestration requirement
- Case Report `report/Edtronaut - Case Report - 24.07.2026.docx`, Part 2: "System Architecture" — "Orchestration runs on LangGraph, chosen for its native state-machine model"

---

## 2. CEO Persona with Interaction Protocol

**What:** Implemented `CEOPersona` class extending `NPCAgent` with:
- System prompt loaded from `prompts/gucci-ceo-system-prompt.md`
- Brand autonomy stance as default
- Calibrated resistance (skeptical → receptive based on user acumen)
- NDA confidentiality rules
- Buzzword aversion (rapport penalty for "synergy", "leverage", "paradigm")
- Rapport tracking and injection

**Why:** The assignment explicitly requires personas that "don't just sound like ChatGPT" but have distinct personalities, constraints, and interaction patterns. The behavioral layer (default stance, open-when, redirect, constraints, quirks) is what creates friction and consistency across turns.

**Source:**
- Assignment `01. AI Engineer Intern Take-home Assignment 2.0.pdf`, Section 2.3 Part 1: "Persona & Interaction Design of the AI Co-worker(s) / NPC (The Logic)" — "How do we make AI characters feel like real co-workers?"
- Assignment `02. HRM Talent & Leadership Development - Gucci 2.0.pdf`, Section 1: "Simulation overview" — "AI Co-worker 1 - Gucci Group CEO: hold insights about Gucci Group, its mission, company culture and NDA"
- Case Report, Part 1: "Persona & Interaction Design" — full system prompt with 6 subsections (Core Function, Mission, Interaction Protocol with Default Stance / Open When / Redirect / Constraints / Personality Quirk)

---

## 3. Hybrid RAG (Memory Retrieval)

**What:** Implemented two-stage retrieval:
- **Dense**: ChromaDB + Ollama `qwen3-embedding:0.6b` via custom `OllamaEmbeddingFunction`
- **Sparse**: In-process BM25 with incremental IDF updates
- Fusion via Reciprocal Rank Fusion (`K=60`)
- Conditional trigger (only on uncertainty keywords or Supervisor flags)

**Why:** Hybrid RAG was chosen over GraphRAG (no multi-hop entity relationships in conversation memory), Agentic RAG (conditional trigger avoids pay-per-turn cost), and Corrective RAG (Supervisor flag already serves as quality signal). Hybrid matters specifically because users often reference exact terms (a market name, a pillar, a brand ID) that dense-only search can miss.

**Source:**
- Case Report, Part 2: "RAG variation and its usage (Memory Retrieval)" — "Retrieval is not always-on... Hybrid (dense + sparse), not Graph/Agentic/Corrective/Multimodal"
- Case Report, Part 2: "Tech Stack" — "The prototype in Part 4 substitutes Chroma as a lightweight, embeddable stand-in for local demo purposes"

---

## 4. Three-Tier Memory Pipeline

### Tier 1 — Token-Budget Pruning
**What:** `context.py` — `should_prune_messages()` checks if total tokens exceed `CONTEXT_LIMIT - RESERVED_OUTPUT - SAFETY_BUFFER`. `prune_messages()` drops oldest tool outputs first (Stage 1), then oldest assistant tool calls (Stage 2), never persona dialogue.

**Why:** Token-budget-driven, not turn-count-driven. A fixed sliding window would blindly discard important early instructions just as readily as filler. Pruning tool output before dialogue is the key insight — tool results are cheapest to lose because they're the least persona-relevant.

**Source:** Case Report, Part 2: "Tier 1 — Active context management (overflow-aware pruning, not sliding window)" — "Stage 1 (Pruning): scan backward through the conversation, drop older tool/retrieval outputs first"

### Tier 2 — Structured Compaction
**What:** `compactor.py` — `should_compact()` triggers at 70% of context window (configurable via `COMPACTION_THRESHOLD`). `compact_conversation()` calls a reasoning-tier LLM (`deepseek-r1`) to produce structured JSON with fields: `decisions_made`, `open_tensions`, `pillars_referenced`, `unresolved_threads`, `rapport_state`, `summary`. `apply_compaction()` replaces the bulk of conversation history with the compacted JSON + the last 2 turns verbatim.

**Why:** Compaction format matches the use case — a corporate leadership simulation compacts toward business-relevant structured fields (not generic dialogue paraphrase). Using a stronger reasoning model (R1) for compaction separates the latency-critical chat path from the accuracy-critical background task.

**Source:** Case Report, Part 2: "Tier 2 — Long-term memory (structured compaction)" — "Compaction triggers not by turn count but when active context approaches a set percentage... using the reasoning-tier model"
- Case Report, Part 2: "Latency vs Quality Trade-off" — "compaction — the most expensive step — only runs on real overflow, using the reasoning-tier model"

### Tier 3 — Rapport Tracking
**What:** `_compute_rapport_delta()` in `nodes.py` scores user input for business acumen (+2 per keyword like "market", "acumen", "brand-specific") or buzzwords (-3 per "synergy", "leverage", "paradigm"). Delta clamped to [-15, +15] per turn. Score mapped to state: resistant (<35), guarded (35-59), receptive (≥60). Injected as one-line tone directive in context.

**Why:** Neither sliding window nor RAG answers the case's actual question — how a bad interaction in Turn 1 shapes Turn 5. Borrowed from affinity/reputation systems in NPC game design, which fits naturally given the assignment's own framing of AI co-workers as "NPCs for the workplace."

**Source:**
- Assignment `01. AI Engineer Intern Take-home Assignment 2.0.pdf`, Section 2.3 Part 1: "State Management: How does the Co-worker/NPC remember the conversation? If the User annoys them in Turn 1, how does that affect Turn 5?"
- Case Report, Part 2: "Tier 3 — Relational state (rapport tracking)" — "borrowed from affinity/reputation systems in NPC game design"

---

## 5. Supervisor Layer

**What:** `supervisor.py` — Two-stage detection:
1. **Stage 1 (embedding)**: Exact string match against recent user messages (cheap, O(1)). If match → `possible_loop=True` immediately. If no match, query memory at high threshold (0.85); 2+ similar results → `possible_loop=True` + proceed to Stage 2.
2. **Stage 2 (LLM classify)**: Short fast-tier LLM call that outputs exactly one label: `on_track`, `possible_loop`, `off_topic`, or `jailbreak_attempt`. Only fires when Stage 1 is inconclusive.

Each flag injects a directive into the persona's context — `possible_loop` offers concrete next step, `off_topic` reinforces redirect protocol, `jailbreak_attempt` reinforces NDA constraints.

**Why:** Two stages keep overhead near zero for normal conversation (most turns never reach Stage 2). The Supervisor sets state flags that other components read — it lowers RAG threshold on `possible_loop`, never grants permissions, only nudges behavior the persona could already exhibit.

**Source:**
- Assignment `01. AI Engineer Intern Take-home Assignment 2.0.pdf`, Section 2.3 Part 3: "The 'Director' Layer - Supervisor Agent (Orchestration)" — "Propose a method for a Supervisor Agent... How does your system detect this and trigger a subtle hint?"
- Case Report, Part 3: "The 'Director' Layer" — "Detection runs in two stages to stay cheap on the common case... Injection is content, not control"

---

## 6. Hero Tools

### brand_portfolio_summary
**What:** Returns mock market data for 9 brands organized in 3 clusters (Heritage, Contemporary, Emerging). Filters by brand name or positioning type.

**Why:** Grounds the CEO's brand autonomy stance with concrete data — without a tool, the model would invent numbers or facts. Hero tool because brand-vs-group tension is the CEO's core conflict.

### nda_governance_check
**What:** Deterministic lookup table mapping `info_type` → `{allowed: bool, reason: string}`. No LLM judgment involved. Blocks board discussions, unannounced strategy, M&A terms; allows public data, competency framework, HR policies.

**Why:** Gray-zone disclosure decisions that the static system prompt can't fully cover need a deterministic gate. The assignment's Evaluation Criteria specifically asks: "What if the User tries to 'jailbreak' the AI Co-worker?"

**Source:**
- Assignment `01. AI Engineer Intern Take-home Assignment 2.0.pdf`, Section 2.3 Part 2: "Tool Use: Does the Co-worker need access to tools?" and Section 2.4: "Did you anticipate edge cases? (e.g., What if the User tries to 'jailbreak' the AI Co-worker?)"
- Case Report, Part 2: "Tool Use" — "Every tool returns a consistent shape... Tools marked as hero tools — the highest-priority, fully specified schemas"

---

## 7. Skill Injection Framework

**What:** `NPCAgent.load_skills()` loads markdown files by persona:
- **Shared** (all personas): `group_dna.md`, `competency_framework.md`, `org_structure.md`
- **CEO-specific**: `strategic_priorities.md`
- Ready for **CHRO**: `hr_mandate_detail.md` and **Regional Manager**: `rollout_case_context.md`

**Why:** Static business knowledge loaded as files eliminates retrieval round-trip for unchanging context. The boundary follows one rule: if information is static within a session and doesn't require deterministic enforcement, it's a skill; if it changes or needs deterministic decisions, it's a tool.

**Source:** Case Report, Part 2: "Skill Injection (Static Business Knowledge)" — "The boundary between skill and tool follows one rule: if the information is static within a session and doesn't require deterministic enforcement, it's a skill"

---

## 8. Tool Call Deduplication

**What:** Added `executed_tool_keys` to `AgentState`. Tool node computes `signature = "tool_name:json.dumps(arguments, sort_keys=True)"` and skips if already executed in the current turn cycle.

**Why:** The LangGraph tool loop (Persona → Tools → Persona) could cause the LLM to request the same tool+arguments again after seeing results. This wastes tokens and latency. Deduplication is a standard safety pattern.

**Source:** Identified during code review — not directly specified in the report, but follows from the architecture's tool-loop design.

---

## 9. BM25 Incremental Indexing

**What:** Replaced full `_rebuild_idf()` (O(total_tokens)) with incremental `_term_doc_count` + per-term IDF update (O(tokens)). Added `bulk_add()` for batch indexing.

**Why:** Each `store()` call was rebuilding the entire IDF map from scratch — unnecessary for a single-document insert. The optimization keeps the index efficient as conversation history grows.

**Source:** Code optimization identified during review — improves on the BM25 implementation described in the Case Report (Part 2: "Hybrid (dense + sparse), not Graph/Agentic/Corrective/Multimodal").

---

## 10. Unit Tests (28 tests, pytest)

**What:** Three test suites:
- `test_bm25.py` (6): basic search, bulk add, scoring order, no match, incremental IDF
- `test_supervisor.py` (10): stage 1 (exact repetition, high similarity, below threshold, insufficient history), stage 2 (jailbreak, off_topic, on_track, LLM error)
- `test_compactor.py` (12): token estimation, should_compact, format messages, apply_compaction, compact_conversation

All use mocked LLM calls — no external API dependencies. Shared fixtures in `conftest.py`.

**Why:** The prototype needs verification that its core logic (supervisor detection, compaction decision) works correctly without real LLM calls. Mocking the LLM isolates the logic under test from external API dependency.

**Source:** Follows software engineering best practices. Not directly specified in the Case Report or Assignment — the assignment expects a prototype, and tests are a professional addition to ensure it works.

---

## Key Design Decisions (Phase 1)

| Decision | Rationale | Source |
|---|---|---|
| ChromaDB over Milvus for prototype | Same embed/store/search pattern, no separate DB server for single-agent PoC | Case Report Part 2 (Tech Stack): "substitutes Chroma as a lightweight, embeddable stand-in" |
| Dual LLM tiers (chat + reasoning) | Separates latency-critical (chat) from accuracy-critical (compaction) paths | Case Report Part 2 (LLM usage): "a stronger reasoning model is reserved for the background compaction pass" |
| Supervisor lowers threshold, not triggers RAG | Keeps Supervisor's role limited to describing state, not controlling retrieval | Case Report Part 3: "The flag doesn't trigger retrieval directly — it lowers the confidence threshold" |
| Skill files over tool calls for static knowledge | Eliminates retrieval round-trip for unchanging context | Case Report Part 2 (Skill Injection): "if the information is static within a session... it's a skill" |

---

## Phase 2 — 2026-07-26

> LLM provider split, reasoning content handling, token budget fix

---

## 1. Reasoning Tier Configuration

**What:** Added `LLM_REASONING_API_KEY` and `LLM_REASONING_BASE_URL` to `config.py` and `.env.example`. Reasoning client in `compactor.py` now uses dedicated credentials with fallback to normal tier.

**Why:** Users may want separate credentials/endpoints for the cheaper fast model (persona, supervisor) and the stronger reasoning model (compaction). The naming convention inserts `REASONING` into the env var name (`LLM_*` → `LLM_REASONING_*`).

**Source:** User requested to split LLM providers for normal and reasoning tiers.

---

## 2. LLM Response Extraction (`llm_utils.py`)

**What:** Introduced `gucci_sim/llm_utils.py` with two functions:
- `extract_response_text(msg)` — reads `content` first, falls back to `reasoning_content` if empty
- `strip_thinking_tags(content)` — strips DeepSeek R1 `</think>` tags before JSON parsing

Integrated into `nodes.py`, `supervisor.py`, and `compactor.py`.

**Why:** OpenCode Zen's `deepseek-v4-flash-free` is a reasoning model that outputs its thinking in `reasoning_content` and leaves `content` empty when `max_tokens` is insufficient. Without the fallback, the persona and supervisor silently received empty responses. Similarly, DeepSeek R1 emits `<think>` tags that break `response_format={"type": "json_object"}` — compaction failed silently.

**Source:** Discovered during manual testing — the normal tier returned empty responses despite consuming tokens. Investigation revealed `reasoning_content` was populated while `content` was empty. Root cause confirmed via systematic `max_tokens` testing (50 → 500 → 1024 → 2048 → 4096).

**Files:**
- `gucci_sim/llm_utils.py` (new)
- `gucci_sim/memory/compactor.py` (updated imports, added strip call)
- `gucci_sim/orchestration/nodes.py` (updated to use `extract_response_text`)
- `gucci_sim/orchestration/supervisor.py` (updated to use `extract_response_text`)

---

## 3. Token Budget Adjustment

**What:** Increased `max_tokens` for LLM calls:
- `nodes.py`: 2048 → 4096 (persona response)
- `supervisor.py`: 512 → 1024 (classification)

**Why:** DeepSeek reasoning models consume tokens during their internal thinking phase before producing visible output. With insufficient token budget, the model hits `finish_reason: length` during thinking and never generates `content`. Testing confirmed that 2048+ tokens are needed for even short prompts.

**Source:** Discovered during manual testing — `max_tokens=50` and `500` produced empty content; `max_tokens=2000` produced valid output. Documented in README DISCLAIMER under LLM Provider Coupling.

---

## 4. Unit Tests — `llm_utils` (11 tests)

**What:** Added `tests/test_llm_utils.py` with 11 tests:
- `TestExtractResponseText` (5): content present, reasoning fallback, both prioritize content, both empty, content None
- `TestStripThinkingTags` (6): closing tag, no closing tag, no tags, empty string, opening tag only, multiple think blocks

Total test suite: 28 → 39 tests.

**Why:** New utility functions need test coverage before integration. Mocking `ChatCompletionMessage` objects isolates the extraction logic from real API calls.

**Source:** Part of code review recommendation — `llm_utils.py` lacked unit tests.

---

## 5. README — DISCLAIMER Section

**What:** Added `## Disclaimer — LLM Provider Coupling` to `README.md` documenting:
- Tight coupling to OpenCode Zen (`deepseek-v4-flash-free`) and Novita AI (`deepseek/deepseek-r1-0528`)
- Why `llm_utils.py` exists (reasoning_content fallback, think tag stripping)
- Upside: both providers are OpenAI-compatible, easy to swap

Also updated:
- Unit Tests section: 28 → 39 tests, added `test_llm_utils.py` suite
- Quick Start: added `LLM_REASONING_API_KEY` to env vars list
- Project Structure: added `llm_utils.py` and `test_llm_utils.py`

**Why:** Anyone forking this prototype needs to know which provider-specific behaviors exist and which code paths depend on them.

---

## Key Design Decisions (Phase 2)

| Decision | Rationale |
|---|---|
| `extract_response_text()` over direct `.content` access | Normalizes inconsistent LLM output fields across providers |
| `strip_thinking_tags()` before JSON parse | R1 emits `<think>` blocks that break `response_format=json_object` |
| Fallback chain (`REASONING_*` → `LLM_*`) | Users can use same credentials for both tiers without breaking config |
| 4096 max_tokens for persona | Empirically validated — 2048 insufficient for thinking + output |
