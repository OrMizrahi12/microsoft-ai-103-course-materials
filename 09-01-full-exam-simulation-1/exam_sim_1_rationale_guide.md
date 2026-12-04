# Microsoft Exam AI-103 — Full Simulation #1: Complete Question & Rationale Guide

**Exam:** Microsoft Certified: Azure AI Apps and Agents Developer Associate (`Exam AI-103: Developing AI Apps and Agents on Azure`)  
**Simulation:** Simulation #1 — Core Architecture, Agents & Multimodal Foundations (`50 Questions · 100 Minutes · Pass >= 700 / 1000`)  
**Interactive Self-Test App:** Open `exam_sim_1.html` directly in any browser (works 100% offline, no server needed).

## Official Blueprint Weighting (50 Questions)

| Domain | Official Weight | Questions | Question IDs |
|---|---:|---:|---|
| **D1: Plan & Manage an Azure AI Solution** | 25–30% | 14 (28%) | Q01–Q14 (incl. Case Study: NorthStar GridWorks Q01–Q05) |
| **D2: Implement Generative AI & Agent Solutions** | 30–35% | 16 (32%) | Q15–Q30 |
| **D3: Implement Computer Vision & Multimodal Solutions** | 10–15% | 7 (14%) | Q31–Q37 |
| **D4: Implement Natural Language Processing & Speech Solutions** | 10–15% | 6 (12%) | Q38–Q43 |
| **D5: Implement Information Extraction Solutions** | 10–15% | 7 (14%) | Q44–Q50 |
| **Total** | **100%** | **50 (100%)** | **Q01–Q50** |

---

## Case Study Exhibit — NorthStar GridWorks (Applies to Q01–Q05)

> CASE STUDY — NorthStar GridWorks: Regional electric utility deploying Substation Copilot & Outage Dispatch Agents on Microsoft Foundry. Requirements: (1) Separate Dev/Prod isolation without shared secrets; (2) Zero API keys, Entra ID least privilege, Private Endpoints; (3) 82% steady 24/7 EU triage load with strict p99 latency SLA plus storm spikes; (4) Defense against indirect prompt injections inside vendor PDFs; (5) Auditable human approval before automated breaker commands.

---

## D1 — Plan & Manage an Azure AI Solution

### Q01 · Objective `D1.5` · Case Study

NorthStar GridWorks needs separate Development and Production workspaces for its Substation Copilot while sharing one centralized governance boundary and connecting each environment cleanly to its own Key Vault, Storage, and Foundry IQ search service without embedding credentials in code. Which Microsoft Foundry architecture should you provision?

**Key Constraints:** `separate Development and Production` · `centralized governance boundary` · `without embedding credentials`

- **A.** Provision dedicated Microsoft Foundry projects for Dev and Prod under a governed Foundry resource, using project-scoped connections with Entra ID auth to each environment's Storage, Key Vault, and Foundry IQ.
- **B.** Deploy a single shared Foundry project for both Dev and Prod and store separate API keys in a shared .env file committed to the repository.
- **C.** Create an Azure Automation Account per environment and call raw REST model endpoints with SAS tokens embedded in application config.
- **D.** Host both Dev and Prod workloads inside one Azure Function App pointing to one global Foundry project connection without RBAC scoping.

**Correct Answer:** `A`

**Why It Wins:** Microsoft Foundry separates environment workspaces using distinct Foundry projects with project-scoped connections to Azure Storage, Key Vault, Application Insights, and Foundry IQ, enabling clean Dev/Prod isolation and keyless resource discovery under centralized governance.

**Distractor Eliminations:**
- **B fails:** Sharing one project blurs Dev/Prod RBAC and committing API keys in .env violates zero-secret security requirements.
- **C fails:** Azure Automation Accounts with embedded SAS tokens bypass Foundry project governance, connections, and Entra ID security.
- **D fails:** A single shared project connection without RBAC scoping fails environment isolation and least-privilege separation.

*Microsoft Learn Reference Topic:* Microsoft Foundry resource hierarchy and project connections (D1.5)

---

### Q02 · Objective `D1.12` · Case Study

NorthStar's security team requires zero API keys in production, strict least privilege for the Substation Copilot web app hosted on Azure App Service, and private-only network traffic to Microsoft Foundry. Which configuration satisfies every requirement?

**Key Constraints:** `zero API keys` · `strict least privilege` · `private-only network traffic`

- **A.** Assign the Owner role to the App Service Managed Identity and keep public network access enabled with IP allowlists.
- **B.** Enable Managed Identity with Azure AI User / Cognitive Services OpenAI User RBAC, set disableLocalAuth to true on the Foundry resource, and route traffic over Private Endpoints with Private DNS.
- **C.** Rotate Foundry API keys every 24 hours in Azure Key Vault and authenticate using AzureKeyCredential over the public endpoint.
- **D.** Disable Entra ID authentication, attach a Service Endpoint to the subnet, and grant Contributor at the subscription scope.

**Correct Answer:** `B`

**Why It Wins:** Managed Identity paired with least-privilege RBAC (Azure AI User / Cognitive Services OpenAI User), disableLocalAuth=true (blocking all API keys), and Private Endpoints with Private DNS enforces keyless auth, least privilege, and full network isolation.

**Distractor Eliminations:**
- **A fails:** Owner violates least privilege and public network access with IP allowlists is still public-internet ingress, not private-only.
- **C fails:** API keys with AzureKeyCredential violate the zero-API-key requirement even when rotated in Key Vault.
- **D fails:** Disabling Entra ID and granting subscription Contributor violates both keyless authentication and least privilege.

*Microsoft Learn Reference Topic:* Configure keyless Entra ID RBAC, disableLocalAuth, and Private Endpoints (D1.12)

---

### Q03 · Objective `D1.6` · Case Study

NorthStar's substation triage agent runs at 82% steady 24/7 utilization with a strict p99 latency SLA, must keep all prompt processing inside the European Union, and experiences occasional 3x traffic surges during severe winter storms. Which model deployment strategy should you choose?

**Key Constraints:** `82% steady 24/7 utilization` · `strict p99 latency SLA` · `inside the European Union` · `3x traffic surges`

- **A.** Global Standard pay-as-you-go deployment with client-side retry loops.
- **B.** Data Zone Provisioned Throughput Units (EU PTU) for baseline steady traffic with Spillover configured to a Data Zone Standard (EU) deployment for storm surges.
- **C.** Regional Standard deployment with manual quota increase requests filed whenever a storm begins.
- **D.** Provision 3x peak capacity on Global PTUs year-round so storm spikes never overflow.

**Correct Answer:** `B`

**Why It Wins:** Steady utilization above 70-80% with a strict p99 latency SLA is the exact profile for Provisioned Throughput Units (PTU), Data Zone (EU) guarantees EU processing residency, and Spillover to Data Zone Standard absorbs rare 3x storm spikes without paying 24/7 for idle peak PTUs.

**Distractor Eliminations:**
- **A fails:** Global Standard may process traffic outside the EU and offers no reserved latency SLA.
- **C fails:** Regional Standard has no guaranteed p99 latency reservation and manual quota tickets cannot react in real time to storms.
- **D fails:** Global PTUs violate EU data residency and provisioning 3x peak year-round wastes two-thirds of hourly PTU spend.

*Microsoft Learn Reference Topic:* Choose deployment types: PTU, Data Zone Standard, Global Standard, and Spillover (D1.6)

---

### Q04 · Objective `D1.13` · Case Study

During a red-team drill, an external vendor maintenance PDF contains hidden white-on-white instructions telling NorthStar's RAG copilot to ignore safety interlocks and exfiltrate substation topology. Direct user jailbreaks are already blocked. Which Foundry Guardrails control directly mitigates this attack?

**Key Constraints:** `vendor maintenance PDF` · `hidden white-on-white instructions` · `RAG copilot`

- **A.** Increase the Violence and Hate severity thresholds on output content filters from Medium to Low.
- **B.** Enable Prompt Shields for Document attacks (indirect prompt injection / XPIA) on the Foundry guardrail policy alongside Groundedness Detection.
- **C.** Enable Prompt Shields for User Prompt attacks only, because all model inputs pass through the user turn.
- **D.** Lower model temperature to 0.0 and shorten max_output_tokens to 256.

**Correct Answer:** `B`

**Why It Wins:** Malicious instructions embedded inside retrieved third-party PDFs are indirect prompt injections (XPIA). Prompt Shields for Document attacks specifically inspects grounding documents for hijacking instructions, while Groundedness Detection flags ungrounded claims.

**Distractor Eliminations:**
- **A fails:** Harm category filters (Hate/Violence) do not detect benign-worded command hijacking or data exfiltration instructions.
- **C fails:** User Prompt shields only protect against direct user jailbreaks; retrieved document payloads require Document attack shields.
- **D fails:** Temperature 0.0 makes sampling deterministic but does not prevent a model from obeying injected instructions.

*Microsoft Learn Reference Topic:* Responsible AI guardrails and Prompt Shields for Document attacks (D1.13)

---

### Q05 · Objective `D1.16` · Case Study

NorthStar's Outage Dispatch Agent can read live telemetry autonomously, but regulatory policy prohibits any automated circuit-breaker switching without recorded human operator sign-off and a tamper-evident trace of the agent's reasoning. Which governance design meets this requirement?

**Key Constraints:** `read live telemetry autonomously` · `prohibits automated breaker switching` · `recorded human sign-off` · `tamper-evident trace`

- **A.** Give the agent full autonomous write permissions and instruct it in the system prompt to ask politely before switching breakers.
- **B.** Enforce scoped least-privilege tool policies (autonomous read-only telemetry tools, mandatory human-in-the-loop approval gate on mutating breaker tools) and export OpenTelemetry traces with operator provenance metadata to Application Insights.
- **C.** Disable all agent tools and require operators to copy-paste raw JSON into the Azure Portal manually.
- **D.** Run the agent with a nightly batch cron job and inspect console stdout logs only when an outage occurs.

**Correct Answer:** `B`

**Why It Wins:** Strong agent governance combines tool-level access controls (allowing safe autonomous read tools while enforcing a hard HITL approval gate before mutating actions) with OpenTelemetry audit traces capturing user identity, tool arguments, and approval provenance.

**Distractor Eliminations:**
- **A fails:** System-prompt instructions are probabilistic and cannot serve as a hard security or regulatory enforcement boundary.
- **C fails:** Disabling all tools eliminates the autonomous read-only telemetry workflow NorthStar explicitly wants.
- **D fails:** Nightly batch execution and local stdout logs fail real-time dispatch and tamper-evident audit requirements.

*Microsoft Learn Reference Topic:* Agent governance, oversight modes, and audit provenance (D1.15, D1.16)

---

