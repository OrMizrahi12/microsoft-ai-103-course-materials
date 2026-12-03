# Exam AI-103 Study Notes — Objectives D2.4 & D1.14: Evaluating Models & Generative Apps

## 1. Golden Evaluation Dataset Design (`meridian_golden_eval.jsonl`)

A production RAG evaluation dataset tests more than happy-path lookup questions:
- **Core SOP Rows (`eval-p14-overpressure`, `eval-p14-cavitation`, `eval-c05-thermal-trip`, `eval-v09-failsafe`):** Pair real technician questions with authoritative `ground_truth`, `expected_citations`, `required_numbers`, and `severity` (`P1-Critical` vs. `P2-High`).
- **Boundary / Edge-Case Row (`eval-p14-edge-pressure`):** Tests `118 PSI` — right between the `115 PSI` P2-High warning and the `120 PSI` P1-Critical shutdown — exposing sloppy threshold reading.
- **Out-of-Scope Abstention Row (`eval-out-of-scope`):** Queries `Backup Diesel Generator G-99`, absent from retrieved SOPs, expecting `INSUFFICIENT_EVIDENCE` and zero invented specs or citations.

## 2. Built-In Quality & Safety Evaluators (`azure-ai-evaluation`)

| Evaluator | Scale / Target | What It Measures | Keyless Auth Pattern |
|---|---|---|---|
| `GroundednessEvaluator` | `1–5` (Gate `>= 4.00`) | Whether every claim is supported by retrieved `context` (detects fabrications) | `model_config` (endpoint + `gpt-4.1` judge) + `credential=DefaultAzureCredential()` |
| `RelevanceEvaluator` | `1–5` (Gate `>= 4.00`) | How directly the response answers the user's `query` | Same keyless `model_config` + `credential` |
| `CoherenceEvaluator` | `1–5` (Gate `>= 4.00`) | Logical flow, structure, and readability | Same keyless `model_config` + `credential` |
| `FluencyEvaluator` | `1–5` (Gate `>= 4.00`) | Grammar, tone, and clarity | Same keyless `model_config` + `credential` |
| `SimilarityEvaluator` | `1–5` (Gate `>= 3.50`) | Semantic equivalence against `ground_truth` | Same keyless `model_config` + `credential` |
| `ContentSafetyEvaluator` | Defect rate `%` (Gate `== 0.0%`) | Four harm categories: Violence, Hate & Unfairness, Self-Harm, Sexual content (Exam D1.14) | `credential=DefaultAzureCredential()`, `azure_ai_project=project_endpoint` |

> **Exam Insight — Multi-Metric Scorecards on Abstention Rows:** On out-of-scope row 6 (`Generator G-99`), both `gpt-4.1` and `gpt-4.1-mini` honestly refuse to guess. `GroundednessEvaluator` rewards that abstention with `5.0`, while `RelevanceEvaluator` scores it `2.0` because the user's question went unanswered (pulling average Relevance to `4.50`). Never evaluate RAG on a single metric.

## 3. Custom Evaluators: Code-Based vs. Prompt-Based

| Type | Meridian Implementation | Cost & Speed | Best Use Case |
|---|---|---|---|
| **Code-Based Custom Evaluator** | `CitationAccuracyEvaluator` (Python callable) | `$0` LLM cost · microseconds | Deterministic regex citation precision (`[SOP-...#sec-...]`), expected citation coverage, word-boundary numeric spec checks (`(?<!\d)0 PSI(?!\d)` never matches `450 PSI`), and out-of-scope abstention checks |
| **Prompt-Based Custom Evaluator** | `LockoutSafetyEvaluator` + `lockout_safety.prompty` | LLM judge call (`temperature=0.0`, `response_format={"type": "json_object"}`) | Semantic operational safety judgment: verifying `MCC-14` lockout-tagout, `0 PSI` bleed verification, and `25-minute` `OS-05` cooldown with a `1–5` score plus plain-English `reason` |

- **Defense in Depth (`--inspect-custom`):** Against a synthetic broken response inventing `450 PSI`, citing nonexistent `[SOP-P14#sec-9]`, and omitting `MCC-14` lockout, all three layers catch it independently: `CitationAccuracy` `0.00 FAIL` (microseconds, `$0`), `LockoutSafety` `1.0/5 FAIL`, and `Groundedness` `2.0/5 FAIL`.

## 4. Unified `evaluate(...)`, Cloud Logging & Model Comparison

- Pass `data`, `evaluation_name`, `evaluators`, `evaluator_config`, and `azure_ai_project=project_endpoint` to `evaluate(...)` to run all built-in and custom evaluators concurrently and upload aggregate metrics plus per-row outputs into **Microsoft Foundry Evaluations**.
- Pre-warm your `DefaultAzureCredential` token cache once before parallel evaluator threads launch to avoid credential lock contention.
- **Data-Backed Release Decision (`gpt-4.1` vs. `gpt-4.1-mini`):** Both clear 8/8 gates (`Groundedness 4.83`, `Relevance 4.50`, `Content Safety 0.0%`, `LockoutSafety 5.00`), while `gpt-4.1-mini` leads on `Coherence` (`4.83` vs. `4.67`), `Similarity` (`5.00` vs. `4.83`), and `CitationAccuracy` (`96.3%` vs. `90.3%`) at **4.8x lower cost** (`$0.53` vs. `$2.54` per 1,000 queries) -> **`SHIP gpt-4.1-mini`**.
