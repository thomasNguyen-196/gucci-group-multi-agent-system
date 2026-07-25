# AI Co-worker Tool Sets — Gucci Group Simulation

## Tool design for Part 2 (System Architecture)

**General principles:**
- ⭐ Hero tool: fully implemented (function + mock data + integrated into NPCAgent)
- 🟢 Support tool: documented interface (function signature + docstring), marked `[not wired — demonstrates extensibility]`
- ❌ Cut: specific reason documented

---

## Persona 1: Gucci Group CEO

### ⭐ brand_portfolio_summary
Directly serves the core tension "brand DNA vs group needs" — most frequently used tool in dialogue.

```
Input:
  focus_area: "positioning" | "market" | "size" | "culture_style"
  brand_cluster?: "heritage" | "contemporary" | "avant_garde"

Output:
  status: "success"
  data: [
    { id: "B1", cluster: "heritage", positioning: "...", market_segment: "...", relative_size: "large" },
    ...
  ]
  source: "brand_portfolio_summary"
```

When model calls it: User asks about brand differences, or proposes a "one-size-fits-all" solution.

### ⭐ nda_governance_check
Compliance gate — this tool is a **deterministic mechanism** for disclosure/restriction decisions, replacing LLM self-judgment which is vulnerable to jailbreak. When the model receives a sensitive query, it classifies `info_type` then calls the tool — 100% code lookup, no LLM.

```
Input:
  info_type: "board_discussion" | "financial_forecast" | "org_change" 
           | "strategic_shift" | "m_and_a" | "brand_specific_data" 
           | "competency_framework_status"

Output:
  status: "success" | "restricted"
  data: {
    allowed: boolean,
    rationale: string,
    alternative_if_blocked?: string
  }
  source: "nda_governance_check"
```

**Deterministic lookup table:**

| info_type | allowed | rationale |
|-----------|---------|-----------|
| `board_discussion` | false | Board proceedings confidential |
| `financial_forecast` | false | Unannounced — market-sensitive |
| `org_change` | false | Pending approval, not public |
| `strategic_shift` | false | Under board review |
| `m_and_a` | false | Under NDA until public announcement |
| `brand_specific_data` | true | Aggregate/anonymized data approved for sharing |
| `competency_framework_status` | true | Framework is a shared Group asset |

When model calls it: User asks for sensitive information. The model self-classifies `info_type` (LLM judgment is unavoidable here), but the allowed/restricted decision is **deterministic code lookup — no LLM**. Every tool call is logged for audit.

### 🟢 leadership_pipeline_overview
```
Input:  level: "brand_ceo" | "group_exec" | "high_potential"
Output: { status, data: { total_count, readiness_pct, mobility_rate_pct } }
Source: "leadership_pipeline_overview"
```
*[not wired — demonstrates extensibility]*

### ❌ meeting_scheduler
**Cut** — does not serve the core tension, does not add informational depth to the persona, a filler.

### ❌ group_strategy_lookup (converted to skill injection)
**Converted** — static content (mission, DNA, strategic goals) is covered by skill file `strategic_priorities.md`, no function call needed.

---

## Persona 2: Gucci Group CHRO

### ~~⭐ competency_framework_lookup~~ (converted to skill injection)
**Converted** — content already covered by shared skill `skills/competency_framework.md`. No tool round-trip needed when data is already available in context.

### ⭐ talent_mobility_dashboard
Serves mandate (b) "increase inter-brand mobility."

```
Input:
  metric: "flow_rate" | "top_sending_brands" | "top_receiving_brands" | "barriers"

Output:
  status: "success"
  data: {
    overall_mobility_rate: number,
    direction: { sending: [...], receiving: [...] },
    barriers: string[],
    trend: string
  }
  source: "talent_mobility_dashboard"
```

When model calls it: User asks about current mobility status between brands, or proposes solutions to increase mobility.

### 🟢 program_template_library
```
Input:  program_type: "360" | "coaching" | "both"
Output: { status, data: { structure, rater_groups, timeline, coach_profile } }
Source: "program_template_library"
```
*[not wired — demonstrates extensibility]*

### 🟢 succession_heatmap
```
Input:  brand_cluster: "heritage" | "contemporary" | "avant_garde"
Output: { status, data: { readiness_pct, gap_analysis, critical_roles } }
Source: "succession_heatmap"
```
*[not wired — demonstrates extensibility]*

### 🟢 talent_pool_analyzer
```
Input:  pillar: string, region?: string
Output: { status, data: { hipo_count, development_gaps, mobility_potential } }
Source: "talent_pool_analyzer"
```
*[not wired — demonstrates extensibility]*

---

## Persona 3: Employer Branding & Internal Comms Regional Manager (Europe)

### ⭐ regional_readiness_scorecard
Core for Module 3 — rollout readiness status per market.

