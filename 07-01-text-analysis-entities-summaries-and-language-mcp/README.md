# Lesson 7.1 — Text Analysis: Entities, Topics, Summaries, Structured JSON & Azure Language MCP

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Section 7 · Exam Domain 4 Kickoff (Objectives D4.1 & D4.2)**

This student kit contains the runnable Python scripts, environment template, and sample outputs from Lesson 7.1, demonstrating how to pair **deterministic Azure AI Language** (`azure-ai-textanalytics`), **Azure AI Content Safety Text API**, **PII-redacted `gpt-4.1-mini` Strict Pydantic JSON**, and Microsoft's **Hosted Azure Language MCP Server** (`/language/mcp`) under one keyless Microsoft Foundry (`AIServices S0`) resource.

## Included Files

- `meridian_ticket_analyzer.py` — 4-stage production pipeline:
  1. **Deterministic Azure AI Language SDK** (`recognize_entities`, `extract_key_phrases`, `analyze_sentiment` with `show_opinion_mining=True`, `recognize_pii_entities`, `begin_extract_summary`, `begin_abstract_summary`)
  2. **Azure AI Content Safety Text API** (`EightSeverityLevels` `0..7` across Hate, SelfHarm, Sexual, Violence) + **PII-Before-LLM Gate** + **`gpt-4.1-mini` Responses API Strict Pydantic JSON** (`MeridianTicketReport`)
  3. **Hosted Azure Language MCP Server** (`RemoteLanguageMcpServer`, `/language/mcp?api-version=2025-11-15-preview`, discovering 11 live tools over Streamable HTTP via `mcp` Python SDK)
  4. **Deterministic vs Generative Comparison Table** and manifest export
- `meridian_language_audit.py` — Live Exam AI-103 D4.1–D4.2 audit:
  - Verifies `disableLocalAuth=true` keyless posture via Azure CLI
  - Runs a two-pass repeatability benchmark (`Azure AI Language` 100% deterministic vs `gpt-4.1-mini` at `temperature=0.7`)
  - Audits the 4 synthetic PII markers (`0/4` leaked pre-LLM) and live hosted Language MCP handshake
  - Prints the Exam AI-103 D4.1–D4.2 service selection matrix
- `.env.example` — Environment variable template (keyless Entra ID only; zero API keys)
- `assets/ticket_analysis_manifest.json` — Sample structured manifest produced by `meridian_ticket_analyzer.py`
- `assets/dashboard.html` — Static 4-card visual diff dashboard (Raw vs PII-Redacted diff, NER & Opinion Mining, Strict JSON & Summaries, Hosted Language MCP & Decision Matrix)
- `notes.md` — Concise Exam AI-103 D4.1–D4.2 study notes and architecture reference

## Prerequisites

- Python 3.11+ and `uv` (or `pip`)
- Azure CLI signed in (`az login`) with **Cognitive Services User** and **Azure AI User** RBAC roles on your Microsoft Foundry (`AIServices S0`) resource (`disableLocalAuth=true`)
- A deployed `gpt-4.1-mini` model in your Microsoft Foundry project

## Quick Start

```bash
# 1. Copy environment template and set your Foundry resource/project values
cp .env.example .env

# 2. Install required packages
uv pip install azure-ai-textanalytics==5.4.0 azure-ai-projects>=2.0.0 azure-identity mcp>=2.3.0 openai httpx pydantic python-dotenv

# 3. Verify Azure CLI authentication (keyless Entra ID)
az account show

# 4. Run the 4-stage Meridian Ticket Analyzer
uv run python meridian_ticket_analyzer.py

# 5. Run the Repeatability, PII Gate & Exam AI-103 Decision Audit
uv run python meridian_language_audit.py
```

## Security & Cost Notes

- **Zero API keys:** All SDK, REST, and Hosted MCP calls authenticate via `DefaultAzureCredential` (`https://cognitiveservices.azure.com/.default`). When copying starter snippets from the Foundry Language Playground (`Code` tab), swap `AzureKeyCredential` for `DefaultAzureCredential` when `disableLocalAuth=true` is enforced.
- **Pay-per-use only:** Runs on standard `AIServices S0` with `$0.00/day` idle spend and zero hourly compute clusters.
- **Synthetic test data only:** All incident ticket samples use fictional placeholders (`Jordan Vance`, `555-019-4821`, RFC 2606 `tech-sample@example.com`, `742 Gridline Road`).