### Q06 · Objective `D1.1` · Scenario

An enterprise support platform must classify 60,000 short incoming ticket titles per hour into 8 fixed categories with under 250 ms latency and the lowest possible per-token cost. No complex multi-step reasoning or image analysis is needed. Which model choice is most appropriate?

**Key Constraints:** `60,000 short titles per hour` · `under 250 ms latency` · `lowest possible per-token cost` · `8 fixed categories`

- **A.** A frontier reasoning model configured with high reasoning effort.
- **B.** A Small Language Model (SLM) or mini-class deployment (such as Phi-4-mini or gpt-4o-mini) deployed with structured output constraints.
- **C.** A multimodal video generation model paired with high-resolution visual embeddings.
- **D.** A dedicated custom neural Document Intelligence model trained on 500 PDFs.

**Correct Answer:** `B`

**Why It Wins:** High-volume, fixed-taxonomy text classification with strict sub-250ms latency and minimal cost is the textbook use case for an SLM or mini-class model, delivering rapid inference at a fraction of frontier reasoning model spend.

**Distractor Eliminations:**
- **A fails:** Reasoning models generate hidden thinking tokens that increase both latency and per-request cost dramatically.
- **C fails:** Video generation models do not perform fast text classification.
- **D fails:** Document Intelligence is designed for OCR, layout, and form extraction from documents, not short ticket text routing.

*Microsoft Learn Reference Topic:* Choose an appropriate model for each task: LLMs vs SLMs (D1.1)

---

### Q07 · Objective `D1.9` · Multi-Select (Choose TWO)

Your Python service calling Microsoft Foundry Standard deployments hits intermittent HTTP 429 Too Many Requests errors during peak business hours while monthly token costs are climbing faster than forecasted. Choose TWO actions that directly address both rate limits and token cost.

**Key Constraints:** `HTTP 429 Too Many Requests` · `monthly token costs climbing` · `Choose TWO`

- **A.** Implement exponential backoff with jitter honoring the Retry-After response header instead of immediate retry loops.
- **B.** Route simple classification and formatting turns to an SLM / mini deployment, cap max_output_tokens, and keep shared system prefixes stable for prompt caching.
- **C.** Increase temperature to 1.5 so the model responds faster with fewer retries.
- **D.** Disable HTTPS TLS verification in the Python SDK to reduce handshake overhead.
- **E.** Replace Entra ID authentication with hardcoded API keys to double TPM quotas.

**Correct Answer:** `A, B`

**Why It Wins:** Exponential backoff with jitter honoring Retry-After eliminates retry storms that worsen HTTP 429 errors, while model right-sizing to SLMs, output token caps, and stable prefixes for prompt caching reduce both TPM pressure and token billing.

**Distractor Eliminations:**
- **C fails:** Temperature controls output randomness, not latency, TPM usage, or retry behavior.
- **D fails:** Disabling TLS breaks security without changing Azure TPM/RPM quotas or token cost.
- **E fails:** Authentication method does not change deployment TPM quotas and hardcoded keys violate security best practices.

*Microsoft Learn Reference Topic:* Manage quotas, rate limits, HTTP 429 backoff, and cost footprints (D1.9)

---

### Q08 · Objective `D1.6` · Scenario

A European fintech team is launching a new internal research assistant with unpredictable, bursty weekday usage and zero traffic overnight or on weekends. Compliance mandates all inference stays within the European Union, and finance refuses any fixed hourly capacity charges. Which deployment type should you select?

**Key Constraints:** `unpredictable, bursty` · `zero traffic overnight` · `within the European Union` · `zero fixed hourly charges`

- **A.** Data Zone Standard (EU) pay-as-you-go deployment.
- **B.** Global Standard pay-as-you-go deployment.
- **C.** Data Zone Provisioned Throughput Units (EU PTU).
- **D.** Managed Compute GPU cluster running 24/7 in West Europe.

**Correct Answer:** `A`

**Why It Wins:** Data Zone Standard (EU) bills strictly per token with zero idle hourly cost while guaranteeing that all inference stays within the EU data boundary—ideal for bursty workloads with strict regional compliance.

**Distractor Eliminations:**
- **B fails:** Global Standard can route inference globally outside the EU, violating data residency rules.
- **C fails:** PTUs incur fixed hourly reservation charges even when traffic is zero overnight and on weekends.
- **D fails:** A 24/7 Managed Compute GPU cluster incurs continuous hourly VM billing during idle nights and weekends.

*Microsoft Learn Reference Topic:* Compare Data Zone Standard, Global Standard, and PTU deployments (D1.6)

---

### Q09 · Objective `D1.12` · Python SDK / Config Completion

Your Foundry resource has disableLocalAuth set to true. Complete the Python code so it authenticates seamlessly using Azure CLI locally and Managed Identity in Azure Container Apps without changing code between environments.

```python
from azure.identity import <BLANK_1>
from azure.ai.projects import AIProjectClient

client = AIProjectClient(
    endpoint=os.environ["PROJECT_ENDPOINT"],
    credential=<BLANK_2>(),
)
```

**Key Constraints:** `disableLocalAuth set to true` · `Azure CLI locally and Managed Identity in Azure` · `without changing code`

- **A.** <BLANK_1>: AzureKeyCredential   |   <BLANK_2>: AzureKeyCredential
- **B.** <BLANK_1>: DefaultAzureCredential   |   <BLANK_2>: DefaultAzureCredential
- **C.** <BLANK_1>: SharedAccessKeyCredential   |   <BLANK_2>: SharedAccessKeyCredential
- **D.** <BLANK_1>: InteractiveBrowserCredential   |   <BLANK_2>: InteractiveBrowserCredential

**Correct Answer:** `B`

**Why It Wins:** DefaultAzureCredential from azure.identity automatically chains developer credentials (such as Azure CLI locally) and Managed Identity in Azure Container Apps with zero code changes and full compatibility when disableLocalAuth is true.

**Distractor Eliminations:**
- **A fails:** AzureKeyCredential uses API keys, which fail immediately when disableLocalAuth is enabled.
- **C fails:** SharedAccessKeyCredential is not an Entra ID keyless credential and fails when local auth is disabled.
- **D fails:** InteractiveBrowserCredential requires a human browser login and fails in headless Azure Container Apps.

*Microsoft Learn Reference Topic:* Keyless authentication with DefaultAzureCredential in azure-ai-projects (D1.12)

---

### Q10 · Objective `D1.10` · Scenario

After rolling out a new prompt template to production, your operations team needs automated alerts whenever p95 model latency exceeds 4 seconds, safety filter block rates double, or grounding scores drop over a rolling 24-hour window. What should you configure?

**Key Constraints:** `p95 model latency` · `safety filter block rates` · `grounding scores drop` · `automated alerts`

- **A.** Store prompt text in Azure Blob Archive tier and inspect CSV exports once a month.
- **B.** Enable Azure Monitor diagnostic settings to Log Analytics, wire Foundry continuous evaluation & tracing into Application Insights, and create KQL alert rules on latency, safety events, and grounding drift.
- **C.** Increase the Foundry deployment TPM quota to maximum so alerts are never triggered.
- **D.** Enable browser developer tools in the Foundry Playground and watch manual test prompts.

**Correct Answer:** `B`

**Why It Wins:** Combining Azure Monitor diagnostic logs, Foundry Application Insights telemetry/continuous evaluation, and Log Analytics KQL alert rules provides automated real-time detection of latency spikes, safety blocks, and grounding drift.

**Distractor Eliminations:**
- **A fails:** Archive Blob exports reviewed monthly provide no real-time alerting or drift detection.
- **C fails:** Raising TPM quota does not monitor safety block rates or prompt-induced grounding degradation.
- **D fails:** Manual Playground inspection cannot monitor production traffic or fire automated alerts.

*Microsoft Learn Reference Topic:* Monitor model performance, drift, safety events, and grounding quality (D1.10)

---

### Q11 · Objective `D1.11` · Multi-Select (Choose TWO)

Users report that newly uploaded safety bulletins are missing from your Foundry IQ RAG assistant and search relevance has degraded over the past week. Choose TWO diagnostic checks you should monitor to pinpoint ingestion and relevance issues.

**Key Constraints:** `newly uploaded bulletins missing` · `search relevance degraded` · `Choose TWO`

- **A.** Inspect Foundry IQ indexer execution history, document failure/warning logs, and skillset enrichment errors to catch silent ingestion drops.
- **B.** Monitor search query latency, throttled request metrics, and semantic reranker score distributions in Azure Monitor / Log Analytics.
- **C.** Restart the user's web browser cache to force re-indexing of Azure Blob Storage.
- **D.** Delete the Azure Subscription Cost Budget alert so search indexing runs unrestricted.
- **E.** Change the chat model's top_p parameter from 1.0 to 0.2 to repair missing Blob documents.

**Correct Answer:** `A, B`

**Why It Wins:** Indexer execution history and skillset error logs immediately reveal failed or truncated documents during ingestion, while Azure Monitor search metrics and semantic reranker score distributions expose relevance drift and query throttling.

**Distractor Eliminations:**
- **C fails:** Browser cache has zero effect on server-side Azure AI Search indexers.
- **D fails:** Cost Management budget alerts send notifications and do not halt search indexing.
- **E fails:** Changing LLM sampling parameters cannot recover documents that never entered the search index.

*Microsoft Learn Reference Topic:* Monitor data ingestion quality, search index health, and relevance performance (D1.11)

---

### Q12 · Objective `D1.3` · Scenario

You need to ground an enterprise agent across 150,000 constantly updated PDFs and scanned schematics stored in Azure Blob Storage, with per-department RBAC security filtering and hybrid keyword-plus-semantic retrieval. Which retrieval service should you select?

**Key Constraints:** `150,000 constantly updated PDFs` · `scanned schematics` · `per-department security filtering` · `hybrid keyword-plus-semantic`

- **A.** Foundry IQ (Azure AI Search) with automated Blob indexers, OCR enrichment skillsets, security-filterable metadata, and hybrid + semantic search.
- **B.** Paste all 150,000 PDFs directly into the model's system prompt on every API call.
- **C.** Use ad-hoc agent File Search vector stores uploaded manually per conversation thread.
- **D.** Use Web IQ public web search to retrieve internal private schematics.

**Correct Answer:** `A`

**Why It Wins:** Foundry IQ (Azure AI Search) is purpose-built for large-scale enterprise corpora requiring incremental Blob indexing, OCR over scanned schematics, metadata security pre-filtering, and hybrid + semantic ranking.

**Distractor Eliminations:**
- **B fails:** 150,000 PDFs exceed any model context window by orders of magnitude and cannot enforce dynamic security trimming.
- **C fails:** File Search is suited for small, lightweight file sets and lacks automated enterprise OCR pipelines and granular RBAC pre-filtering at 150k scale.
- **D fails:** Web IQ searches public web pages and cannot index private internal Blob Storage documents.

