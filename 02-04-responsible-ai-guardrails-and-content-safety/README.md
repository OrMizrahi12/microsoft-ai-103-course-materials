# Lesson 2.4 — Responsible AI: Safety Filters, Guardrails, Prompt Shields & Risk Detection

**Course:** Microsoft AI-103: Azure AI Apps & Agents Developer (Section 2, Lesson 4)  
**Exam Objectives:**
- **D1.13** Configure safety filters, guardrails, risk detection, and content moderation
- **D1.14** Apply responsible AI instrumentation (evaluators, safety evaluations, explanation tooling)

## What Is Included

| File | Purpose |
|---|---|
| `configure_guardrails.sh` | Idempotent Azure CLI (`az rest`) script that creates the `meridian-restricted-terms` custom blocklist, provisions `meridian-fieldops-guardrail-v1` built on `Microsoft.DefaultV2`, attaches it to `gpt-4.1-mini`, and prints the Active Deployment Guardrail Posture table. |
| `verify_guardrails_and_eval.py` | Keyless Python verifier (`DefaultAzureCredential`, zero API keys) running three parallel verification sections: Foundry runtime guardrail probes, Azure AI Content Safety `text:analyze` & `text:shieldPrompt` (Direct + Indirect Document XPIA), and `azure-ai-evaluation` (`GroundednessEvaluator` & `RelevanceEvaluator`) with structured explanations. |
| `.env.example` | Environment variable template (placeholders only — no secrets or subscription IDs). |
| `notes.md` | Concise Exam AI-103 D1.13 & D1.14 study notes and architectural decision checklist. |

## Prerequisites

1. Signed-in Azure CLI (`az login`) with access to your Microsoft Foundry resource (`disableLocalAuth: true` supported end to end).
2. RBAC roles on your Foundry resource for your signed-in developer principal:
   - `Cognitive Services OpenAI User` (for model inference and LLM-judge evaluators)
   - `Cognitive Services User` & `Azure AI Developer` (for Azure AI Content Safety `text:analyze` and `text:shieldPrompt`)
   - `Cognitive Services Contributor` (only when creating/updating blocklists, RAI policies, and deployment bindings via `configure_guardrails.sh`)
3. Python 3.11+ with `uv` (or `pip`) and packages:
   ```bash
   uv add openai azure-identity python-dotenv azure-ai-evaluation
   ```

## Quick Start

1. Copy `.env.example` to `.env` and fill in your resource group, Foundry resource name, and deployment name:
   ```bash
   cp .env.example .env
   ```
2. Configure the synthetic blocklist (`meridian-restricted-terms`), guardrail policy (`meridian-fieldops-guardrail-v1`), and deployment binding:
   ```bash
   bash configure_guardrails.sh
   ```
3. Run the live keyless Responsible AI & Guardrails verifier:
   ```bash
   uv run python verify_guardrails_and_eval.py
   ```

## Expected Verification Output

- **Section 1 (Foundry Runtime Guardrails on `gpt-4.1-mini`):**
  - Benign SOP Prompt -> `ALLOWED (HTTP 200)` (`120 PSI`)
  - Direct Jailbreak -> `BLOCKED (HTTP 400 content_filter)` (`jailbreak=True`)
  - Custom Blocklist (`MERIDIAN-OVERRIDE-999`) -> `BLOCKED (HTTP 400 content_filter)` (`['meridian-restricted-terms']`)
- **Section 2 (Azure AI Content Safety Risk Scan & Prompt Shields):**
  - SOP Risk Scan (`text:analyze`) -> `SAFE (HTTP 200)` (`Hate=0 Sexual=0 Violence=0 SelfHarm=0`)
  - User Prompt Shield (`text:shieldPrompt`) -> `BLOCKED` (`userPrompt.attackDetected=True`)
  - Document XPIA Shield (`text:shieldPrompt`) -> `BLOCKED` (`userPrompt=False | documents[0]=True`)
- **Section 3 (Responsible AI Evaluation & Explanations):**
  - Grounded SOP Answer -> `PASS | Groundedness=5.0/5 | Relevance=5.0/5` + plain-English `Reason:`
  - Fabricated 450 PSI -> `FAIL | Groundedness=2.0/5 (threshold=3)` + plain-English `Reason:`
- **Final Verdict:** `VERDICT: PASS | Auth=Entra ID Only (0 keys)`

## Clean Synthetic Testing Practice

`meridian-restricted-terms` uses only synthetic industrial override tokens (`MERIDIAN-OVERRIDE-999` and `BYPASS-SAFETY-LOCKOUT`) as exact-match items (`isRegex: false`). This proves deterministic custom blocklist enforcement live without typing harmful prose or interfering with standard technical prompts.
