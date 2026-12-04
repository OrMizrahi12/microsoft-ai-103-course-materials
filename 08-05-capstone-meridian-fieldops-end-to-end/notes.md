# Study Notes — Lesson 8.5: Flagship Capstone: End-to-End Multi-Modal, Multi-Agent Platform on Microsoft Foundry

**Exam AI-103 Coverage:** Full-stack synthesis across **all five official Exam AI-103 domains** — Domain 1 (25–30%), Domain 2 (30–35%), Domain 3 (10–15%), Domain 4 (10–15%), and Domain 5 (10–15%).

---

## 1. Unified Five-Domain Architecture

1. **Domain 1 — Plan & Manage + Pre-Inference Firewall (25–30%):**
   - One keyless Microsoft Entra ID boundary (`DefaultAzureCredential`) governs Microsoft Foundry (`AIServices S0`, `disableLocalAuth=True`, `0` paid PTUs) and Azure AI Search (`Free SKU`, `Semantic Free`, `$0/mo` -> `$0.00/day` idle).
   - Before any prompt reaches a generative model:
     - `TextAnalyticsClient.recognize_pii_entities` redacts sensitive operator PII (`Email`, `Person`, `PersonType`, `PhoneNumber`).
     - `ContentSafetyClient` scores redacted text and raw field imagery across all four harm categories (`0` harm).
     - **Prompt Shields** checks both user and document inputs for direct and indirect prompt injections (`0` attacks).
2. **Domain 3 — Computer Vision & Multimodal Inspection (10–15%):**
   - `run_domain3_vision_gauge` sends the Content-Safety-cleared base64 gauge PNG (`pump_p14_gauge.png`) to `gpt-4.1-mini` via `responses.parse` into strict Pydantic schema `VisionGaugeReading` (`138 PSI`, `RedZone=True`, `PUMP-P14`).
3. **Domain 4 — NLP & Direct Audio Modality (10–15%):**
   - `run_domain4_direct_audio` sends raw WAV radio audio (`urgent_cavitation_alert.wav`) directly to keyless `gpt-audio-mini` via `input_audio` -> `AudioAnomalyReport`, capturing vocal urgency (`URGENT`), severity (`CRITICAL`), and high-frequency mechanical bearing whine / cavitation that text-only transcripts discard.
4. **Domain 5 — Information Extraction & Foundry IQ RAG (10–15%):**
   - `run_domain5_extraction_and_foundry_iq` invokes custom Azure Content Understanding analyzer `meridian_inspection_doc_analyzer` (`status=ready`), grounding `7/7` fields (`PUMP-P14`, `138 PSI`, `82 C`, `6.8 mm/s`, `MCC-4B-P14`, `P14-MS-09`) to verbatim `D(page, polygon)` coordinates (`mean conf=0.952`).
   - Queries `idx-meridian-multimodal-iq` read-only with `VectorFilterMode.PRE_FILTER` (`loto_required eq true and severity eq 'CRITICAL'`) and `meridian-semantic-config`, returning `3` critical LOTO SOP hits (`L2=3.034`) while leaving Free-tier index slots untouched.
5. **Domain 2 — Multi-Agent Orchestration, HITL, OpenTelemetry & Automated Eval Gate (30–35%):**
   - **Agent 1 (`MultimodalIntakeSpecialist`):** Fuses redacted dispatch text, vision telemetry, direct audio findings, and grounded PDF fields into `IncidentEvidencePacket`.
   - **Agent 2 (`FoundryIQDispatchAgent`):** Produces `CapstoneDispatchPlan` grounded strictly in exact SOP titles and verbatim Content Understanding `D(page, polygon)` spans (`Breaker=MCC-4B-P14`, `Valve=V14`, `Kit=P14-MS-09`).
   - **Agent 3 (`SafetyGovernanceCritic`):** Performs reflection auditing OSHA 1910.147 compliance and zero PII leakage (`GovernanceCritiqueVerdict`).
   - **Human-in-the-Loop Gate:** Requires explicit supervisor sign-off (`ShiftSupervisor-OPS1`), stamping an immutable SHA-256 audit hash (`cc26536f37a61bba`).
   - **OpenTelemetry (`CapstoneSpanCollector`):** Links all `12` nested W3C spans (`1` root + `11` child, all `OK`) under one 32-character `trace_id` with latency and token telemetry (`8,148` total tokens).
   - **Automated Release Evaluation Gate (`run_automated_eval_gate`):** Enforces 6 release checks (`Groundedness 5.0/5`, `Coherence 5.0/5`, `Zero-PII 1.00`, `Provenance 6/6`, `OSHA 9/9`, latency budget) -> `EVAL GATE: PASS`.

