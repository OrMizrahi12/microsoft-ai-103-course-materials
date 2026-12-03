# Study Notes — Lesson 5.3: Model Reflection, Self-Critique Loops & Hybrid LLM + Rules Orchestration

**Microsoft Exam AI-103 Objectives:**
- **D2.14:** Implement model reflection, chain-of-thought evaluations, and self-critique loops
- **D2.16:** Orchestrate multiple models, flows, or hybrid LLM and rules engines

---

## 1. Architecture Overview

Production AI pipelines should never rely on a single flagship model call for deterministic business rules or multi-constraint compliance outputs. Instead, layer deterministic code around dynamic routing and bounded reflection:

1. **Pre-LLM Deterministic Rules (`0 ms`, `$0.00`):**
   - `scrub_pii_pre_llm()` redacts emails, phone extensions, and employee IDs with compiled regular expressions before any token leaves the application.
   - `evaluate_spend_policy()` parses currency quotes and deterministically flags quotes above `$1,000` with `HITL_APPROVAL_REQUIRED`.
2. **Dynamic 3-Tier Multi-Model Router (Keyless Entra ID):**
   - **Tier 1 (Routine lookups):** `gpt-4.1-mini` (`GlobalStandard`) — lowest cost and fast throughput.
   - **Tier 2 (Multi-constraint drafting):** `gpt-4.1` (`Standard`) — high instruction-following precision (`temperature=0.1`).
   - **Tier 3 (CoT audits & critique):** `gpt-5.4-mini` (`DataZoneStandard`) — reasoning model invoked with `reasoning={"effort": "medium"}` and **without `temperature`** (reasoning models reject `temperature`).
3. **Bounded Generator -> CoT Critic Reflection Loop (`MAX_REFLECTION_ROUNDS = 3`):**
   - **Generator (`gpt-4.1`)** produces a draft compliance report.
   - **Post-LLM Deterministic Validator (`validate_compliance_rules()`)** checks four hard invariants at zero latency: zero residual PII, lockout breaker code (`MCC-...`), bracketed SOP citation (`[SOP-...]`), and HITL supervisor approval notice.
   - **Reasoning Critic (`gpt-5.4-mini` via `oai.responses.parse`)** evaluates the draft against the policy reference and returns a machine-checkable Pydantic `CritiqueVerdict` (`passed`, `score`, `missing_items`, `reasoning_summary`, `revision_prompt`).
   - If either deterministic rules or the CoT critic fails, targeted revision feedback feeds back to the Generator for the next round.
   - **Early exit on pass:** In the live demo, Round 1 (`FAIL`, score `0.00`, Rules `1/4`, `rsn=54`) upgrades cleanly to Round 2 (`PASS`, score `1.00`, Rules `4/4`, `rsn=239`), exiting at `2/3` and saving Round 3's token budget.
   - **Runaway Protection:** When a persistently failing draft exhausts all `3/3` rounds, the loop deterministically halts and returns `ESCALATE_HUMAN_FALLBACK` / `ESCALATE_HUMAN_REVIEW` so infinite retry loops never burn tokens.

---

## 2. Exam AI-103 Pattern Comparison Matrix

| Pattern | Strengths | Trade-offs | Best Fit |
|---|---|---|---|
| **Single-Pass LLM** | Lowest latency and token cost | Can silently miss multi-constraint compliance rules | Low-risk summaries, Q&A, informal drafts |
| **Reflection + CoT Loop** | Catches subtle policy/logic gaps iteratively; structured `CritiqueVerdict` | Extra critic + revision latency/tokens; requires hard retry cap (`MAX_ROUNDS = 3`) | High-stakes compliance, code review, safety reports |
| **Hybrid LLM + Rules** | Hard invariants (PII redaction, spend caps, regex IDs) enforced at `0 ms` & `$0.00` | Requires maintaining explicit rule code alongside prompts | Regulated enterprise workflows with non-negotiable thresholds |

---

## 3. Custom 3-Tier Router vs. Microsoft Foundry Model Router (D2.16)

| Dimension | Custom 3-Tier Hybrid Router | Microsoft Foundry Managed `model-router` |
|---|---|---|
| **Control** | Full Python routing logic, pre/post regex & spend-cap gates | Managed deployment (`model-router`, `2025-11-18`, GA) with automatic prompt routing |
| **Optimization Modes** | Explicit classifier rules (`routine`, `compliance_draft`, `cot_audit`) | Built-in **Routing mode**: `Quality`, `Cost`, or `Balanced` (default), plus **Model subset** restrictions |
| **SDK Integration** | `AIProjectClient` + `DefaultAzureCredential` -> `oai.responses.create` / `.parse` | Same keyless Responses API pattern with `deployment_name = "model-router"` |
| **When to Pick on Exam AI-103** | When deterministic business rules (PII scrubbing, spend thresholds, audit policies) must gate every request | When you want managed automatic quality/cost routing across approved models without maintaining classifier code |

---

## 4. Tiered Cost Economics (Per 1,000 Requests)

- **100% Flagship (`gpt-4.1`):** `$5.60 / 1,000 requests`
- **70 / 20 / 10 Three-Tier Mix** (`70% gpt-4.1-mini`, `20% gpt-4.1`, `10% gpt-5.4-mini` including reasoning output tokens): `$2.30 / 1,000 requests`
- **Net Savings:** **`$3.30` saved (`58.9%` reduction)** with **`$0.00/day`** idle compute cost.

---

## 5. Five Exam AI-103 Key Terms

1. **Model Reflection & Self-Critique Loops:** Pairing a Generator with an independent Critic to iteratively detect and fix quality or policy gaps.
2. **Chain-of-Thought (CoT) Evaluation:** Using a reasoning-capable critic (`gpt-5.4-mini` with `reasoning={"effort": "medium"}` and no `temperature`) returning a structured Pydantic `CritiqueVerdict`.
3. **Bounded Retry Budgets:** Enforcing a strict round ceiling (`MAX_REFLECTION_ROUNDS = 3`) that exits early on pass and falls back deterministically to human escalation on budget exhaustion.
4. **Hybrid LLM + Rules Orchestration:** Wrapping probabilistic LLM calls with zero-latency deterministic pre-checks (PII redaction, spend caps) and post-checks (regex/citation invariants).
5. **Multi-Model Routing:** Selecting the right model tier per request via custom classifiers or Microsoft Foundry's managed `model-router` (`Quality`, `Cost`, `Balanced`, `Model subset`).