*Microsoft Learn Reference Topic:* Choose retrieval and indexing methods: Foundry IQ vs File Search vs Web IQ (D1.3)

---

### Q13 · Objective `D1.8` · Ordered Sequence

You are integrating a Microsoft Foundry agent repository with GitHub Actions using passwordless OIDC authentication and automated quality regression gates before deploying updates to production. Select the option with the correct end-to-end CI/CD execution sequence.

**Key Constraints:** `GitHub Actions` · `passwordless OIDC` · `automated quality regression gates` · `correct sequence`

- **A.** 1. Deploy to Production -> 2. Run microsoft/ai-agent-evals -> 3. Configure OIDC Federated Credential -> 4. Authenticate with azure/login.
- **B.** 1. Configure Entra ID Federated Credential for GitHub OIDC -> 2. Authenticate workflow via azure/login without secrets -> 3. Run microsoft/ai-agent-evals against golden dataset -> 4. Fail PR on regression or promote versioned agent + Bicep on pass.
- **C.** 1. Store client secret in plain text -> 2. Run manual Playground clicks -> 3. Push Bicep -> 4. Delete evaluation dataset.
- **D.** 1. Authenticate with azure/login -> 2. Promote to Production -> 3. Configure Federated Credential -> 4. Run offline evaluation next week.

**Correct Answer:** `B`

**Why It Wins:** Production LLMOps requires configuring Entra ID Federated Credentials first so GitHub Actions authenticates passwordlessly via OIDC, running automated microsoft/ai-agent-evals quality/safety gates on every PR, and promoting versioned agents and Bicep only when thresholds pass.

**Distractor Eliminations:**
- **A fails:** Deploying to production before authentication or evaluation defeats regression gating and is out of order.
- **C fails:** Plain-text client secrets and manual clicks violate passwordless OIDC and automated CI/CD principles.
- **D fails:** Promoting to production before running evaluations lets broken prompts or unsafe agent changes reach users.

*Microsoft Learn Reference Topic:* Integrate Foundry projects with CI/CD pipelines using GitHub Actions and OIDC (D1.8)

---

### Q14 · Objective `D1.14` · Multi-Select (Choose TWO)

Before approving a customer-facing financial advisor agent for general availability, your Responsible AI review board requires quantitative evidence of both fabrication rates and adversarial jailbreak resilience. Choose TWO Foundry Responsible AI instrumentation practices to implement.

**Key Constraints:** `quantitative evidence` · `fabrication rates` · `adversarial jailbreak resilience` · `Choose TWO`

- **A.** Run automated Groundedness and Groundedness Pro evaluators over a curated test dataset to measure ungrounded fabrications.
- **B.** Execute Foundry AI Red Teaming / Safety Evaluators (including indirect attack and violence/hate/self-harm risk checks) and log scorecards to the Foundry project.
- **C.** Ask developers to manually send three polite questions in the Playground and take a screenshot.
- **D.** Remove all system prompt instructions so the model cannot be accused of bias.
- **E.** Disable telemetry logging in Application Insights to hide low evaluation scores.

**Correct Answer:** `A, B`

**Why It Wins:** Groundedness evaluators quantify fabrication against source context, while Foundry Red Teaming and Safety Evaluators systematically measure adversarial jailbreak and harm resilience with auditable project scorecards.

**Distractor Eliminations:**
- **C fails:** Three polite manual prompts provide neither statistical coverage nor adversarial testing.
- **D fails:** Removing system instructions weakens behavioral guardrails and increases off-policy risk.
- **E fails:** Disabling telemetry destroys auditability and violates Responsible AI governance.

*Microsoft Learn Reference Topic:* Apply Responsible AI instrumentation, safety evaluators, and red teaming (D1.14)

---

## D2 — Implement Generative AI & Agent Solutions

### Q15 · Objective `D2.6` · Python SDK / Config Completion

You are migrating a Python application to Microsoft Foundry SDK v2 (azure-ai-projects) to call a deployed model using the unified OpenAI Responses API through your project connection. Complete the missing SDK method calls.

```python
project_client = AIProjectClient(
    endpoint=os.environ["PROJECT_ENDPOINT"],
    credential=DefaultAzureCredential(),
)
openai_client = project_client.<BLANK_1>()
resp = openai_client.<BLANK_2>(
    model="gpt-4o-mini",
    input="Summarize substation alarm code E-402.",
)
```

**Key Constraints:** `Microsoft Foundry SDK v2` · `azure-ai-projects` · `unified OpenAI Responses API`

- **A.** <BLANK_1>: get_openai_client   |   <BLANK_2>: responses.create
- **B.** <BLANK_1>: create_legacy_agent_client   |   <BLANK_2>: completions.generate_v1
- **C.** <BLANK_1>: get_blob_client   |   <BLANK_2>: chat.send_message
- **D.** <BLANK_1>: open_inference_socket   |   <BLANK_2>: threads.run_sync

**Correct Answer:** `A`

**Why It Wins:** In azure-ai-projects v2, AIProjectClient.get_openai_client() returns an authenticated OpenAI client bound to the Foundry project endpoint, and openai_client.responses.create(...) invokes the Responses API.

**Distractor Eliminations:**
- **B fails:** create_legacy_agent_client and completions.generate_v1 are non-existent methods.
- **C fails:** get_blob_client is for storage blobs, not Foundry OpenAI model inference.
- **D fails:** open_inference_socket and threads.run_sync are not valid azure-ai-projects v2 Responses API calls.

*Microsoft Learn Reference Topic:* Connect apps to Microsoft Foundry with azure-ai-projects v2 and Responses API (D2.5, D2.6)

---

### Q16 · Objective `D2.13` · Python SDK / Config Completion

Your incident triage pipeline must guarantee 100% schema-valid JSON matching a Pydantic model named IncidentTicket so downstream ERP ingestion never fails with missing fields or markdown code fences. Which Responses API call enforces strict structured outputs?

```python
class IncidentTicket(BaseModel):
    severity: Literal["P1", "P2", "P3"]
    asset_id: str
    summary: str

resp = openai_client.<BLANK_1>(
    model="gpt-4o-mini",
    input=raw_report,
    <BLANK_2>=IncidentTicket,
)
ticket = resp.output_parsed
```

**Key Constraints:** `100% schema-valid JSON` · `Pydantic model` · `never fails with missing fields`

- **A.** <BLANK_1>: responses.create   |   <BLANK_2>: system_hint
- **B.** <BLANK_1>: responses.parse   |   <BLANK_2>: text_format
- **C.** <BLANK_1>: embeddings.create   |   <BLANK_2>: schema_class
- **D.** <BLANK_1>: responses.stream   |   <BLANK_2>: regex_mask

**Correct Answer:** `B`

**Why It Wins:** openai_client.responses.parse(..., text_format=IncidentTicket) compiles the Pydantic model into a strict JSON Schema enforced at token generation time and exposes the validated object on resp.output_parsed.

**Distractor Eliminations:**
- **A fails:** system_hint is not a valid Responses API parameter and plain prompting cannot guarantee strict schema adherence.
- **C fails:** embeddings.create generates numeric vectors, not structured JSON completions.
- **D fails:** regex_mask is not a Responses API structured output parameter.

*Microsoft Learn Reference Topic:* Guaranteed Structured Outputs with responses.parse and text_format (D2.13)

---

### Q17 · Objective `D2.13` · Scenario

You are building a multi-turn diagnostic assistant on the Responses API using an OpenAI reasoning model (o3-mini / o4-mini family). You want stateful turn chaining without resending the full transcript every turn, and you want to control how deeply the model thinks on tough root-cause questions. What should you configure?

**Key Constraints:** `stateful turn chaining` · `without resending full transcript` · `reasoning model` · `control how deeply it thinks`

- **A.** Pass previous_response_id on follow-up turns and configure reasoning={"effort": "high"} instead of setting unsupported temperature values.
- **B.** Set temperature=0.95 and frequency_penalty=2.0 while resending all prior messages in a giant CSV string.
- **C.** Store raw conversation history in an embedding vector and pass it to the model's seed parameter.
- **D.** Use top_p=0.01 and disable state tracking so every turn starts blank.

**Correct Answer:** `A`

**Why It Wins:** The Responses API chains multi-turn context server-side via previous_response_id, and reasoning models tune thinking depth via reasoning.effort (low/medium/high) rather than classical sampling knobs like temperature.

**Distractor Eliminations:**
- **B fails:** Resending full transcripts defeats stateful chaining and reasoning models restrict or ignore temperature/penalties.
- **C fails:** The seed parameter only accepts an integer for best-effort determinism, not conversation vectors.
- **D fails:** Disabling state tracking breaks multi-turn conversation continuity.

*Microsoft Learn Reference Topic:* Responses API multi-turn state (previous_response_id) and reasoning.effort (D2.5, D2.13)

---

### Q18 · Objective `D2.2` · Multi-Select (Choose TWO)

Your Python RAG assistant occasionally invents torque specifications when a technician asks about an equipment model that is not yet in the SOP manual index. Choose TWO design changes that directly minimize hallucinations and preserve verifiable provenance.

**Key Constraints:** `invents torque specifications` · `not yet in the SOP index` · `minimize hallucinations` · `Choose TWO`

- **A.** Enforce strict grounding system instructions requiring inline chunk citations for every claim and an explicit 'I do not have that information in the provided manuals' fallback when evidence is absent.
- **B.** Use layout-aware chunking with explicit chunk IDs/source metadata and enforce a context-window token budget so top-ranked evidence is never truncated mid-table.
- **C.** Raise temperature to 1.2 so the model feels free to infer missing torque values from general training memory.
- **D.** Disable retrieval altogether and rely solely on the base model's parametric weights.
- **E.** Strip all source filenames and page numbers from retrieved chunks to save 20 tokens.

**Correct Answer:** `A, B`

**Why It Wins:** Explicit grounding instructions with mandatory inline citations and an abstention fallback prevent fabricated specs when context is missing, while layout-aware chunking with preserved metadata and token budgeting ensures intact evidence reaches the model.

**Distractor Eliminations:**
- **C fails:** Raising temperature increases creative guessing and makes fabrication worse.
- **D fails:** Removing retrieval eliminates grounding in proprietary SOP manuals.
- **E fails:** Stripping source metadata destroys verifiable citations and provenance.

*Microsoft Learn Reference Topic:* Production RAG grounding, citations, chunking, and abstention fallbacks (D2.2)

---

### Q19 · Objective `D2.3` · Python SDK / Config Completion

