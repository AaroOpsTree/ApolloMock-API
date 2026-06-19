# OpsTree GTM Intelligence Platform - Dual Engine Design Document

**Version 2.0 | Architecture & Scoring Engines**

## 1. What Is This Document
This document outlines the architecture, design, and implementation logic of the OpsTree GTM Intelligence Platform's dual-engine scoring system. Following the core principles defined in the original `OpsTree_GTM_Scoring_Framework`, the platform utilizes two independent execution models—a **Deterministic Rule Engine** and an **LLM Reasoning Engine**—to evaluate prospect companies, calculate priority scores, and recommend engagement models.

The goal of this dual architecture is to combine strict, predictable mathematical precision (Deterministic) with highly contextual, fuzzy-logic inference (LLM), allowing the GTM team to cross-verify signals and trust the final priority ranking.

---

## 2. System Architecture Overview

The system evaluates raw prospect data (provided via the Apollo API or custom JSON fixtures) using two distinct Python-based engines that run in parallel. Both engines output structurally identical JSON payloads that include the Fit Score, Signal Score, Priority Score, and Engagement Model.

### 2.1 Engine 1: The Deterministic Engine (`deterministic_engine.py`)
A strictly typed, hard-coded Python script that applies boolean logic and set-math to determine scores.
- **Pros:** 100% predictable, fast, mathematically precise, immune to hallucination.
- **Cons:** Rigid. Can miss nuanced context (e.g., if a company mentions a tool by an unrecognized variation).
- **Primary Use:** Baseline scoring and high-volume, cost-free batch processing.

### 2.2 Engine 2: The LLM Engine (`llm_engine.py`)
An AI-driven engine utilizing `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` (via OpenRouter) powered by a highly structured prompt that mimics the deterministic rules.
- **Pros:** Highly contextual. Can infer intent and appropriately classify new or misspelled tools into the right offering buckets.
- **Cons:** Slower, incurs token costs, and can occasionally vary slightly in output format or logic.
- **Primary Use:** Deep-dive analysis on high-value prospects and catching complex semantic signals (e.g., reading between the lines of a recent hiring spree).

### 2.3 The Orchestrator (`run_both_engines.py`)
A lightweight runner script that triggers both engines against the same fixture data and outputs side-by-side results (`scoring_results.json` and `llm_scoring_results.json`) for easy comparison.

---

## 3. Core Scoring Logic (Shared by Both Engines)

Both engines strictly adhere to the following formula and constraints:

**Priority Score  =  ( Offering Fit Score  ×  3 )  +  Signal Score  −  Negative Score**

- **Maximum possible score:** 21
- **Minimum possible score:** 0

### Layer 1 — Offering Fit Score (Base Score: 1 to 3)
The engines assess the tech stack and industry to find the strongest OpsTree fit. The highest scoring offering becomes the **Primary Offering**.

* **Cloud & DevSecOps (Product: BuildPiper):** Scores 3 if legacy CI/CD (Jenkins, Bamboo) or manual deployments are found. Elevated to 3 if Retail lacks Kubernetes, or if a GCC is in its first 2 years.
* **AI Led SRE & Observability (Product: REMS/Olly):** Scores 3 if legacy monitoring (Nagios) is used, or if modern observability is entirely absent. Elevated to 3 for Digital Native/Gaming companies lacking observability.
* **AI Led App Modernization:** Scores 3 if legacy enterprise tools (Java EE, WebSphere, COBOL, Mainframe) or on-premise infrastructure is detected.
* **Data Engineering:** Scores 3 if basic databases exist without data warehouses/pipelines. Elevated to 3 for Healthcare lacking Airflow/dbt.
* **Enterprise AI:** Scores 3 if massive data infrastructure exists but AI/ML tooling is missing, or if an active AI transition is happening.

### Layer 2 — Signal Score (Capped at 12 Points)
Signals indicate *when* to buy. Points are additive.

* **High Gravity (+3):** Recent funding (<90 days), New Tech Leader (<90 days), IPO/DRHP imminent, GCC setup in year 1.
* **Medium Gravity (+2):** Funding/Leadership change (3-6 months), Mass tech hiring (3+ roles simultaneously), Upcoming compliance deadlines, Cloud partnerships.
* **Low Gravity (+1):** Isolated hiring (1-2 roles), Calendar pressure (e.g., Q4 for retail), High release velocity tools detected, Complex tech density (20+ tools), Engineering blog/OSS presence.

### Layer 3 — Negative Signals & Displacement (Subtract 1)
If a problem is already partially solved by a mature competitor, the fit score drops by 1 (minimum score is 1).
* **Harness/Backstage:** -1 to Cloud & DevSecOps
* **Dynatrace/Splunk:** -1 to AI Led SRE & Observability
* **Snowflake + dbt + Databricks:** -1 to Data Engineering
* **Azure OpenAI / Vertex AI:** -1 to Enterprise AI

---

## 4. Priority Bands

Based on the Priority Score calculation, both engines map the company into an action band:

| Band | Score Range | Action Required |
| :--- | :--- | :--- |
| **HIGH** | 15 - 21 | Sales outreach within 2 weeks. Strong fit + active buying signals. |
| **MEDIUM**| 9 - 14 | Marketing nurture + sales queue. Keep warm. |
| **LOW** | 0 - 8 | Monitor monthly. Wait for a trigger event. |
| **WATCH** | Fit score 1 on all | Do not pursue this cycle. No meaningful OpsTree angle. |

---

## 5. Engagement Models

Engines determine the commercial structure based on the segment and identified gaps:

1. **Managed Service:** Assigned if 3+ critical gaps exist, or if the prospect is a GCC in year 1. Also the default for Data Engineering and Cloud DevSecOps (for GCCs/Enterprises).
2. **Solution / One Time Project:** Default for App Modernization.
3. **Product (Licensing):** Assigned for AI Led SRE & Observability if the segment is SAAS_ISV.
4. **T&M — Time & Material:** The fallback for specific skill gaps in capable teams.

---

## 6. Implementation Deep Dive

### Deterministic Implementation
The script `deterministic_engine.py` operates via explicit dictionaries of known tools:
```python
OBS_TOOLS = {"datadog", "new relic", "prometheus", "grafana", ...}
DATA_WAREHOUSES = {"snowflake", "databricks", "redshift", ...}
```
It utilizes standard library functions to parse the Apollo API schema, extracting `employee_metrics` to calculate job postings, and executing timestamp math on `latest_funding_date` to dynamically apply time-bound gravity signals.

### LLM Implementation
The script `llm_engine.py` generates an expansive text prompt dynamically embedding the current date (to resolve calendar signals like "last 90 days") and the raw JSON of the company. It enforces structured JSON generation using the `response_format: { "type": "json_object" }` flag, forcing the LLM to output specific keys (`step_1_offering_fit_analysis`, `step_3_math_calculation`) to expose its reasoning path before determining the final integer score. 

## 7. Discrepancy Resolution (Engine vs. Engine)
Because the LLM parses natural language, it may count "Hiring for AI Engineers" as a generic AI intent signal, whereas the Deterministic engine requires exact schema matches. 

**Best Practice:**
If the Deterministic Engine scores a company as **MEDIUM** but the LLM Engine scores them as **HIGH**, sales reps should read the LLM's `reasoning` block. The LLM often uncovers latent signals inside unstructured keywords that the rigid python sets miss. Conversely, if the LLM hallucinates a math error (e.g. 3*3+4=14), the deterministic output acts as the verifiable source of truth.
