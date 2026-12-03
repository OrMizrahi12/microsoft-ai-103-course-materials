# Lesson 2.3 — Enterprise AI Security: Managed Identity, Keyless Auth, RBAC & Private Networking

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Exam Objective:** D1.12 Configure security, including managed identity, private networking, keyless credentials, and role policies

## What's Included
- [`configure_security_rbac.sh`](./configure_security_rbac.sh) — Idempotent Azure CLI script creating the `$0/mo` User-Assigned Managed Identity (`id-meridian-agent-worker`), assigning four least-privilege data-plane RBAC roles, and enforcing `properties.disableLocalAuth=true` on Microsoft Foundry while preserving lab `publicNetworkAccess`.
- [`verify_keyless_security.py`](./verify_keyless_security.py) — End-to-end Python verifier proving live that ARM key listing (`BadRequest`) and static API-key calls (`HTTP 401/403`) are blocked while `DefaultAzureCredential` passes `HTTP 200` across Microsoft Foundry (`gpt-4.1-mini`) and Azure AI Search (`idx-meridian-sops`).
- [`private-networking.bicep`](./private-networking.bicep) — Production private networking blueprint (`vnet-meridian-ai103`, `snet-private-endpoints` with `privateEndpointNetworkPolicies: 'Disabled'`, `snet-agents`, 6 `privatelink.*` Private DNS Zones + VNet links, and 4 Private Endpoints + Private DNS Zone Groups).
- [`.env.example`](./.env.example) — Zero-key environment configuration template.
- [`notes.md`](./notes.md) — Concise Exam AI-103 D1.12 study notes and quick-reference tables.

## Prerequisites
- Azure CLI (`az login` completed with RBAC permissions on your resource group)
- Python 3.11+ with `azure-identity`, `azure-search-documents`, `openai`, and `python-dotenv`
- Microsoft Foundry resource + project, Azure AI Search index, and RBAC-enabled Key Vault from Section 1 & Lesson 2.2

## Quick Start

1. Configure your environment (no API keys):
   ```bash
   cp .env.example .env
   # Edit .env with your resource names
   ```

2. Create the User-Assigned Managed Identity, assign the 4 data-plane RBAC roles, and enforce `disableLocalAuth=true`:
   ```bash
   bash configure_security_rbac.sh
   ```

3. Confirm ARM blocks static key listing even for a Subscription Owner:
   ```bash
   az cognitiveservices account keys list -g "$AZURE_RESOURCE_GROUP" -n "$FOUNDRY_RESOURCE_NAME"
   # Expected: (BadRequest) Failed to list key. disableLocalAuth is set to be true
   ```

4. Run the end-to-end keyless verification suite:
   ```bash
   python verify_keyless_security.py
   ```

5. Validate the Private Endpoint & Private DNS Bicep template at zero hourly spend:
   ```bash
   az bicep lint --file private-networking.bicep
   az deployment group what-if -g "$AZURE_RESOURCE_GROUP" -f private-networking.bicep
   ```

## Lab Cost-Safety Reminder
- Do **not** set `publicNetworkAccess: Disabled` on your lab resources unless you have a private VNet VPN, ExpressRoute, or jump host — otherwise your local workstation will be locked out of subsequent lessons.
- Running `az deployment group what-if` previews all 21 planned private networking resources against Azure Resource Manager at `$0.00` spend.
