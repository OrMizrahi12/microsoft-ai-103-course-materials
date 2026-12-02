# Lesson 1.4 — Designing Azure Infrastructure & Provisioning a Microsoft Foundry Project

**Course:** Microsoft AI-103 — Developing AI Apps and Agents on Azure  
**Exam Domain:** D1.5 — Design Azure infrastructure for AI apps and agent-based solutions  
**Capstone Project:** Meridian FieldOps AI

## What You Will Build

A repeatable, keyless Azure infrastructure stack defined in a single 118-line Bicep template (`main.bicep`) and verified end-to-end with a Python validation script (`verify_foundry_infra.py`):

1. **Log Analytics Workspace** (`log-meridian-ai103`, `PerGB2018`, 30-day retention)
2. **Workspace-based Application Insights** (`appi-meridian-ai103`, wired via `WorkspaceResourceId`)
3. **Hardened StorageV2 Account** (`allowBlobPublicAccess: false`, `TLS1_2`, `supportsHttpsTrafficOnly: true`)
4. **RBAC-enabled Azure Key Vault** (`enableRbacAuthorization: true`, soft delete enabled)
5. **Microsoft Foundry Resource** (`Microsoft.CognitiveServices/accounts`, `kind: 'AIServices'`, `sku: 'S0'`, `allowProjectManagement: true`, `SystemAssigned` managed identity)
6. **Microsoft Foundry Project** (`Microsoft.CognitiveServices/accounts/projects`, `meridian-fieldops-proj`, `SystemAssigned` managed identity)
7. **Two Managed Connections:** Application Insights (`AppInsights`, server-side ARM) and keyless Storage (`AzureStorageAccount`, `authType: 'AAD'` via Microsoft Entra ID)

## Files in This Kit

- `main.bicep` — Complete 118-line Bicep template (6 Azure resources, 2 Foundry connections, 6 secret-free outputs).
- `verify_foundry_infra.py` — Pydantic + Azure CLI verifier confirming live resource settings and `.env` hygiene.
- `.env.example` — Non-secret local configuration template.
- `notes.md` — Concise Exam AI-103 Domain 1.5 study notes.

## Prerequisites

- Azure CLI (`az --version`) signed in (`az login`) with permission to create resources in a target resource group.
- Bicep CLI (`az bicep version`, bundled with Azure CLI).
- Python 3.11+ with `python-dotenv` and `pydantic` installed (e.g. `uv add python-dotenv pydantic` or `pip install python-dotenv pydantic`).

## Step-by-Step Deployment

### 1. Create the Resource Group (East US 2)

```bash
az group create --name rg-meridian-ai103 --location eastus2
```

### 2. Lint the Bicep Template

```bash
az bicep lint -f main.bicep
```

Expected result: zero errors and zero warnings.

### 3. Preview Changes with What-If

```bash
az deployment group what-if \
  -g rg-meridian-ai103 \
  -f main.bicep \
  --result-format ResourceIdOnly
```

Verify that all 8 `Create` operations appear before deploying live.

### 4. Deploy Live to East US 2

```bash
az deployment group create \
  -g rg-meridian-ai103 \
  -f main.bicep \
  --query "properties.{State:provisioningState, Foundry:outputs.foundryResourceName.value, Project:outputs.foundryProjectName.value, Endpoint:outputs.foundryProjectEndpoint.value, Storage:outputs.storageAccountName.value, KeyVault:outputs.keyVaultName.value, AppInsights:outputs.appInsightsName.value}" \
  -o yaml
```

### 5. Confirm Live Resources via Azure CLI

```bash
az resource list \
  -g rg-meridian-ai103 \
  --query "[].{Name:name, Type:type, Location:location}" \
  -o table
```

### 6. Configure Local `.env` and Verify

Copy `.env.example` to `.env`, fill in your deployment output values (zero API keys!), ensure `.env` is in `.gitignore`, and run:

```bash
python verify_foundry_infra.py
```

Expected output: 7 green `[PASS]` lines ending with `[PASS] Foundry Project endpoint configured`.

## Cleanup (Optional)

When you are finished with the entire course and want to stop ongoing storage/logging charges:

```bash
az group delete --name rg-meridian-ai103 --yes --no-wait
```