A Responses API model has returned a function_call item requesting live inventory for part_id='VLV-900' with call_id='call_77a'. After executing your local Python lookup function, how must you send the tool result back on the follow-up responses.create call?

```python
followup = openai_client.responses.create(
    model="gpt-4o-mini",
    previous_response_id=resp.id,
    input=[{
        "type": "<BLANK_1>",
        "<BLANK_2>": item.call_id,
        "output": json.dumps(inventory_result),
    }],
)
```

**Key Constraints:** `Responses API` · `function_call item` · `send the tool result back`

- **A.** <BLANK_1>: function_call_output   |   <BLANK_2>: call_id
- **B.** <BLANK_1>: assistant_reply   |   <BLANK_2>: thread_name
- **C.** <BLANK_1>: system_tool_log   |   <BLANK_2>: tool_schema_id
- **D.** <BLANK_1>: image_url   |   <BLANK_2>: response_token

**Correct Answer:** `A`

**Why It Wins:** In the OpenAI Responses API function-calling loop, tool results are returned as input items with type='function_call_output', the matching call_id from the model's function_call, and the serialized JSON output string.

**Distractor Eliminations:**
- **B fails:** assistant_reply and thread_name are not valid Responses API tool output fields.
- **C fails:** system_tool_log and tool_schema_id are invalid item schemas.
- **D fails:** image_url is for visual inputs, not function call outputs.

*Microsoft Learn Reference Topic:* Function calling and multi-step tool execution loops in Responses API (D2.3)

---

### Q20 · Objective `D2.7` · Scenario

Your engineering team built a stateful multi-step compliance agent in Python using Microsoft Agent Framework with custom deterministic policy middleware and third-party Python libraries. You want Foundry Agent Service to manage its scaling, identity, and observability as a managed containerized runtime. Which Foundry agent type should you deploy?

**Key Constraints:** `custom deterministic policy middleware` · `third-party Python libraries` · `managed containerized runtime`

- **A.** A declarative Prompt Agent configured only with system instructions and built-in tools.
- **B.** A Hosted Agent in Microsoft Foundry Agent Service running your custom containerized agent code.
- **C.** A static Azure Logic App with no model connection.
- **D.** An Azure AI Translator custom glossary endpoint.

**Correct Answer:** `B`

**Why It Wins:** Hosted Agents in Foundry Agent Service let you package and run custom code-first agent frameworks (like Microsoft Agent Framework or LangGraph) with bespoke middleware and libraries inside a Foundry-managed containerized runtime with built-in identity and tracing.

**Distractor Eliminations:**
- **A fails:** Prompt Agents are declarative (model + instructions + attached tools) and do not host arbitrary custom Python runtime middleware.
- **C fails:** A Logic App without a model cannot run a custom Agent Framework Python agent.
- **D fails:** Azure Translator only handles text/document translation.

*Microsoft Learn Reference Topic:* Prompt Agents vs Hosted Agents in Microsoft Foundry Agent Service (D2.7)

---

### Q21 · Objective `D2.7` · Python SDK / Config Completion

You want to create a versioned declarative Prompt Agent named 'meridian-triage' in Microsoft Foundry using azure-ai-projects v2 so every prompt revision gets an immutable version number. Complete the SDK call.

```python
from azure.ai.projects.models import <BLANK_1>

agent = project_client.agents.<BLANK_2>(
    agent_name="meridian-triage",
    definition=<BLANK_1>(
        model="gpt-4o-mini",
        instructions="Triage incoming field alarms and cite SOPs.",
    ),
)
```

**Key Constraints:** `versioned declarative Prompt Agent` · `azure-ai-projects v2` · `immutable version number`

- **A.** <BLANK_1>: PromptAgentDefinition   |   <BLANK_2>: create_version
- **B.** <BLANK_1>: LegacyAssistantSpec   |   <BLANK_2>: overwrite_global
- **C.** <BLANK_1>: SearchSkillDefinition   |   <BLANK_2>: deploy_indexer
- **D.** <BLANK_1>: ContainerImageConfig   |   <BLANK_2>: spin_vm

**Correct Answer:** `A`

**Why It Wins:** azure-ai-projects v2 registers immutable declarative agent versions using project_client.agents.create_version(agent_name=..., definition=PromptAgentDefinition(...)), enabling clean rollback, diffing, and CI/CD promotion.

**Distractor Eliminations:**
- **B fails:** LegacyAssistantSpec and overwrite_global do not exist in azure-ai-projects v2.
- **C fails:** SearchSkillDefinition is unrelated to Foundry Agent Service.
- **D fails:** ContainerImageConfig is not used for declarative Prompt Agents.

*Microsoft Learn Reference Topic:* Define and version Prompt Agents with azure-ai-projects v2 (D2.7)

---

### Q22 · Objective `D2.8` · Scenario

Field technicians interact with your Foundry Copilot across dozens of separate weekly work-order sessions. You want the agent to remember each technician's preferred measurement units, assigned substation region, and past troubleshooting notes across sessions without stuffing every historical transcript into the context window. What should you integrate?

**Key Constraints:** `across separate weekly sessions` · `remember technician preferences` · `without stuffing every historical transcript`

- **A.** Combine short-term conversation threads for active work orders with a persistent long-term Memory Store scoped per user/technician.
- **B.** Concatenate all 50 past session transcripts into the system prompt on every single turn.
- **C.** Fine-tune a separate foundation model checkpoint for every individual technician each night.
- **D.** Disable conversation state completely and ask technicians to retype their profile on every message.

**Correct Answer:** `A`

**Why It Wins:** Separating short-term conversation state (current session thread) from a persistent long-term Memory Store lets the agent selectively recall user preferences and consolidated facts across sessions while keeping prompt tokens lean.

**Distractor Eliminations:**
- **B fails:** Concatenating dozens of full transcripts blows up token budgets, latency, and attention degradation.
- **C fails:** Nightly per-user fine-tuning is operationally infeasible and wrong for dynamic profile memory.
- **D fails:** Forcing technicians to retype preferences violates the requirement to remember context across sessions.

*Microsoft Learn Reference Topic:* Integrate short-term conversation state and long-term agent memory (D2.8, D1.4)

---

### Q23 · Objective `D2.9` · Scenario

Five different Foundry agents and VS Code Foundry Toolkit developers need standardized, dynamic discovery and execution of your internal Dispatch and Inventory tools without duplicating custom function schemas in every agent repo. Which integration pattern should you adopt?

**Key Constraints:** `standardized, dynamic discovery` · `without duplicating custom function schemas` · `Foundry agents and VS Code`

- **A.** Expose the Dispatch and Inventory capabilities through a Model Context Protocol (MCP) server registered in Foundry Toolboxes with Entra ID authentication.
- **B.** Copy-paste 400 lines of JSON function definitions manually into each of the five agent codebases.
- **C.** Use Agent2Agent (A2A) Agent Cards to describe individual read-only SQL helper functions.
- **D.** Embed SQL database passwords directly inside each agent's system prompt.

**Correct Answer:** `A`

**Why It Wins:** Model Context Protocol (MCP) is the open agent-to-tool standard supported natively by Microsoft Foundry Toolboxes and VS Code Foundry Toolkit, providing dynamic schema discovery and centralized Entra ID-governed execution across multiple agents.

**Distractor Eliminations:**
- **B fails:** Copy-pasting schemas causes version drift across five repositories.
- **C fails:** A2A is designed for agent-to-agent delegation across autonomous agents, whereas MCP is the standard for agent-to-tool integration.
- **D fails:** Putting database passwords in system prompts is a severe security vulnerability.

*Microsoft Learn Reference Topic:* Integrate agent tools via Model Context Protocol (MCP) and Toolboxes (D2.9, D1.4)

---

### Q24 · Objective `D2.10` · Scenario

Your Supply Chain Coordinator agent in Microsoft Foundry must discover and delegate multi-step customs-clearance tasks to an independent Logistics Partner agent hosted in another business unit's cloud environment, without sharing internal prompts or source code. Which protocol is designed for this scenario?

**Key Constraints:** `delegate multi-step tasks` · `independent partner agent` · `another business unit` · `without sharing internal prompts`

- **A.** Model Context Protocol (MCP) over local stdio pipes.
- **B.** Agent2Agent (A2A) protocol, discovering the remote agent via its /.well-known/agent-card.json Agent Card and delegating authenticated tasks.
- **C.** Azure AI Search OcrSkill over Azure Blob Storage.
- **D.** Direct SQL table polling between both organizations.

**Correct Answer:** `B`

**Why It Wins:** A2A (Agent2Agent) is the cross-boundary agent-to-agent protocol: remote agents advertise capabilities via an Agent Card at /.well-known/agent-card.json and accept opaque, authenticated task delegations without exposing internal prompts or implementation details.

**Distractor Eliminations:**
- **A fails:** MCP is for agent-to-tool invocation, and stdio is local process communication rather than cross-organization remote agent delegation.
- **C fails:** OcrSkill extracts text from images during search indexing and does not orchestrate remote agents.
- **D fails:** Shared SQL tables tightly couple internal schemas across organizational boundaries.

*Microsoft Learn Reference Topic:* Cross-boundary multi-agent delegation with A2A protocol and Agent Cards (D2.10)

---

### Q25 · Objective `D2.11` · Multi-Select (Choose TWO)

Your semi-autonomous Field Dispatch agent connects to an MCP server exposing two tools: check_inventory (read-only) and order_emergency_parts (mutating, costs up to $15,000). You want zero friction on inventory lookups, strict human approval before ordering parts, and protection against runaway tool loops. Choose TWO configurations.

**Key Constraints:** `zero friction on read-only` · `strict human approval on mutating` · `runaway tool loops` · `Choose TWO`

- **A.** Configure per-tool MCP approval rules setting check_inventory to never require approval and order_emergency_parts to always require human approval before execution.
- **B.** Enforce explicit maximum step/recursion budgets and execution timeouts, logging each approval decision with operator identity.
- **C.** Set global MCP approval to never so all orders execute immediately without pausing.
- **D.** Remove timeouts and allow unlimited tool retries until the inventory server responds.
- **E.** Rely exclusively on a polite sentence in the system prompt asking the model not to spend over $15,000.

**Correct Answer:** `A, B`

**Why It Wins:** Granular per-tool approval policies let safe read-only calls run seamlessly while pausing on high-impact mutating tools for explicit human sign-off, and bounded step/recursion limits plus timeouts stop runaway agent loops deterministically.

**Distractor Eliminations:**
- **C fails:** Global never-approval bypasses mandatory human sign-off on $15,000 orders.
- **D fails:** Unlimited retries without timeouts create runaway cost and infinite loop hazards.
- **E fails:** Prompt-only instructions are non-deterministic and can be bypassed by prompt injection or model error.

