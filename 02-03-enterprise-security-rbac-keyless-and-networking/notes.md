# Exam AI-103 Objective D1.12 — Quick Reference Notes

**Objective:** Configure security, including managed identity, private networking, keyless credentials, and role policies

## 1. System-Assigned vs. User-Assigned Managed Identities

| Feature | System-Assigned Managed Identity | User-Assigned Managed Identity (UAMI) |
|---|---|---|
| Lifecycle | 1:1 with parent Azure resource (deleted automatically when resource is deleted) | Independent Azure resource (survives compute rebuilds and container redeploys) |
| Sharing | Dedicated to a single resource | Shared across multiple agent workers, Container Apps, or AKS pods |
| Pre-authorization | Granted only after resource exists | Can be created and granted RBAC before compute deploys |
| Cost | `$0/mo` | `$0/mo` |
| Typical Meridian use | Foundry resource, Foundry project, Azure AI Search | Portable worker identity (`id-meridian-agent-worker`) |

## 2. Control-Plane vs. Least-Privilege Data-Plane RBAC

| Plane | Built-In Role | Scope & Purpose |
|---|---|---|
| Control Plane | `Owner`, `Contributor`, `Foundry Account Owner` | Administer Azure resources, deployments, networking, and policies |
| Data Plane | `Foundry User` *(live Azure rename of Exam AI-103's `Azure AI User`; same role ID `53ca6127-db72-4b80-b1b0-d745d6d5456d`)* | Project-scoped runtime access to Microsoft Foundry projects and agents |
| Data Plane | `Cognitive Services OpenAI User` | Model inference without permission to create or delete deployments |
| Data Plane | `Search Index Data Reader` | Read-only queries against Azure AI Search indexes (cannot alter schema or index data) |
| Data Plane | `Key Vault Secrets User` | Read secret values in RBAC-enabled Key Vaults (`enableRbacAuthorization: true`) |
| Legacy Note | `Azure AI Developer` | Applies to legacy Hub-based / Azure Machine Learning workspaces, not new Microsoft Foundry projects |

- Always pass `--assignee-principal-type ServicePrincipal` in `az role assignment create` for newly created Managed Identities to avoid Entra ID replication race errors.

## 3. Keyless Authentication (`disableLocalAuth: true`)
- Setting `properties.disableLocalAuth = true` on a Microsoft Foundry / Azure AI Services resource disables **both**:
  1. **Control-plane key listing:** `az cognitiveservices account keys list` fails with `BadRequest: Failed to list key. disableLocalAuth is set to be true` — even for a Subscription Owner.
  2. **Data-plane API-key calls:** requests sending an `api-key` header fail with `HTTP 401 Access Denied` (or `HTTP 403`).
- The Microsoft Foundry portal continues working over your Entra ID session and automatically switches code samples to `DefaultAzureCredential`.
- In Python:
  - OpenAI / Foundry client: pass `get_bearer_token_provider(DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default")` as `api_key`.
  - Azure AI Search client: pass `credential=DefaultAzureCredential()` directly into `SearchClient`.

## 4. Private Networking, Private DNS & Managed Virtual Networks

### Six Required Private DNS Zones
1. `privatelink.services.ai.azure.com` (Microsoft Foundry)
2. `privatelink.openai.azure.com` (Azure OpenAI)
3. `privatelink.cognitiveservices.azure.com` (Azure AI Services)
4. `privatelink.search.windows.net` (Azure AI Search)
5. `privatelink.vaultcore.azure.net` (Azure Key Vault)
6. `privatelink.blob.core.windows.net` (Azure Storage Blob; use `environment().suffixes.storage` in Bicep)

### Key Exam Details
- **Private Endpoint Subnet Requirement:** Set `privateEndpointNetworkPolicies: 'Disabled'` on `snet-private-endpoints` so Azure can attach Private Link NICs.
- **Foundry Private Endpoint DNS Group:** Bind all **three** AI zones (`services.ai`, `openai`, `cognitiveservices`) inside one `privateDnsZoneGroups` resource on the Foundry Private Endpoint.
- **Public Access Lockdown:** Production environments set `publicNetworkAccess: 'Disabled'` (and `networkAcls.defaultAction: 'Deny'`) once Private Endpoints and DNS links are live.
- **Standard Agent Service Network Injection:** Binds the Agent runtime to a delegated subnet in your own VNet; the delegated subnet **cannot be changed after deployment** without redeploying the template.
- **Foundry Managed Virtual Network Modes:**
  - `Allow Internet Outbound` — permits general outbound internet egress from managed compute.
  - `Allow Only Approved Outbound` — restricts egress strictly to explicitly configured outbound rules (FQDN / Private Endpoint allowlists).
