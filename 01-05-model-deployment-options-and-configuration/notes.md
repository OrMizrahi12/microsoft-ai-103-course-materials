# Exam AI-103 Quick Notes — Domains D1.6 & D1.7

## D1.6: Choose Appropriate Deployment Options

| Deployment Option | Billing Model | Data Processing Boundary | Best Used For |
|---|---|---|---|
| **Regional Standard** (`Standard`) | Pay-per-token | Strictly within your single Azure region (e.g., `eastus2`) | Strict single-region data residency requirements; steady moderate traffic |
| **Data Zone Standard** (`DataZoneStandard`) | Pay-per-token | Within your designated geographic zone (US Data Zone or EU Data Zone) | Regional compliance zones (US/EU) with higher TPM quota than Regional Standard |
| **Global Standard** (`GlobalStandard`) | Pay-per-token | Processed globally across Microsoft Azure regions (data at rest stays in resource geography) | Maximum throughput, highest default quota, lowest per-token cost where global processing is permitted |
| **Global / Data Zone Batch** | Discounted pay-per-token | Async 24-hour completion window (Global or Data Zone) | Large offline evaluations, backfills, and non-interactive batch pipelines |
| **Provisioned Throughput (PTU)** | Reserved hourly capacity (Regional, Data Zone, or Global) | Matches chosen PTU scope | High-volume production workloads needing predictable low latency and guaranteed capacity SLAs |
| **Serverless API (MaaS)** | Pay-per-token | Managed partner inference endpoints | Partner models (Phi, Llama, Mistral, Cohere) without managing GPU infrastructure |
| **Managed Compute** | Hourly dedicated GPU VMs | Single-tenant virtual machines in your subscription | Custom containers, fine-tuned weights, or specialized open-weight models requiring dedicated GPUs |

### Key Decision Heuristics for Exam AI-103
- **Traffic is ramping or bursty?** Start on pay-per-token (`Standard`, `DataZoneStandard`, or `GlobalStandard`) rather than paying 24/7 hourly PTU reservations.
- **Need US or EU processing boundary plus higher quota than single-region Standard?** Choose **Data Zone Standard**. (A Foundry resource in `eastus2` maps to the **US Data Zone**; a resource in `swedencentral` maps to the **EU Data Zone**.)
- **Need predictable latency SLA at high steady volume?** Size with the **PTU Calculator** and reserve **Provisioned Throughput Units (PTUs)**.

---

## D1.7: Configure Model & Agent Deployments

### 1. Quota & Rate Limits (TPM / RPM)
- Azure allocates quota **per subscription, per region, per model, and per SKU** (e.g., running out of `GlobalStandard` quota does not block `DataZoneStandard`).
- Always set an explicit **Tokens per Minute (TPM) Rate Limit** (e.g., `50K` out of `200K` available quota) so one runaway client cannot starve sibling applications.
- **Dynamic Quota** on Standard tiers lets Azure opportunistically burst traffic above your floor when spare capacity is available in the region, without changing your guaranteed floor.

### 2. Model Version Upgrade Policies
Exam AI-103 tests all three lifecycle options:
1. **`OnceNewDefaultVersionAvailable`** — Automatically upgrades to the newest default minor/snapshot version; keeps deployments current with minimal operations overhead.
2. **`OnceCurrentVersionExpired`** — Stays on your pinned snapshot until retirement date, balancing predictability with automatic continuity before cutoff.
3. **`NoAutoUpgrade`** — Pins exact model behavior indefinitely until your team runs evaluations and promotes manually (requires tracking deprecation dates).

### 3. PTU Spillover (`--spillover-deployment-name`)
- Production PTU deployments can designate a pay-per-token `Standard` deployment as their **spillover target**.
- When traffic exceeds reserved PTU capacity, excess requests overflow automatically to the Standard deployment instead of returning HTTP `429 Too Many Requests` errors.

### 4. Guardrails & Keyless Authentication
- **Guardrails:** `DefaultV2` content filtering attaches automatically to Foundry deployments and can be customized per deployment with zero downtime via **Edit**.
- **Keyless Auth:** Never store API keys in `.env`. Use `DefaultAzureCredential()` with `get_bearer_token_provider(..., "https://cognitiveservices.azure.com/.default")` and assign the **`Cognitive Services OpenAI User`** RBAC role to your developer or managed identity.