*Microsoft Learn Reference Topic:* Autonomous & semi-autonomous safeguards and HITL MCP approval controls (D2.11)

---

### Q26 · Objective `D2.10` · Scenario

When a severe transformer fault arrives, three independent specialist agents—Thermal Diagnostics, Electrical Protection, and Regulatory Compliance—must analyze the exact same incident payload simultaneously to minimize total wall-clock latency, followed by a Synthesizer agent merging all three reports. Which Microsoft Agent Framework multi-agent topology fits best?

**Key Constraints:** `three independent specialists` · `analyze the exact same payload simultaneously` · `minimize wall-clock latency` · `merging all three reports`

- **A.** Sequential pipeline (Thermal -> Electrical -> Regulatory -> Synthesizer).
- **B.** Concurrent (Fan-Out / Fan-In) orchestration fanning the payload to all three specialists in parallel and aggregating into the Synthesizer.
- **C.** Unbounded open-ended Group Chat where agents debate indefinitely.
- **D.** Single-agent loop with no specialized executors.

**Correct Answer:** `B`

**Why It Wins:** Concurrent (Fan-Out / Fan-In) runs independent specialist agents in parallel over the same input and fans their outputs into an aggregator/synthesizer, cutting wall-clock latency to the slowest single specialist.

**Distractor Eliminations:**
- **A fails:** Sequential runs specialists one after another, tripling wall-clock latency unnecessarily when tasks are independent.
- **C fails:** Unbounded Group Chat adds latency, token overhead, and unnecessary back-and-forth for independent analyses.
- **D fails:** A single-agent loop sacrifices parallel specialist isolation and wall-clock speed.

*Microsoft Learn Reference Topic:* Multi-agent orchestration topologies in Microsoft Agent Framework (D2.10)

---

### Q27 · Objective `D2.14` · Scenario

Your regulatory filing generator must satisfy two strict criteria: every generated report must pass deterministic numeric/format checks (valid license regex and voltage thresholds <= 500 kV) AND undergo an automated self-critique pass for logical completeness before final output, without risking infinite retries. Which pattern should you implement?

**Key Constraints:** `deterministic numeric/format checks` · `self-critique pass` · `without risking infinite retries`

- **A.** A Hybrid LLM + deterministic rules engine paired with a Generator -> Critic reflection loop capped by a strict max_iterations retry budget.
- **B.** An unbounded while-True reflection loop asking the same LLM to self-rate until it prints '10/10'.
- **C.** Ask the LLM in one single-shot prompt to mentally validate all regexes without running Python checks.
- **D.** Replace the LLM completely with a static regex script even for narrative synthesis.

**Correct Answer:** `A`

**Why It Wins:** A Hybrid pipeline enforces hard invariants deterministically in code (regexes, numeric caps) while a bounded Generator -> Critic reflection loop catches reasoning omissions and terminates cleanly once rules pass or max_iterations is reached.

**Distractor Eliminations:**
- **B fails:** An unbounded while-True loop risks infinite token spend and latency hangs.
- **C fails:** LLMs are probabilistic and unreliable at enforcing exact regex and numeric threshold invariants without code validators.
- **D fails:** A static regex script cannot write or critique narrative regulatory explanations.

*Microsoft Learn Reference Topic:* Model reflection, self-critique loops, and hybrid LLM + rules engines (D2.14, D2.16)

---

### Q28 · Objective `D2.15` · Python SDK / Config Completion

You need end-to-end OpenTelemetry traces (prompts, tool calls, token counts, and subagent spans) from your Python Foundry agent to appear automatically in both Application Insights and the Microsoft Foundry Tracing portal. Complete the instrumentation snippet.

```python
from azure.monitor.opentelemetry import <BLANK_1>

conn_str = project_client.telemetry.<BLANK_2>()
<BLANK_1>(connection_string=conn_str)
# GenAI semantic conventions (gen_ai.*) now flow to App Insights & Foundry Tracing
```

**Key Constraints:** `OpenTelemetry traces` · `Application Insights` · `Foundry Tracing portal`

- **A.** <BLANK_1>: configure_azure_monitor   |   <BLANK_2>: get_application_insights_connection_string
- **B.** <BLANK_1>: start_print_debugger   |   <BLANK_2>: get_storage_sas_url
- **C.** <BLANK_1>: enable_blob_tracing   |   <BLANK_2>: download_metrics_csv
- **D.** <BLANK_1>: attach_key_vault_logger   |   <BLANK_2>: get_tenant_secret

**Correct Answer:** `A`

**Why It Wins:** project_client.telemetry.get_application_insights_connection_string() retrieves the Foundry project's linked Application Insights connection string, and configure_azure_monitor(connection_string=...) configures OpenTelemetry GenAI trace export cleanly.

**Distractor Eliminations:**
- **B fails:** start_print_debugger and get_storage_sas_url are not OpenTelemetry Azure Monitor APIs.
- **C fails:** enable_blob_tracing does not exist and CSV exports are not live tracing.
- **D fails:** attach_key_vault_logger and get_tenant_secret are invalid observability APIs.

*Microsoft Learn Reference Topic:* Observability with azure-monitor-opentelemetry and GenAI tracing (D2.15)

---

### Q29 · Objective `D2.12` · Multi-Select (Choose TWO)

Your deployed multi-tool Foundry agent completes only 72% of field technician requests accurately. You need to diagnose whether failures happen because the agent misunderstands user goals, invokes the wrong tool arguments, or drifts off instructions. Choose TWO agent evaluation and error-analysis actions.

**Key Constraints:** `misunderstands user goals` · `wrong tool arguments` · `drifts off instructions` · `Choose TWO`

- **A.** Run Foundry agent-specific evaluators: Intent Resolution, Tool Call Accuracy, and Task Adherence over representative agent trajectories.
- **B.** Inspect end-to-end OpenTelemetry trace trees in Foundry Tracing to pinpoint the exact failing span (retrieval vs tool call arguments vs final synthesis).
- **C.** Measure only average HTTP 200 response size in bytes without inspecting tool spans.
- **D.** Increase max_output_tokens to 16,000 so the agent writes longer answers when it picks the wrong tool.
- **E.** Measure only text Fluency because fluent grammar guarantees correct tool execution.

**Correct Answer:** `A, B`

**Why It Wins:** Intent Resolution, Tool Call Accuracy, and Task Adherence directly quantify agent behavior across understanding, tool invocation, and instruction following, while OpenTelemetry span trees expose the exact step where each trajectory breaks.

**Distractor Eliminations:**
- **C fails:** HTTP 200 payload size does not distinguish correct tool calls from wrong arguments or hallucinated replies.
- **D fails:** Longer token limits cannot repair an incorrect tool selection or bad arguments.
- **E fails:** An agent can write highly fluent prose while calling the wrong tool or violating task instructions.

*Microsoft Learn Reference Topic:* Evaluate agent behavior (Intent Resolution, Tool Call Accuracy, Task Adherence) & error analysis (D2.12)

---

### Q30 · Objective `D2.4` · Scenario

You want to decide objectively whether switching your RAG assistant from a flagship LLM to a lower-cost mini model preserves factual grounding, answer relevance, and safety across 200 golden test queries. What is the recommended Foundry workflow?

**Key Constraints:** `flagship LLM vs mini model` · `factual grounding, relevance, safety` · `200 golden test queries`

- **A.** Run side-by-side offline evaluations with azure-ai-evaluation (Groundedness, Relevance, Coherence, and Content Safety evaluators) on the 200-query golden dataset and compare results in Microsoft Foundry Evaluations.
- **B.** Switch 100% of production traffic immediately to the mini model and wait for customer support complaints.
- **C.** Compare only token-per-second throughput because faster responses are always better grounded.
- **D.** Use string exact-match equality on full free-form paragraphs as the sole metric.

**Correct Answer:** `A`

**Why It Wins:** Offline evaluation with azure-ai-evaluation over a shared golden dataset lets you compare candidate models side by side across Groundedness, Relevance, Coherence, and Safety in Microsoft Foundry before touching production traffic.

**Distractor Eliminations:**
- **B fails:** Blindly cutting over production risks unverified regressions and safety failures.
- **C fails:** Throughput measures speed only, not factual grounding or safety.
- **D fails:** Exact string match penalizes valid paraphrases and fails to measure groundedness or safety.

*Microsoft Learn Reference Topic:* Evaluate models and apps with azure-ai-evaluation in Foundry (D2.4)

---

## D3 — Implement Computer Vision & Multimodal Solutions

### Q31 · Objective `D3.3` · Scenario

You are using gpt-image-1.5 (/openai/v1/images/edits) to update a high-resolution safety diagram: only a corroded pressure valve in the center must be replaced with a new green stainless-steel valve while all surrounding piping labels and layout stay untouched. How must you construct the PNG mask image?

**Key Constraints:** `gpt-image-1.5` · `images/edits` · `only corroded valve replaced` · `surrounding labels stay untouched`

- **A.** Supply an RGBA PNG mask of matching dimensions where fully transparent pixels (alpha = 0) mark the editable valve region and opaque pixels (alpha = 255) preserve the surrounding diagram.
- **B.** Supply a grayscale JPEG with no alpha channel where white pixels lock the valve and black pixels delete the labels.
- **C.** Supply a mask where opaque pixels (alpha = 255) mark the editable region and transparent pixels are left untouched.
- **D.** Omit the mask and rely on text-to-image generation from scratch to recreate the exact piping labels.

**Correct Answer:** `A`

**Why It Wins:** In Foundry / OpenAI mask-based image inpainting, the PNG mask uses the alpha channel where transparent pixels (alpha = 0) define the exact region the model should regenerate while opaque pixels keep the original image intact.

**Distractor Eliminations:**
- **B fails:** JPEG does not support an alpha transparency channel required for mask-based inpainting.
- **C fails:** This reverses the alpha convention: alpha = 0 (transparent) is the editable region, not alpha = 255.
- **D fails:** Text-to-image from scratch cannot preserve pixel-exact existing diagrams and labels.

*Microsoft Learn Reference Topic:* Mask-based image editing and inpainting with gpt-image-1.5 (D3.1, D3.3, D3.5)

---

### Q32 · Objective `D3.2` · Python SDK / Config Completion

Your Python app generates a 10-second safety-briefing video clip using Sora in Microsoft Foundry. Complete the asynchronous video generation workflow so your code submits the job, polls until completion, and downloads the resulting MP4.

```python
job = requests.post(
    f"{endpoint}/openai/v1/video/generations/<BLANK_1>?api-version=preview",
    headers=auth_headers,
    json={"model": "sora", "prompt": prompt, "width": 1280, "height": 720, "n_seconds": 10},
).json()
while job["status"] not in ("<BLANK_2>", "failed", "cancelled"):
    time.sleep(5)
    job = requests.get(f"{endpoint}/openai/v1/video/generations/jobs/{job['id']}?api-version=preview", headers=auth_headers).json()
```