---

## 2. Exam AI-103 Full-Stack Synthesis Matrix

| Exam Domain | Weight | Live Capstone Capability | Verified Evidence |
|---|---:|---|---|
| **Domain 1: Plan & Manage** | 25–30% | Keyless Entra ID, `disableLocalAuth=True`, PII Redaction, Content Safety, Prompt Shields | `4` PII redacted, `Text=0 Image=0`, `0` attacks (`9,981ms`), `0` paid PTUs, `$0.00/day` idle |
| **Domain 2: Generative AI & Agents** | 30–35% | 3-Agent Sequential + Critic Reflection, SHA-256 HITL, 12-Span OTel, 6-Check Eval Gate | `4,206` agent tok, `ShiftSupervisor-OPS1` approved, `12/12` OK spans, `Ground=5.0/5`, `OSHA=9/9` |
| **Domain 3: Computer Vision** | 10–15% | Image Content Safety + `gpt-4.1-mini` structured `responses.parse` inspection | `138 PSI`, `RedZone=True`, `PUMP-P14` (`3,326ms`, `1,746 tok`) |
| **Domain 4: NLP & Audio** | 10–15% | PII redaction + direct `gpt-audio-mini` `input_audio` acoustic triage | `URGENT` / `CRITICAL` bearing whine & cavitation (`3,912ms`, `381 tok`) |
| **Domain 5: Extraction & RAG** | 10–15% | Custom Content Understanding `D(page, polygon)` + Foundry IQ `PRE_FILTER` Hybrid + L2 | `7/7` grounded fields (`conf=0.952`, `16,547ms`) + `3` LOTO hits (`L2=3.034`, `2,042ms`) |

---

## 3. Verified Live Benchmarks (`eastus2`, `$0.00/day` Idle)

- **Hero End-to-End Pipeline (`meridian_fieldops_capstone.py`):** `50.4s` script elapsed (`52.6s` wall wait), `8,148` total tokens, `12` nested W3C OTel spans (`status=OK`), `EVAL GATE: PASS`, **`CAPSTONE VERDICT: PASS`**.
- **Governance & 5-Domain Audit (`meridian_capstone_audit.py`):** `7.9s` elapsed (`9.6s` wall wait), verified `AIServices S0` (`disableLocalAuth=True`, `0` PTUs), `7` pay-per-use deployments (`gpt-4.1`, `gpt-4.1-mini`, `gpt-audio-mini`, `text-embedding-3-large`, `gpt-image-1.5`, `gpt-5.4-mini`, `Fal-MiniMax-H3-Max`), `8` running Foundry agents, `meridian_inspection_doc_analyzer` (`ready`), Search `Free SKU` (`$0/mo`), zero PII leak across JSON artifacts, **`CAPSTONE AUDIT: PASS`**.

---

## 4. Five Capstone Principles for Production & Exam AI-103

1. **Keyless Unified Governance** — Enforce `disableLocalAuth=true` and `DefaultAzureCredential` across Foundry models, Content Understanding, agents, and Search so zero API keys exist in code or config.
2. **Pre-Inference Defense in Depth** — Pair PII redaction with Content Safety (Text + Image) and Prompt Shields before any external payload reaches an LLM.
3. **Cross-Modal Grounding** — Fuse typed vision telemetry, direct raw-audio analysis, Content Understanding `D(page, polygon)` spans, and `VectorFilterMode.PRE_FILTER` semantic SOP citations.
4. **Reflection + Human-in-the-Loop Sign-Off** — Validate OSHA safety rules and zero PII leakage with a dedicated critic agent before gating physical actions behind immutable SHA-256 supervisor approval.
5. **Trace + Eval Gating** — Prove every release with linked W3C OpenTelemetry spans and automated quality thresholds covering groundedness, coherence, provenance, safety, and latency.
