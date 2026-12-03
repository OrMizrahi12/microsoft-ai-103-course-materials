# Lesson 5.3 — Model Reflection, Self-Critique Loops & Hybrid LLM + Rules Orchestration

Hands-on code and study companion for **Microsoft Exam AI-103 (Developing AI Apps and Agents on Azure)** covering:

- **D2.14** — Implement model reflection, chain-of-thought evaluations, and self-critique loops
- **D2.16** — Orchestrate multiple models, flows, or hybrid LLM and rules engines

## What Is Included

| File | Description |
|---|---|
| `reflection_hybrid_router.py` | End-to-end keyless Python pipeline combining pre-LLM deterministic rules (`scrub_pii_pre_llm`, `evaluate_spend_policy`), a 3-tier dynamic router (`gpt-4.1-mini`, `gpt-4.1`, `gpt-5.4-mini`), a bounded Generator -> CoT Critic reflection loop (`MAX_REFLECTION_ROUNDS = 3`), post-LLM OSHA compliance verification, and `--routing-audit`. |
| `.env.example` | Environment variable template (keyless Microsoft Entra ID — zero API keys). |
| `notes.md` | Structured Exam AI-103 study notes, decision matrices, and key takeaways. |

## Prerequisites

1. Python 3.11+ with [`uv`](https://docs.astral.sh/uv/) (or `pip`).
2. Signed in to Azure CLI (`az login`) with **Azure AI User** (or equivalent RBAC role) on your Microsoft Foundry project.
3. Three pay-per-token deployments in your Foundry project (`eastus2` or your region):
   - `gpt-4.1-mini` (Tier 1 routine lookups)
   - `gpt-4.1` (Tier 2 compliance drafting + Reflection Generator)
   - `gpt-5.4-mini` (Tier 3 CoT audit + Reflection Critic)

## Setup & Run

```bash
cp .env.example .env
# Edit .env with your Foundry project endpoint and deployment names

uv pip install azure-ai-projects azure-identity openai pydantic python-dotenv

# 1. Run the live Hybrid Rules + 3-Tier Router + Bounded Reflection pipeline
uv run python reflection_hybrid_router.py

# 2. Run the Reflection Patterns, Retry Breaker & Tiered Cost Audit
uv run python reflection_hybrid_router.py --routing-audit
```

## Security & Cost Notes

- **Keyless by default:** Uses `DefaultAzureCredential` over Microsoft Entra ID with `disableLocalAuth: true` (API key auth disabled).
- **Zero idle cost:** Consumes pay-per-token Microsoft Foundry deployments only during execution (`$0.00/day` idle compute).
- **Synthetic test data only:** The sample shift incident uses synthetic RFC 2606 (`example.com`), `555-0199`, and `EMP-9042` identifiers to demonstrate pre-LLM PII scrubbing safely.