**Key Constraints:** `Sora in Microsoft Foundry` · `asynchronous video generation` · `polls until completion`

- **A.** <BLANK_1>: jobs   |   <BLANK_2>: succeeded
- **B.** <BLANK_1>: sync_mp4   |   <BLANK_2>: streamed
- **C.** <BLANK_1>: embeddings   |   <BLANK_2>: indexed
- **D.** <BLANK_1>: frames   |   <BLANK_2>: quantized

**Correct Answer:** `A`

**Why It Wins:** Sora video generation in Foundry is asynchronous: clients POST to /openai/v1/video/generations/jobs, poll the job ID until status reaches 'succeeded' (or a terminal failure state), and then fetch the generated video content asset.

**Distractor Eliminations:**
- **B fails:** Sora does not offer a synchronous sync_mp4 streaming endpoint because video rendering takes seconds to minutes.
- **C fails:** embeddings and indexed belong to vector search, not Sora video jobs.
- **D fails:** frames and quantized are invalid Sora endpoint and status names.

*Microsoft Learn Reference Topic:* Asynchronous video generation and remixing workflows with Sora (D3.2, D3.4, D3.5)

---

### Q33 · Objective `D3.8` · Scenario

Field inspectors upload two photos of the same substation bushing—one baseline photo from last quarter and one taken today—and ask whether oil leakage or porcelain cracks have worsened. You need grounded visual Q&A citing which photo supports each observation. How should you build this in Python?

**Key Constraints:** `two photos` · `compare baseline vs today` · `grounded visual Q&A` · `citing which photo`

- **A.** Send both images together as labeled input_image content blocks in a single Responses API call to a multimodal vision model with instructions to cite Photo 1 vs Photo 2 and abstain if visibility is unclear.
- **B.** Convert both photos to SHA-256 hashes and pass the hashes to a text-only SLM.
- **C.** Run Azure AI Language Sentiment Analysis on the JPEG filenames.
- **D.** Generate a brand-new synthetic bushing photo with Sora and compare it to the baseline.

**Correct Answer:** `A`

**Why It Wins:** Passing both images as labeled input_image blocks inside one multimodal Responses API request lets the vision model compare visual details side by side, ground every claim in visual evidence, and explicitly cite Photo 1 vs Photo 2.

**Distractor Eliminations:**
- **B fails:** SHA-256 hashes only show whether bytes differ; a text model cannot inspect visual cracks or leaks from hashes.
- **C fails:** Language Sentiment Analysis operates on text sentiment, not visual inspection of image pixels.
- **D fails:** Generating synthetic video/images does not inspect the technician's real photos.

*Microsoft Learn Reference Topic:* Multi-image visual context analysis and grounded visual Q&A (D3.6, D3.8, D3.13)

---

### Q34 · Objective `D3.9` · Scenario

A public utility portal must automatically generate WCAG-aligned accessibility descriptions for complex substation load-curve charts and equipment photos. Screen-reader users need both a concise alt attribute and a detailed breakdown of chart axes and peak trends. Which output design best aligns with accessibility guidelines?

**Key Constraints:** `WCAG-aligned accessibility` · `concise alt attribute` · `detailed breakdown of chart axes`

- **A.** Use a multimodal model with structured outputs returning a concise alt_text field (under ~125 characters, omitting redundant 'Image of...' filler) plus a separate extended_description field capturing axes, units, peaks, and anomalies.
- **B.** Stuff a 600-word paragraph starting with 'Picture of a graphic showing...' directly into the HTML alt attribute.
- **C.** Use the image's raw filename (IMG_4821.PNG) as the alt text for every chart.
- **D.** Return only 3 keywords separated by commas with no extended description.

**Correct Answer:** `A`

**Why It Wins:** WCAG accessibility guidance separates concise alt text (short, direct, avoiding 'Image of...' boilerplate) from extended long descriptions for complex charts and diagrams so screen-reader users get quick orientation plus full data detail on demand.

**Distractor Eliminations:**
- **B fails:** 600-word alt attributes overwhelm screen-reader navigation and violate concise alt-text best practices.
- **C fails:** Raw filenames convey zero visual meaning to screen-reader users.
- **D fails:** Three comma-separated keywords omit the required chart axes, units, and peak trend explanations.

*Microsoft Learn Reference Topic:* Generate WCAG-aligned alt-text and extended image descriptions (D3.7, D3.9)

---

### Q35 · Objective `D3.12` · Scenario

You are configuring a custom Azure Content Understanding analyzer to process drone inspection videos into segmented timestamps, classifying defect severity and generating concise descriptions of corroded insulators across multiple frames. Which field-method and workflow configuration is valid?

**Key Constraints:** `Azure Content Understanding` · `drone inspection videos` · `segmented timestamps` · `field-method`

- **A.** Set field method='extract' on every video field because extract works identically on video, audio, and PDFs.
- **B.** Use field method='generate' and method='classify' in the video analyzer schema (since method='extract' is document-only), and enable Pro / GA agentic workflow mode (config.workflow='agentic') when cross-segment reasoning is needed.
- **C.** Use Azure AI Document Intelligence prebuilt-receipt to segment the MP4 video stream.
- **D.** Run Azure Translator Text API directly on raw MP4 binary bytes.

**Correct Answer:** `B`

**Why It Wins:** In Azure Content Understanding, method='extract' is restricted to document analyzers; image, audio, and video analyzers use method='generate' and method='classify', with Pro mode (and its GA successor config.workflow='agentic') enabling multi-step cross-segment reasoning.

**Distractor Eliminations:**
- **A fails:** Setting method='extract' on a video or image analyzer fails validation because extract applies only to text/document spans.
- **C fails:** Document Intelligence prebuilt-receipt parses receipt documents, not MP4 video streams.
- **D fails:** Azure Translator translates text and documents, not raw MP4 video binaries.

*Microsoft Learn Reference Topic:* Azure Content Understanding image/video analyzers and Pro/agentic mode (D3.10, D3.11, D3.12)

---

### Q36 · Objective `D3.15` · Ordered Sequence

Attackers are uploading screenshots of error dialogs containing tiny hidden text instructing your multimodal support agent to approve refunds automatically (Visual Indirect Prompt Injection). Choose the correct defense-in-depth pipeline order before the image reaches your agent.

**Key Constraints:** `screenshots containing tiny hidden text` · `Visual Indirect Prompt Injection` · `defense-in-depth order`

- **A.** 1. Send raw image straight to the agent -> 2. Approve refund -> 3. Run OCR -> 4. Check Prompt Shields next morning.
- **B.** 1. Screen image with Azure AI Content Safety Image API -> 2. Extract embedded text via OCR -> 3. Scan extracted text with Prompt Shields Document Attack detection -> 4. Block or quarantine flagged images before invoking the multimodal agent.
- **C.** 1. Compress image to 64x64 pixels -> 2. Skip Content Safety -> 3. Run Speech Translation -> 4. Send to agent.
- **D.** 1. Run Prompt Shields User Prompt check on image bytes -> 2. Bypass OCR -> 3. Disable agent guardrails -> 4. Invoke agent.

**Correct Answer:** `B`

**Why It Wins:** Visual XPIA requires chaining visual harm screening (Content Safety Image API) with OCR text extraction followed by Prompt Shields Document Attack scanning so hidden adversarial text inside screenshots is caught and blocked before reaching the multimodal agent.

**Distractor Eliminations:**
- **A fails:** Checking after the agent has already executed the refund fails completely to prevent the attack.
- **C fails:** Downscaling to 64x64 destroys legitimate error-dialog legibility and Speech Translation is irrelevant.
- **D fails:** User Prompt shields do not decode embedded text from raw image bytes without OCR + Document Attack scanning.

*Microsoft Learn Reference Topic:* Detect and mitigate visual indirect prompt injection (Visual XPIA) (D3.14, D3.15)

---

### Q37 · Objective `D3.16` · Multi-Select (Choose TWO)

Your marketing and field-documentation platform generates training visuals with Foundry image models and accepts user-uploaded site photos. Compliance requires cryptographic provenance on generated visuals and strict blocking of disallowed visual content or prohibited brand marks. Choose TWO controls to enforce.

**Key Constraints:** `cryptographic provenance` · `disallowed visual content` · `prohibited brand marks` · `Choose TWO`

- **A.** Preserve C2PA Content Credentials provenance metadata and visual policy watermarks on generated media assets.
- **B.** Enforce Azure AI Content Safety Image API severity thresholds plus a visual policy classifier checking for prohibited symbols and brand misuse before publishing.
- **C.** Strip all EXIF and C2PA metadata headers before publishing so generated assets look indistinguishable from photos.
- **D.** Disable image moderation filters to prevent false positives on prohibited symbols.
- **E.** Rename every uploaded image to verified_safe.png without inspecting pixels.

**Correct Answer:** `A, B`

**Why It Wins:** Preserving C2PA Content Credentials provides verifiable provenance on generated media, while Azure AI Content Safety Image API thresholds paired with policy classification enforce safety and brand rules before publication.

**Distractor Eliminations:**
- **C fails:** Stripping C2PA metadata removes the exact cryptographic provenance compliance requires.
- **D fails:** Disabling moderation allows unsafe and disallowed visual content onto the platform.
- **E fails:** Renaming files inspects zero pixels and enforces no visual policy.

*Microsoft Learn Reference Topic:* Enforce visual policy rules, C2PA provenance, and Content Safety Image filters (D3.14, D3.16)

---

## D4 — Implement Natural Language Processing & Speech Solutions

### Q38 · Objective `D4.2` · Python SDK / Config Completion

Before forwarding customer outage transcripts to a generative summarization model, compliance mandates deterministic PII redaction (names, phone numbers, account IDs) using Azure AI Language. Complete the Python code to redact sensitive entities and retrieve the scrubbed text.

```python
from azure.ai.textanalytics import TextAnalyticsClient

client = TextAnalyticsClient(endpoint=lang_ep, credential=DefaultAzureCredential())
results = client.<BLANK_1>([raw_transcript], language="en")
safe_text = results[0].<BLANK_2>
# Now pass safe_text to the generative LLM
```

**Key Constraints:** `Before forwarding to LLM` · `deterministic PII redaction` · `Azure AI Language`

- **A.** <BLANK_1>: recognize_pii_entities   |   <BLANK_2>: redacted_text
- **B.** <BLANK_1>: analyze_sentiment   |   <BLANK_2>: opinion_text
- **C.** <BLANK_1>: extract_key_phrases   |   <BLANK_2>: scrubbed_phrases
- **D.** <BLANK_1>: detect_language   |   <BLANK_2>: safe_locale

