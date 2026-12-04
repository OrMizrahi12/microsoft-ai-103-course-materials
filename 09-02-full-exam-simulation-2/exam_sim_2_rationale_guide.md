# Microsoft Exam AI-103 — Full Simulation #2: Complete Question & Rationale Guide

**Exam:** Microsoft Certified: Azure AI Apps and Agents Developer Associate (`Exam AI-103: Developing AI Apps and Agents on Azure`)  
**Simulation:** Simulation #2 — Production Multi-Agent, Security, RAG & Edge Cases (`50 Questions · 100 Minutes · Pass >= 700 / 1000`)  
**Interactive Self-Test App:** Open `exam_sim_2.html` directly in any browser (works 100% offline, no server needed).

## Official Blueprint Weighting (50 Questions)

| Domain | Official Weight | Questions | Question IDs |
|---|---:|---:|---|
| **D1: Plan & Manage an Azure AI Solution** | 25–30% | 14 (28%) | Q01–Q14 (incl. Case Study #1: Helios AeroLogistics Q01–Q05) |
| **D2: Implement Generative AI & Agent Solutions** | 30–35% | 16 (32%) | Q15–Q30 (incl. Case Study #2: Vanguard BioLabs Q15–Q19) |
| **D3: Implement Computer Vision & Multimodal Solutions** | 10–15% | 7 (14%) | Q31–Q37 |
| **D4: Implement Natural Language Processing & Speech Solutions** | 10–15% | 6 (12%) | Q38–Q43 |
| **D5: Implement Information Extraction Solutions** | 10–15% | 7 (14%) | Q44–Q50 |
| **Total** | **100%** | **50 (100%)** | **Q01–Q50** |

---

## Case Study Exhibit #1 — Helios AeroLogistics (Applies to Q01–Q05)

> CASE STUDY #1 — Helios AeroLogistics: Global air-cargo carrier deploying flight-ops, customs, and ramp-safety AI on Microsoft Foundry. Constraints: (1) EU data residency for bursty Frankfurt manifest jobs (0 idle spend) plus steady 78% 24/7 Heathrow triage with 2.5x fog spikes; (2) Private-only ingress, disableLocalAuth=true, shared User-Assigned Managed Identity across 4 Container Apps; (3) Block indirect prompt injections in both broker PDFs and ramp crate photos; (4) Auto-route simple lookups vs complex tariff reasoning via one endpoint; (5) Isolate safety-alert TPM & enforce division spend caps.

## Case Study Exhibit #2 — Vanguard BioLabs (Applies to Q15–Q19)

> CASE STUDY #2 — Vanguard BioLabs: Clinical genomics platform building a multi-agent Trial Protocol & Compound Safety suite on Microsoft Foundry. Constraints: (1) Deterministic Python DAG (Intake -> parallel Literature & Toxicity fan-out/fan-in -> Regulatory Reviewer) with typed state & checkpoints; (2) Delegate simulations to an external CRO's opaque autonomous agent across Entra tenants; (3) Expose internal Lab LIMS tools via MCP Toolbox with delegated Entra OAuth & HITL sign-off on reagent orders; (4) Bounded reflection loop + deterministic FDA dosage rules; (5) Distributed OpenTelemetry spans & GitHub Actions OIDC eval gates.

---

## D1 — Plan & Manage an Azure AI Solution

### Q01 · Objective `D1.6` · Case Study

Helios runs a Frankfurt cargo manifest parser only 4 hours nightly with bursty volume (strict EU residency, zero idle hourly charges) and a Heathrow customs triage service at 78% steady 24/7 utilization with a strict p95 latency SLA and rare 2.5x fog spikes. Which combined deployment design fits both?

**Key Constraints:** `EU residency` · `zero idle hourly charges` · `78% steady 24/7` · `2.5x fog spikes`

- **A.** Use Global Standard pay-as-you-go for Frankfurt and provision 2.5x peak Global PTUs year-round for Heathrow.
- **B.** Host both workloads on one 24/7 Managed Compute GPU pool in East US 2 with a VNet VPN back to Frankfurt.
- **C.** Deploy Regional PTUs for Frankfurt to keep latency low overnight, and Global Standard for Heathrow with client retries.
- **D.** Deploy Data Zone Standard (EU) for Frankfurt's bursty nightly jobs, and Data Zone Provisioned Throughput Units (EU PTU) with Spillover to Data Zone Standard (EU) for Heathrow.

**Correct Answer:** `D`

**Why It Wins:** Data Zone Standard (EU) bills strictly per token with zero idle cost inside the EU boundary for Frankfurt, while Data Zone PTU (EU) locks predictable p95 latency for Heathrow's 78% steady load and spills rare 2.5x fog bursts cleanly to Data Zone Standard (EU).

**Distractor Eliminations:**
- **A fails:** Global deployments can route inference outside the EU, violating residency, and 2.5x peak PTUs waste 60% of hourly capacity.
- **B fails:** East US 2 violates EU data residency and a 24/7 GPU pool incurs constant idle billing.
- **C fails:** PTUs charge fixed hourly fees during Frankfurt's 20 idle hours, and Global Standard violates EU residency and Heathrow's p95 SLA.

*Microsoft Learn Reference Topic:* Deployment topologies: Data Zone Standard vs Data Zone PTU + Spillover (D1.6)

---

### Q02 · Objective `D1.12` · Case Study

Four Helios microservices in Azure Container Apps inside a corporate VNet must call one hardened Foundry resource (disableLocalAuth=true, publicNetworkAccess=Disabled) using a single centrally managed Entra ID identity with least-privilege inference access. Which configuration succeeds?

**Key Constraints:** `4 Container Apps` · `single centrally managed identity` · `disableLocalAuth=true` · `publicNetworkAccess=Disabled`

- **A.** Attach one User-Assigned Managed Identity to all four Container Apps, grant it Azure AI User / Cognitive Services OpenAI User on the Foundry resource, and connect via a Private Endpoint with Private DNS zones linked to the VNet.
- **B.** Enable four separate System-Assigned Managed Identities, grant Subscription Contributor to each, and add the VNet egress IP to the Foundry public firewall.
- **C.** Store a shared Foundry API key in Azure Key Vault and fetch it at startup using a service principal client secret.
- **D.** Enable Managed Identity without RBAC assignments and disable Private DNS so Container Apps resolve the public Foundry FQDN.

**Correct Answer:** `A`

**Why It Wins:** A User-Assigned Managed Identity shares one centrally managed lifecycle across multiple Container Apps, Azure AI User / Cognitive Services OpenAI User satisfies least privilege, and a Private Endpoint with linked Private DNS resolves private IPs when public access is disabled.

**Distractor Eliminations:**
- **B fails:** Public firewall allowlists fail when publicNetworkAccess is Disabled, and Subscription Contributor violates least privilege.
- **C fails:** API keys are rejected immediately when disableLocalAuth is true, and client secrets violate zero-secret rules.
- **D fails:** Without RBAC roles calls fail with 403 Forbidden, and without Private DNS the public FQDN resolves to a blocked public IP.

*Microsoft Learn Reference Topic:* User-Assigned Managed Identity, least-privilege RBAC, and Private Endpoints (D1.12)

---

### Q03 · Objective `D1.13` · Case Study

During a security audit, red-teamers hide prompt-hijacking text inside both an emailed customs broker PDF and a printed crate barcode photo uploaded by ramp staff, attempting to force an unauthorized hazmat clearance. What layered defense blocks BOTH indirect attack paths?

**Key Constraints:** `customs broker PDF` · `crate barcode photo` · `hidden prompt-hijacking text` · `BOTH indirect paths`

- **A.** Enable Prompt Shields for User Prompt attacks only and raise Hate/Violence filter thresholds to High.
- **B.** Convert PDFs to plain ASCII text and add the word 'hazmat' to a custom Content Safety blocklist.
- **C.** Run Azure AI Content Safety image screening + OCR text extraction on uploaded photos, then pass both OCR text and retrieved PDF chunks through Prompt Shields Document Attack (XPIA) detection before agent reasoning.
- **D.** Strip EXIF metadata from crate photos and set model temperature to 0.0 for deterministic hazmat clearance.

**Correct Answer:** `C`

**Why It Wins:** Both broker PDFs and embedded text in ramp photos are indirect prompt injections (XPIA). Extracting image text with OCR and scanning both OCR output and PDF chunks via Prompt Shields Document Attack detection—alongside Content Safety image filtering—blocks both vectors.

**Distractor Eliminations:**
- **A fails:** User Prompt shields only inspect direct user messages, and Hate/Violence filters ignore polite command-hijacking instructions.
- **B fails:** Converting PDFs to ASCII preserves injected instructions, and blocking 'hazmat' breaks legitimate cargo clearance.
- **D fails:** Stripping EXIF leaves pixel-rendered text untouched, and temperature 0.0 does not resist injected instructions.

*Microsoft Learn Reference Topic:* Prompt Shields Document Attacks and Visual XPIA defense-in-depth (D1.13, D3.15)

---

### Q04 · Objective `D1.1` · Case Study

Helios serves 40% simple airway-bill status lookups and 60% complex multi-country tariff calculations through one application endpoint. Management wants Microsoft Foundry to automatically select the most cost-effective capable model per request without building custom classifier glue code. What should you deploy?

**Key Constraints:** `40% simple lookups` · `60% complex reasoning` · `one endpoint` · `no custom classifier glue code`

- **A.** Create an Azure Load Balancer that round-robins prompts randomly across an SLM and a frontier LLM.
- **B.** Pin every request to a frontier reasoning deployment at high reasoning effort so complex queries never fail.
- **C.** Deploy Microsoft Foundry Model Router configured with a balanced cost/quality routing policy behind a single deployment endpoint.
- **D.** Deploy a single Small Language Model (SLM) and double max_output_tokens so it solves multi-country tariff rules.

**Correct Answer:** `C`

**Why It Wins:** Microsoft Foundry Model Router inspects prompt complexity in real time behind one unified deployment endpoint, dynamically routing simple lookups to fast low-cost models and complex tariff prompts to stronger models without custom classifier code.

**Distractor Eliminations:**
- **A fails:** Random round-robin routing sends complex tariff questions to small models half the time, causing accuracy failures.
- **B fails:** Running 40% simple lookups through a high-effort reasoning model wastes latency and token spend.
- **D fails:** Doubling max_output_tokens does not add multi-step tariff reasoning capacity to a small model.

*Microsoft Learn Reference Topic:* Dynamic cost/quality routing with Microsoft Foundry Model Router (D1.1, D2.16)

---

### Q05 · Objective `D1.9` · Case Study

During an Atlantic storm, low-priority cargo analytics bursts 3x and starves flight-safety alerts of TPM quota on the same Foundry deployment, while monthly token costs approach the division cap. Which governance design isolates safety-alert capacity and enforces spend visibility?

**Key Constraints:** `starves flight-safety alerts` · `TPM quota` · `monthly token costs` · `division cap`

- **A.** Keep all workloads on one shared Standard deployment and disable client-side retry backoff so cargo analytics fails fast.
- **B.** Separate flight-safety onto dedicated deployment capacity (or PTU with Spillover), enforce per-division token rate limits via Azure API Management llm-token-limit policies, and attach Azure Cost Management budgets with automated alerts.
- **C.** Set Azure Cost Management budgets to automatically delete the Foundry resource when 80% spend is reached.
- **D.** Remove rate limits across all subscriptions and review raw billing CSV files at the end of each quarter.

**Correct Answer:** `B`

**Why It Wins:** Dedicated deployment/PTU capacity with Spillover guarantees safety alerts are never starved by analytics bursts, API Management token-limit policies enforce per-consumer TPM quotas, and Cost Management budgets trigger proactive alerts before caps are breached.

**Distractor Eliminations:**
- **A fails:** Sharing one deployment still allows analytics traffic to exhaust TPM; removing backoff creates retry storms.
- **C fails:** Deleting a live production Foundry resource during a storm would knock out mission-critical flight-safety systems.
- **D fails:** Quarterly CSV reviews cannot prevent mid-month cost overruns or real-time TPM starvation.

*Microsoft Learn Reference Topic:* Workload TPM isolation, APIM token limits, and Cost Management budgets (D1.9)

---

### Q06 · Objective `D1.5` · Code Completion

Complete this Bicep resource definition for a production Microsoft Foundry AIServices account so API-key authentication is completely blocked and only Private Endpoint network access is permitted.

```bicep
resource foundryAccount 'Microsoft.CognitiveServices/accounts@2025-04-01-preview' = {
  name: accountName
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  properties: {
    <BLANK_1>: true
    <BLANK_2>: 'Disabled'
  }
}
```

**Key Constraints:** `Bicep` · `API-key auth blocked` · `Private Endpoint only`

- **A.** <BLANK_1>: disableLocalAuth   |   <BLANK_2>: publicNetworkAccess
- **B.** <BLANK_1>: localAuthOnly   |   <BLANK_2>: vnetBypass
- **C.** <BLANK_1>: enforceApiKeys   |   <BLANK_2>: internetIngress
- **D.** <BLANK_1>: allowKeyFallback   |   <BLANK_2>: firewallMode

**Correct Answer:** `A`

**Why It Wins:** On Microsoft.CognitiveServices/accounts (kind: AIServices), setting disableLocalAuth: true blocks all subscription/API keys and forces Entra ID auth, while publicNetworkAccess: 'Disabled' restricts traffic to Private Endpoints.

**Distractor Eliminations:**
- **B fails:** localAuthOnly and vnetBypass are invalid properties and contradict keyless private isolation.
- **C fails:** enforceApiKeys and internetIngress do not exist in the Microsoft.CognitiveServices schema.
- **D fails:** allowKeyFallback and firewallMode are not valid ARM/Bicep properties on CognitiveServices accounts.

*Microsoft Learn Reference Topic:* Infrastructure-as-Code hardening for Foundry AIServices in Bicep (D1.5, D1.12)

---

### Q07 · Objective `D1.12` · Multi-Select (Choose 2)

After enabling disableLocalAuth=true on both Microsoft Foundry and Azure AI Search, your Container App using DefaultAzureCredential throws HTTP 403 Forbidden during RAG queries. Choose TWO least-privilege Azure RBAC roles the app's Managed Identity needs.

**Key Constraints:** `disableLocalAuth=true` · `HTTP 403 Forbidden` · `RAG queries` · `Choose TWO`

- **A.** Billing Reader on the Foundry resource group.
- **B.** Cognitive Services OpenAI User (or Azure AI User) on the Microsoft Foundry resource.
- **C.** Key Vault Secrets Officer on the storage account.
- **D.** Search Index Data Reader on the Azure AI Search (Foundry IQ) service.
- **E.** Owner at the Azure Subscription scope.

**Correct Answer:** `B + D`

**Why It Wins:** Keyless RAG queries require data-plane inference permission on Foundry (Cognitive Services OpenAI User or Azure AI User) and read-only index query permission on Azure AI Search (Search Index Data Reader).

**Distractor Eliminations:**
- **A fails:** Billing Reader only exposes cost data and grants zero inference or search query permissions.
- **C fails:** Key Vault Secrets Officer is unrelated to keyless direct calls against Foundry and AI Search.
- **E fails:** Subscription Owner violates least privilege and does not even grant Cognitive Services / Search data-plane rights by itself.

*Microsoft Learn Reference Topic:* Least-privilege Entra ID data-plane RBAC roles for Foundry and AI Search (D1.12)

---

### Q08 · Objective `D1.2` · Production Edge Case

A corporate legal platform must ground an agent across 80,000 private SharePoint/Blob contracts, pull live public statutory updates from government websites, and convert scanned contract exhibits containing charts and tables into grounded JSON. Which Microsoft Foundry service combination fits best?

**Key Constraints:** `80,000 private contracts` · `live public statutory updates` · `scanned exhibits with charts` · `grounded JSON`

- **A.** Fine-tune a base LLM every night on all 80k contracts and public laws without any retrieval service.
- **B.** Foundry IQ (Azure AI Search) for the 80k private corpus, Web IQ for live public statutory grounding, and Azure Content Understanding for extracting charts/tables into grounded JSON.
- **C.** Azure AI Vision Read OCR only, piped directly into a single ungrounded prompt without indexing.
- **D.** File Search vector stores for all 80k contracts, Azure Translator for statutory lookups, and Sora for exhibit parsing.

**Correct Answer:** `B`

**Why It Wins:** Foundry IQ handles enterprise-scale private indexing and RBAC retrieval, Web IQ provides AI-native live public web grounding with citations, and Azure Content Understanding extracts multimodal charts, figures, and tables into schema-enforced grounded JSON.

**Distractor Eliminations:**
- **A fails:** Nightly fine-tuning is expensive, lags real-time legal updates, and cannot guarantee verifiable citations or security trimming.
- **C fails:** Plain OCR loses chart semantics and 80k contracts cannot fit in a raw prompt without retrieval.
- **D fails:** File Search is not built for 80k continuously updated enterprise contracts, Translator translates text, and Sora generates video.

*Microsoft Learn Reference Topic:* Selecting Foundry services: Foundry IQ, Web IQ, and Content Understanding (D1.2)

---

### Q09 · Objective `D1.7` · Production Edge Case

Your data science team wants to test a third-party open-weight partner model from the Microsoft Foundry Model Catalog for sporadic prototype traffic with zero idle GPU infrastructure management and pure pay-per-token billing. Which deployment option should you choose?

**Key Constraints:** `third-party partner model` · `sporadic prototype traffic` · `zero idle GPU management` · `pay-per-token`

- **A.** Self-hosted AKS GPU node pool with manual NVIDIA driver patching.
- **B.** Provisioned Throughput Units (PTU) reserved annually on Global capacity.
- **C.** Managed Compute deployment on dedicated NC-series GPU virtual machines.
- **D.** Serverless API (Models-as-a-Service / Pay-as-you-go) deployment in Microsoft Foundry.

**Correct Answer:** `D`

**Why It Wins:** Serverless API (MaaS pay-as-you-go) exposes partner and open-weight catalog models behind a fully managed endpoint billed strictly per input/output token with zero idle VM or GPU quota management.

**Distractor Eliminations:**
- **A fails:** Self-hosted AKS requires ongoing cluster, scaling, and GPU driver management.
- **B fails:** PTUs are hourly capacity reservations intended for high steady throughput, not sporadic prototype calls.
- **C fails:** Managed Compute provisions dedicated GPU VMs that incur hourly compute costs even when prototype traffic is idle.

*Microsoft Learn Reference Topic:* Serverless API (MaaS) vs Managed Compute vs PTU model deployments (D1.6, D1.7)

---

### Q10 · Objective `D1.10` · Multi-Select (Choose 2)

After a knowledge-base refresh, your RAG assistant still returns HTTP 200 in under 1.2 seconds, yet user thumbs-down feedback triples. Choose TWO observability practices that pinpoint grounding drift versus model failure.

**Key Constraints:** `HTTP 200 under 1.2s` · `thumbs-down triples` · `grounding drift` · `Choose TWO`

- **A.** Run Foundry continuous evaluation sampling production traffic with Groundedness and Relevance evaluators to quantify fabrication spikes.
- **B.** Turn off OpenTelemetry trace sampling so production responses return 5 ms faster.
- **C.** Query Application Insights / Log Analytics KQL across gen_ai trace spans to correlate low feedback with retrieved chunk IDs, reranker scores, and safety filter signals.
- **D.** Increase the App Service CPU SKU to eliminate latency bottlenecks.
- **E.** Rotate the Foundry project connection string to reset model weights.

**Correct Answer:** `A + C`

**Why It Wins:** Fast HTTP 200 responses with bad answers indicate semantic/grounding drift. Continuous Groundedness and Relevance evaluation detects fabrication trends quantitatively, while KQL over gen_ai spans ties bad answers directly to degraded chunks or retrieval scores.

**Distractor Eliminations:**
- **B fails:** Disabling tracing removes the exact telemetry required to diagnose root cause.
- **D fails:** Latency is already healthy at 1.2s, so scaling CPU does nothing for retrieval or grounding quality.
- **E fails:** Rotating connection strings does not affect model weights or retrieval quality.

*Microsoft Learn Reference Topic:* Monitoring grounding drift with continuous evaluation and KQL trace analysis (D1.10)

---

### Q11 · Objective `D1.11` · Production Edge Case

Your Foundry IQ indexer runs nightly over 12,000 maintenance PDFs and silently skips 35 oversized scanned manuals that exceed enrichment timeouts, leaving blind spots in agent RAG answers. What monitoring and resilience configuration catches every skipped document deterministically?

**Key Constraints:** `silently skips 35 PDFs` · `enrichment timeouts` · `blind spots` · `catches every skipped document`

- **A.** Configure bounded maxFailedItems / maxFailedItemsPerBatch thresholds, stream Azure AI Search diagnostic logs to Log Analytics with KQL alerts on indexer warnings/failures, and inspect per-document error keys for remediation.
- **B.** Set maxFailedItems to -1 and ignore indexer execution history warnings so runs always report green.
- **C.** Delete the OCR skill from the skillset so scanned PDFs index as empty strings without timing out.
- **D.** Switch the search query from hybrid to pure keyword search so missing documents appear anyway.

**Correct Answer:** `A`

**Why It Wins:** Bounded failure thresholds prevent silent wholesale skips while Azure Monitor diagnostic logs and indexer execution history expose the exact failed document keys and timeout causes for automated alerting and remediation.

**Distractor Eliminations:**
- **B fails:** Setting maxFailedItems to -1 hides unlimited failures and worsens silent RAG blind spots.
- **C fails:** Removing OCR makes scanned PDFs unsearchable and strips all visual text from the index.
- **D fails:** Changing query mode cannot retrieve documents that failed to enter the index.

*Microsoft Learn Reference Topic:* Foundry IQ indexer health, failure thresholds, and diagnostic log alerts (D1.11)

---

### Q12 · Objective `D1.15` · Production Edge Case

A banking regulator audits an autonomous fraud-review agent and demands verifiable provenance showing which Entra ID user initiated each session, which exact knowledge-base document chunks grounded the recommendation, and which manager approved the account freeze. Which architecture satisfies D1.15?

**Key Constraints:** `verifiable provenance` · `Entra ID user` · `exact chunks` · `manager approval`

- **A.** Ask the agent to append a summary paragraph at the end of its chat reply claiming a manager approved it.
- **B.** Enable browser console logging on the analyst workstation and export screenshots weekly.
- **C.** Store only the final model output string in Redis cache with a 24-hour TTL.
- **D.** Propagate caller Entra ID identity claims into OpenTelemetry gen_ai traces, log immutable tool-call arguments, citation/chunk provenance metadata, and signed human approval events to Azure Monitor / Log Analytics.

**Correct Answer:** `D`

**Why It Wins:** Auditable provenance requires system-enforced telemetry—propagating verified Entra ID identity, OpenTelemetry gen_ai spans, retrieved chunk/version metadata, tool arguments, and explicit approval records into a centralized immutable audit store.

**Distractor Eliminations:**
- **A fails:** LLM-generated self-attestations can hallucinate and are not tamper-evident audit records.
- **B fails:** Local workstation screenshots are incomplete, manual, and trivially altered.
- **C fails:** A 24-hour Redis cache loses citations, caller identity, approval history, and fails long-term retention.

*Microsoft Learn Reference Topic:* Tamper-evident agent auditing, trace logging, and provenance metadata (D1.15)

---

### Q13 · Objective `D1.12` · Ordered Sequence

You are migrating a live Foundry resource from API keys on public endpoints to zero-trust keyless private networking without causing production downtime. Select the correct rollout sequence.

**Key Constraints:** `zero-trust migration` · `without production downtime` · `correct sequence`

- **A.** 1. Disable publicNetworkAccess -> 2. Wait for 403 alerts -> 3. Grant Subscription Owner -> 4. Re-enable API keys.
- **B.** 1. Delete all DNS zones -> 2. Switch apps to AzureKeyCredential -> 3. Disable Entra ID -> 4. Enable Private Endpoints.
- **C.** 1. Assign Managed Identity least-privilege RBAC roles -> 2. Switch apps to DefaultAzureCredential and verify keyless traffic -> 3. Deploy Private Endpoints & Private DNS zones -> 4. Set disableLocalAuth=true and publicNetworkAccess=Disabled.
- **D.** 1. Set disableLocalAuth=true & publicNetworkAccess=Disabled -> 2. Assign RBAC roles -> 3. Create Private Endpoints -> 4. Switch app code to DefaultAzureCredential.

**Correct Answer:** `C`

**Why It Wins:** Zero-downtime hardening grants Entra ID RBAC first, validates keyless app traffic via DefaultAzureCredential, establishes Private Endpoint + Private DNS connectivity next, and only then disables local API keys and public network ingress.

**Distractor Eliminations:**
- **A fails:** Blocking public access before Private Endpoints breaks traffic, and Subscription Owner + API keys violate zero trust.
- **B fails:** Deleting DNS and switching to AzureKeyCredential moves away from keyless private networking.
- **D fails:** Disabling local auth and public access before configuring RBAC, app code, and Private Endpoints causes an immediate outage.

*Microsoft Learn Reference Topic:* Zero-downtime migration to keyless RBAC and Private Endpoints (D1.12)

---

### Q14 · Objective `D1.4` · Multi-Select (Choose 3)

An enterprise architect is designing tool and governance boundaries for a Foundry agent that reads ERP invoices via an existing REST API with an OpenAPI 3.0 spec and triggers vendor payouts. Choose THREE controls that align with Microsoft Foundry best practices.

**Key Constraints:** `existing OpenAPI 3.0 REST API` · `triggers vendor payouts` · `Choose THREE`

- **A.** Attach the ERP read endpoint declaratively as an OpenAPI 3.0 tool using an Entra ID / OAuth Foundry connection rather than writing custom wrapper plumbing.
- **B.** Apply least-privilege OAuth/RBAC scopes and step/cost budgets so the agent cannot exceed authorized payout thresholds or loop indefinitely.
- **C.** Separate read-only lookup tools from mutating payout tools and enforce a mandatory human-in-the-loop approval gate before any payout call executes.
- **D.** Disable tool schema validation so the LLM can invent undocumented ERP query parameters dynamically.
- **E.** Embed an admin Basic Auth password inside the agent's system prompt so every tool call succeeds automatically.

**Correct Answer:** `A + B + C`

**Why It Wins:** Declarative OpenAPI 3.0 connections eliminate boilerplate for documented REST APIs, separating read vs mutating tools with mandatory HITL approvals protects financial actions, and least-privilege OAuth scopes plus execution budgets enforce hard governance.

**Distractor Eliminations:**
- **D fails:** Disabling schema validation leads to malformed ERP calls and unpredictable side effects.
- **E fails:** Embedding admin passwords in system prompts leaks credentials and violates zero-secret security.

*Microsoft Learn Reference Topic:* Agent tool integration (OpenAPI 3.0) and least-privilege governance controls (D1.4, D1.16)

---

## D2 — Implement Generative AI & Agent Solutions

### Q15 · Objective `D2.10` · Case Study

Vanguard BioLabs needs a deterministic Python graph workflow executing Sample Intake, then fanning out concurrently to Literature and Toxicity specialists, merging typed shared state, and persisting checkpoints before Regulatory Review. Which orchestration approach best satisfies these constraints?

**Key Constraints:** `deterministic Python graph` · `parallel fan-out/fan-in` · `typed shared state` · `checkpoints`

- **A.** An unguided Group Chat where all four agents take random turns until one says 'DONE'.
- **B.** A single declarative Prompt Agent relying on system-prompt prose to remember all four stages.
- **C.** Four separate Azure Logic Apps polling a shared CSV file in Blob Storage every 15 minutes.
- **D.** Microsoft Agent Framework graph workflow with explicit executors, Concurrent fan-out/fan-in edges, typed shared state, and checkpointing (optionally deployed as a Hosted Agent on Foundry).

**Correct Answer:** `D`

**Why It Wins:** Microsoft Agent Framework gives developers code-first Python graph edges, native Concurrent fan-out/fan-in execution, strongly typed shared state, and checkpoint recovery—and can run inside Foundry Agent Service as a Hosted Agent for managed runtime governance.

**Distractor Eliminations:**
- **A fails:** Unguided Group Chat is non-deterministic and wastes tokens instead of running strict parallel fan-out/fan-in stages.
- **B fails:** A single declarative Prompt Agent cannot enforce deterministic Python DAG edges, parallel fan-out, or typed checkpoints.
- **C fails:** Polling CSV files every 15 minutes adds massive latency and lacks typed agent state and native Foundry tracing.

*Microsoft Learn Reference Topic:* Microsoft Agent Framework graph orchestration vs declarative Prompt Agents (D2.10)

---

### Q16 · Objective `D2.10` · Case Study

Vanguard's Trial Coordinator agent must discover and delegate multi-step pharmacokinetic simulations to an external CRO's autonomous Pharmacology Agent across Entra ID tenant boundaries without exposing the CRO's internal prompts, models, or sub-tools. Which protocol and discovery artifact should be used?

**Key Constraints:** `external CRO autonomous agent` · `cross-boundary delegation` · `opaque internal prompts and tools`

- **A.** Responses API Code Interpreter running local Python scripts inside Vanguard's sandbox.
- **B.** Agent2Agent (A2A) protocol using the CRO's published /.well-known/agent-card.json Agent Card and authenticated A2A task delegation endpoint.
- **C.** Azure File Search uploading the CRO's source code into Vanguard's vector store.
- **D.** Model Context Protocol (MCP) exposing the CRO's raw database SQL functions directly to Vanguard's coordinator.

**Correct Answer:** `B`

**Why It Wins:** A2A (Agent2Agent) is specifically designed for cross-boundary agent-to-agent discovery via /.well-known/agent-card.json and authenticated multi-step task delegation while keeping the remote agent's internals completely opaque.

**Distractor Eliminations:**
- **A fails:** Code Interpreter runs local sandboxed Python and cannot reach the external CRO's private autonomous agent.
- **C fails:** File Search retrieves static documents and cannot invoke a remote autonomous simulation agent.
- **D fails:** MCP connects an agent to tools/data sources; exposing raw CRO SQL functions violates the opaque autonomous-agent boundary.

*Microsoft Learn Reference Topic:* Cross-boundary agent delegation with A2A and Agent Cards vs MCP (D2.10)

---

### Q17 · Objective `D2.9` · Case Study

Vanguard exposes three Lab LIMS tools (read_assay, list_samples, order_reagent) to multiple Foundry agents via an MCP Toolbox. Security requires zero shared admin keys, least-privilege delegated Entra ID OAuth scopes, autonomous reads, and mandatory human approval before order_reagent runs. What configuration enforces this?

**Key Constraints:** `MCP Toolbox` · `delegated Entra ID OAuth` · `autonomous reads` · `mandatory HITL on order_reagent`

- **A.** Convert order_reagent into an A2A Agent Card so MCP approval policies are bypassed.
- **B.** Pass a shared LIMS superuser API key in an HTTP header on every agent request and disable OAuth.
- **C.** Set require_approval='never' globally on the MCPTool and add a polite warning in the system prompt not to order expensive reagents.
- **D.** Register the MCP server via a Foundry Toolbox connection with Entra ID / OAuth passthrough, configure MCPToolRequireApproval with never=['read_assay','list_samples'] and always=['order_reagent'], and validate caller scopes server-side.

**Correct Answer:** `D`

**Why It Wins:** Foundry MCPToolRequireApproval lets read-only tools execute autonomously (never) while forcing a server-side mcp_approval_request pause before mutating calls (always=['order_reagent']), paired with delegated Entra ID OAuth and server-side RBAC enforcement.

**Distractor Eliminations:**
- **A fails:** Bypassing approval policies violates Vanguard's mandatory HITL governance requirement.
- **B fails:** A shared superuser API key violates zero-shared-key and least-privilege delegated OAuth rules.
- **C fails:** System prompts are probabilistic and cannot enforce hard approval gates when require_approval is globally 'never'.

*Microsoft Learn Reference Topic:* MCP Toolboxes, per-tool approval policies, and delegated Entra ID OAuth (D2.9, D2.11)

---

### Q18 · Objective `D2.14` · Case Study

Vanguard's Protocol Draft Generator occasionally violates mandatory FDA numeric dosage caps even after an LLM self-critique pass. You need deep scientific revision plus a 100% deterministic guarantee that dosage limits and prohibited excipients never slip through, with no infinite loops. Which design solves this?

**Key Constraints:** `100% deterministic guarantee` · `FDA numeric dosage caps` · `scientific revision` · `no infinite loops`

- **A.** Replace the generator LLM entirely with a regex script so no scientific synthesis occurs.
- **B.** Run an unbounded while-True loop where the generator critiques its own text until it says 'looks safe'.
- **C.** Raise temperature to 1.0 and ask the generator to output three drafts, picking the longest response automatically.
- **D.** Combine a bounded Generator -> Critic reflection loop (with strict max_iterations) and a deterministic Python policy/rules validator checking dosage caps and excipients, escalating to human review if retries exhaust.

**Correct Answer:** `D`

**Why It Wins:** Hybrid LLM + deterministic rules orchestration pairs probabilistic scientific critique with 100% deterministic numeric/policy validation, while a strict max_iterations cap and human escalation fallback eliminate runaway loops.

**Distractor Eliminations:**
- **A fails:** Pure regex cannot perform clinical protocol drafting or scientific synthesis.
- **B fails:** Unbounded self-critique loops risk infinite token burn and probabilistic LLM checks cannot guarantee 100% numeric rule compliance.
- **C fails:** Higher temperature and length heuristics increase variance without enforcing dosage caps.

*Microsoft Learn Reference Topic:* Bounded reflection loops and hybrid LLM + deterministic rules engines (D2.14, D2.16)

---

### Q19 · Objective `D2.15` · Case Study

Vanguard's multi-agent pipeline spans a Python coordinator, an MCP LIMS server, and an A2A remote agent. Engineering needs end-to-end distributed trace correlation across all hops AND automated GitHub Actions PR gates failing if ToolCallAccuracy < 0.90 without storing Azure secrets. What pairing works?

**Key Constraints:** `distributed trace correlation` · `MCP + A2A hops` · `PR gate ToolCallAccuracy < 0.90` · `zero Azure secrets`

- **A.** Instrument with azure-monitor-opentelemetry emitting gen_ai.* spans with W3C traceparent propagation to Application Insights, and run microsoft/ai-agent-evals in GitHub Actions via Entra ID OIDC Federated Credentials gating ToolCallAccuracy.
- **B.** Enable browser network logging in the Foundry Playground and merge PRs manually after visual inspection.
- **C.** Use Application Insights page-view tracking only and run unit tests with mocked strings instead of agent evaluations.
- **D.** Print local Python timestamps to stdout and store a static Azure service principal password in GitHub repo variables.

**Correct Answer:** `A`

**Why It Wins:** OpenTelemetry with azure-monitor-opentelemetry correlates coordinator, MCP, and A2A spans via W3C traceparent and gen_ai.* attributes in Application Insights, while Entra ID OIDC + microsoft/ai-agent-evals enforces passwordless automated PR quality gates.

**Distractor Eliminations:**
- **B fails:** Manual Playground inspection cannot provide distributed production tracing or automated PR merge gates.
- **C fails:** Page-view logs miss gen_ai tool spans, and mocked string unit tests cannot measure real ToolCallAccuracy.
- **D fails:** Local stdout lacks distributed correlation across services, and static passwords violate zero-secret CI/CD.

*Microsoft Learn Reference Topic:* Distributed OpenTelemetry GenAI tracing and GitHub Actions OIDC eval gates (D2.15, D1.8)

---

### Q20 · Objective `D2.7` · Code Completion

Complete this Microsoft Foundry Python SDK v2 snippet to create a versioned declarative Prompt Agent and invoke it through the project's OpenAI Responses client using an agent reference.

```python
agent = project_client.agents.<BLANK_1>(
    agent_name="helios-customs-agent",
    definition=<BLANK_2>(model="gpt-4.1-mini", instructions="Verify HS tariff codes."),
)
oai = project_client.get_openai_client()
resp = oai.responses.create(
    input="Classify lithium-ion cargo battery pack UN3480.",
    extra_body={"agent_reference": {"name": agent.name, "type": "agent_reference"}},
)
```

**Key Constraints:** `azure-ai-projects v2` · `versioned Prompt Agent` · `agent_reference`

- **A.** <BLANK_1>: create_version   |   <BLANK_2>: PromptAgentDefinition
- **B.** <BLANK_1>: register_container   |   <BLANK_2>: HostedImageSpec
- **C.** <BLANK_1>: deploy_assistant   |   <BLANK_2>: LegacyThreadConfig
- **D.** <BLANK_1>: publish_prompt   |   <BLANK_2>: ChatCompletionAgent

**Correct Answer:** `A`

**Why It Wins:** In azure-ai-projects v2, project_client.agents.create_version(..., definition=PromptAgentDefinition(...)) registers an immutable versioned declarative agent that is invoked via get_openai_client().responses.create with extra_body agent_reference.

**Distractor Eliminations:**
- **B fails:** HostedImageSpec refers to custom containerized hosted agents, not declarative prompt agents.
- **C fails:** deploy_assistant and LegacyThreadConfig are not azure-ai-projects v2 APIs.
- **D fails:** publish_prompt and ChatCompletionAgent are not valid Foundry SDK v2 agent creation methods.

*Microsoft Learn Reference Topic:* Creating and invoking versioned Prompt Agents in azure-ai-projects v2 (D2.7)

---

### Q21 · Objective `D2.7` · Production Edge Case

Your quant engineering team already built a stateful Python + Microsoft Agent Framework agent packaged as an OCI container image with compiled C++ risk libraries, and wants Foundry Agent Service to provide managed scaling, Entra ID identity, tracing, and a unified invocation endpoint. Which Foundry agent hosting model fits?

**Key Constraints:** `existing OCI container` · `compiled C++ libraries` · `managed scaling & tracing in Foundry`

- **A.** Visual Foundry Workflow composed strictly of no-code prompt nodes.
- **B.** Static OpenAPI 3.0 tool connection pointing at an Azure Storage blob.
- **C.** Foundry Hosted Agent deployed from the containerized custom agent image onto Foundry Agent Service managed runtime.
- **D.** Declarative Prompt Agent created with PromptAgentDefinition.

**Correct Answer:** `C`

**Why It Wins:** Foundry Hosted Agents let you bring custom-coded, containerized agents (including frameworks like Microsoft Agent Framework or LangGraph and native compiled dependencies) directly onto Foundry Agent Service with managed scaling, Entra ID identity, and unified tracing.

**Distractor Eliminations:**
- **A fails:** No-code visual Foundry Workflows do not run arbitrary custom container runtimes with C++ libraries.
- **B fails:** A Storage blob is static file storage and cannot execute a stateful container agent.
- **D fails:** Declarative Prompt Agents only configure prompts, models, and attached tools; they cannot execute custom compiled C++ binaries.

*Microsoft Learn Reference Topic:* Choosing among Prompt Agents, Foundry Workflows, and Hosted Agents (D2.7)

---

### Q22 · Objective `D2.10` · Production Edge Case

An enterprise IT helpdesk system greets callers with a Frontline Triage Agent. Once the issue is identified as VPN routing or SAP billing, full conversation control must transfer directly to the matching specialist agent so it converses with the user without routing every reply back through Triage. Which Microsoft Agent Framework topology fits?

**Key Constraints:** `transfer full conversation control` · `specialist converses directly` · `without routing back through Triage`

- **A.** Handoff orchestration.
- **B.** Magentic (Hub-and-Spoke task ledger) orchestration.
- **C.** Sequential pipeline orchestration.
- **D.** Concurrent (Fan-Out / Fan-In) orchestration.

**Correct Answer:** `A`

**Why It Wins:** Handoff orchestration dynamically transfers active conversation control from a triage agent straight to the appropriate specialist agent, allowing direct user-specialist turns without bouncing every message through a central hub.

**Distractor Eliminations:**
- **B fails:** Magentic keeps a central manager coordinating a dynamic task ledger across agents rather than handing off direct conversation ownership.
- **C fails:** Sequential executes a fixed linear chain A -> B -> C regardless of user routing intent.
- **D fails:** Concurrent runs multiple specialists in parallel on the same input and aggregates outputs rather than transferring conversational control.

*Microsoft Learn Reference Topic:* Microsoft Agent Framework multi-agent topologies: Handoff vs Sequential/Concurrent/Magentic (D2.10)

---

### Q23 · Objective `D2.10` · Production Edge Case

During a zero-day production outage, no fixed playbook exists: a manager agent must iteratively build and update a dynamic task ledger, assign ad-hoc subtasks across LogAnalyst, PacketInspector, and PatchCoder specialists, detect stalled progress, and replan until root cause is proven. Which topology is built for this?

**Key Constraints:** `no fixed playbook` · `dynamic task ledger` · `detect stalled progress and replan`

- **A.** Sequential orchestration.
- **B.** Magentic orchestration.
- **C.** Single-turn prompt chaining.
- **D.** Handoff orchestration.

**Correct Answer:** `B`

**Why It Wins:** Magentic orchestration uses a manager agent maintaining an evolving task and progress ledger—delegating open-ended subtasks to specialist agents, detecting stalls, and dynamically replanning until completion.

**Distractor Eliminations:**
- **A fails:** Sequential requires a predetermined fixed order and cannot dynamically replan open-ended investigations.
- **C fails:** Single-turn prompt chaining lacks autonomous progress tracking, stall detection, and multi-agent replanning.
- **D fails:** Handoff transfers control one-to-one between specialists rather than managing an iterative multi-specialist task ledger.

*Microsoft Learn Reference Topic:* Open-ended multi-agent planning with Magentic orchestration (D2.10)

---

### Q24 · Objective `D2.11` · Code Completion

A Foundry agent paused on a privileged MCP tool call and returned an mcp_approval_request item in resp.output. Complete the Python code to submit the human operator's decision and resume the exact paused turn cleanly.

```python
req = next(i for i in resp.output if getattr(i, "type", "") == "mcp_approval_request")
resumed = oai.responses.create(
    model="gpt-4.1-mini",
    <BLANK_1>=resp.id,
    input=[{
        "type": "<BLANK_2>",
        "approval_request_id": req.id,
        "approve": operator_approved,
    }],
)
```

**Key Constraints:** `mcp_approval_request` · `resume paused turn` · `operator decision`

- **A.** <BLANK_1>: conversation_seed   |   <BLANK_2>: hitl_grant
- **B.** <BLANK_1>: thread_checkpoint_id   |   <BLANK_2>: function_call_ack
- **C.** <BLANK_1>: previous_response_id   |   <BLANK_2>: mcp_approval_response
- **D.** <BLANK_1>: parent_span_id   |   <BLANK_2>: tool_override

**Correct Answer:** `C`

**Why It Wins:** Resuming a server-side MCP approval pause passes previous_response_id=resp.id alongside an input item of type 'mcp_approval_response' referencing approval_request_id=req.id and boolean approve.

**Distractor Eliminations:**
- **A fails:** conversation_seed and hitl_grant are invalid parameter and item type names.
- **B fails:** thread_checkpoint_id and function_call_ack are not valid Responses API fields.
- **D fails:** parent_span_id is for tracing, not Responses API turn continuation, and tool_override does not exist.

*Microsoft Learn Reference Topic:* Resuming server-side MCP human-in-the-loop approvals on Responses API (D2.11)

---

### Q25 · Objective `D2.11` · Multi-Select (Choose 2)

A semi-autonomous research and deployment agent occasionally enters a recursive tool-calling loop when an external API returns flaky errors, burning thousands of tokens and issuing duplicate write actions. Choose TWO production safeguards to eliminate both risks.

**Key Constraints:** `recursive tool-calling loop` · `burning tokens` · `duplicate write actions` · `Choose TWO`

- **A.** Disable all error messages returned by tools so the agent assumes every call succeeded.
- **B.** Require idempotency keys on mutating tools and gate high-impact writes behind human-in-the-loop approval policies.
- **C.** Enforce explicit max-step / recursion limits, total token budgets, and per-tool timeouts with deterministic circuit-breaker termination.
- **D.** Remove token usage telemetry so billing alerts stop firing.
- **E.** Set temperature to 2.0 so the agent guesses different random arguments on every retry.

**Correct Answer:** `B + C`

**Why It Wins:** Step/recursion limits, token budgets, and per-tool timeouts cap runaway loops deterministically, while idempotency keys and HITL approval gates guarantee flaky retries never trigger duplicate or unauthorized write mutations.

**Distractor Eliminations:**
- **A fails:** Swallowing tool errors causes the agent to hallucinate successful mutations when operations failed.
- **D fails:** Removing telemetry hides cost spikes instead of preventing runaway loops.
- **E fails:** High temperature makes tool arguments erratic and increases loop failure rates.

*Microsoft Learn Reference Topic:* Safeguards, recursion budgets, timeouts, and idempotency in autonomous agents (D2.11)

---

### Q26 · Objective `D2.13` · Code Completion

Your Responses API call to an o4-mini reasoning model returns empty output text even though HTTP 200 succeeded because hidden reasoning tokens exhausted max_output_tokens=256. Complete the diagnostic check and production fix.

```python
resp = oai.responses.create(
    model="o4-mini",
    input=complex_architecture_prompt,
    reasoning={"effort": "medium"},
    <BLANK_1>=2500,
)
if resp.status == "<BLANK_2>":
    log_truncation(resp.incomplete_details.reason)
```

**Key Constraints:** `o4-mini reasoning model` · `empty output text` · `hidden reasoning tokens exhausted budget`

- **A.** <BLANK_1>: max_prompt_chars   |   <BLANK_2>: cancelled
- **B.** <BLANK_1>: temperature_cap   |   <BLANK_2>: failed_auth
- **C.** <BLANK_1>: top_k_budget   |   <BLANK_2>: throttled
- **D.** <BLANK_1>: max_output_tokens   |   <BLANK_2>: incomplete

**Correct Answer:** `D`

**Why It Wins:** On OpenAI reasoning models via the Responses API, max_output_tokens caps BOTH hidden reasoning tokens and visible answer tokens combined. Raising max_output_tokens gives room for the visible reply, and checking resp.status == 'incomplete' detects truncation cleanly.

**Distractor Eliminations:**
- **A fails:** max_prompt_chars is invalid and truncation reports status 'incomplete', not 'cancelled'.
- **B fails:** temperature_cap is invalid and empty reasoning output is not an authentication failure.
- **C fails:** top_k_budget does not exist in the Responses API and HTTP 200 exhaustion is not throttling.

*Microsoft Learn Reference Topic:* Reasoning model token budgets (max_output_tokens) and incomplete status handling (D2.13)

---

### Q27 · Objective `D2.8` · Multi-Select (Choose 2)

A long-running Foundry support agent suffers severe latency and token bloat after 40 conversation turns, yet still forgets each customer's preferred language and site ID when they open a new support session next week. Choose TWO memory improvements.

**Key Constraints:** `token bloat after 40 turns` · `forgets preferences next week` · `Choose TWO`

- **A.** Fine-tune the base LLM hourly whenever a customer updates their preferred language.
- **B.** Concatenate every past user conversation from the last 12 months into every system prompt.
- **C.** Apply sliding-window or rolling-summary compaction to short-term conversation history so per-turn context stays within a fixed token budget.
- **D.** Disable conversation state completely so every turn is answered in isolation without prior context.
- **E.** Store durable user profile facts (language, site ID) in a scoped long-term agent Memory store retrieved selectively at session start.

**Correct Answer:** `C + E`

**Why It Wins:** Short-term history compaction or windowing prevents 40-turn token bloat and latency spikes, while a dedicated long-term Memory store preserves durable cross-session facts without stuffing raw transcripts into prompts.

**Distractor Eliminations:**
- **A fails:** Hourly fine-tuning is slow, expensive, and leaks user preferences across tenants.
- **B fails:** Concatenating 12 months of chats makes context bloat and cost orders of magnitude worse.
- **D fails:** Disabling state breaks multi-turn troubleshooting within an active support session.

*Microsoft Learn Reference Topic:* Short-term conversation compaction vs long-term cross-session agent memory (D2.8)

---

### Q28 · Objective `D2.12` · Code Completion

Complete this keyless azure-ai-evaluation snippet that instantiates the three core agent-behavior evaluators measuring whether the agent understood the user's goal, invoked tools accurately, and followed system rules.

```python
from azure.ai.evaluation import (
    <BLANK_1>,
    <BLANK_2>,
    TaskAdherenceEvaluator,
)
intent_eval = <BLANK_1>(model_config=model_cfg, credential=DefaultAzureCredential())
tool_eval = <BLANK_2>(model_config=model_cfg, credential=DefaultAzureCredential())
```

**Key Constraints:** `azure-ai-evaluation` · `understood user goal` · `invoked tools accurately` · `keyless`

- **A.** <BLANK_1>: TokenLatencyEvaluator   |   <BLANK_2>: HttpStatusEvaluator
- **B.** <BLANK_1>: BleuScoreEvaluator   |   <BLANK_2>: RougeLengthEvaluator
- **C.** <BLANK_1>: IntentResolutionEvaluator   |   <BLANK_2>: ToolCallAccuracyEvaluator
- **D.** <BLANK_1>: SentimentPolarityEvaluator   |   <BLANK_2>: RegexMatchEvaluator

**Correct Answer:** `C`

**Why It Wins:** azure-ai-evaluation provides IntentResolutionEvaluator, ToolCallAccuracyEvaluator, and TaskAdherenceEvaluator specifically to score agent goal understanding, tool selection/arguments, and instruction adherence with Entra ID credentials.

**Distractor Eliminations:**
- **A fails:** TokenLatencyEvaluator and HttpStatusEvaluator are not built-in azure-ai-evaluation agent behavior classes.
- **B fails:** BLEU and ROUGE measure n-gram text overlap against reference strings, not agent intent or tool-call accuracy.
- **D fails:** Sentiment and regex checks do not evaluate multi-step agent intent resolution or tool parameter accuracy.

*Microsoft Learn Reference Topic:* Agent behavior evaluation with IntentResolution, ToolCallAccuracy, and TaskAdherence (D2.12, D2.4)

---

### Q29 · Objective `D2.12` · Production Edge Case

Your Foundry agent evaluation scorecard shows IntentResolution = 4.8 / 5.0 and Fluency = 4.9 / 5.0, yet ToolCallAccuracy = 2.1 / 5.0 and TaskAdherence = 2.3 / 5.0. What is the most likely root cause and highest-leverage engineering fix?

**Key Constraints:** `IntentResolution 4.8` · `ToolCallAccuracy 2.1` · `TaskAdherence 2.3` · `highest-leverage fix`

- **A.** Remove all system prompt constraints so the agent improvises freely.
- **B.** The agent grasps user intent but chooses the wrong tool or passes malformed arguments; tighten JSON tool schemas with strict parameter descriptions, enums, and concrete tool-usage examples in instructions.
- **C.** The model cannot write fluent English; switch to a larger creative-writing model and raise top_p.
- **D.** Increase Azure AI Search replica count to double query throughput.

**Correct Answer:** `B`

**Why It Wins:** High IntentResolution + Fluency paired with low ToolCallAccuracy + TaskAdherence pinpoints ambiguous tool definitions or weak parameter schemas. Tightening JSON schemas, adding enums/descriptions, and giving concrete tool-use instructions fixes tool invocation directly.

**Distractor Eliminations:**
- **A fails:** Removing system constraints degrades TaskAdherence even further.
- **C fails:** Fluency is already 4.9/5.0, and raising top_p makes structured tool-call parameters less reliable.
- **D fails:** Scaling search replicas improves query QPS, not malformed agent tool schemas.

*Microsoft Learn Reference Topic:* Systematic agent error analysis from Foundry evaluation metrics (D2.12)

---

### Q30 · Objective `D2.3` · Ordered Sequence

In a single Responses API turn, your diagnostics model emits TWO parallel function_call items (get_sensor_temp with call_id='c1' and get_valve_state with call_id='c2'). Select the correct execution sequence to complete the turn cleanly.

**Key Constraints:** `TWO parallel function_call items` · `call_id c1 and c2` · `Responses API` · `correct sequence`

- **A.** 1. Submit previous_response_id before running any function -> 2. Execute functions after the model replies -> 3. Discard outputs.
- **B.** 1. Inspect resp.output for both function_call items -> 2. Execute both Python functions (optionally concurrently) -> 3. Submit BOTH function_call_output items matched by their exact call_id alongside previous_response_id=resp.id -> 4. Receive the final synthesized response.
- **C.** 1. Concatenate both JSON outputs into a single user message string -> 2. Omit call_id -> 3. Re-register the agent -> 4. Stream audio.
- **D.** 1. Send only c1 output -> 2. Ignore c2 -> 3. Create a brand new conversation without previous_response_id -> 4. Parse text.

**Correct Answer:** `B`

**Why It Wins:** When the Responses API emits parallel function_call items, the client must execute every requested function and return a matching function_call_output item for EACH call_id in the follow-up request chained via previous_response_id.

**Distractor Eliminations:**
- **A fails:** You cannot supply tool results to the model before executing the functions.
- **C fails:** Responses API expects structured function_call_output items keyed by call_id, not concatenated user prose.
- **D fails:** Omitting c2 leaves an unresolved tool call and fails the stateful continuation.

*Microsoft Learn Reference Topic:* Parallel function calling and call_id pairing on the Responses API (D2.3)

---

## D3 — Implement Computer Vision & Multimodal Solutions

### Q31 · Objective `D3.3` · Code Completion

You are building a mask-based inpainting workflow with gpt-image-1.5 to replace ONLY the safety warning banner inside EDIT_BOX while keeping the rest of the schematic intact. Complete the Pillow RGBA mask construction and edit call.

```python
mask = Image.new("RGBA", base.size, (255, 255, 255, <BLANK_1>))
ImageDraw.Draw(mask).rectangle(EDIT_BOX, fill=(0, 0, 0, <BLANK_2>))
mask.save("banner_mask.png", format="PNG")

result = oai.images.edit(
    model="gpt-image-1.5",
    image=open("schematic.png", "rb"),
    mask=open("banner_mask.png", "rb"),
    prompt="Replace the masked banner with green LOTO VERIFIED text.",
)
```

**Key Constraints:** `gpt-image-1.5` · `mask-based inpainting` · `replace ONLY EDIT_BOX` · `preserve rest`

- **A.** <BLANK_1>: 128   |   <BLANK_2>: 128
- **B.** <BLANK_1>: 0   |   <BLANK_2>: 255
- **C.** <BLANK_1>: 255   |   <BLANK_2>: 0
- **D.** <BLANK_1>: 1   |   <BLANK_2>: 1

**Correct Answer:** `C`

**Why It Wins:** In gpt-image-1.5 mask inpainting, opaque pixels (alpha = 255) preserve the original image region, while fully transparent pixels (alpha = 0) unlock the edit zone to be regenerated from the prompt.

**Distractor Eliminations:**
- **A fails:** Uniform alpha 128 creates no distinct edit boundary between preserved and edited pixels.
- **B fails:** Reversing alpha (0 outside, 255 inside) regenerates the entire schematic and locks EDIT_BOX unchanged.
- **D fails:** Alpha 1 is nearly transparent across the entire image and leaves no solid preservation region.

*Microsoft Learn Reference Topic:* Mask-based image inpainting with RGBA alpha=0 edit zones on gpt-image-1.5 (D3.3)

---

### Q32 · Objective `D3.1` · Production Edge Case

A hardware marketing team must generate web-ready product icons depicting an exact proprietary turbine rotor from two reference CAD photos, with a strictly transparent background so designers can composite them over dark and light web pages. Which Foundry image setup satisfies all requirements?

**Key Constraints:** `two reference CAD photos` · `strictly transparent background` · `web compositing`

- **A.** Use Azure AI Vision Read OCR to extract pixel colors from the CAD photos and output a BMP.
- **B.** Use Sora video generation and take a random JPEG screenshot of frame 1.
- **C.** Use gpt-image-1.5 with the reference photos supplied to the edit/reference-media endpoint, setting background='transparent' and output_format='png' (or 'webp').
- **D.** Use text-only generation with output_format='jpeg' and ask for 'transparent' in the prompt text.

**Correct Answer:** `C`

**Why It Wins:** gpt-image-1.5 accepts reference media to preserve proprietary product geometry and supports native RGBA alpha transparency when background='transparent' is paired with an alpha-capable format like PNG or WebP.

**Distractor Eliminations:**
- **A fails:** Vision Read OCR extracts text, not generative product icons, and standard BMP lacks web-optimized alpha workflow.
- **B fails:** Sora generates video clips and JPEG frames cannot preserve transparent alpha backgrounds.
- **D fails:** JPEG does not support an alpha channel, and text-only prompts cannot match exact proprietary CAD geometry.

*Microsoft Learn Reference Topic:* Reference-media image generation and transparent background controls (D3.1, D3.5)

---

### Q33 · Objective `D3.4` · Multi-Select (Choose 2)

Your Python media pipeline uses Sora in Microsoft Foundry to produce 10-second safety briefing clips and then iterate on lighting without rebuilding the scene from scratch. Choose TWO correct engineering practices for Sora generation and editing workflows.

**Key Constraints:** `Sora` · `10-second clips` · `iterate on lighting` · `Choose TWO`

- **A.** Submit video generation as an asynchronous job (/openai/v1/video/generations/jobs) and poll job status with backoff until succeeded before downloading the asset.
- **B.** Use Sora's video remix/edit workflow referencing the existing generation ID with a targeted modification prompt while enforcing duration, aspect ratio, and content-filter controls.
- **C.** Disable Foundry content moderation on Sora deployments so safety clips render faster.
- **D.** Open a single synchronous 5-second HTTP timeout expecting raw MP4 bytes in the initial POST body.
- **E.** Pass raw MP4 video bytes into the text Embeddings API to brighten the clip lighting.

**Correct Answer:** `A + B`

**Why It Wins:** Sora video synthesis is long-running and asynchronous—requiring job creation, status polling, and asset download—and iterative clip edits use the remix/edit workflow anchored to the prior generation ID with explicit duration and safety controls.

**Distractor Eliminations:**
- **C fails:** Content safety policies remain mandatory for enterprise video generation and do not accelerate rendering.
- **D fails:** Video rendering takes tens of seconds; a 5-second synchronous HTTP call always times out and jobs return metadata first.
- **E fails:** Embeddings models emit numeric vectors for search and cannot edit video frames.

*Microsoft Learn Reference Topic:* Asynchronous Sora video generation, polling, and remix editing workflows (D3.2, D3.4, D3.5)

---

### Q34 · Objective `D3.13` · Production Edge Case

An automated fulfillment center needs two visual capabilities on the same conveyor camera feed: (1) exact pixel bounding-box coordinates for 30 cartons per frame in under 250 ms to steer a robotic arm, and (2) grounded natural-language Q&A explaining to supervisors why a stacked pallet looks unsafe. Which architecture fits?

**Key Constraints:** `exact pixel bounding boxes` · `under 250 ms` · `30 cartons` · `natural-language safety Q&A`

- **A.** Send every conveyor frame to a frontier reasoning LLM asking it to guess 30 pixel coordinates in prose.
- **B.** Use Azure AI Vision Image Analysis 4.0 alone to write multi-paragraph OSHA pallet-stability explanations.
- **C.** Use Azure AI Vision Image Analysis 4.0 / custom object detection for fast, exact bounding-box coordinates, and invoke a vision-capable Multimodal LLM via Responses API for supervisor visual Q&A reasoning.
- **D.** Use Azure Translator to convert camera pixels into bounding boxes.

**Correct Answer:** `C`

**Why It Wins:** Specialized Azure AI Vision object detection delivers deterministic, sub-second pixel coordinates for robotics, whereas a Multimodal LLM excels at open-ended grounded visual reasoning and safety explanations.

**Distractor Eliminations:**
- **A fails:** Frontier reasoning LLMs exceed 250 ms latency and produce imprecise prose coordinates unsuitable for robotic pickup.
- **B fails:** Vision 4.0 outputs tags, short captions, and boxes—not nuanced multi-paragraph visual safety Q&A.
- **D fails:** Azure Translator translates text and documents; it does not perform object detection.

*Microsoft Learn Reference Topic:* Combining Azure AI Vision bounding boxes with Multimodal LLM Visual Q&A (D3.6, D3.8, D3.13)

---

### Q35 · Objective `D3.9` · Production Edge Case

A public healthcare portal publishes complex multi-series clinical trend charts alongside purely decorative section divider icons. How should your multimodal accessibility pipeline generate WCAG-aligned image descriptions?

**Key Constraints:** `multi-series clinical charts` · `purely decorative icons` · `WCAG-aligned`

- **A.** Emit empty alt='' for purely decorative icons so screen readers skip them, and generate both concise alt-text (~125 chars summarizing the main insight) plus a structured extended description detailing axes, data values, and trends for complex charts.
- **B.** Generate a 300-word alt attribute for every decorative icon and chart alike so nothing is missed.
- **C.** Set alt='image' on every graphic and omit extended descriptions to keep HTML small.
- **D.** Run Read OCR only and dump unsorted axis numbers into the alt attribute.

**Correct Answer:** `A`

**Why It Wins:** WCAG accessibility guidelines require empty alt='' on decorative graphics to avoid screen-reader noise, while complex data charts need concise alt-text for quick orientation paired with an extended description conveying full quantitative trends.

**Distractor Eliminations:**
- **B fails:** Verbose alt text on decorative icons creates severe screen-reader fatigue and violates WCAG best practices.
- **C fails:** Generic alt='image' labels fail accessibility compliance and deny blind users clinical chart data.
- **D fails:** Unsorted OCR tokens lose series-to-axis relationships and fail to explain clinical trends.

*Microsoft Learn Reference Topic:* WCAG-aligned alt-text and extended descriptions for multimodal accessibility (D3.9, D3.7)

---

### Q36 · Objective `D3.12` · Production Edge Case

An insurance claims analyzer in Azure Content Understanding must inspect a 3-minute dashcam video AND cross-reference it against an uploaded PDF police report and repair estimate to flag timeline contradictions across all three files. Which Content Understanding pipeline mode is required?

**Key Constraints:** `3-minute dashcam video` · `cross-reference PDF police report` · `contradictions across multiple files`

- **A.** Azure AI Language Key Phrase Extraction on the video filename.
- **B.** Document Intelligence prebuilt-read running on MP4 frames.
- **C.** Standard single-task analyzer mode running independently on the video file alone.
- **D.** Pro mode (and its GA successor, agentic workflow mode config.workflow='agentic'), which performs multi-step, cross-file reasoning and discrepancy detection across multimodal inputs.

**Correct Answer:** `D`

**Why It Wins:** Standard single-task Content Understanding analyzers process one file in isolation, whereas Pro mode (and GA agentic mode config.workflow='agentic') unlocks multi-step, multi-document/cross-modal reasoning to catch contradictions between video and PDFs.

**Distractor Eliminations:**
- **A fails:** Key Phrase Extraction over a filename ignores all video and document content.
- **B fails:** Document Intelligence prebuilt-read does not analyze dashcam video segments or cross-file timeline logic.
- **C fails:** Single-task mode cannot cross-reference discrepancies across a video and multiple companion PDF documents.

*Microsoft Learn Reference Topic:* Content Understanding single-task vs Pro / GA agentic workflow mode (D3.10, D3.11, D3.12)

---

### Q37 · Objective `D3.15` · Code Completion

Complete this multimodal security gatekeeper so uploaded photos are first screened for visual harm via Azure AI Content Safety and then checked for hidden Visual Indirect Prompt Injection (XPIA) text via Prompt Shields.

```python
img_res = safety_client.<BLANK_1>(
    AnalyzeImageOptions(image=ImageData(content=raw_bytes))
)
ocr_text = extract_ocr_text(raw_bytes)
shield_payload = {"userPrompt": user_question, "<BLANK_2>": [ocr_text]}
shield_res = call_prompt_shields(shield_payload)
```

**Key Constraints:** `visual harm screening` · `Visual XPIA` · `Prompt Shields` · `OCR text`

- **A.** <BLANK_1>: analyze_text   |   <BLANK_2>: systemInstructions
- **B.** <BLANK_1>: filter_video   |   <BLANK_2>: userPrompt
- **C.** <BLANK_1>: scan_watermark   |   <BLANK_2>: embeddings
- **D.** <BLANK_1>: analyze_image   |   <BLANK_2>: documents

**Correct Answer:** `D`

**Why It Wins:** ContentSafetyClient.analyze_image screens pixels for harm categories, and Prompt Shields expects untrusted third-party text—including OCR extracted from uploaded images—inside the 'documents' array to trigger indirect XPIA detection.

**Distractor Eliminations:**
- **A fails:** analyze_text inspects strings rather than image bytes, and systemInstructions is not the Prompt Shields indirect-attack field.
- **B fails:** filter_video is invalid, and placing OCR text in userPrompt checks direct attacks instead of indirect document attacks.
- **C fails:** scan_watermark and embeddings are not valid Content Safety / Prompt Shields API calls.

*Microsoft Learn Reference Topic:* Content Safety Image API + OCR + Prompt Shields Document Attack mitigation (D3.14, D3.15)

---

## D4 — Implement Natural Language Processing & Speech Solutions

### Q38 · Objective `D4.2` · Multi-Select (Choose 2)

A retail CX platform must deterministically know whether reviews praise 'battery life' while criticizing 'shipping speed', redact customer phone numbers and SSNs before any LLM sees the text, and let a Foundry agent invoke these Language tools dynamically without custom wrapper code. Choose TWO Azure AI Language capabilities.

**Key Constraints:** `aspect-level sentiment` · `redact PII before LLM` · `Foundry agent dynamically` · `Choose TWO`

- **A.** Call Azure AI Language analyze_sentiment(show_opinion_mining=True) for target-level opinions and recognize_pii_entities before forwarding redacted text to the LLM.
- **B.** Send unredacted customer SSNs straight to a frontier LLM and ask it to promise not to remember them.
- **C.** Use Document Intelligence prebuilt-receipt to mine aspect-level product opinions.
- **D.** Use Azure Translator language detection to mask phone numbers and SSNs.
- **E.** Connect the Foundry agent to the hosted Azure Language MCP server (language-mcp) so the agent invokes deterministic PII redaction and entity analysis dynamically.

**Correct Answer:** `A + E`

**Why It Wins:** Opinion mining (show_opinion_mining=True) pairs aspect targets like 'battery life' with granular polarity, recognize_pii_entities deterministically strips PII prior to LLM inference, and language-mcp exposes Azure AI Language natively to Foundry agents.

**Distractor Eliminations:**
- **B fails:** Sending raw SSNs to an LLM violates PII-before-LLM compliance even if prompted politely.
- **C fails:** Document Intelligence prebuilt-receipt parses store receipts, not aspect-based sentiment mining.
- **D fails:** Language detection identifies spoken/written language codes and does not redact PII.

*Microsoft Learn Reference Topic:* Azure AI Language opinion mining, PII-before-LLM, and Hosted Language MCP (D4.1, D4.2)

---

### Q39 · Objective `D4.3` · Production Edge Case

A pharmaceutical enterprise must localize 12,000 regulatory clinical SOP PDFs into 8 languages while preserving exact tables and enforcing an approved drug-terminology table, AND adapt 15 marketing campaign taglines into playful regional idioms. Which hybrid translation strategy is best?

**Key Constraints:** `12,000 SOP PDFs` · `preserve tables & approved terminology` · `15 playful idiomatic taglines`

- **A.** Use Azure Translator Asynchronous Document Translation with a Custom Glossary for the 12,000 layout-preserved SOP PDFs, and an LLM translation flow with tone/register instructions for the 15 idiomatic taglines.
- **B.** Use Azure Translator plain text translation for the 15 creative idioms and skip glossaries on the SOP PDFs.
- **C.** Feed all 12,000 raw PDFs page by page into a frontier reasoning LLM to preserve PDF tables cheaply.
- **D.** Use Speech Translation to read all 12,000 PDFs aloud and re-transcribe them in 8 languages.

**Correct Answer:** `A`

**Why It Wins:** Azure Translator Document Translation handles bulk multi-format documents at low cost while preserving PDF layout and enforcing deterministic custom glossaries, whereas LLM flows excel at low-volume creative localization requiring cultural register and idiom adaptation.

**Distractor Eliminations:**
- **B fails:** Skipping glossaries risks mistranslating regulated drug names, and literal machine translation flattens playful marketing idioms.
- **C fails:** Translating 12,000 PDFs through a reasoning LLM destroys native PDF layout and explodes token cost.
- **D fails:** Converting text PDFs to audio and back introduces transcription errors and strips document layout.

*Microsoft Learn Reference Topic:* Azure Translator Document Translation & Custom Glossaries vs LLM translation (D4.3, D4.4)

---

### Q40 · Objective `D4.5` · Multi-Select (Choose 2)

A Foundry compliance agent must transcribe 2-hour recorded boardroom audio files with speaker diarization stored in a private Azure Blob container (public access disabled, storage account keys disabled) using Azure Speech / Hosted Speech MCP. Choose TWO correct design choices.

**Key Constraints:** `2-hour audio files` · `speaker diarization` · `private Blob, keys disabled` · `Choose TWO`

- **A.** Authorize private Blob access for Speech / Hosted Speech MCP using Entra ID Managed Identity or short-lived User Delegation SAS tokens rather than storage account keys or public containers.
- **B.** Embed a permanent storage AccountKey inside the agent's system prompt.
- **C.** Use Azure Speech Batch Transcription (asynchronous) rather than Fast Transcription, because Fast Transcription targets shorter audio under its duration/size ceiling while Batch handles multi-hour recordings with diarization.
- **D.** Use synchronous single-shot speech recognition expecting a 2-hour file to finish in a 15-second REST call.
- **E.** Enable anonymous public blob read access on the boardroom recordings container so Speech can download files without auth.

**Correct Answer:** `A + C`

**Why It Wins:** Batch Speech-to-Text asynchronously transcribes multi-hour recordings with speaker diarization, and User Delegation SAS (signed by Entra ID) or Managed Identity accesses private Blobs securely even when storage account keys are disabled.

**Distractor Eliminations:**
- **B fails:** Account keys fail when shared-key access is disabled and must never enter prompts.
- **D fails:** Synchronous short-audio APIs reject or time out on 2-hour multi-speaker recordings.
- **E fails:** Making confidential boardroom recordings publicly readable creates a critical data leak.

*Microsoft Learn Reference Topic:* Batch vs Fast Speech-to-Text and User Delegation SAS with Hosted Speech MCP (D4.5)

---

### Q41 · Objective `D4.6` · Code Completion

Complete this Microsoft Foundry Voice Live API WebSocket handler so a noisy-factory hands-free voice agent uses semantic voice activity detection, removes speaker feedback echo, and stops agent playback cleanly the instant a technician barges in.

```python
await ws.send_json({
    "type": "session.update",
    "session": {
        "turn_detection": {"type": "<BLANK_1>"},
        "input_audio_echo_cancellation": {"type": "server_echo_cancellation"},
    },
})
# When technician interrupts mid-sentence:
if evt.get("type") == "input_audio_buffer.speech_started":
    await ws.send_json({"type": "<BLANK_2>"})
```

**Key Constraints:** `Voice Live API` · `semantic VAD` · `server_echo_cancellation` · `barge-in interruption`

- **A.** <BLANK_1>: fixed_silence_10s   |   <BLANK_2>: session.terminate
- **B.** <BLANK_1>: azure_semantic_vad   |   <BLANK_2>: response.cancel
- **C.** <BLANK_1>: keyword_spotter   |   <BLANK_2>: buffer.flush_disk
- **D.** <BLANK_1>: batch_diarization   |   <BLANK_2>: audio.mute_all

**Correct Answer:** `B`

**Why It Wins:** Foundry Voice Live API uses turn_detection type 'azure_semantic_vad' (paired with server_echo_cancellation and deep noise suppression) for natural turn-taking, and sends 'response.cancel' on speech_started to execute crisp full-duplex barge-in.

**Distractor Eliminations:**
- **A fails:** session.terminate kills the entire WebSocket session instead of interrupting only the current spoken reply.
- **C fails:** keyword_spotter and buffer.flush_disk are invalid Voice Live event types.
- **D fails:** batch_diarization and audio.mute_all are not Voice Live realtime WebSocket protocol values.

*Microsoft Learn Reference Topic:* Voice Live API full-duplex session.update, azure_semantic_vad, and barge-in (D4.6)

---

### Q42 · Objective `D4.7` · Production Edge Case

Technicians upload 30-second voice memos from a compressor room. Even when a technician verbally says 'Pump P-4 looks okay', a sharp metallic bearing whine and breathless vocal stress in the recording signal imminent failure. Why does a cascaded Speech-to-Text -> Text LLM pipeline miss this, and what should you deploy instead?

**Key Constraints:** `metallic bearing whine` · `vocal stress` · `words say 'looks okay'` · `cascaded misses non-verbal cues`

- **A.** Translate the transcript into German and back to English to amplify acoustic clues.
- **B.** Transcription discards non-verbal acoustic signals (bearing whine, pitch, vocal stress); send the raw audio directly to a multimodal audio reasoning model (such as gpt-audio-mini / gpt-audio) via input_audio.
- **C.** Switch the text LLM to a higher temperature so it guesses background machinery noise from plain transcripts.
- **D.** Run Azure AI Language Sentiment Analysis on the transcript 'Pump P-4 looks okay' to detect bearing whine.

**Correct Answer:** `B`

**Why It Wins:** A cascaded Speech-to-Text pipeline reduces rich audio to plain words, stripping acoustic anomalies and vocal urgency. Direct multimodal audio reasoning (gpt-audio-mini / gpt-audio) inspects raw audio waveforms jointly with speech content to flag both bearing noise and vocal stress.

**Distractor Eliminations:**
- **A fails:** Round-trip text translation cannot reconstruct non-verbal audio signals.
- **C fails:** No text-only LLM parameter can recover acoustic bearing noise that was discarded during transcription.
- **D fails:** Text sentiment analysis over 'Pump P-4 looks okay' sees neutral/positive wording and has zero access to audio frequencies.

*Microsoft Learn Reference Topic:* Direct multimodal audio reasoning (gpt-audio-mini) vs cascaded transcription (D4.7)

---

### Q43 · Objective `D4.8` · Production Edge Case

An international aviation dispatch bridge uses Microsoft Foundry Live Interpreter v2 so speakers switch fluidly between English, French, and Mandarin mid-call. However, the tenant has NOT yet obtained Microsoft Limited Access approval for Personal Voice. What happens at runtime and how should you design for it?

**Key Constraints:** `Live Interpreter v2` · `mid-call language switch` · `no Personal Voice Limited Access yet`

- **A.** Live Interpreter v2 still performs automatic open-range language detection and real-time mid-session speech translation, falling back cleanly to standard Azure neural speech synthesis voices until Personal Voice Limited Access is approved.
- **B.** The app must disconnect and reconnect a new WebSocket session every time a speaker switches languages.
- **C.** You can bypass Limited Access approval by passing disableLocalAuth=false in the speech config.
- **D.** Live Interpreter v2 refuses all translation until Personal Voice approval is granted, forcing a fallback to text chat.

**Correct Answer:** `A`

**Why It Wins:** Personal Voice requires gated Microsoft Limited Access approval for responsible AI governance, but Live Interpreter v2 still delivers continuous mid-call language switching and real-time translation using standard Azure neural voices as a compliant fallback.

**Distractor Eliminations:**
- **B fails:** Reconnecting sessions on every language change defeats Live Interpreter v2's continuous mid-session language detection.
- **C fails:** disableLocalAuth controls API-key auth and never bypasses Microsoft Limited Access gating.
- **D fails:** Live Interpreter v2 does not halt translation without Personal Voice; standard neural voices remain immediately available.

*Microsoft Learn Reference Topic:* Live Interpreter v2 continuous switching and Personal Voice Limited Access fallback (D4.8)

---

## D5 — Implement Information Extraction Solutions

### Q44 · Objective `D5.4` · Code Completion

Complete this Foundry IQ (Azure AI Search) chunk-projection and keyless custom WebApiSkill configuration so ONLY child chunks are indexed (never raw parent blobs), parent-child soft-delete sync works cleanly, and the custom skill authenticates with Managed Identity.

```python
chunk_id = SearchField(
    name="chunk_id", type="Edm.String", key=True, analyzer_name="<BLANK_1>"
)
projection = SearchIndexerIndexProjection(
    selectors=[SearchIndexerIndexProjectionSelector(
        target_index_name=IDX, parent_key_field_name="parent_id", source_context="/document/pages/*")],
    parameters=SearchIndexerIndexProjectionsParameters(
        projection_mode=IndexProjectionMode.<BLANK_2>),
)
skill = WebApiSkill(uri=FUNC_URL, auth_resource_id=APP_URI, inputs=ins, outputs=outs)
```

**Key Constraints:** `index only child chunks` · `parent-child soft-delete sync` · `WebApiSkill auth_resource_id`

- **A.** <BLANK_1>: whitespace   |   <BLANK_2>: MERGE_RAW_BLOBS
- **B.** <BLANK_1>: keyword   |   <BLANK_2>: SKIP_INDEXING_PARENT_DOCUMENTS
- **C.** <BLANK_1>: en.microsoft   |   <BLANK_2>: DROP_CHILD_CHUNKS
- **D.** <BLANK_1>: standard.lucene   |   <BLANK_2>: INCLUDE_INDEXING_PARENT_DOCUMENTS

**Correct Answer:** `B`

**Why It Wins:** Azure AI Search index projections require the child key field (chunk_id) to use analyzer_name='keyword' for exact parent-child deletion tracking, and IndexProjectionMode.SKIP_INDEXING_PARENT_DOCUMENTS prevents redundant parent blob rows in the chunk index alongside keyless WebApiSkill auth_resource_id.

**Distractor Eliminations:**
- **A fails:** whitespace analyzer is invalid for index-projection key fields and MERGE_RAW_BLOBS does not exist.
- **C fails:** en.microsoft stems keys and DROP_CHILD_CHUNKS is not a valid IndexProjectionMode enum value.
- **D fails:** standard.lucene tokenizes key characters and breaks projection validation, and INCLUDE indexes unwanted raw parent documents.

*Microsoft Learn Reference Topic:* Foundry IQ SearchIndexerIndexProjection, keyword chunk_id, and keyless WebApiSkill (D5.1, D5.3, D5.4)

---

### Q45 · Objective `D5.2` · Production Edge Case

A multi-tenant Foundry IQ index stores 500,000 legal chunks across 80 clients. Queries filtering client_id eq 'ACME' (0.8% of the index) with k_nearest_neighbors=10 and VectorFilterMode.POST_FILTER return 0 or 1 result despite 4,000 relevant ACME chunks existing. Why did recall collapse and what fixes it?

**Key Constraints:** `0.8% selective filter` · `k_nearest_neighbors=10` · `VectorFilterMode.POST_FILTER` · `returns 0-1 results`

- **A.** POST_FILTER retrieves only the global top-10 neighbors across all 80 clients first and discards non-ACME rows afterward; switch to VectorFilterMode.PRE_FILTER so Azure AI Search applies the client_id filter before HNSW neighbor evaluation.
- **B.** Remove the client_id filter completely and rely on the LLM prompt to hide other clients' contracts.
- **C.** Switch the chunk_id field from Edm.String to Edm.Int64.
- **D.** Lower k_nearest_neighbors from 10 to 2 so HNSW finishes faster.

**Correct Answer:** `A`

**Why It Wins:** With a highly selective filter (0.8%), POST_FILTER picks k=10 vectors globally before filtering, leaving almost zero matching client rows. Switching to VectorFilterMode.PRE_FILTER evaluates the OData filter first so all k=10 neighbors come from ACME.

**Distractor Eliminations:**
- **B fails:** Removing metadata security filters exposes confidential multi-tenant contracts to the model context and risks cross-tenant leaks.
- **C fails:** Changing chunk_id data type has no effect on pre-filter vs post-filter vector recall.
- **D fails:** Reducing k to 2 makes post-filter recall collapse even more severe.

*Microsoft Learn Reference Topic:* VectorFilterMode.PRE_FILTER vs POST_FILTER recall collapse in Foundry IQ (D5.2)

---

### Q46 · Objective `D5.2` · Production Edge Case

Your 2-million-chunk legal discovery index uses HNSW vector indexing and shows slightly lower recall than expected on nuanced queries. You want to raise vector recall immediately at query time WITHOUT rebuilding the entire index or incurring Exhaustive KNN brute-force latency across 2 million vectors. What should you adjust?

**Key Constraints:** `2-million-chunk HNSW` · `raise recall without rebuilding index` · `avoid Exhaustive KNN latency`

- **A.** Increase query-time HNSW efSearch (and oversampling if compressed) to expand the candidate search list without re-indexing, reserving Exhaustive KNN for small indexes or offline ground-truth recall benchmarks.
- **B.** Switch every production user query on the 2-million-chunk index to Exhaustive KNN.
- **C.** Rebuild the index daily with a lower HNSW m parameter (m=2) to cut graph connectivity.
- **D.** Truncate every embedding vector from 1536 dimensions to 8 dimensions.

**Correct Answer:** `A`

**Why It Wins:** HNSW efSearch controls the dynamic candidate list explored at query time—raising it improves recall immediately with modest latency cost and zero re-indexing, while Exhaustive KNN scans every vector linearly and fits small datasets or offline ground-truth benchmarking.

**Distractor Eliminations:**
- **B fails:** Exhaustive KNN computes brute-force distances over all 2 million vectors per query, causing severe latency spikes at scale.
- **C fails:** Lowering m reduces graph edges, requires a full index rebuild, and worsens recall rather than improving it.
- **D fails:** Truncating embeddings to 8 dimensions destroys semantic fidelity and collapses search relevance.

*Microsoft Learn Reference Topic:* Tuning HNSW efSearch vs Exhaustive KNN in Azure AI Search / Foundry IQ (D5.2)

---

### Q47 · Objective `D5.5` · Code Completion

Complete this Foundry Agent AzureAISearchTool configuration so the agent combines BM25 exact drug-code matching ('NDC-0071-0155'), dense vector recall via Reciprocal Rank Fusion (RRF), and L2 Semantic Ranker reranking over a keyless project connection.

```python
search_tool = AzureAISearchTool(
    azure_ai_search=AzureAISearchToolResource(
        indexes=[AISearchIndexResource(
            <BLANK_1>=search_conn.id,
            index_name="idx-clinical-iq",
            query_type=AzureAISearchQueryType.<BLANK_2>,
            top_k=5,
        )]
    )
)
```

**Key Constraints:** `exact drug codes + conceptual queries` · `RRF + L2 Semantic Ranker` · `keyless project connection`

- **A.** <BLANK_1>: storage_blob_uri   |   <BLANK_2>: SEMANTIC
- **B.** <BLANK_1>: admin_api_key   |   <BLANK_2>: SIMPLE
- **C.** <BLANK_1>: project_connection_id   |   <BLANK_2>: VECTOR_SEMANTIC_HYBRID
- **D.** <BLANK_1>: public_sas_url   |   <BLANK_2>: VECTOR

**Correct Answer:** `C`

**Why It Wins:** AISearchIndexResource binds keyless Foundry Search access via project_connection_id, while AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID combines BM25 exact drug-code matching, dense vector RRF fusion, and L2 Semantic Ranker reranking.

**Distractor Eliminations:**
- **A fails:** storage_blob_uri is not a Search connection parameter, and SEMANTIC omits dense vector retrieval.
- **B fails:** admin_api_key violates keyless Foundry connections, and SIMPLE runs keyword-only queries without vector or semantic ranking.
- **D fails:** public_sas_url is invalid for Search connections, and VECTOR misses exact drug codes like NDC-0071-0155.

*Microsoft Learn Reference Topic:* Grounding Foundry Agents with AzureAISearchTool VECTOR_SEMANTIC_HYBRID (D5.5, D5.2)

---

### Q48 · Objective `D5.6` · Multi-Select (Choose 2)

An insurance carrier processes 45 fixed-layout claim forms plus 8 variable-layout hospital discharge summaries through ONE unified endpoint ID, and must prevent low-confidence OCR values from silently corrupting payouts. Choose TWO Azure AI Document Intelligence design decisions.

**Key Constraints:** `45 fixed forms + 8 variable layouts` · `ONE unified endpoint ID` · `prevent silent payout corruption` · `Choose TWO`

- **A.** Use prebuilt-read plain OCR to auto-approve insurance payouts without field extraction or confidence thresholds.
- **B.** Train a single Custom Template model on all 53 wildly different layouts and disable confidence score inspection.
- **C.** Split the 53 models across 10 separate Composed models because Composed models allow at most 5 sub-models.
- **D.** Implement a 3-tier confidence router over per-field confidence scores (e.g., >=0.90 auto-approve, 0.75-0.89 LLM cross-check against prebuilt-layout Markdown, <0.75 escalate to human review).
- **E.** Train Custom Template models for the 45 fixed-layout forms, Custom Neural models for the 8 varied-layout summaries, and combine all 53 into one Composed model (within the 100-model limit) for automatic routing.

**Correct Answer:** `D + E`

**Why It Wins:** Custom Template models excel on fixed forms, Custom Neural models generalize across varied layouts, and one Composed model supports up to 100 sub-models behind a single auto-routing ID—while 3-tier confidence routing catches noisy fields safely.

**Distractor Eliminations:**
- **A fails:** prebuilt-read returns raw text lines without structured fields, tables, or field-level confidence routing.
- **B fails:** Custom Template models fail on variable multi-layout narratives, and ignoring confidence scores corrupts payouts.
- **C fails:** Composed models support up to 100 custom models, not 5, so all 53 fit cleanly in one composed ID.

*Microsoft Learn Reference Topic:* Document Intelligence Custom Template, Custom Neural, Composed (<=100), and 3-tier confidence routing (D5.6)

---

### Q49 · Objective `D5.7` · Production Edge Case

You have two distinct document pipelines: Pipeline 1 extracts deterministic invoice totals, bounding polygons, and safety checkbox marks for ERP auditing; Pipeline 2 converts 200-page engineering manuals packed with embedded bar charts, schematics, and photos into semantic RAG Markdown describing every figure. Which service assignment is optimal?

**Key Constraints:** `deterministic totals & checkboxes` · `200-page manuals with charts & photos` · `semantic RAG Markdown with figure descriptions`

- **A.** Use Sora video remixing for Pipeline 2 and Azure Translator for Pipeline 1.
- **B.** Use Azure AI Language NER for both pipelines to extract embedded schematics and checkboxes.
- **C.** Use Document Intelligence prebuilt-read for both pipelines because plain OCR describes bar charts automatically.
- **D.** Use Azure AI Document Intelligence (prebuilt-invoice / prebuilt-layout) for Pipeline 1's deterministic fields, polygons, and selection marks, and Azure Content Understanding (prebuilt-documentSearch) for Pipeline 2's chart-rich RAG Markdown with figure descriptions.

**Correct Answer:** `D`

**Why It Wins:** Document Intelligence prebuilt-invoice and prebuilt-layout provide fast, deterministic structured fields, selection marks, and polygons for ERP compliance, whereas Content Understanding prebuilt-documentSearch natively generates rich natural-language descriptions of embedded figures and charts inside clean RAG Markdown.

**Distractor Eliminations:**
- **A fails:** Sora and Translator do not perform multimodal document extraction or layout parsing.
- **B fails:** Azure AI Language NER operates on plain text and cannot parse PDF layout, figures, or selection marks.
- **C fails:** prebuilt-read only extracts text strings and cannot describe visual bar charts, schematics, or checkbox states.

*Microsoft Learn Reference Topic:* Document Intelligence prebuilt-layout vs Content Understanding prebuilt-documentSearch (D5.6, D5.7)

---

### Q50 · Objective `D5.8` · Code Completion

Complete this custom Azure Content Understanding document analyzer config so verbatim document values use extraction, synthesized compliance summaries use generation, and every field emits confidence scores plus D(page, polygon) grounding coordinates.

```python
analyzer_config = ContentAnalyzerConfig(
    <BLANK_1>=True,
    enable_layout=True,
)
fields = {
    "PolicyNumber": ContentFieldDefinition(
        type="string", method=GenerationMethod.<BLANK_2>),
    "RiskSummary": ContentFieldDefinition(
        type="string", method=GenerationMethod.GENERATE),
}
```

**Key Constraints:** `D(page, polygon) grounding` · `confidence scores` · `verbatim PolicyNumber` · `synthesized RiskSummary`

- **A.** <BLANK_1>: force_ocr_only   |   <BLANK_2>: TRANSLATE
- **B.** <BLANK_1>: estimate_field_source_and_confidence   |   <BLANK_2>: EXTRACT
- **C.** <BLANK_1>: disable_grounding_spans   |   <BLANK_2>: GENERATE
- **D.** <BLANK_1>: include_raw_pixels   |   <BLANK_2>: CLASSIFY

**Correct Answer:** `B`

**Why It Wins:** Setting estimate_field_source_and_confidence=True (estimateFieldSourceAndConfidence in REST) outputs per-field confidence and D(page, polygon) source grounding spans, while GenerationMethod.EXTRACT captures verbatim text fields alongside GenerationMethod.GENERATE for synthesized summaries.

**Distractor Eliminations:**
- **A fails:** force_ocr_only and GenerationMethod.TRANSLATE are not valid Content Understanding SDK properties.
- **C fails:** disable_grounding_spans does not exist and GENERATE synthesizes text rather than extracting verbatim policy numbers.
- **D fails:** include_raw_pixels is invalid and CLASSIFY picks from fixed enum labels rather than extracting verbatim IDs.

*Microsoft Learn Reference Topic:* Custom Content Understanding analyzers: estimate_field_source_and_confidence & GenerationMethod (D5.8)

---
