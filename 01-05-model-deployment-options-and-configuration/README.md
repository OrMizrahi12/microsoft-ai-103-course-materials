# Lesson 1.5 — Model Deployment Options: Standard, Global, Data Zone, PTU & Serverless

**Course:** Microsoft AI-103: Azure AI Apps & Agents Developer (Section 1, Lesson 5)  
**Exam Domains Covered:**
- **D1.6** — Choose appropriate deployment options
- **D1.7** — Configure model and agent deployments

## What You Build in This Lesson

You provision and verify a pay-per-token four-model fleet in Microsoft Foundry (`eastus2`) across three residency tiers—with zero API keys stored anywhere:

| Deployment Name | Model & Version | Deployment SKU | Capacity (TPM) | Upgrade Policy | Role |
|---|---|---|---:|---|---|
| `gpt-4.1` | `gpt-4.1` (`2025-04-14`) | `Standard` (Regional) | `30K` | `OnceNewDefaultVersionAvailable` | Flagship multimodal LLM (strict single-region) |
| `gpt-4.1-mini` | `gpt-4.1-mini` (`2025-04-14`) | `GlobalStandard` | `50K` | `OnceNewDefaultVersionAvailable` | Fast / high-throughput routing & triage |
| `gpt-5.4-mini` | `gpt-5.4-mini` (`2026-03-17`) | `DataZoneStandard` (US) | `50K` | `OnceNewDefaultVersionAvailable` | Reasoning-capable GA model inside US Data Zone |
| `text-embedding-3-large` | `text-embedding-3-large` (`1`) | `Standard` (Regional) | `120K` | `OnceNewDefaultVersionAvailable` | 3,072-dimension vector embeddings for RAG |

> **Cost Note:** All four deployments are **100% pay-per-token** ($0 idle hourly cost). No Provisioned Throughput Units (PTUs) or Managed Compute GPU VMs are provisioned.

## Files in This Student Kit

- [`.env.example`](.env.example) — Environment template containing resource and deployment names (zero API keys).
- [`deploy_models.sh`](deploy_models.sh) — Repeatable Azure CLI script to deploy `gpt-4.1`, `gpt-4.1-mini`, and `text-embedding-3-large` across `Standard` and `GlobalStandard` SKUs, including `--spillover-deployment-name` guidance for production PTU workloads.
- [`verify_deployments.py`](verify_deployments.py) — Keyless Python smoke test authenticating via Microsoft Entra ID (`DefaultAzureCredential` + `get_bearer_token_provider`) against the Azure OpenAI v1 Responses and Embeddings APIs.
- [`notes.md`](notes.md) — Concise Exam AI-103 D1.6 & D1.7 quick-reference guide covering SKU routing, quota & TPM caps, version upgrade policies, Dynamic Quota, and PTU Spillover.

## Quick Start

1. **Prerequisites**
   - Azure CLI signed in (`az login`) with `Cognitive Services OpenAI User` on your Microsoft Foundry resource.
   - Python 3.11+ with `openai`, `azure-identity`, and `python-dotenv` installed (e.g., via `uv add openai azure-identity python-dotenv`).

2. **Configure `.env`**
   ```bash
   cp .env.example .env
   # Fill in your Foundry resource name, project name, and resource group (no API keys!)
   ```

3. **Deploy `gpt-5.4-mini` on Data Zone Standard** (via the Microsoft Foundry portal under **Catalog -> gpt-5.4-mini -> Deploy -> Custom settings -> Data Zone Standard**, 50K TPM, `OnceNewDefaultVersionAvailable`), or add a matching `az cognitiveservices account deployment create` command.

4. **Automate the Remaining 3 Deployments via Azure CLI**
   ```bash
   export AZURE_RESOURCE_GROUP="rg-meridian-ai103"
   export FOUNDRY_RESOURCE_NAME="<your-foundry-resource>"
   bash deploy_models.sh
   ```

5. **Inspect Live Inventory**
   ```bash
   az cognitiveservices account deployment list \
     -g "$AZURE_RESOURCE_GROUP" -n "$FOUNDRY_RESOURCE_NAME" \
     --query "[].{Name:name, Model:properties.model.name, Version:properties.model.version, SKU:sku.name, TPM_K:sku.capacity, Upgrade:properties.versionUpgradeOption, State:properties.provisioningState}" \
     -o table
   ```

6. **Run the Keyless Smoke Test**
   ```bash
   uv run python verify_deployments.py
   ```
   Expected output confirms `[PASS]` across all four models, `dims=3072 norm=1.000` for embeddings, and `Auth Hygiene | Microsoft Entra ID (DefaultAzureCredential, 0 keys)`.