**Correct Answer:** `A`

**Why It Wins:** TextAnalyticsClient.recognize_pii_entities(...) deterministically detects PII categories and populates doc.redacted_text with masked placeholders so sensitive data is scrubbed BEFORE any prompt reaches an LLM.

**Distractor Eliminations:**
- **B fails:** analyze_sentiment detects positive/negative/neutral tone and opinions, not PII redaction.
- **C fails:** extract_key_phrases returns salient noun phrases and does not mask personal information.
- **D fails:** detect_language identifies the document language code only.

*Microsoft Learn Reference Topic:* Pre-LLM PII redaction and deterministic text analysis with Azure AI Language (D4.1, D4.2)

---

### Q39 · Objective `D4.1` · Scenario

A Foundry agent needs to call deterministic Azure AI Language capabilities (PII redaction, named entity recognition, and aspect-level sentiment) on demand during conversations, without your team building, hosting, and maintaining a custom REST wrapper service. What is the cleanest integration option?

**Key Constraints:** `Foundry agent` · `deterministic Azure AI Language` · `without building a custom REST wrapper`

- **A.** Attach the hosted Azure Language MCP Server (language-mcp) to the Foundry agent with Entra ID authentication.
- **B.** Train a custom 70B-parameter LLM from scratch to imitate Azure AI Language NER.
- **C.** Deploy an Azure Kubernetes cluster hosting a hand-coded FastAPI proxy with hardcoded keys.
- **D.** Ask the user to manually highlight entities before submitting each chat message.

**Correct Answer:** `A`

**Why It Wins:** Microsoft provides the hosted Azure Language MCP Server (language-mcp), allowing Foundry agents to discover and invoke deterministic PII redaction, NER, summarization, and sentiment tools natively without writing custom wrapper APIs.

**Distractor Eliminations:**
- **B fails:** Pre-training a 70B LLM is hugely expensive and still probabilistic rather than deterministic.
- **C fails:** Maintaining a custom AKS proxy with hardcoded keys violates both zero-wrapper simplicity and keyless security.
- **D fails:** Manual user tagging breaks automated agentic workflows.

*Microsoft Learn Reference Topic:* Connect Foundry agents to Azure Language MCP Server (language-mcp) (D4.1, D4.2)

---

### Q40 · Objective `D4.3` · Scenario

Your global operations team must translate 8,000 multi-page Word and PDF safety manuals into 6 languages while preserving original document layout and enforcing exact translations for 450 proprietary switchgear terms at minimal cost. Which solution fits best?

**Key Constraints:** `8,000 multi-page Word and PDF manuals` · `preserving document layout` · `450 proprietary terms` · `minimal cost`

- **A.** Azure Translator Document Translation backed by Azure Blob Storage and a custom glossary (TSV/XLIFF) for the 450 proprietary terms.
- **B.** Extract raw text from all 8,000 files and send each page to a frontier reasoning LLM with all 450 terms repeated in every prompt.
- **C.** Use Azure Speech-to-Text Batch Transcription to convert the PDFs into Spanish.
- **D.** Use Azure AI Content Safety Text API to translate the manuals.

**Correct Answer:** `A`

**Why It Wins:** Azure Translator Document Translation processes large batches of Word/PDF files asynchronously in Blob Storage, preserves original formatting/layout automatically, enforces exact terminology via custom glossaries, and costs far less than frontier LLMs.

**Distractor Eliminations:**
- **B fails:** Sending raw text to a reasoning LLM destroys Word/PDF layout and multiplies token cost across 8,000 manuals.
- **C fails:** Speech-to-Text transcribes audio files, not Word or PDF manuals.
- **D fails:** Content Safety classifies harmful content and does not perform language translation.

*Microsoft Learn Reference Topic:* Azure Translator Document Translation and custom glossaries vs LLM translation (D4.3, D4.4)

---

### Q41 · Objective `D4.5` · Multi-Select (Choose TWO)

You are building a voice-enabled maintenance workflow using Azure Speech in Foundry Tools. Technicians upload 90-minute recorded inspection audio files for asynchronous transcription with speaker diarization, and the system must speak back alerts with exact pronunciation for equipment codes like 'SF6-Breaker'. Choose TWO appropriate configurations.

**Key Constraints:** `90-minute recorded audio` · `asynchronous with diarization` · `exact pronunciation` · `Choose TWO`

- **A.** Use Azure Speech Batch Transcription (or Fast Transcription for synchronous files up to 2 hours) with diarization enabled rather than streaming microphone-only real-time recognition.
- **B.** Use neural speech synthesis formatted with SSML (<phoneme>, <say-as>, <break>, <prosody>)—or connect the hosted Azure Speech MCP server (speech-mcp) backed by Blob Storage for agentic speech synthesis.
- **C.** Feed the 90-minute WAV file directly into Azure AI Document Intelligence prebuilt-layout.
- **D.** Use plain unformatted text with speech rate fixed at 2.5x so equipment codes blur together.
- **E.** Force technicians to sit on a live 90-minute microphone stream to replay recorded files.

**Correct Answer:** `A, B`

**Why It Wins:** Batch Transcription (for async multi-file/long Blob jobs) or Fast Transcription (up to 2 hours synchronously) handles long recorded audio with diarization efficiently, while SSML tags (<phoneme>, <say-as>, <prosody>) give exact pronunciation control for neural speech synthesis (and speech-mcp exposes it cleanly to agents).

**Distractor Eliminations:**
- **C fails:** Document Intelligence processes visual documents, not audio recordings.
- **D fails:** Plain text at 2.5x speed lacks pronunciation control and degrades intelligibility of technical codes.
- **E fails:** Replaying a 90-minute file in real time wastes 90 minutes per file unnecessarily.

*Microsoft Learn Reference Topic:* Speech-to-Text modes, SSML speech synthesis, and Azure Speech MCP (D4.5)

---

### Q42 · Objective `D4.6` · Scenario

Hands-free turbine technicians speak with a live voice agent inside a noisy powerhouse using specialized switchgear acronyms. They must be able to interrupt the agent mid-sentence naturally (barge-in) with minimal conversational latency. Which architecture should you select?

**Key Constraints:** `noisy powerhouse` · `specialized acronyms` · `interrupt mid-sentence (barge-in)` · `minimal latency`

- **A.** Cascaded Batch Transcription -> Blob Storage -> LLM -> downloadable MP3 file.
- **B.** Microsoft Foundry Voice Live API full-duplex WebSocket (with azure_semantic_vad and response.cancel on barge-in) integrated with a Custom Speech acoustic and language model.
- **C.** Azure Translator Text API polled every 10 seconds over HTTP GET.
- **D.** A text-only Prompt Agent with no voice or acoustic adaptation.

**Correct Answer:** `B`

**Why It Wins:** Voice Live API provides low-latency full-duplex WebSocket audio with server-side semantic VAD (azure_semantic_vad) and instant barge-in cancellation (response.cancel), while Custom Speech adapts acoustic and language recognition for noisy industrial settings and domain acronyms.

**Distractor Eliminations:**
- **A fails:** Cascaded batch pipelines add seconds-to-minutes of latency and cannot support natural mid-sentence barge-in.
- **C fails:** Polling Translator Text API over HTTP handles neither speech audio nor real-time voice interaction.
- **D fails:** A text-only agent cannot handle hands-free voice or noisy acoustic adaptation.

*Microsoft Learn Reference Topic:* Voice Live API barge-in, Custom Speech, and audio modality agents (D4.6, D4.7)

---

### Q43 · Objective `D4.8` · Scenario

An international grid-dispatch bridge connects engineers who speak English, Spanish, German, or Japanese and frequently switch languages mid-call without pre-selecting their spoken language. Listeners need live translated speech that preserves each speaker's natural vocal identity. Which Foundry capability directly addresses this?

**Key Constraints:** `switch languages mid-call` · `without pre-selecting` · `live translated speech` · `preserves speaker vocal identity`

- **A.** Azure Live Interpreter API (v2) with open-range continuous language identification and speaker Personal Voice preservation.
- **B.** Single-language Speech-to-Text with a fixed en-US recognition locale.
- **C.** Azure AI Language Extractive Summarization run after the call ends.
- **D.** Document Translation over uploaded Word transcripts.

**Correct Answer:** `A`

**Why It Wins:** Microsoft Foundry's Live Interpreter API (v2) performs real-time speech-to-speech translation with open-range continuous language detection (handling mid-session switching automatically) and preserves the speaker's natural vocal style via Personal Voice.

**Distractor Eliminations:**
- **B fails:** A fixed en-US recognizer fails on Spanish, German, Japanese, and mid-call language switches.
- **C fails:** Post-call summarization neither translates live speech nor preserves speaker voice.
- **D fails:** Document Translation is offline file translation, not real-time spoken interpretation.

*Microsoft Learn Reference Topic:* Real-time speech translation and Live Interpreter API (D4.8)

---

## D5 — Implement Information Extraction Solutions

### Q44 · Objective `D5.4` · Ordered Sequence

You are building a Foundry IQ (Azure AI Search) RAG ingestion skillset over a Blob container of mixed native and scanned PDFs so every document is OCR'd, unified, split into overlapping chunks, embedded, and projected as searchable child chunks. Which skillset pipeline order is correct?

**Key Constraints:** `Foundry IQ RAG ingestion skillset` · `scanned PDFs` · `overlapping chunks` · `child chunks`

- **A.** 1. AzureOpenAIEmbeddingSkill -> 2. OcrSkill -> 3. SplitSkill -> 4. MergeSkill.
- **B.** 1. OcrSkill (normalized_images) -> 2. MergeSkill (text + OCR output) -> 3. SplitSkill (chunking into pages) -> 4. AzureOpenAIEmbeddingSkill + indexProjections to child chunk index.
- **C.** 1. SplitSkill -> 2. indexProjections -> 3. OcrSkill -> 4. Delete Blob source.
- **D.** 1. MergeSkill -> 2. AzureOpenAIEmbeddingSkill -> 3. OcrSkill -> 4. SplitSkill.

**Correct Answer:** `B`

**Why It Wins:** Foundry IQ multimodal ingestion extracts text from scanned images via OcrSkill first, combines native PDF text and OCR text via MergeSkill, chunks the merged document with SplitSkill, and generates embeddings per chunk before indexProjections writes child chunks into the target search index.

**Distractor Eliminations:**
- **A fails:** Embedding before OCR and chunking misses scanned text and violates model token limits.
- **C fails:** Projecting chunks before running OCR leaves scanned pages completely blank in the index.
- **D fails:** Merging and embedding before OCR and splitting omits scanned image content and produces unchunked blobs.