```
Input:
  market: "Italy" | "France" | "UK" | "Germany" | "Spain"

Output:
  status: "success"
  data: {
    market: string,
    readiness_pct: number,
    existing_infrastructure: string[],
    risk_flags: string[],
    recommended_approach: string
  }
  source: "regional_readiness_scorecard"
```

When model calls it: User asks about regional readiness or begins building a rollout plan (Module 3).

### ⭐ training_needs_analysis
Identifies training needs by market and pillar.

```
Input:
  market: "Italy" | "France" | "UK" | "Germany" | "Spain"
  pillar?: "Vision" | "Entrepreneurship" | "Passion" | "Trust"

Output:
  status: "success"
  data: {
    market: string,
    gaps: { pillar: string, gap_score: number, priority: "high" | "medium" | "low" }[],
    preferred_format: "workshop" | "coaching" | "e_learning" | "blended",
    suggested_trainer_profile: string
  }
  source: "training_needs_analysis"
```

When model calls it: User asks about training needs or needs to identify trainer profiles for rollout.

### 🟢 trainer_database
```
Input:  market: string, specialization?: string
Output: { status, data: { count, languages, certifications, availability } }
Source: "trainer_database"
```
*[not wired — demonstrates extensibility]*

### 🟢 cultural_nuance_library
```
Input:  market: string, topic: "training" | "comms" | "leadership"
Output: { status, data: { nuances: string[], recommendations: string[] } }
Source: "cultural_nuance_library"
```
*[not wired — demonstrates extensibility]*

### 🟢 initiative_lessons_learned
```
Input:  initiative_type?: "competency" | "360" | "leadership"
Output: { status, data: { lessons: string[], adoption_rates: number[], failure_patterns: string[] } }
Source: "initiative_lessons_learned"
```
*[not wired — demonstrates extensibility]*

### 🟢 channel_performance_analytics
```
Input:  market: string, channel?: string
Output: { status, data: { reach: number, engagement: number, effectiveness: string } }
Source: "channel_performance_analytics"
```
*[not wired — demonstrates extensibility]*

### ❌ localization_toolkit
**Cut** — content already covered by `cultural_nuance_library` + `training_needs_analysis`.

---

## Skill Injection Framework

Replaces cut tools (and tools that don't require hard enforcement) with skill injection — static knowledge loaded reactively into context at agent initialization, no round-trip function call cost.

**Classification principles:**
- Information that is **fixed throughout a session**, does not require hard enforcement → Skill injection
- Decisions requiring **deterministic, jailbreak-resistant logic** → Tool (e.g., `nda_governance_check`)
- Information that **varies by brand/market** (metrics, status) → Tool

### Shared Skills (loaded for all 3 personas)

| File | Content |
|------|---------|
| `skills/group_dna.md` | Mission, culture, "Group DNA" definition — shared tone |
| `skills/competency_framework.md` | Full 4-pillar definition (Vision/Entrepreneurship/Passion/Trust) + behavioral indicators |
| `skills/org_structure.md` | 9 autonomous brands (anonymized), Group HR's 3-part mandate |

### Persona-Specific Skills

| Persona | File | Content |
|---------|------|---------|
| CEO | `skills/strategic_priorities.md` | Group strategic goals/direction — replaces `group_strategy_lookup` |
| CHRO | `skills/hr_mandate_detail.md` | Detail of 3-part mandate from CHRO's perspective |
| Regional Manager | `skills/rollout_case_context.md` | Module 3 context: cascade risks, KPI framing |

### Loading Mechanism

Skill files are loaded reactively when the agent is initialized:

```python
def load_skills(persona_id: str) -> str:
    skills = []
    
    # Shared
    skills.append(read_file("skills/group_dna.md"))
    skills.append(read_file("skills/competency_framework.md"))
    skills.append(read_file("skills/org_structure.md"))
    
    # Persona-specific
    persona_skills = {
        "ceo": "skills/strategic_priorities.md",
        "chro": "skills/hr_mandate_detail.md",
        "regional_manager": "skills/rollout_case_context.md",
    }
    if persona_id in persona_skills:
        skills.append(read_file(persona_skills[persona_id]))
    
    return "\n\n---\n\n".join(skills)
```

---

## Summary

| Persona | Hero tools (implemented) | Support tools (interface) | Skill files | Cut |
|---|---|---|---|---|
| CEO | 2 | 1 | 4 (3 shared + 1 specific) | 1 |
| CHRO | 1 | 3 | 4 (3 shared + 1 specific) | 1 |
| Regional Manager | 2 | 4 | 4 (3 shared + 1 specific) | 1 |
| **Total** | **5** | **8** | **6 files** | **4** |

6 hero tools: real Python functions + mock JSON data + integrated into NPCAgent.
8 support tools: function signature + docstring, marked `[not wired]` in report.
6 skill files: static knowledge injected into context at initialization.
