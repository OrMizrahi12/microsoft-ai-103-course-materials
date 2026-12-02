# Exam AI-103 Study Notes — Domain 1.5: Azure Infrastructure & Microsoft Foundry Architecture

## 1. Modern Resource-Based Foundry vs. Legacy Hub-Based Projects

| Dimension | Modern Resource-Based Microsoft Foundry | Legacy Hub-Based AI Studio / ML Workspace |
|---|---|---|
| **Parent Resource** | `Microsoft.CognitiveServices/accounts` with `kind: 'AIServices'` and `allowProjectManagement: true` | Azure Machine Learning Hub (`Microsoft.MachineLearningServices/workspaces`) |
| **Child Workspace** | `Microsoft.CognitiveServices/accounts/projects` (nested under parent Foundry resource) | Hub-backed Project workspace |
| **Extra Plumbing** | None required for core Agents, Responses, and Models | Required dedicated ML workspace + mandatory hub storage plumbing |
| **Identity & RBAC** | Independent `SystemAssigned` managed identities on both parent resource and child project | Shared hub RBAC with heavier inheritance chains |
| **Unified Endpoint** | `https://<foundry-resource>.services.ai.azure.com/api/projects/<project>` | Fragmented endpoints across ML & OpenAI resources |

**Exam Key Fact:** Two properties turn a Cognitive Services account into a Microsoft Foundry parent resource capable of hosting child projects:
1. `kind: 'AIServices'`
2. `properties.allowProjectManagement: true` (alongside a `customSubDomainName`)

## 2. Deterministic Naming with `uniqueString()`

- Storage Accounts (`3–24` lowercase alphanumeric), Key Vaults (`3–24` globally unique), and Foundry custom subdomains must be globally unique across Azure.
- `take(uniqueString(resourceGroup().id), 6)` produces deterministic suffixes per resource group, preventing name collisions across dev/staging/prod while keeping re-deployments idempotent.

## 3. Enterprise Security & Compliance Defaults

- **Key Vault RBAC (`enableRbacAuthorization: true`):** Modern Azure architecture prefers Microsoft Entra ID RBAC role assignments (fine-grained, auditable, short-lived tokens) over legacy Vault Access Policies.
- **Hardened StorageV2:** Always set `allowBlobPublicAccess: false`, `minimumTlsVersion: 'TLS1_2'`, and `supportsHttpsTrafficOnly: true` so grounding documents and agent artifacts never leak publicly.
- **Keyless Project Connections (`authType: 'AAD'`):** Connecting Azure Storage to Foundry with `authType: 'AAD'` authenticates via Microsoft Entra ID so zero static storage keys exist in code, `.env`, or portal connections (`No key available`).
- **Safe Bicep Outputs:** Deployment outputs are persisted and readable in Azure Resource Manager deployment history. Never output API keys, SAS tokens, or connection strings from Bicep templates.

## 4. Observability Architecture

- Create a **Log Analytics Workspace** (`PerGB2018`, 30-day retention) first.
- Link **Workspace-based Application Insights** using `WorkspaceResourceId: logAnalytics.id`.
- Attach Application Insights to the Foundry parent resource via `Microsoft.CognitiveServices/accounts/connections` (`category: 'AppInsights'`, `isSharedToAll: true`) so OpenTelemetry traces and agent spans flow automatically without developers copying keys into Git.

## 5. Safe Deployment & Local Configuration Workflow

1. `az bicep lint -f main.bicep` — catches syntax, API version, and best-practice issues locally.
2. `az deployment group what-if` — previews every `Create`, `Modify`, and `Delete` action before touching live infrastructure.
3. `az deployment group create` — idempotently provisions the stack in the target region (e.g. `eastus2`), eliminating portal region-default drift.
4. **Local `.env` Hygiene:** Store only non-secret configuration (`FOUNDRY_PROJECT_ENDPOINT`, resource names, region), keep `.env` in `.gitignore`, and authenticate locally with `DefaultAzureCredential` (`az login` / Entra ID).