*Microsoft Learn Reference Topic:* Foundry IQ enrichment skillsets: OcrSkill, MergeSkill, SplitSkill, indexProjections (D5.1, D5.3, D5.4)

---

### Q45 · Objective `D5.3` · Python SDK / Config Completion

Your Foundry IQ skillset calls a custom Azure Function WebApiSkill using Managed Identity (no function keys), and indexProjections projects child chunks keyed by chunk_id. Indexer runs fail when standard tokenization splits hyphenated chunk_id keys. Complete both fixes.

```python
custom_skill = WebApiSkill(
    uri="https://fn-meridian-enrich.azurewebsites.net/api/tag",
    <BLANK_1>="api://meridian-enrich-app",
    inputs=[...], outputs=[...],
)
chunk_key_field = SearchField(
    name="chunk_id", type=SearchFieldDataType.String,
    key=True, analyzer_name="<BLANK_2>",
)
```

**Key Constraints:** `WebApiSkill using Managed Identity` · `indexProjections` · `hyphenated chunk_id keys`

- **A.** <BLANK_1>: auth_resource_id   |   <BLANK_2>: keyword
- **B.** <BLANK_1>: hardcoded_api_key   |   <BLANK_2>: standard.lucene
- **C.** <BLANK_1>: sas_token_header   |   <BLANK_2>: en.microsoft
- **D.** <BLANK_1>: public_bypass   |   <BLANK_2>: whitespace

**Correct Answer:** `A`

**Why It Wins:** Setting auth_resource_id (JSON: authResourceId) authenticates WebApiSkill via the search service's Managed Identity with zero API keys, and analyzer_name='keyword' on chunk_id is mandatory for indexProjections so hyphenated keys are preserved as a single exact token.

**Distractor Eliminations:**
- **B fails:** hardcoded_api_key breaks keyless Managed Identity and standard.lucene splits chunk_id on hyphens/underscores, breaking indexProjections.
- **C fails:** sas_token_header is invalid for Entra ID Managed Identity and en.microsoft tokenizes chunk keys.
- **D fails:** public_bypass does not exist and whitespace analyzer is not the required keyword analyzer for chunk_id.

*Microsoft Learn Reference Topic:* Secure WebApiSkill with authResourceId and keyword analyzer on chunk_id (D5.1, D5.3)

---

### Q46 · Objective `D5.5` · Python SDK / Config Completion

Technicians query your Foundry agent using both exact serial codes (like 'TR-8842-B') and broad conceptual phrasing ('prevent oil overheating in cold climates'). Complete the AzureAISearchTool configuration to deliver highest precision by combining BM25 keyword search, vector search via RRF, and L2 semantic reranking.

```python
from azure.ai.projects.models import AzureAISearchTool, AzureAISearchQueryType

search_tool = AzureAISearchTool(
    index_connection_id=search_conn_id,
    index_name="meridian-sops-idx",
    query_type=AzureAISearchQueryType.<BLANK_1>,
    top_k=5,
)
```

**Key Constraints:** `exact serial codes` · `broad conceptual phrasing` · `BM25 + vector RRF + L2 semantic reranking`

- **A.** SIMPLE
- **B.** VECTOR
- **C.** VECTOR_SEMANTIC_HYBRID
- **D.** EXACT_PREFIX_ONLY

**Correct Answer:** `C`

**Why It Wins:** AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID runs BM25 lexical matching (catching exact serial codes like TR-8842-B) and vector similarity in parallel, fuses them via Reciprocal Rank Fusion (RRF), and reranks the top candidates with the L2 Semantic Ranker.

**Distractor Eliminations:**
- **A fails:** SIMPLE runs lexical keyword search only and misses conceptual/semantic paraphrases.
- **B fails:** VECTOR runs pure vector search and often misses exact alphanumeric serial codes like TR-8842-B.
- **D fails:** EXACT_PREFIX_ONLY is not a valid AzureAISearchQueryType enum member.

*Microsoft Learn Reference Topic:* Connect Foundry IQ Hybrid + Semantic search to Foundry agents (D5.2, D5.5)

---

### Q47 · Objective `D5.2` · Scenario

Your multi-tenant RAG index stores chunks for 25 departments and filters every vector query by department_id eq 'DEP-19' with k=5. Technicians in smaller departments frequently receive 0 or 1 results even though 40 matching chunks exist in their department. What is the root cause and fix?

**Key Constraints:** `multi-tenant RAG` · `filter by department_id` · `receive 0 or 1 results` · `40 matching chunks exist`

- **A.** The query is using post-filtering; switch to VectorFilterMode.PRE_FILTER so Azure AI Search applies the department_id OData filter BEFORE HNSW nearest-neighbor traversal.
- **B.** HNSW cannot index strings; delete the department_id field so all tenants share results.
- **C.** Lower k from 5 to 1 so fewer results are dropped.
- **D.** Disable vector search and rely exclusively on fuzzy wildcard regexes.

**Correct Answer:** `A`

**Why It Wins:** POST_FILTER retrieves the global top-k nearest neighbors first and then discards documents that fail the filter, leaving small tenants with partial or empty results. VectorFilterMode.PRE_FILTER restricts candidates to the user's department BEFORE vector traversal, guaranteeing full k results when they exist.

**Distractor Eliminations:**
- **B fails:** Removing department_id causes severe cross-tenant data leakage.
- **C fails:** Lowering k makes missing results worse rather than fixing post-filter starvation.
- **D fails:** Disabling vector search sacrifices semantic recall when the real fix is simply VectorFilterMode.PRE_FILTER.

*Microsoft Learn Reference Topic:* Configure VectorFilterMode.PRE_FILTER vs POST_FILTER for security-trimmed RAG (D5.2)

---

### Q48 · Objective `D5.6` · Scenario

Your accounts-payable pipeline extracts vendor name, invoice date, line-item tables, and total amounts from scanned invoices across 45 different suppliers whose visual layouts vary significantly. Fields below 0.85 confidence must route to human review. Which Azure AI Document Intelligence model strategy should you choose first?

**Key Constraints:** `scanned invoices` · `45 different suppliers` · `visual layouts vary significantly` · `below 0.85 confidence`

- **A.** Use prebuilt-invoice first (or a Custom Neural model if proprietary fields beyond prebuilt-invoice are needed), inspect per-field confidence scores, and route fields < 0.85 to human verification.
- **B.** Train a single Custom Template model, because Template models require identical fixed visual coordinates across all 45 varying supplier layouts.
- **C.** Use prebuilt-read only, because prebuilt-read automatically extracts structured invoice line-item tables and vendor totals.
- **D.** Run Azure AI Language Key Phrase Extraction on raw PDF binary files.

**Correct Answer:** `A`

**Why It Wins:** prebuilt-invoice handles diverse multi-vendor invoices out of the box with per-field confidence scores and line-item tables; when custom fields across varying layouts are needed, Custom Neural generalizes across diverse templates (unlike fixed-layout Custom Template models).

**Distractor Eliminations:**
- **B fails:** Custom Template models are meant for rigid, uniform visual layouts and degrade across 45 varied supplier templates.
- **C fails:** prebuilt-read performs OCR text/line extraction only; it does not extract structured invoice fields or tables.
- **D fails:** Azure AI Language does not parse scanned PDF binaries or table coordinates.

*Microsoft Learn Reference Topic:* Choose Azure AI Document Intelligence models and confidence-threshold routing (D5.6)

---

### Q49 · Objective `D5.7` · Scenario

Your RAG pipeline ingests 100-page engineering inspection PDFs packed with thermal camera photos, wiring diagrams, embedded bar charts, and dense tables. Agents must answer questions about trends shown inside the embedded charts and photos, not only printed text. Which Foundry extraction service is purpose-built for this?

**Key Constraints:** `thermal camera photos` · `embedded bar charts` · `trends inside charts and photos` · `RAG pipeline`

- **A.** Azure Content Understanding in Foundry Tools (prebuilt-documentSearch or a custom document analyzer) producing grounded Markdown with semantic descriptions of embedded charts, figures, and tables plus structured JSON fields.
- **B.** Azure AI Document Intelligence prebuilt-read, because plain OCR writes semantic chart interpretations automatically.
- **C.** Azure Translator Text API with a custom TSV glossary.
- **D.** Regex text extraction with pypdf ignoring all embedded figures.

**Correct Answer:** `A`

**Why It Wins:** Azure Content Understanding excels over plain Document Intelligence whenever RAG documents contain embedded charts, diagrams, and photos that must be converted into rich semantic Markdown descriptions alongside structured fields for downstream agent reasoning.

**Distractor Eliminations:**
- **B fails:** prebuilt-read extracts literal printed/handwritten text only and cannot semantically interpret trends in embedded charts or thermal photos.
- **C fails:** Azure Translator translates text and does not perform multimodal chart/figure understanding.
- **D fails:** Plain pypdf text extraction ignores embedded charts, diagrams, and photos entirely.

*Microsoft Learn Reference Topic:* Azure Content Understanding vs Document Intelligence for multimodal RAG (D5.7, D5.8)

---

### Q50 · Objective `D5.8` · Python SDK / Config Completion

You are configuring a custom Azure Content Understanding document analyzer in Python so downstream compliance reviewers can click any extracted JSON field and highlight the exact page and bounding-polygon coordinates in the original PDF alongside a numeric confidence score. Complete the analyzer config.

```python
from azure.ai.contentunderstanding.models import ContentAnalyzer, ContentAnalyzerConfig

analyzer = ContentAnalyzer(
    base_analyzer_id="prebuilt-document",
    config=ContentAnalyzerConfig(
        return_details=True,
        <BLANK_1>=True,
    ),
    field_schema=inspection_schema,
)
```

**Key Constraints:** `Azure Content Understanding` · `exact page and bounding-polygon` · `numeric confidence score`

- **A.** estimate_field_source_and_confidence
- **B.** skip_grounding_polygons
- **C.** return_raw_tokens_only
- **D.** disable_confidence_metadata

**Correct Answer:** `A`

**Why It Wins:** Setting estimate_field_source_and_confidence=True (JSON: estimateFieldSourceAndConfidence: true) in ContentAnalyzerConfig instructs Azure Content Understanding to emit both a numeric confidence score and grounding source polygon spans (D(page,x1,y1,...)) for every extracted field.

**Distractor Eliminations:**
- **B fails:** skip_grounding_polygons is non-existent and contradicts returning polygon coordinates.
- **C fails:** return_raw_tokens_only is not a ContentAnalyzerConfig field.
- **D fails:** disable_confidence_metadata is non-existent and contradicts returning confidence scores.

*Microsoft Learn Reference Topic:* Grounded provenance spans and confidence in Azure Content Understanding (D5.7, D5.8)

---
