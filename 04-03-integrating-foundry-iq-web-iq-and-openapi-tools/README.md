# Lesson 4.3 — Connecting Agents to Enterprise Knowledge: Foundry IQ, Web IQ, OpenAPI & Content Understanding

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objective:** D2.9 — Integrate agent tools, including APIs, knowledge stores, search, content understanding, and custom functions

## What You Will Build

One keyless Microsoft Foundry prompt agent (`MeridianKnowledgeAgent` on `gpt-4.1-mini`) uniting all four enterprise knowledge and tool surfaces in a single `PromptAgentDefinition` with zero API keys:

1. **Foundry IQ / Azure AI Search (`AzureAISearchTool`):** Keyless Microsoft Entra ID project connection (`search-meridian-connection`) with `Search Index Data Reader` RBAC querying `idx-meridian-sops-rag` server-side with verifiable citations.
2. **Live Public Web Grounding (`WebSearchPreviewTool` vs. Web IQ / Bing Grounding):** Built-in server-side `web_search_call` verifying live public standards (`ISO 20816-3`), with explicit compliance-boundary awareness (`Web IQ`).
3. **Declarative REST API Integration (`OpenApiTool`):** OpenAPI 3.0.3 spec (`meridian_external_openapi.json`) invoking `https://api.open-meteo.com/v1/forecast` (`getSiteWeather`) server-side with zero custom HTTP wrapper code, covering all three Foundry OpenAPI auth schemes (`Anonymous`, `ProjectConnection`, and `ManagedIdentity`).
4. **Azure Content Understanding GA (`2025-11-01`):** Strict callable `FunctionTool` (`inspect_field_media_with_content_understanding`, `strict=True`, `additionalProperties: False`) streaming raw gauge photos via keyless Entra ID to `prebuilt-imageSearch`.

## Files Included

- [`meridian_knowledge_agent.py`](meridian_knowledge_agent.py) — Full keyless Python agent script with both the 4-tool live demo and `--tools-audit` mode.
- [`meridian_external_openapi.json`](meridian_external_openapi.json) — OpenAPI 3.0.3 specification for the Meridian Plant Site Weather & Dispatch Safety API (`getSiteWeather`).
- [`.env.example`](.env.example) — Environment variable template (keyless Entra ID via `DefaultAzureCredential`; no API keys).

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry project endpoint, resource name, project name, and Azure AI Search service endpoint.
2. Sign in with Azure CLI (`az login`) using an identity with Foundry project access and `Search Index Data Reader` RBAC on your Search service.
3. Ensure your Foundry project has a keyless `AAD` CognitiveSearch connection named `search-meridian-connection`, Content Understanding GA (`2025-11-01`) model defaults configured, and `meridian_external_openapi.json` placed at `agents/specs/meridian_external_openapi.json`.
4. Install dependencies (`azure-ai-projects`, `azure-identity`, `azure-search-documents`, `httpx`, `python-dotenv`, `openai`) and run:

```bash
uv run python agents/meridian_knowledge_agent.py
uv run python agents/meridian_knowledge_agent.py --tools-audit
```

## Exam AI-103 D2.9 Quick Reference

| Surface | Foundry Tool / Pattern | Authentication | Execution Path |
|---|---|---|---|
| **Foundry IQ / Azure AI Search** | `AzureAISearchTool` + Project Connection | Keyless Entra ID (`AAD`) + `Search Index Data Reader` | Server-side (`azure_ai_search_call`) |
| **Web Search Preview / Web IQ** | `WebSearchPreviewTool` vs. Grounding with Bing / Web IQ | Built-in vs. Dedicated Connection (external compliance boundary) | Server-side (`web_search_call`) |
| **OpenAPI 3.0 REST APIs** | `OpenApiTool` + OpenAPI 3.0.3 JSON spec | `Anonymous`, `ProjectConnection` (API Key/OAuth), or `ManagedIdentity` | Server-side (`openapi_call`) |
| **Azure Content Understanding GA** | Strict `FunctionTool` -> `2025-11-01` `:analyzeBinary` | Keyless Entra ID (`cognitiveservices.azure.com/.default`) | Client tool loop (`function_call`) |
