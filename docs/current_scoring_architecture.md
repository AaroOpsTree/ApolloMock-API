# Current Scoring Architecture

## 1. System Overview

The OpsTree GTM Intelligence Platform uses a dual-engine scoring architecture to evaluate prospect companies and recommend engagement models. 
The system processes data through:
- **Deterministic Engine**: A Python script (`deterministic_engine.py`) using hard-coded sets, boolean logic, and exact schema parsing for mathematically precise baseline scoring.
- **LLM Reasoning Engine**: An AI-powered engine (`llm_engine.py`) using structured prompting (`nvidia/nemotron-3-nano-omni-30b-a3b-reasoning`) to infer intent, correct misspellings, and catch complex semantic signals.

Both engines run in parallel via an orchestrator (`run_both_engines.py`) and output structurally identical JSON payloads for comparative analysis.

## 2. Data Flow & Execution

```mermaid
graph TD
    A[Company JSON Data] --> B(run_both_engines.py)
    B --> C[Deterministic Engine]
    B --> D[LLM Reasoning Engine]
    
    C --> E[Extract Tech Stack & Meta]
    D --> F[Generate Dynamic Prompt]
    
    E --> G[Evaluate Fit Score Layer 1]
    E --> H[Evaluate Signals Layer 2]
    
    F --> I[LLM Analysis & JSON Generation]
    
    G --> J[Apply Displacement Layer 3]
    J --> K[Calculate Priority Score & Band]
    H --> K
    
    K --> L[scoring_results.json]
    I --> M[llm_scoring_results.json]
```

## 3. Scoring Methodology

The core formula shared by both engines:
**Priority Score = (Primary Offering Fit Score × 3) + Signal Score - Negative Score**
*(Maximum 21, Minimum 0)*

### Layer 1: Offering Fit Score (1-3 points)
Evaluates five core offerings based on the company's tech stack and industry:
1. **Cloud & DevSecOps**: Highest score (3) if legacy CI/CD (Jenkins, Bamboo) or manual deployments exist.
2. **AI Led SRE & Observability**: Highest score (3) if only legacy monitoring (Nagios/Zabbix) or no observability exists.
3. **AI Led App Modernization**: Highest score (3) if legacy enterprise tools (Java EE, COBOL, Mainframe) or on-prem infra is detected.
4. **Data Engineering**: Highest score (3) if basic DBs exist without modern data warehouses (Snowflake, Databricks).
5. **Enterprise AI**: Highest score (3) if massive data infra exists but AI/ML tooling is missing.

### Layer 2: Signal Score (Max 12 points)
Additive points based on buying triggers:
- **High Gravity (+3)**: Recent funding (<90 days), New Tech Leader (<90 days), IPO imminent, GCC year 1.
- **Medium Gravity (+2)**: Funding/Leadership (3-6 mo), Mass tech hiring (3+ roles), Compliance deadlines, Cloud partnerships.
- **Low Gravity (+1)**: Isolated hiring, Calendar pressure, High release velocity, High tech density, Engineering blog presence.

### Layer 3: Negative Signals & Displacement (-1 point)
If a mature competitor tool is detected, the fit score is reduced by 1 (minimum 1).
- Harness/Backstage → -1 to Cloud & DevSecOps
- Dynatrace/Splunk → -1 to SRE & Observability
- Snowflake+dbt+Databricks → -1 to Data Engineering
- Azure OpenAI/Vertex AI → -1 to Enterprise AI

## 4. Priority Bands & Engagement Models

**Bands:**
- HIGH (15-21): Sales outreach within 2 weeks.
- MEDIUM (9-14): Marketing nurture.
- LOW (0-8): Monitor monthly.
- WATCH (Fit score 1 on all): Do not pursue.

**Engagement Models:**
Determined by segment (GCC, Large Enterprise, SAAS_ISV) and critical gaps:
- Managed Service
- Solution / One Time Project
- Product (Licensing)
- T&M — Time & Material

## 5. Current Strengths & Limitations

**Strengths:**
- High predictability with deterministic logic.
- Strong LLM fallback for nuanced unstructured texts.
- Well-structured priority formulas prioritizing fit over generic noise.

**Limitations:**
- Deterministic taxonomies are brittle and lack recent tool variations.
- Does not fully encompass all offerings present in the latest marketing decks (e.g., Professional Services, Enterprise Cloud Security).
- Missing mappings for newer buying signals, industries, and business initiatives.
