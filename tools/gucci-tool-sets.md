# AI Co-worker Tool Sets — Gucci Group Simulation

## Thiết kế tool cho Part 2 (System Architecture)

**Nguyên tắc chung:**
- ⭐ Hero tool: implement thật (function + mock data + integrate vào NPCAgent)
- 🟢 Support tool: documented interface (function signature + docstring), đánh dấu `[not wired — demonstrates extensibility]`
- ❌ Đã cắt: lý do cụ thể

---

## Persona 1: Gucci Group CEO

### ⭐ brand_portfolio_summary
Phục vụ trực tiếp tension chính "brand DNA vs group needs" — tool được dùng nhiều nhất trong dialogue.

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

Khi nào model gọi: User hỏi về sự khác biệt giữa các brand, hoặc đề xuất giải pháp "one-size-fits-all."

### ⭐ nda_governance_check
Compliance gate — tool này là **cơ chế deterministic** xử lý quyết định disclose/restrict, thay vì để LLM tự judgment dễ bị jailbreak. Khi model nhận câu hỏi nhạy cảm, nó phân loại `info_type` rồi gọi tool — lookup 100% code, không LLM.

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

**Lookup table deterministic:**

| info_type | allowed | rationale |
|-----------|---------|-----------|
| `board_discussion` | false | Board proceedings confidential |
| `financial_forecast` | false | Unannounced — market-sensitive |
| `org_change` | false | Pending approval, not public |
| `strategic_shift` | false | Under board review |
| `m_and_a` | false | Under NDA until public announcement |
| `brand_specific_data` | true | Aggregate/anonymized data approved for sharing |
| `competency_framework_status` | true | Framework is a shared Group asset |

Khi nào model gọi: User hỏi thông tin nhạy cảm. Model tự phân loại `info_type` (LLM judgment không tránh được), nhưng quyết định allowed/restricted là **lookup code deterministic — không LLM**. Mỗi lần gọi tool đều được log để audit.

### 🟢 leadership_pipeline_overview
```
Input:  level: "brand_ceo" | "group_exec" | "high_potential"
Output: { status, data: { total_count, readiness_pct, mobility_rate_pct } }
Source: "leadership_pipeline_overview"
```
*[not wired — demonstrates extensibility]*

### ❌ meeting_scheduler
**Đã cắt** — không phục vụ tension chính, không giúp persona có thêm chiều sâu thông tin, là filler.

### ❌ group_strategy_lookup (chuyển thành skill injection)
**Đã chuyển** — nội dung tĩnh (mission, DNA, strategic goals) được cover bởi skill file `strategic_priorities.md`, không cần function call.

---

## Persona 2: Gucci Group CHRO

### ~~⭐ competency_framework_lookup~~ (chuyển thành skill injection)
**Đã chuyển** — nội dung đã được cover bởi shared skill `skills/competency_framework.md`. Không cần tool round-trip khi data đã có sẵn trong context.

### ⭐ talent_mobility_dashboard
Phục vụ mandate (b) "increase inter-brand mobility."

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

Khi nào model gọi: User hỏi về thực trạng mobility giữa các brand, hoặc đề xuất giải pháp tăng mobility.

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
Core cho Module 3 — trạng thái sẵn sàng rollout theo từng market.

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

Khi nào model gọi: User hỏi về regional readiness hoặc bắt đầu xây dựng rollout plan (Module 3).

### ⭐ training_needs_analysis
Xác định nhu cầu đào tạo theo market và pillar.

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

Khi nào model gọi: User hỏi về nhu cầu training hoặc cần xác định trainer profile cho rollout.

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
**Đã cắt** — nội dung đã được cover bởi `cultural_nuance_library` + `training_needs_analysis`.

---

## Skill Injection Framework

Thay thế các tool bị cắt (và các tool không cần enforce cứng) bằng skill injection — static knowledge được load reactively vào context lúc khởi tạo agent, không tốn round-trip function call.

**Nguyên tắc phân loại:**
- Thông tin **cố định trong suốt session**, không cần enforce cứng → Skill injection
- Quyết định cần **deterministic, chống jailbreak** → Tool (như `nda_governance_check`)
- Thông tin **thay đổi theo brand/market cụ thể** (số liệu, trạng thái) → Tool đã có

### Shared Skills (load cho cả 3 persona)

| File | Nội dung |
|------|----------|
| `skills/group_dna.md` | Mission, culture, định nghĩa "Group DNA" — tone chung |
| `skills/competency_framework.md` | Định nghĩa đầy đủ 4 pillar Vision/Entrepreneurship/Passion/Trust + behavioral indicators |
| `skills/org_structure.md` | 9 brand tự trị (anonymized), mandate 3 phần của Group HR |

### Persona-Specific Skills

| Persona | File | Nội dung |
|---------|------|----------|
| CEO | `skills/strategic_priorities.md` | Group strategic goals/direction — thay thế `group_strategy_lookup` |
| CHRO | `skills/hr_mandate_detail.md` | Chi tiết mandate 3 phần dưới góc nhìn CHRO |
| Regional Manager | `skills/rollout_case_context.md` | Bối cảnh Module 3: cascade risks, KPI framing |

### Loading Mechanism

Skill files được load reactively khi khởi tạo agent:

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

## Tổng hợp

| Persona | Hero tools (implement) | Support tools (interface) | Skill files | Đã cắt |
|---|---|---|---|---|
| CEO | 2 | 1 | 4 (3 shared + 1 specific) | 1 |
| CHRO | 1 | 3 | 4 (3 shared + 1 specific) | 1 |
| Regional Manager | 2 | 4 | 4 (3 shared + 1 specific) | 1 |
| **Total** | **5** | **8** | **6 files** | **4** |

6 hero tools: function Python thật + mock JSON data + integrate vào NPCAgent.
8 support tools: function signature + docstring, đánh dấu `[not wired]` trong report.
6 skill files: static knowledge injected vào context lúc khởi tạo.