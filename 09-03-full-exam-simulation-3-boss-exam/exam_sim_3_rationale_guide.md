# Microsoft Exam AI-103 — Full Simulation #3: Final Readiness Boss Exam & Open-Book Microsoft Learn Guide

**Exam:** Microsoft Certified: Azure AI Apps and Agents Developer Associate (`Exam AI-103: Developing AI Apps and Agents on Azure`)  
**Simulation:** Simulation #3 — Final Readiness Boss Exam & Open-Book Microsoft Learn Strategy (`50 Questions · 100 Minutes · Pass >= 700 / 1000`)  
**Interactive Self-Test App:** Open `exam_sim_3.html` directly in any browser (works 100% offline, includes Pearson VUE–style Split-Pane Microsoft Learn Lookup Drawer on 6 designated high-precision syntax questions).

## Official Blueprint Weighting (50 Questions · 64/64 Official Objectives)

| Domain | Official Weight | Questions | Question IDs | Open-Book Learn Drills |
|---|---:|---:|---|---|
| **D1: Plan & Manage an Azure AI Solution** | 25–30% | 14 (28%) | Q01–Q14 (incl. Case Study: Cobalt Maritime Energy Q01–Q05) | Q08 |
| **D2: Implement Generative AI & Agent Solutions** | 30–35% | 16 (32%) | Q15–Q30 | Q18, Q26 |
| **D3: Implement Computer Vision & Multimodal Solutions** | 10–15% | 7 (14%) | Q31–Q37 | Q34 |
| **D4: Implement Natural Language Processing & Speech Solutions** | 10–15% | 6 (12%) | Q38–Q43 | Q42 |
| **D5: Implement Information Extraction Solutions** | 10–15% | 7 (14%) | Q44–Q50 | Q48 |
| **Total** | **100%** | **50 (100%)** | **Q01–Q50** | **6 Live Drills (<45s each)** |

## Open-Book Microsoft Learn Split-Pane Strategy (6 Designated Drills)

During the real Pearson VUE Exam AI-103, Microsoft Learn is available in a split-pane drawer, **but the exam timer never pauses**. Follow the **Under-45-Second Rule**:
- **SKIP Learn** on architectural trade-off questions (you already know PTU vs Data Zone vs Global Batch, MCP vs A2A, Prompt vs Hosted Agents).
- **OPEN Learn ONLY** when two SDK class names, Bicep properties, or enum spellings look equally plausible — type 4–6 exact symbol words, verify in `<35–45 seconds`, close the drawer, and move on.

| Q# | Domain | Exact Search Query (<45s) | Target Doc & Verified Symbol |
|---|---|---|---|
| **Q08** | D1 (D1.7) | `Microsoft.CognitiveServices accounts deployments Bicep versionUpgradeOption raiPolicyName` | ARM / Bicep Template Reference — Microsoft.CognitiveServices/accounts/deployments -> `properties.versionUpgradeOption = 'NoAutoUpgrade' | properties.raiPolicyName = '<policy>'` |
| **Q18** | D2 (D2.13) | `Azure OpenAI Responses API parameters store false max_output_tokens text_format` | Azure OpenAI Responses API Reference — Create a Model Response -> `store=False (no server-side state persistence) + max_output_tokens (Responses API cap)` |
| **Q26** | D2 (D2.11) | `Microsoft Foundry MCP tool require_approval never always mcp_approval_response` | Connect to Model Context Protocol (MCP) servers — Tool Approval Controls -> `require_approval: {'never': {'tool_names': [...]}, 'always': {'tool_names': [...]}} + type: 'mcp_approval_response'` |
| **Q34** | D3 (D3.10) | `Azure Content Understanding ContentAnalyzerConfig enable_segment GenerationMethod GENERATE EXTRACT video` | Azure Content Understanding — Field Extraction Methods by Modality -> `enable_segment=True + GenerationMethod.GENERATE / CLASSIFY (EXTRACT = documents only)` |
| **Q42** | D4 (D4.7) | `Azure OpenAI gpt-audio-mini input_audio format wav vs Foundry Voice Live API` | Azure AI Foundry — Multimodal Audio Inputs vs Voice Live API -> `type='input_audio', input_audio={'data': b64, 'format': 'wav'} (acoustic reasoning) vs Voice Live API (full-duplex barge-in)` |
| **Q48** | D5 (D5.6) | `azure-ai-documentintelligence begin_analyze_document prebuilt-layout DocumentContentFormat.MARKDOWN` | Azure AI Document Intelligence Python SDK — Layout Model Markdown Output -> `model_id='prebuilt-layout', output_content_format=DocumentContentFormat.MARKDOWN` |

---

## Case Study Exhibit — Cobalt Maritime Energy (Applies to Q01–Q05)

> CASE STUDY — Cobalt Maritime Energy: Offshore energy operator managing 18 deep-water vessels across the North Sea and Norwegian Continental Shelf on Microsoft Foundry. Requirements: (1) Vessels experience intermittent satellite uplinks yet must run local safety-checklist AI offline and sync cleanly to regional EU/Norway Foundry projects when connected; (2) Subscription-wide zero local-auth policy, least-privilege Entra ID, and Customer-Managed Keys; (3) Per-vessel token budgets and chargeback across 18 fleets without rewriting vessel client code; (4) Custom safety filter thresholds that avoid false-blocking maritime terms like 'explosion suppression valve' while keeping Prompt Shields active; (5) Regulator-auditable provenance linking agent version, SOP revision, and human ballast-pump sign-off.

---

## D1 — Plan & Manage an Azure AI Solution

### Q01 · Objective `D1.5` · Case Study

Cobalt Maritime Energy's 18 offshore vessels lose satellite connectivity for hours during North Sea storms, yet crew members must run safety-checklist triage continuously onboard and synchronize telemetry to an onshore Norway/EU Microsoft Foundry project once uplink returns. Which hybrid architecture satisfies both intermittent connectivity and regional governance?

**Key Constraints:** `lose satellite connectivity for hours` · `run safety-checklist triage onboard` · `synchronize to regional EU/Norway Foundry`

- **A.** Call a Global Standard frontier reasoning model exclusively over public HTTPS with a 6-hour client retry timeout on every vessel tablet.
- **B.** Deploy a quantized small language model (such as Phi-4-mini via Foundry Local / edge runtime) onboard each vessel for offline checklist triage, and sync encrypted logs and escalated queries to a regional Norway/EU Foundry project over Private Endpoints when satellite uplink restores.
- **C.** Host a single shared onshore Foundry project in East US and instruct crew members to wait until port arrival before using safety checklists.
- **D.** Embed a long-lived Foundry API key inside each vessel's browser localStorage so cached JavaScript pages can call cloud endpoints offline.

**Correct Answer:** `B`

**Why It Wins:** Running an onboard small language model (Phi-4-mini via Foundry Local/edge) guarantees zero-downtime checklist assistance during satellite blackouts, while syncing back to a regional Norway/EU Foundry project over Private Endpoints satisfies regional residency and centralized governance.

**Distractor Eliminations:**
- **A fails:** Global Standard violates EU/Norway residency and a 6-hour HTTP retry leaves crew completely blocked during satellite blackouts.
- **C fails:** East US violates European residency and waiting until port arrival fails continuous onboard triage.
- **D fails:** Browser localStorage cannot invoke cloud endpoints without connectivity, and embedded API keys violate Cobalt's zero local-auth policy.

*Microsoft Learn Reference Topic:* Design hybrid edge-and-cloud Azure AI infrastructure with Microsoft Foundry (D1.5)

---
### Q02 · Objective `D1.12` · Case Study

Cobalt Maritime's cloud security architects must guarantee that no developer can ever re-enable API keys on any Foundry resource, that the Maritime Operations API uses least-privilege identity, and that stored batch audit data is encrypted with keys controlled by Cobalt's own security team. Which control set fulfills all three mandates?

**Key Constraints:** `no developer can re-enable API keys` · `least-privilege identity` · `keys controlled by Cobalt`

- **A.** Store regenerated API keys inside Azure App Configuration and grant the API Contributor on the subscription.
- **B.** Rely on Microsoft-managed storage keys alone and email developers a quarterly reminder not to copy Foundry keys.
- **C.** Enforce Azure Policy to require disableLocalAuth=true across the subscription, assign User-Assigned Managed Identity with Azure AI User RBAC, and enable Customer-Managed Keys (CMK) backed by Azure Key Vault with purge protection.
- **D.** Enable anonymous public blob access with IP allowlisting and assign Owner to the Maritime Operations API.

**Correct Answer:** `C`

**Why It Wins:** Azure Policy enforces disableLocalAuth=true preventatively across all Foundry resources, User-Assigned Managed Identity with Azure AI User enforces least-privilege keyless access, and Customer-Managed Keys (CMK) in Key Vault with purge protection give Cobalt full cryptographic key control.

**Distractor Eliminations:**
- **A fails:** Storing API keys violates zero local-auth and subscription Contributor violates least privilege.
- **B fails:** Email reminders do not technically block key re-enablement and Microsoft-managed keys do not satisfy customer-controlled encryption.
- **D fails:** Anonymous blob access and Owner RBAC severely violate enterprise zero-trust and least-privilege requirements.

*Microsoft Learn Reference Topic:* Azure Policy for disableLocalAuth, Managed Identity RBAC, and CMK encryption (D1.12)

---
### Q03 · Objective `D1.9` · Case Study

All 18 Cobalt vessels call one centralized onshore Foundry deployment, but a runaway diagnostic script on Vessel 14 recently consumed 90% of the shared TPM quota and starved the rest of the fleet. Management needs per-vessel token caps, cost chargeback metrics, and automatic failover to a backup deployment without modifying code on the 18 vessels. What should you place in front of Foundry?

**Key Constraints:** `per-vessel token caps` · `cost chargeback metrics` · `without modifying vessel client code`

- **A.** Azure API Management (APIM) configured as an AI Gateway using azure-openai-token-limit, azure-openai-emit-token-metric, and circuit-breaker backend pool policies.
- **B.** An Azure DNS CNAME record pointing randomly to three Foundry endpoints with no gateway layer.
- **C.** A manual monthly Azure Cost Management CSV export emailed to each vessel captain.
- **D.** Increase max_output_tokens on the Foundry deployment to 16,384 so Vessel 14 finishes faster.

**Correct Answer:** `A`

**Why It Wins:** Azure API Management's AI Gateway capabilities enforce per-consumer/per-vessel TPM limits (azure-openai-token-limit), emit per-vessel token usage for chargeback (azure-openai-emit-token-metric), and manage circuit-breaker failover across backends transparently without changing vessel code.

**Distractor Eliminations:**
- **B fails:** DNS CNAME records cannot inspect HTTP tokens, enforce per-vessel TPM caps, or emit chargeback telemetry.
- **C fails:** Monthly CSV exports cannot prevent a runaway vessel from starving live TPM quota in real time.
- **D fails:** Raising max_output_tokens allows Vessel 14 to burn even more quota rather than capping it.

*Microsoft Learn Reference Topic:* AI Gateway token rate limiting, chargeback, and failover with Azure API Management (D1.9)

---
### Q04 · Objective `D1.13` · Case Study

Cobalt engineers report that legitimate offshore safety logs containing phrases like 'explosion suppression valve', 'hull rupture drill', and 'flame arrestor maintenance' are frequently false-blocked by the default Foundry safety filter, delaying maintenance briefings. Security still requires strict protection against jailbreaks, indirect document attacks, and real hate or self-harm content. How should you configure Foundry Guardrails?

**Key Constraints:** `false-blocked maritime safety terms` · `strict protection against jailbreaks and indirect attacks` · `keep hate/self-harm protection`

- **A.** Disable all content filters and Prompt Shields across the Foundry resource so no safety log is ever blocked.
- **B.** Ask crew members to misspell maritime equipment names using random symbols so filters cannot parse them.
- **C.** Turn off Document Prompt Shields and lower temperature to 0.1.
- **D.** Create a custom Foundry content filter policy that adjusts the Violence severity threshold carefully (validating first with annotate-only telemetry in staging) while keeping Hate, Self-Harm, and both User and Document Prompt Shields strictly enabled.

**Correct Answer:** `D`

**Why It Wins:** Custom Foundry content filter policies let you tune per-category severity thresholds (such as adjusting Violence filtering after measuring annotate-only logs on domain terminology) while preserving strict Hate, Self-Harm, and User + Document Prompt Shields.

**Distractor Eliminations:**
- **A fails:** Disabling all filters and Prompt Shields leaves the app exposed to jailbreaks, XPIA, and genuinely harmful content.
- **B fails:** Deliberately corrupting safety terminology harms RAG recall and inspection accuracy.
- **C fails:** Disabling Document Prompt Shields weakens XPIA defense and does not tune Violence severity thresholds.

*Microsoft Learn Reference Topic:* Configure custom content filter severity thresholds and Prompt Shields (D1.13)

---
### Q05 · Objective `D1.15` · Case Study

Maritime safety regulators audit Cobalt's Ballast Advisory Agent after every offshore inspection and require tamper-evident proof showing the exact agent version, underlying model deployment, retrieved SOP document revision, and operator approval timestamp behind every advisory. Which auditing architecture meets this regulatory bar?

**Key Constraints:** `tamper-evident proof` · `exact agent version and SOP revision` · `operator approval timestamp`

- **A.** Log unversioned chat transcripts to ephemeral container stdout and ask operators to confirm approvals verbally over VHF radio.
- **B.** Combine immutable Foundry agent versioning, OpenTelemetry GenAI traces (capturing model deployment, agent ID, tool inputs, and citation source metadata) exported to Application Insights, and write signed HITL approval records to Azure Blob Storage with immutable WORM retention policies.
- **C.** Ask the model in its system prompt to invent a unique compliance ID at the bottom of every chat reply.
- **D.** Export weekly prompt averages from Azure Cost Management without storing tool arguments or approval identities.

**Correct Answer:** `B`

**Why It Wins:** True regulatory auditability requires immutable agent version pinning, structured OpenTelemetry GenAI provenance traces linking model/tool/SOP citations, and tamper-evident WORM storage for operator approval decisions.

**Distractor Eliminations:**
- **A fails:** Ephemeral stdout and verbal radio confirmations disappear on container restart and fail tamper-evident auditing.
- **C fails:** LLM-generated compliance strings are unverified text and provide zero cryptographic or trace provenance.
- **D fails:** Billing summaries do not record SOP revisions, tool payloads, or operator approval timestamps.

*Microsoft Learn Reference Topic:* Implement auditing with trace logging, provenance metadata, and approval records (D1.15)

---
### Q06 · Objective `D1.2` · Single-Select

A maritime customs brokerage needs one cohesive Microsoft Foundry solution to: (1) convert multi-page scanned shipping manifests containing embedded cargo photos into citation-grounded Markdown, (2) search 400,000 historical customs rulings with RBAC security trimming, and (3) orchestrate multi-step clearance verification. Which service combination fits best?

**Key Constraints:** `scanned manifests with embedded photos` · `400,000 rulings with RBAC security trimming` · `multi-step clearance verification`

- **A.** Azure Content Understanding for multimodal manifest-to-Markdown extraction, Foundry IQ (Azure AI Search) for security-trimmed hybrid/semantic retrieval, and Foundry Agent Service for multi-step clearance orchestration.
- **B.** Azure AI Translator alone for all extraction, indexing, and multi-step workflow orchestration.
- **C.** Sora video generation for manifest parsing paired with browser cookies for 400,000-document search.
- **D.** Single-turn prompt stuffing of all 400,000 customs rulings into one raw Responses API request.

**Correct Answer:** `A`

**Why It Wins:** Azure Content Understanding excels at multimodal documents containing both text and embedded cargo imagery, Foundry IQ handles 400k-scale security-trimmed hybrid/semantic search, and Foundry Agent Service orchestrates multi-step reasoning and tool calls.

**Distractor Eliminations:**
- **B fails:** Azure AI Translator translates text and documents; it does not perform multimodal photo extraction, vector search, or agent orchestration.
- **C fails:** Sora generates video and browser cookies cannot index 400,000 enterprise rulings.
- **D fails:** 400,000 documents vastly exceed any LLM context window and cannot enforce per-user RBAC trimming.

*Microsoft Learn Reference Topic:* Choose appropriate Foundry services for multimodal extraction, grounding, and agents (D1.2)

---
### Q07 · Objective `D1.4` · Multi-Select (Choose TWO)

You are architecting a Port Clearance Agent that must remember each customs broker's preferred port codes and compliance checklists across months of separate sessions while also invoking live vessel-tracking endpoints whose tool definitions evolve weekly across five engineering teams. Choose TWO integration services to include.

**Key Constraints:** `remember broker preferences across months` · `live vessel-tracking endpoints` · `tool definitions evolve weekly` · `Choose TWO`

- **A.** Keep only the last 3 messages in short-term thread state and delete all broker data when each session closes.
- **B.** Foundry Agent Memory Store (long-term user-scoped memory) to persist broker preferences across separate conversation threads.
- **C.** Hardcode raw REST payloads in static Markdown files uploaded to File Search.
- **D.** Model Context Protocol (MCP) server registered in a Foundry Toolbox so agents discover evolving vessel-tracking tool schemas dynamically with Entra ID governance.
- **E.** Use Web IQ public web search to store private broker preferences.

**Correct Answer:** `B, D`

**Why It Wins:** Long-term user-scoped Agent Memory persists broker preferences cleanly across months without overflowing thread history, while an MCP server registered via a Foundry Toolbox provides dynamic schema discovery and centralized Entra ID governance for evolving live APIs.

**Distractor Eliminations:**
- **A fails:** Short-term thread state loses broker preferences as soon as a new session begins.
- **C fails:** Static Markdown files in File Search cannot execute live vessel-tracking API calls.
- **E fails:** Web IQ searches public internet pages and is not a persistent private user memory store.

*Microsoft Learn Reference Topic:* Choose memory, tool, and knowledge integration services for agents (D1.4)

---
### Q08 · Objective `D1.7` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

You are automating a regulated EU Foundry model deployment in Bicep. Compliance mandates EU processing residency, attaching your custom safety guardrail policy named 'cobalt-maritime-rai', and pinning the model version so surprise automatic upgrades never alter production behavior. Complete the two missing Bicep properties.

**Key Constraints:** `Bicep model deployment` · `prevent surprise automatic upgrades` · `attach custom guardrail policy`

```bicep
resource gptDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: foundryAccount
  name: 'gpt-4.1-mini-prod'
  sku: {
    name: 'DataZoneStandard'
    capacity: 150
  }
  properties: {
    model: { format: 'OpenAI', name: 'gpt-4.1-mini', version: '2025-04-14' }
    <BLANK_1>: 'NoAutoUpgrade'
    <BLANK_2>: 'cobalt-maritime-rai'
  }
}
```

- **A.** <BLANK_1>: autoPatchMode   |   <BLANK_2>: contentFilterId
- **B.** <BLANK_1>: versionUpgradeOption   |   <BLANK_2>: raiPolicyName
- **C.** <BLANK_1>: releaseChannel   |   <BLANK_2>: firewallProfileName
- **D.** <BLANK_1>: modelFreeze   |   <BLANK_2>: guardrailEndpoint

**Correct Answer:** `B`

**Why It Wins:** On Microsoft.CognitiveServices/accounts/deployments, versionUpgradeOption ('NoAutoUpgrade', 'OnceNewDefaultVersionAvailable', or 'OnceCurrentVersionExpired') controls automatic model version upgrades, and raiPolicyName binds the deployment to a named Responsible AI content filter policy.

**Distractor Eliminations:**
- **A fails:** autoPatchMode and contentFilterId are not valid ARM/Bicep deployment properties.
- **C fails:** releaseChannel and firewallProfileName do not exist on CognitiveServices deployment resources.
- **D fails:** modelFreeze and guardrailEndpoint are fabricated property names.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `Microsoft.CognitiveServices accounts deployments Bicep versionUpgradeOption raiPolicyName`  
> Target: *ARM / Bicep Template Reference — Microsoft.CognitiveServices/accounts/deployments*  
> Verified Symbol: `properties.versionUpgradeOption = 'NoAutoUpgrade' | properties.raiPolicyName = '<policy>'`  
> Strategy Note: Open Learn ONLY when two Bicep/SDK property names look equally plausible — skip conceptual prose and jump straight to the Properties table.

*Microsoft Learn Reference Topic:* Configure model deployments in Bicep: versionUpgradeOption and raiPolicyName (D1.7)

---
### Q09 · Objective `D1.6` · Single-Select

An insurance analytics team must reclassify and summarize 2.4 million archived maritime claim transcripts overnight every Sunday. Interactive sub-second latency is not required as long as jobs finish within 24 hours, and the workload must not compete with weekday live chat TPM quota while cutting token spend by roughly 50%. Which deployment option should you choose?

**Key Constraints:** `2.4 million archived transcripts overnight` · `finish within 24 hours` · `must not compete with live TPM quota` · `cut token spend by ~50%`

- **A.** Provision 10x Global PTUs all week just to absorb Sunday night's archival job.
- **B.** Send 2.4 million synchronous requests sequentially through the live customer-facing Standard chat deployment.
- **C.** Use the Voice Live API WebSocket to read transcripts aloud and re-transcribe them.
- **D.** Global Batch (or Data Zone Batch) deployment processing asynchronous JSONL batch files with a 24-hour completion SLA and separate batch quota.

**Correct Answer:** `D`

**Why It Wins:** Azure OpenAI / Foundry Batch deployments (Global Batch or Data Zone Batch) are purpose-built for massive asynchronous JSONL workloads: they offer ~50% lower token pricing, a separate batch quota pool isolated from live traffic, and a 24-hour turnaround target.

**Distractor Eliminations:**
- **A fails:** Paying hourly PTUs 24/7 for a once-a-week overnight batch job wastes massive budget.
- **B fails:** Sending millions of synchronous calls over the live chat deployment triggers HTTP 429 throttling and disrupts live users.
- **C fails:** Voice Live API is for real-time low-latency conversational audio, not bulk text analytics.

*Microsoft Learn Reference Topic:* Choose deployment options: Global Batch and Data Zone Batch vs Standard and PTU (D1.6)

---
### Q10 · Objective `D1.1` · Single-Select

A defense-contractor software engineering team needs an AI assistant that reviews Python and C++ pull request diffs for memory leaks and SQL injection flaws inside an air-gapped developer workstation environment with modest local GPU memory (16 GB VRAM) and zero external cloud egress. Which model category fits best?

**Key Constraints:** `Python and C++ PR diffs` · `air-gapped workstation` · `16 GB VRAM` · `zero external egress`

- **A.** A cloud-only 600B-parameter frontier model accessed over Global Standard public HTTPS.
- **B.** An Azure AI Speech Custom Neural Voice endpoint.
- **C.** A quantized code-capable Small Language Model (SLM) packaged for local ONNX / Foundry Local execution within the 16 GB VRAM envelope.
- **D.** A cloud Sora video synthesis deployment.

**Correct Answer:** `C`

**Why It Wins:** An air-gapped 16 GB VRAM workstation with zero cloud egress requires a compact, quantized code-capable SLM running locally via ONNX Runtime / Foundry Local.

**Distractor Eliminations:**
- **A fails:** Cloud-only Global Standard endpoints violate zero external egress and cannot run inside an air-gapped machine.
- **B fails:** Speech endpoints synthesize audio rather than analyzing source code diffs.
- **D fails:** Sora generates video rather than reviewing Python and C++ code.

*Microsoft Learn Reference Topic:* Choose an appropriate model for code tasks and edge/SLM constraints (D1.1)

---
### Q11 · Objective `D1.10` · Multi-Select (Choose TWO)

Three days after a minor model version update rolled out to your production maritime compliance assistant, HTTP status codes remain 200 OK and latency is unchanged, yet legal reviewers notice subtle citation omissions and rising verbosity. Choose TWO operational controls that detect and prevent this silent quality drift.

**Key Constraints:** `HTTP 200 OK unchanged` · `subtle citation omissions` · `silent quality drift` · `Choose TWO`

- **A.** Enable continuous online evaluation sampling in Microsoft Foundry (tracking Groundedness, Relevance, and output token ratios) wired to Azure Monitor alerts on score degradation.
- **B.** Monitor only HTTP 500 error counts in Azure Load Balancer.
- **C.** Pin regulated production deployments to NoAutoUpgrade and run golden-dataset regression evaluations before promoting any new model snapshot.
- **D.** Increase the model temperature to 1.4 to encourage shorter summaries.
- **E.** Disable Application Insights tracing to avoid paying for evaluation telemetry.

**Correct Answer:** `A, C`

**Why It Wins:** Silent semantic drift occurs even when HTTP 200 and latency look healthy; continuous online Foundry evaluators detect groundedness/relevance drops in production traffic, while NoAutoUpgrade + golden-dataset regression checks prevent unvetted model snapshots from silently changing production outputs.

**Distractor Eliminations:**
- **B fails:** HTTP 500 counters remain zero during semantic quality drift.
- **D fails:** Raising temperature increases randomness and fabrication risk rather than fixing citation omissions.
- **E fails:** Disabling tracing blinds operations to both drift and token regressions.

*Microsoft Learn Reference Topic:* Monitor model drift, continuous evaluation, and upgrade governance (D1.10)

---
### Q12 · Objective `D1.11` · Single-Select

Your Foundry IQ indexer run reports Status: Success with 0 failed documents after ingesting 300-page maritime chemical-safety manuals, yet queries targeting Appendix G at the end of every manual return zero hits. What is the most likely ingestion diagnostic cause to inspect first?

**Key Constraints:** `Status: Success with 0 failed documents` · `300-page manuals` · `Appendix G at the end returns zero hits`

- **A.** Inspect indexer execution warnings for document character/size truncation limits (such as SKU max extracted character caps) that silently clipped the tail of 300-page PDFs while still marking the document succeeded.
- **B.** Replace Managed Identity with an API key so the indexer reads further into PDF files.
- **C.** Lower the chat model's frequency_penalty to -1.0.
- **D.** Enable CORS on the Azure Blob Storage container.

**Correct Answer:** `A`

**Why It Wins:** Azure AI Search / Foundry IQ indexers emit non-fatal truncation warnings when oversized PDFs exceed the service tier's extracted character limit, causing the run to report 'Success' with 0 errors while silently dropping trailing appendices.

**Distractor Eliminations:**
- **B fails:** Authentication method does not change indexer character extraction limits.
- **C fails:** LLM sampling parameters cannot recover text that was truncated during ingestion.
- **D fails:** Blob CORS rules only affect browser cross-origin calls, not server-side indexers.

*Microsoft Learn Reference Topic:* Diagnose Foundry IQ indexer warnings and document truncation limits (D1.11)

---
### Q13 · Objective `D1.14` · Single-Select

Your Responsible AI governance committee asks for a structured, side-by-side comparison of two candidate Foundry models across task accuracy, groundedness, safety defect rates, and latency before approving production launch, along with documented intended use and limitations. Which Foundry workflow delivers this evidence?

**Key Constraints:** `side-by-side comparison of two models` · `accuracy, groundedness, safety, latency` · `documented intended use and limitations`

- **A.** Read only marketing blog summaries and pick whichever model has the newest release date.
- **B.** Run Foundry Evaluation & Model Benchmarks on your domain dataset with both quality and safety evaluators, compare scorecards side-by-side, and publish a model/system Transparency Note documenting capabilities, limits, and mitigation controls.
- **C.** Deploy both models directly to 100% of external customers without guardrails and see which gets fewer support complaints.
- **D.** Use Azure Advisor Cost Recommendations as a substitute for Responsible AI safety evaluations.

**Correct Answer:** `B`

**Why It Wins:** Microsoft Foundry Evaluation and Model Benchmarks produce objective side-by-side quality, groundedness, safety, and latency scorecards on your real domain dataset, paired with Responsible AI Transparency Notes documenting intended use, limitations, and mitigations.

**Distractor Eliminations:**
- **A fails:** Marketing summaries do not measure domain-specific groundedness or safety defect rates.
- **C fails:** Unvetted production rollouts without guardrails violate Responsible AI release governance.
- **D fails:** Azure Advisor Cost Recommendations do not evaluate AI quality, fabrication, or safety risks.

*Microsoft Learn Reference Topic:* Responsible AI instrumentation, Foundry Benchmarks, and Transparency Notes (D1.14)

---
### Q14 · Objective `D1.8` · Multi-Select (Choose TWO)

You are hardening a GitHub Actions LLMOps pipeline that promotes Foundry agents and Bicep infrastructure from Staging to Production. Choose TWO best practices that prevent unapproved or degraded changes from reaching Production.

**Key Constraints:** `GitHub Actions LLMOps` · `Staging to Production promotion` · `prevent degraded changes` · `Choose TWO`

- **A.** Reuse one Subscription Owner service principal secret across Dev, Staging, and Production for simplicity.
- **B.** Use separate Entra ID OIDC Federated Credentials scoped per environment (Staging vs Production) combined with GitHub Environment required reviewers before Production deploy.
- **C.** Allow developers to hot-edit production agent instructions directly in the Foundry Portal without committing to Git.
- **D.** Skip evaluation runs on minor prompt wording tweaks to save CI minutes.
- **E.** Gate every release on automated evaluation thresholds (for example Groundedness >= 4.2/5, Tool Call Accuracy >= 95%, and zero Critical safety failures) before promoting immutable versioned agent manifests.

**Correct Answer:** `B, E`

**Why It Wins:** Per-environment OIDC workload identities with required reviewers isolate blast radius and enforce human release governance, while automated evaluation threshold gates stop prompt or tool regressions before immutable agent manifests reach Production.

**Distractor Eliminations:**
- **A fails:** Shared Owner secrets violate least privilege and passwordless OIDC best practices.
- **C fails:** Manual Portal edits cause configuration drift and bypass Git version control and CI gates.
- **D fails:** Small prompt wording changes frequently trigger major regressions in tool selection or groundedness.

*Microsoft Learn Reference Topic:* Harden Foundry CI/CD promotion pipelines with OIDC and automated evaluation gates (D1.8)

---

## D2 — Implement Generative AI & Agent Solutions

### Q15 · Objective `D2.1` · Single-Select

A maritime logistics startup wants to evaluate an open-weights partner model (such as Mistral Large or Meta Llama) inside Microsoft Foundry with pure pay-per-token billing, zero GPU VM management, and the same unified inference SDK pattern used for Azure OpenAI models. Which deployment option should they select in the Foundry Model Catalog?

**Key Constraints:** `open-weights partner model` · `pay-per-token billing` · `zero GPU VM management`

- **A.** Managed Compute online endpoint backed by dedicated NC-series GPU virtual machines billed 24/7.
- **B.** Provision an Azure Kubernetes Service cluster manually and compile CUDA kernels from source.
- **C.** Serverless API (Models-as-a-Service / Foundry Models pay-as-you-go deployment) backed by unified Foundry inference.
- **D.** Upload raw model safetensors weights into an Azure AI Search index.

**Correct Answer:** `C`

**Why It Wins:** Microsoft Foundry Serverless API / Models-as-a-Service deployments host partner and open-weights models with pay-per-token billing, zero GPU VM lifecycle overhead, and unified SDK consumption.

**Distractor Eliminations:**
- **A fails:** Managed Compute bills hourly for dedicated GPU VMs and requires SKU/scaling management.
- **B fails:** Self-managed AKS GPU clusters add heavy infrastructure and operational maintenance.
- **D fails:** Azure AI Search indexes documents and vectors, not model weight inference runtimes.

*Microsoft Learn Reference Topic:* Deploy partner and open-weights models via Foundry Serverless API vs Managed Compute (D2.1)

---
### Q16 · Objective `D2.6` · Python / Bicep Code Completion

Your Python application connects to a Microsoft Foundry project and must dynamically resolve the project's default Azure AI Search connection without hardcoding search URLs or API keys in application code. Complete the two missing SDK pieces.

**Key Constraints:** `dynamically resolve default Azure AI Search connection` · `azure-ai-projects v2` · `no hardcoded search URLs`

```python
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import <BLANK_1>

project = AIProjectClient(
    endpoint=os.environ["PROJECT_ENDPOINT"],
    credential=DefaultAzureCredential(),
)
search_conn = project.connections.<BLANK_2>(
    connection_type=ConnectionType.AZURE_AI_SEARCH
)
```

- **A.** <BLANK_1>: SearchCredential   |   <BLANK_2>: fetch_secret_key
- **B.** <BLANK_1>: IndexBinding   |   <BLANK_2>: open_socket
- **C.** <BLANK_1>: BlobStorageType   |   <BLANK_2>: download_connection
- **D.** <BLANK_1>: ConnectionType   |   <BLANK_2>: get_default

**Correct Answer:** `D`

**Why It Wins:** In azure-ai-projects v2, project.connections.get_default(connection_type=ConnectionType.AZURE_AI_SEARCH) resolves the project's linked default Foundry IQ / Azure AI Search connection cleanly using Entra ID without hardcoded URLs or keys.

**Distractor Eliminations:**
- **A fails:** SearchCredential and fetch_secret_key are not valid azure-ai-projects connection discovery methods.
- **B fails:** IndexBinding and open_socket do not exist in azure.ai.projects.models.
- **C fails:** BlobStorageType is for storage, not Azure AI Search connection lookup.

*Microsoft Learn Reference Topic:* Resolve Foundry project connections dynamically with AIProjectClient (D2.6)

---
### Q17 · Objective `D2.5` · Python / Bicep Code Completion

Your web dashboard streams live voyage-briefing text from the OpenAI Responses API so bridge officers see the first words within 400 ms, while backend telemetry still captures exact final token usage when generation finishes. Complete the streaming event checks.

**Key Constraints:** `OpenAI Responses API streaming` · `incremental text delta` · `capture final token usage`

```python
stream = openai_client.responses.create(
    model="gpt-4.1-mini",
    input=briefing_prompt,
    stream=True,
)
for event in stream:
    if event.type == "<BLANK_1>":
        print(event.delta, end="", flush=True)
    elif event.type == "<BLANK_2>":
        record_usage(event.response.usage)
```

- **A.** <BLANK_1>: response.output_text.delta   |   <BLANK_2>: response.completed
- **B.** <BLANK_1>: chat.chunk.word   |   <BLANK_2>: stream.eof_tokens
- **C.** <BLANK_1>: completion.token.push   |   <BLANK_2>: billing.finalized
- **D.** <BLANK_1>: message.delta.string   |   <BLANK_2>: socket.closed

**Correct Answer:** `A`

**Why It Wins:** Responses API server-sent events emit incremental text tokens on event.type == 'response.output_text.delta' (via event.delta) and deliver the complete response object including token usage on event.type == 'response.completed'.

**Distractor Eliminations:**
- **B fails:** chat.chunk.word and stream.eof_tokens are fabricated event names.
- **C fails:** completion.token.push and billing.finalized do not exist in the Responses API event schema.
- **D fails:** message.delta.string and socket.closed are not Responses API streaming event types.

*Microsoft Learn Reference Topic:* Stream Responses API output deltas and usage events in Python (D2.5)

---
### Q18 · Objective `D2.13` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

A maritime medical-evacuation triage API calls the Responses API to extract a strict Pydantic schema (MedEvacOrder). Strict privacy policy forbids retaining request/response state server-side on the Responses endpoint, AND output length must be hard-capped to prevent runaway JSON tokens. Complete the two missing parameters.

**Key Constraints:** `forbids retaining state server-side` · `hard-capped output length` · `Responses API responses.parse`

```python
resp = openai_client.responses.parse(
    model="gpt-4.1-mini",
    input=patient_handoff,
    text_format=MedEvacOrder,
    <BLANK_1>=False,
    <BLANK_2>=600,
)
order = resp.output_parsed
```

- **A.** <BLANK_1>: persist_thread   |   <BLANK_2>: max_tokens
- **B.** <BLANK_1>: retain_logs   |   <BLANK_2>: completion_limit
- **C.** <BLANK_1>: store   |   <BLANK_2>: max_output_tokens
- **D.** <BLANK_1>: cache_state   |   <BLANK_2>: token_ceiling

**Correct Answer:** `C`

**Why It Wins:** In the Responses API, store=False disables server-side response state persistence for strict privacy/stateless execution, and max_output_tokens (replacing legacy max_tokens) caps total generated output tokens cleanly.

**Distractor Eliminations:**
- **A fails:** persist_thread is invalid and max_tokens belongs to legacy Chat Completions rather than the Responses API.
- **B fails:** retain_logs and completion_limit are not valid Responses API parameters.
- **D fails:** cache_state and token_ceiling do not exist in the OpenAI Responses API SDK.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `Azure OpenAI Responses API parameters store false max_output_tokens text_format`  
> Target: *Azure OpenAI Responses API Reference — Create a Model Response*  
> Verified Symbol: `store=False (no server-side state persistence) + max_output_tokens (Responses API cap)`  
> Strategy Note: Open Learn immediately when a code question pits legacy Chat Completions parameter names (max_tokens) against Responses API names (max_output_tokens, store).

*Microsoft Learn Reference Topic:* Responses API stateless privacy (store=False), text_format, and max_output_tokens (D2.13)

---
### Q19 · Objective `D2.2` · Sequence / Ordering

You are architecting a high-stakes maritime compliance RAG pipeline where every returned claim must carry a verified SOP chunk citation and ungrounded claims must be intercepted before reaching officers. Select the correct end-to-end execution order.

**Key Constraints:** `verified SOP chunk citation` · `intercept ungrounded claims` · `correct execution order`

- **A.** 1. Generate unconstrained answer -> 2. Search Foundry IQ afterward -> 3. Strip chunk IDs -> 4. Return to officer.
- **B.** 1. Rewrite query & apply user RBAC pre-filter -> 2. Retrieve top-k chunks via Hybrid + Semantic Search with source IDs -> 3. Assemble bounded context prompt requiring inline citations & abstention -> 4. Verify Groundedness/citations before returning final response.
- **C.** 1. Verify Groundedness first -> 2. Skip retrieval -> 3. Assemble empty prompt -> 4. Run OCR during user turn.
- **D.** 1. Retrieve unfiltered cross-tenant chunks -> 2. Generate answer -> 3. Apply RBAC filter only to UI CSS -> 4. Skip verification.

**Correct Answer:** `B`

**Why It Wins:** A production citation-verified RAG pipeline first applies query rewriting and RBAC pre-filtering, retrieves hybrid+semantic evidence with source IDs, prompts with explicit citation and abstention constraints inside a token budget, and runs post-generation groundedness/citation verification before delivery.

**Distractor Eliminations:**
- **A fails:** Generating before retrieval causes pure parametric hallucination and stripping chunk IDs destroys provenance.
- **C fails:** You cannot verify groundedness before retrieving evidence or generating an answer.
- **D fails:** Retrieving unfiltered cross-tenant chunks leaks confidential data directly into the prompt context.

*Microsoft Learn Reference Topic:* Design end-to-end production RAG retrieval, grounding, and citation verification (D2.2)

---
### Q20 · Objective `D2.7` · Single-Select

A maritime engineering group built a specialized stability-calculation agent in Python using Microsoft Agent Framework that executes a compiled C/Rust hydrostatic solver binary alongside custom retry state machines. They want Microsoft Foundry to manage container scaling, Entra ID identity, versioning, and OpenTelemetry tracing without switching to a prompt-only template. Which Foundry Agent model should they deploy?

**Key Constraints:** `compiled C/Rust hydrostatic solver binary` · `custom Agent Framework state machine` · `Foundry-managed container scaling and identity`

- **A.** A declarative Prompt Agent with only a system prompt string and no custom runtime container.
- **B.** A static Azure AI Translator glossary file.
- **C.** A one-shot Azure AI Document Intelligence prebuilt-receipt call.
- **D.** A Microsoft Foundry Hosted Agent (containerized custom agent runtime hosted inside Foundry Agent Service).

**Correct Answer:** `D`

**Why It Wins:** Foundry Hosted Agents run your custom containerized code (including Agent Framework graphs and native C/Rust binaries) directly on Foundry-managed infrastructure with built-in scaling, Entra ID identity, versioning, and tracing.

**Distractor Eliminations:**
- **A fails:** Declarative Prompt Agents are ideal for configuration-first prompt + managed-tool workflows, not arbitrary compiled native binaries inside a custom runtime.
- **B fails:** Translator glossaries only map terminology during translation.
- **C fails:** Document Intelligence prebuilt-receipt extracts retail receipts, not ship stability calculations.

*Microsoft Learn Reference Topic:* Choose between Prompt Agents, Hosted Agents, and App-Managed Agents (D2.7)

---
### Q21 · Objective `D2.8` · Python / Bicep Code Completion

You are invoking a versioned Foundry Agent named 'cobalt-vessel-advisor' across multiple follow-up turns in Python (`azure-ai-projects` v2) so conversation state persists cleanly across turns without resending old messages. Complete the two missing calls.

**Key Constraints:** `versioned Foundry Agent` · `persist conversation state across turns` · `azure-ai-projects v2`

```python
openai_client = project_client.get_openai_client()
conv = openai_client.<BLANK_1>.create()
resp = openai_client.responses.create(
    conversation=conv.id,
    input="Check fuel pump pressure limits on Hull 07.",
    <BLANK_2>={"agent_reference": {"name": "cobalt-vessel-advisor", "type": "agent_reference"}},
)
```

- **A.** <BLANK_1>: conversations   |   <BLANK_2>: extra_body
- **B.** <BLANK_1>: sessions_v1   |   <BLANK_2>: agent_header
- **C.** <BLANK_1>: assistants   |   <BLANK_2>: system_target
- **D.** <BLANK_1>: chat_rooms   |   <BLANK_2>: metadata_agent

**Correct Answer:** `A`

**Why It Wins:** In azure-ai-projects v2 with the OpenAI Responses API, openai_client.conversations.create() initializes a persistent server-side conversation ID and extra_body passes the Foundry agent_reference cleanly to responses.create().

**Distractor Eliminations:**
- **B fails:** sessions_v1 and agent_header are not valid SDK attributes.
- **C fails:** assistants belongs to the legacy v1 Assistants API rather than v2 Conversations + Responses.
- **D fails:** chat_rooms and metadata_agent do not exist in the OpenAI/Foundry Python SDK.

*Microsoft Learn Reference Topic:* Invoke versioned Foundry agents with persistent conversations in SDK v2 (D2.8)

---
### Q22 · Objective `D2.9` · Multi-Select (Choose TWO)

Your Foundry Maintenance Agent uses two external tools: an internal OpenAPI 3.0 Work-Order REST API and Web IQ (Grounding with Bing Search) to check public Coast Guard weather advisories. Choose TWO security and grounding controls you must configure.

**Key Constraints:** `OpenAPI 3.0 internal REST API` · `Web IQ public weather advisories` · `security and grounding controls` · `Choose TWO`

- **A.** Paste a permanent admin API key directly into the public OpenAPI YAML description field.
- **B.** Disable all safety guardrails when Web IQ is attached because public web pages are pre-verified.
- **C.** Authenticate the internal OpenAPI 3.0 tool via a Foundry Managed Identity / Entra ID OAuth project connection instead of embedding static bearer tokens in the OpenAPI spec.
- **D.** Keep Prompt Shields for Document/indirect attacks enabled on Web IQ responses and require URL citations so poisoned public web pages cannot hijack the internal Work-Order tool.
- **E.** Expose the internal Work-Order REST API anonymously on the public internet so Web IQ can crawl it.

**Correct Answer:** `C, D`

**Why It Wins:** Binding internal OpenAPI tools through Entra ID / Managed Identity project connections prevents secret leakage, and enforcing Document Prompt Shields plus URL citations over Web IQ prevents indirect prompt injection from external web pages from triggering mutating internal tools.

**Distractor Eliminations:**
- **A fails:** Hardcoding admin keys in OpenAPI specs leaks credentials to everyone with read access.
- **B fails:** Public web content is untrusted and a primary vector for indirect prompt injection (XPIA).
- **E fails:** Exposing internal ERP endpoints anonymously creates a critical external security breach.

*Microsoft Learn Reference Topic:* Secure OpenAPI 3.0 tools and Web IQ grounding in Foundry Agent Service (D2.9)

---
### Q23 · Objective `D2.9` · Single-Select

Six engineering squads maintain 40 different Microsoft Foundry agents that all need governed, auditable access to a shared set of enterprise MCP servers (ERP inventory, maritime telemetry, HR scheduling) with centralized Entra ID authorization and consistent approval policies. What Foundry capability eliminates per-agent duplicate tool wiring?

**Key Constraints:** `40 Foundry agents across 6 squads` · `shared enterprise MCP servers` · `centralized Entra ID and approval policies`

- **A.** Copy-paste raw local stdio Python subprocess scripts onto every developer's laptop.
- **B.** Microsoft Foundry Toolboxes / Tool Catalog registering governed MCP servers once with Entra ID connections and reusable approval rules.
- **C.** Store tool JSON schemas inside a shared Word document on SharePoint.
- **D.** Combine all 40 agents into a single 50,000-word monolithic system prompt.

**Correct Answer:** `B`

**Why It Wins:** Foundry Toolboxes and the Tool Catalog centralize MCP server registration, Entra ID authentication, RBAC visibility, and tool approval policies so all 40 agents consume governed tools dynamically without duplicated configuration.

**Distractor Eliminations:**
- **A fails:** Local stdio scripts do not scale across 40 cloud agents and lack centralized Entra ID auditability.
- **C fails:** A Word document cannot expose executable MCP endpoints or enforce runtime approval policies.
- **D fails:** A monolithic prompt destroys separation of concerns and does not provide governed MCP execution.

*Microsoft Learn Reference Topic:* Centralize MCP governance across agents with Foundry Toolboxes (D2.9)

---
### Q24 · Objective `D2.10` · Single-Select

You are designing a multi-agent Maritime Casualty Investigation system with four specialist agents (Weather Analyst, Hull Salvage Engineer, Marine Insurance Reviewer, Regulatory Counsel). Unlike fixed linear pipelines, the exact sequence of specialists needed cannot be predicted ahead of time and must adapt dynamically using a shared task ledger as new evidence emerges. Which multi-agent orchestration topology should you choose?

**Key Constraints:** `exact sequence cannot be predicted ahead of time` · `adapt dynamically` · `shared task ledger`

- **A.** Rigid fixed-order Sequential pipeline that always runs Weather -> Salvage -> Insurance -> Legal regardless of findings.
- **B.** Single ungrounded LLM prompt with no tools or specialist agents.
- **C.** Static Blob Storage batch copy pipeline.
- **D.** Magentic (Manager-led Hub-and-Spoke with dynamic task & progress ledger) orchestration in Microsoft Agent Framework.

**Correct Answer:** `D`

**Why It Wins:** Magentic orchestration uses a central manager maintaining a dynamic task and progress ledger to plan, delegate, re-plan, and invoke whichever specialist agents are required as open-ended investigation facts evolve.

**Distractor Eliminations:**
- **A fails:** Sequential pipelines hardcode a fixed linear order and cannot dynamically re-plan when unexpected evidence requires revisiting an earlier specialist.
- **B fails:** A single ungrounded prompt lacks specialized tool isolation and multi-agent task tracking.
- **C fails:** Blob copy pipelines do not perform multi-agent reasoning.

*Microsoft Learn Reference Topic:* Select multi-agent topologies: Sequential, Concurrent, Handoff, Group Chat, and Magentic (D2.10)

---
### Q25 · Objective `D2.10` · Python / Bicep Code Completion

Cobalt's Port Logistics Coordinator agent in Microsoft Foundry must discover and delegate customs-bond verification to an external partner organization's remote agent over the Agent2Agent (A2A) protocol using Entra ID auth. Complete the well-known discovery metadata path and the outgoing Foundry tool type.

**Key Constraints:** `external partner organization remote agent` · `Agent2Agent (A2A) protocol` · `well-known discovery metadata path`

```python
# Partner agent publishes its discovery card at:
# https://customs-partner.example.com<BLANK_1>

coordinator_tools = [
    {
        "type": "<BLANK_2>",
        "project_connection_id": os.environ["PARTNER_A2A_CONN_ID"],
    }
]
```

- **A.** <BLANK_1>: /mcp/tools.yaml   |   <BLANK_2>: file_search
- **B.** <BLANK_1>: /robots.txt   |   <BLANK_2>: code_interpreter
- **C.** <BLANK_1>: /.well-known/agent-card.json   |   <BLANK_2>: a2a_preview (or a2a)
- **D.** <BLANK_1>: /api/v1/openapi.xml   |   <BLANK_2>: bing_grounding

**Correct Answer:** `C`

**Why It Wins:** The A2A (Agent2Agent) protocol standardizes cross-boundary agent capability discovery via /.well-known/agent-card.json and delegates remote agent tasks using Foundry's outgoing A2A tool wired to an authenticated project connection.

**Distractor Eliminations:**
- **A fails:** MCP is agent-to-tool and file_search retrieves vector-store files rather than delegating to remote agents.
- **B fails:** robots.txt is for web crawlers and code_interpreter runs local Python sandboxes.
- **D fails:** openapi.xml and bing_grounding do not implement A2A Agent Card discovery.

*Microsoft Learn Reference Topic:* Cross-boundary agent discovery and delegation with A2A Agent Cards (D2.10)

---
### Q26 · Objective `D2.11` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

Your semi-autonomous Fleet Dispatch Agent connects to an MCP server offering `get_vessel_position` (safe read-only) and `reroute_vessel_course` (high-risk mutating action). You want `get_vessel_position` to run autonomously while `reroute_vessel_course` pauses for human officer sign-off, then resumes once approved. Complete the approval configuration and resume item type.

**Key Constraints:** `safe read-only autonomous` · `high-risk mutating pauses for human sign-off` · `resume once approved`

```python
mcp_tool = {
    "type": "mcp",
    "server_label": "fleet_dispatch",
    "server_url": os.environ["MCP_URL"],
    "<BLANK_1>": {
        "never": {"tool_names": ["get_vessel_position"]},
        "always": {"tool_names": ["reroute_vessel_course"]},
    },
}
# After officer approves pending req.id:
resume_input = [{"type": "<BLANK_2>", "approval_request_id": req.id, "approve": True}]
```

- **A.** <BLANK_1>: require_approval   |   <BLANK_2>: mcp_approval_response
- **B.** <BLANK_1>: human_gate   |   <BLANK_2>: function_call_resume
- **C.** <BLANK_1>: approval_policy_mode   |   <BLANK_2>: tool_override_ack
- **D.** <BLANK_1>: block_writes   |   <BLANK_2>: assistant_confirm

**Correct Answer:** `A`

**Why It Wins:** Foundry's MCP tool definition uses require_approval (supporting per-tool 'never' and 'always' allow/gate lists) to pause only on high-risk actions, and the application resumes execution by submitting an input item with type='mcp_approval_response', approval_request_id, and approve=True/False.

**Distractor Eliminations:**
- **B fails:** human_gate and function_call_resume are not valid MCP approval schema fields.
- **C fails:** approval_policy_mode and tool_override_ack do not exist in the Responses/Foundry MCP specification.
- **D fails:** block_writes and assistant_confirm are fabricated field names.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `Microsoft Foundry MCP tool require_approval never always mcp_approval_response`  
> Target: *Connect to Model Context Protocol (MCP) servers — Tool Approval Controls*  
> Verified Symbol: `require_approval: {'never': {'tool_names': [...]}, 'always': {'tool_names': [...]}} + type: 'mcp_approval_response'`  
> Strategy Note: Open Learn for 30 seconds whenever a question tests exact JSON payload keys for HITL resume items — never guess between mcp_approval_response and function_call_output.

*Microsoft Learn Reference Topic:* Configure per-tool MCP human-in-the-loop approvals and resume payloads (D2.11)

---
### Q27 · Objective `D2.14` · Multi-Select (Choose TWO)

You are implementing a Generator -> Critic self-critique reflection loop to improve the accuracy of complex maritime environmental-impact filings. In early testing, the Critic kept requesting minor style tweaks indefinitely, burning 14x expected tokens. Choose TWO safeguards that make reflection loops production-safe.

**Key Constraints:** `Generator -> Critic reflection loop` · `infinite tweak loops burning 14x tokens` · `production-safe safeguards` · `Choose TWO`

- **A.** Enforce a strict hard iteration ceiling (such as max_iterations=2 or 3) paired with an explicit structured pass/score convergence exit condition.
- **B.** Allow unlimited retries until the Critic outputs the exact string 'perfect' at temperature 1.3.
- **C.** Have the Critic modify the Generator's system prompt dynamically without logging diffs.
- **D.** Run deterministic schema, regex, and policy checks outside the LLM loop before triggering another expensive Critic LLM turn, escalating to human review if retries exhaust.
- **E.** Remove the rubric criteria so the Critic approves every draft solely on length.

**Correct Answer:** `A, D`

**Why It Wins:** Production reflection loops require bounded iteration caps plus structured rubric convergence checks to prevent runaway token spend, alongside deterministic non-LLM validators (schema/policy rules) and clean human escalation when the retry budget expires.

**Distractor Eliminations:**
- **B fails:** Unbounded loops with high temperature guarantee runaway latency and cost spikes.
- **C fails:** Unlogged prompt self-mutation breaks auditability and reproducibility.
- **E fails:** Checking length alone defeats the accuracy purpose of self-critique.

*Microsoft Learn Reference Topic:* Implement bounded model reflection and self-critique loops safely (D2.14)

---
### Q28 · Objective `D2.16` · Single-Select

A maritime operations platform handles two kinds of traffic: hard regulatory interlock validation (which must be 100% deterministic with zero probabilistic variance) and natural-language engineering queries ranging from simple glossary lookups to intricate multi-variable propulsion failures. How should you orchestrate models and rules?

**Key Constraints:** `100% deterministic regulatory interlocks` · `simple lookups vs complex propulsion failures` · `orchestrate models and rules`

- **A.** Ask a single frontier reasoning model to enforce every safety interlock using free-text prompting alone.
- **B.** Route every query randomly across five models using round-robin DNS.
- **C.** Replace the deterministic interlock engine with high-temperature creative prompting.
- **D.** Place a deterministic Python/business rules engine in front of and after model execution for hard safety interlocks, and route natural-language queries through Microsoft Foundry Model Router so simple queries hit an economical SLM while complex faults route dynamically to a stronger reasoning model.

**Correct Answer:** `D`

**Why It Wins:** Hybrid LLM + deterministic rules orchestration reserves non-negotiable safety interlocks for deterministic code, while Microsoft Foundry Model Router dynamically matches each natural-language prompt's complexity to the most cost-effective model.

**Distractor Eliminations:**
- **A fails:** Probabilistic prompts cannot guarantee 100% deterministic compliance on hard safety interlocks.
- **B fails:** Random round-robin sends complex faults to weak models and trivial lookups to expensive models.
- **C fails:** High-temperature prompting increases variance where zero variance is required.

*Microsoft Learn Reference Topic:* Orchestrate hybrid LLM + rules engines and Foundry Model Router (D2.16)

---
### Q29 · Objective `D2.15` · Single-Select

End-to-end latency on your deployed Foundry Maintenance Agent spiked from 1.9 seconds to 9.4 seconds. Opening the distributed OpenTelemetry GenAI trace tree in Foundry Tracing / Application Insights shows: `chat` LLM span = 420 ms, `foundry_iq_search` span = 290 ms, `execute_tool: erp_spare_parts_api` span = 8,410 ms, and `chat` synthesis span = 280 ms. What should you optimize first?

**Key Constraints:** `OpenTelemetry GenAI trace tree` · `LLM span 420 ms` · `execute_tool erp_spare_parts_api 8,410 ms`

- **A.** Purchase 500 additional Provisioned Throughput Units (PTUs) for the LLM deployment immediately.
- **B.** Reduce Foundry IQ top_k from 5 to 1 to save 50 milliseconds.
- **C.** Investigate and optimize the downstream erp_spare_parts_api dependency (database indexing, caching, or connection pooling) because the trace proves 89% of latency comes from that tool span, not model inference.
- **D.** Rewrite the agent's system prompt to be 20 words shorter.

**Correct Answer:** `C`

**Why It Wins:** Span-level latency breakdown in OpenTelemetry GenAI traces isolates bottlenecks objectively: at 8,410 ms out of 9,400 ms, the external ERP tool span accounts for ~89% of wall time, so fixing that backend dependency yields immediate improvement.

**Distractor Eliminations:**
- **A fails:** LLM inference already finishes in 420 ms + 280 ms; buying expensive PTUs will not speed up an 8.4-second ERP API.
- **B fails:** Trimming Foundry IQ top_k saves at most a few milliseconds while risking retrieval recall.
- **D fails:** Shortening the prompt by 20 words has negligible impact on an external 8.4-second tool call.

*Microsoft Learn Reference Topic:* Use OpenTelemetry GenAI span breakdowns to diagnose latency bottlenecks (D2.15)

---
### Q30 · Objective `D2.12` · Multi-Select (Choose TWO)

Your deployed Vessel Booking Agent scores 4.8/5 on Fluency and Coherence, yet 34% of bookings fail end-to-end because the agent frequently calls `cancel_berth` instead of `reschedule_berth` or omits required port-code arguments. Choose TWO actions that directly diagnose and evaluate this failure mode.

**Key Constraints:** `Fluency 4.8/5 yet 34% bookings fail` · `wrong tool and missing arguments` · `Choose TWO`

- **A.** Rely solely on the Coherence evaluator since it already scores 4.8/5.
- **B.** Run Microsoft Foundry agent-specific evaluators — specifically Tool Call Accuracy, Intent Resolution, and Task Adherence — over recorded production trajectories.
- **C.** Perform root-cause error analysis on failed trace spans and tighten the tool JSON schema descriptions, parameter enums, and few-shot tool selection guidance.
- **D.** Remove parameter descriptions from tool schemas so prompts use fewer input tokens.
- **E.** Switch the agent's authentication from Entra ID to an API key.

**Correct Answer:** `B, C`

**Why It Wins:** Text-quality metrics like Fluency/Coherence miss tool-use mistakes; Foundry's agent evaluators (Tool Call Accuracy, Intent Resolution, Task Adherence) quantify execution defects directly, and trace error analysis guides sharper tool descriptions and strict argument schemas.

**Distractor Eliminations:**
- **A fails:** High Fluency/Coherence only means the agent sounds polite while calling the wrong tool.
- **D fails:** Removing parameter descriptions worsens tool argument errors.
- **E fails:** Authentication method does not fix tool-selection reasoning.

*Microsoft Learn Reference Topic:* Evaluate deployed agents (Tool Call Accuracy, Intent Resolution, Task Adherence) and error analysis (D2.4, D2.12)

---

## D3 — Implement Computer Vision & Multimodal Solutions

### Q31 · Objective `D3.1` · Single-Select

Your maritime UI team uses `gpt-image-1.5` in Microsoft Foundry to generate clean schematic equipment icons from text prompts plus a reference style image so the icons drop directly onto dark vessel bridge dashboards without white rectangular backgrounds. Which generation control combination should you configure?

**Key Constraints:** `gpt-image-1.5` · `drop directly onto dark dashboards` · `without white rectangular backgrounds`

- **A.** Set output_format='jpeg' and ask the model in plain text to 'make pixels invisible'.
- **B.** Set background='transparent', output_format='png' (or 'webp'), specify explicit size/quality controls, and pass the reference style image cleanly.
- **C.** Use Azure AI Speech Synthesis with SSML pitch tags to generate transparent icons.
- **D.** Set moderation='off' and force 256-color GIF compression.

**Correct Answer:** `B`

**Why It Wins:** gpt-image-1.5 supports native alpha transparency via background='transparent' when paired with an alpha-capable output_format ('png' or 'webp') alongside explicit resolution and quality controls.

**Distractor Eliminations:**
- **A fails:** JPEG does not support an alpha transparency channel, so transparent backgrounds cannot be saved in JPEG.
- **C fails:** Speech Synthesis generates audio, not images.
- **D fails:** Disabling safety moderation is unsupported/unsafe and 256-color GIF is not a Foundry gpt-image control.

*Microsoft Learn Reference Topic:* Image generation controls with gpt-image-1.5: background, output_format, quality, size (D3.1, D3.5)

---
### Q32 · Objective `D3.3` · Single-Select

A developer invokes `/openai/v1/images/edits` with `gpt-image-1.5` and an RGBA PNG mask to replace only a corroded pressure gauge on a bridge console photo while keeping the rest of the console untouched. Instead, the model regenerates the entire bridge console and leaves the corroded gauge completely unchanged. What caused this bug?

**Key Constraints:** `mask-based inpainting` · `regenerated entire console` · `left corroded gauge unchanged`

- **A.** The RGBA mask's alpha channel is inverted: fully transparent pixels (alpha = 0) mark the region TO EDIT, while opaque pixels (alpha = 255) mark regions TO PRESERVE.
- **B.** The prompt lacked the word 'please' before describing the new pressure gauge.
- **C.** Mask-based editing requires passing a Base64-encoded MP4 video file instead of an RGBA PNG.
- **D.** The developer authenticated with DefaultAzureCredential instead of an API key.

**Correct Answer:** `A`

**Why It Wins:** In Foundry / OpenAI mask-based image editing, transparent pixels (alpha = 0) specify where the model should repaint and opaque pixels (alpha = 255) protect areas to preserve; inverting the alpha channel flips the editable and preserved regions.

**Distractor Eliminations:**
- **B fails:** Politeness words have zero effect on RGBA mask pixel semantics.
- **C fails:** Image inpainting masks must be PNG images with an alpha channel matching the source dimensions, not MP4 video.
- **D fails:** Authentication method does not invert image mask alpha channels.

*Microsoft Learn Reference Topic:* Configure mask-based image inpainting and RGBA alpha conventions (D3.3)

---
### Q33 · Objective `D3.2` · Sequence / Ordering

You are building a Python pipeline using Sora 2 in Microsoft Foundry to generate a 10-second lifeboat-launch training clip from a reference photo and then produce a calmer lighting remix edit. Select the correct asynchronous workflow sequence.

**Key Constraints:** `Sora 2 video generation and remix` · `asynchronous workflow` · `correct sequence`

- **A.** 1. Download MP4 bytes synchronously on the first POST -> 2. Poll status next week -> 3. Skip content moderation -> 4. Remix before generation finishes.
- **B.** 1. Upload prompt to Azure AI Search -> 2. Wait for Blob indexer -> 3. Run TextAnalyticsClient -> 4. Export WAV audio.
- **C.** 1. Submit async POST video generation job (prompt, reference frame, resolution, duration, aspect ratio) -> 2. Poll job status with backoff until succeeded -> 3. Download generated MP4 via generation ID -> 4. Submit targeted edit/remix revision job under enterprise cost caps and safety filters.
- **D.** 1. Call responses.parse with Pydantic video bytes -> 2. Stream raw H.264 frames over SSE -> 3. Disable job polling.

**Correct Answer:** `C`

**Why It Wins:** Sora video generation and editing in Microsoft Foundry runs as an asynchronous job lifecycle: submit the job with platform controls and optional reference media, poll status cleanly until succeeded, retrieve the generated MP4 asset, and iterate via targeted remix/edit jobs under cost and safety guardrails.

**Distractor Eliminations:**
- **A fails:** Video synthesis takes tens of seconds to minutes asynchronously; raw MP4 bytes are never returned inline on the initial POST.
- **B fails:** Azure AI Search and TextAnalyticsClient do not generate or remix videos.
- **D fails:** responses.parse outputs structured JSON text, not binary H.264 video files.

*Microsoft Learn Reference Topic:* Implement asynchronous Sora video generation and editing workflows (D3.2, D3.4, D3.5)

---
### Q34 · Objective `D3.10` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

You are configuring a custom Azure Content Understanding video analyzer (`azure-ai-contentunderstanding`) to split underwater ROV hull-inspection videos into timestamped segments, classify marine-growth severity, and summarize observed weld defects. Complete the two missing schema method/config choices without triggering a modality validation error.

**Key Constraints:** `Content Understanding video analyzer` · `timestamped segments` · `avoid modality validation error`

```python
analyzer = ContentAnalyzer(
    base_analyzer_id="prebuilt-videoSearch",
    config=ContentAnalyzerConfig(
        <BLANK_1>=True,
    ),
    field_schema=ContentFieldSchema(
        fields={
            "growth_severity": ContentFieldDefinition(type="string", method=GenerationMethod.CLASSIFY, enum=["low", "medium", "high"]),
            "weld_defect_summary": ContentFieldDefinition(type="string", method=GenerationMethod.<BLANK_2>),
        }
    ),
)
```

- **A.** <BLANK_1>: enable_ocr_only   |   <BLANK_2>: EXTRACT
- **B.** <BLANK_1>: enable_segment   |   <BLANK_2>: GENERATE
- **C.** <BLANK_1>: split_audio_mono   |   <BLANK_2>: EXTRACT
- **D.** <BLANK_1>: disable_keyframes   |   <BLANK_2>: TRANSCRIBE

**Correct Answer:** `B`

**Why It Wins:** On Azure Content Understanding video analyzers, enable_segment=True activates automatic timestamped video segmentation, and visual/video free-form descriptions MUST use GenerationMethod.GENERATE (or CLASSIFY for enums) because GenerationMethod.EXTRACT is supported only for text/document extraction.

**Distractor Eliminations:**
- **A fails:** GenerationMethod.EXTRACT fails validation on image and video analyzers, and enable_ocr_only is invalid.
- **C fails:** GenerationMethod.EXTRACT is invalid for video modalities and split_audio_mono is not a ContentAnalyzerConfig field.
- **D fails:** GenerationMethod.TRANSCRIBE does not exist and disabling keyframes breaks visual video inspection.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `Azure Content Understanding ContentAnalyzerConfig enable_segment GenerationMethod GENERATE EXTRACT video`  
> Target: *Azure Content Understanding — Field Extraction Methods by Modality*  
> Verified Symbol: `enable_segment=True + GenerationMethod.GENERATE / CLASSIFY (EXTRACT = documents only)`  
> Strategy Note: Open Learn for 30 seconds whenever a question mixes Content Understanding modalities (document vs image/video) with GenerationMethod enums.

*Microsoft Learn Reference Topic:* Configure Azure Content Understanding video segmentation and GenerationMethod (D3.10, D3.11)

---
### Q35 · Objective `D3.13` · Single-Select

A shipyard crane monitoring system inspects 400 camera frames per minute and needs two outputs: (1) deterministic pixel-exact bounding-box coordinates (`x, y, w, h`) around hard-hats and crane hooks in under 200 ms, and (2) rich WCAG-compliant extended accessibility descriptions plus grounded multi-image incident Q&A whenever a safety anomaly is flagged. Which architecture fits best?

**Key Constraints:** `pixel-exact bounding boxes under 200 ms` · `WCAG extended accessibility descriptions` · `grounded multi-image Q&A`

- **A.** Send all 400 frames per minute to a high-effort reasoning model and ask it to guess exact pixel rectangles in prose.
- **B.** Use Azure AI Language NER on raw JPEG binary headers.
- **C.** Use Azure AI Document Intelligence prebuilt-invoice on crane camera frames.
- **D.** Use Azure AI Vision Image Analysis for low-latency deterministic object bounding boxes on every frame, and route flagged multi-image anomalies to a multimodal Foundry LLM (Responses API) for grounded visual Q&A, detailed captions, and WCAG alt-text/extended descriptions.

**Correct Answer:** `D`

**Why It Wins:** Combining Azure AI Vision (fast, deterministic pixel bounding boxes at 400 frames/min) with a multimodal Foundry LLM on flagged events (multi-image visual Q&A, detailed captions, and WCAG alt-text + extended descriptions) delivers both sub-200ms precision and deep visual reasoning at minimal cost.

**Distractor Eliminations:**
- **A fails:** High-effort reasoning models are far too slow and expensive at 400 frames/min and are less reliable for exact pixel coordinates than dedicated Vision object detection.
- **B fails:** Azure AI Language NER analyzes text, not raw JPEG image bytes.
- **C fails:** prebuilt-invoice is trained for financial invoices, not crane safety imagery.

*Microsoft Learn Reference Topic:* Combine Azure AI Vision bounding boxes with multimodal LLM Q&A, captions, and WCAG alt-text (D3.6–D3.9, D3.13)

---
### Q36 · Objective `D3.12` · Single-Select

A marine insurance adjuster uploads a bundled claim packet containing 3 multi-page damage survey PDFs, 8 hull-dent photographs, and a vessel coverage policy, and needs Azure Content Understanding to cross-reference policy exclusions against visual damage evidence in one multi-file reasoning workflow. Which Content Understanding mode should you configure?

**Key Constraints:** `bundled multi-file claim packet` · `cross-reference policy exclusions against hull photos` · `multi-file reasoning`

- **A.** Content Understanding Pro-Mode / GA Agentic Workflow Mode (`config.workflow='agentic'`) supporting multi-step, cross-file multimodal reasoning.
- **B.** Single-task OCR read-only mode processing each photo independently without cross-document context.
- **C.** Azure AI Speech Batch Transcription.
- **D.** A standalone BM25 keyword query with no multimodal extraction.

**Correct Answer:** `A`

**Why It Wins:** Whereas single-task Content Understanding extracts fields from one file in a single pass, Pro-Mode (and its GA successor, Agentic Workflow Mode) performs multi-step, cross-file reasoning across combined documents and images.

**Distractor Eliminations:**
- **B fails:** Single-task mode operates per-file without cross-referencing policy clauses against separate damage photographs.
- **C fails:** Speech Batch Transcription handles audio files, not PDFs and hull photos.
- **D fails:** BM25 keyword search cannot inspect visual hull-dent photographs or reason across policy exclusions.

*Microsoft Learn Reference Topic:* Configure Content Understanding Single-Task vs Pro-Mode / GA Agentic Workflow Mode (D3.12)

---
### Q37 · Objective `D3.15` · Multi-Select (Choose TWO)

External port vendors upload cargo container photos to your multimodal Foundry Inspection Agent. Security flags three risks: unsafe/violent uploads, hidden adversarial instructions printed in tiny low-contrast text on shipping stickers (visual indirect prompt injection), and unverified AI-altered damage photos. Choose TWO defenses to enforce before the image reaches your agent.

**Key Constraints:** `unsafe uploads` · `tiny low-contrast text on stickers` · `unverified altered photos` · `Choose TWO`

- **A.** Screen every uploaded image with the Azure AI Content Safety Image API for harm categories and enforce C2PA provenance metadata / prohibited-symbol visual policy checks.
- **B.** Resize every image to 16x16 pixels so neither attackers nor inspectors can see damage.
- **C.** Trust the uploader's filename extension (.jpg) as proof of image safety and authenticity.
- **D.** Enable only User Prompt Shields on the text box and pass raw images straight to the LLM.
- **E.** Run OCR text extraction on every uploaded image and scan the extracted text through Azure AI Content Safety Prompt Shields (Document attack detection) before passing the image to the multimodal agent.

**Correct Answer:** `A, E`

**Why It Wins:** A defense-in-depth multimodal gatekeeper screens pixels with Content Safety Image API plus C2PA/visual policy checks AND extracts embedded text via OCR into Document Prompt Shields to catch visual indirect prompt injection (XPIA) hidden inside images.

**Distractor Eliminations:**
- **B fails:** Downscaling to 16x16 destroys legitimate cargo inspection detail.
- **C fails:** File extensions provide zero safety, provenance, or prompt-injection protection.
- **D fails:** User Prompt Shields on text input alone will miss adversarial instructions embedded inside pixels.

*Microsoft Learn Reference Topic:* Multimodal Responsible AI: Content Safety Image, Visual XPIA OCR+Prompt Shields, and C2PA (D3.14–D3.16)

---

## D4 — Implement Natural Language Processing & Speech Solutions

### Q38 · Objective `D4.2` · Single-Select

A maritime crew-welfare portal ingests 50,000 monthly survey comments and must deterministically link specific aspect targets (such as 'galley meals', 'satellite Wi-Fi', and 'cabin noise') to granular positive/negative opinions with exact character offsets and predictable per-record pricing, alongside extractive key-sentence summaries. Which Foundry Tool capability fits best?

**Key Constraints:** `link specific aspect targets to opinions` · `exact character offsets` · `predictable per-record pricing`

- **A.** Azure AI Translator Document Translation API.
- **B.** Azure AI Language (`azure-ai-textanalytics`) Sentiment Analysis with Opinion Mining (`show_opinion_mining=True`) paired with Extractive Summarization (or invoked via `language-mcp`).
- **C.** Azure AI Vision Read OCR API.
- **D.** Unconstrained creative prompting on a high-effort reasoning model without character-offset indexing.

**Correct Answer:** `B`

**Why It Wins:** Azure AI Language Sentiment Analysis with Opinion Mining (`show_opinion_mining=True`) deterministically extracts target-assessment opinion pairs with exact character offsets and confidence scores at predictable per-text-record cost, and pairs cleanly with Extractive Summarization.

**Distractor Eliminations:**
- **A fails:** Azure Translator translates text across languages rather than mining target-level sentiment opinions.
- **C fails:** Vision Read OCR extracts text from images, not aspect-based sentiment.
- **D fails:** LLMs cannot guarantee exact deterministic character offsets reliably and cost far more per 50k high-effort calls.

*Microsoft Learn Reference Topic:* Azure AI Language Opinion Mining, NER, PII, Summarization, and language-mcp (D4.1, D4.2)

---
### Q39 · Objective `D4.3` · Multi-Select (Choose TWO)

Cobalt distributes regulatory safety bulletins in 9 languages. Two strict requirements apply: (1) proprietary valve part numbers and mandated IMO safety terms must NEVER be mistranslated during bulk translation, and (2) every translated bulletin must also yield a schema-locked compliance summary tailored to maritime audit categories. Choose TWO techniques to combine.

**Key Constraints:** `proprietary codes never mistranslated` · `9 languages bulk translation` · `schema-locked maritime compliance summary` · `Choose TWO`

- **A.** Translate bulletins twice through random intermediate languages to smooth phrasing.
- **B.** Use Speech-to-Text batch transcription to translate written Word bulletins.
- **C.** Use Azure Translator with Custom Glossaries / Dynamic Dictionary tags (`<mstrans:dictionary>`) or Custom Translator to lock exact maritime terminology and part codes.
- **D.** Strip all part numbers before translation and ask readers to guess them.
- **E.** Customize downstream Foundry LLM outputs using domain-specific few-shot examples, compliance taxonomy instructions, and strict structured outputs (`responses.parse`).

**Correct Answer:** `C, E`

**Why It Wins:** Azure Translator Custom Glossaries / Dynamic Dictionaries guarantee deterministic terminology lock across 9 languages at low cost, while domain-customized few-shot prompting with strict responses.parse produces reliable schema-locked maritime compliance summaries.

**Distractor Eliminations:**
- **A fails:** Double round-trip translation degrades fidelity and corrupts regulatory terminology.
- **B fails:** Speech-to-Text converts audio, not written Word documents.
- **D fails:** Removing part numbers destroys operational safety utility.

*Microsoft Learn Reference Topic:* Azure Translator glossaries and domain-customized LLM compliance outputs (D4.3, D4.4)

---
### Q40 · Objective `D4.5` · Single-Select

An offshore safety archive contains 4,000 recorded 30-minute VHF bridge audio files stored in Azure Blob Storage. Analysts need accurate asynchronous transcription with speaker diarization (identifying Captain vs Pilot vs Tug Master) and word timestamps at the lowest cost, with zero real-time streaming requirement. Which Azure AI Speech transcription mode should you use?

**Key Constraints:** `4,000 recorded 30-minute Blob audio files` · `speaker diarization` · `asynchronous lowest cost`

- **A.** Open 4,000 simultaneous live microphone WebSockets through the Voice Live API.
- **B.** Play every 30-minute audio file over a workstation speaker into real-time SpeechRecognizer.
- **C.** Azure AI Document Intelligence prebuilt-read.
- **D.** Azure AI Speech Batch Transcription API reading directly from Blob Storage SAS/Managed Identity containers with diarization enabled.

**Correct Answer:** `D`

**Why It Wins:** Azure AI Speech Batch Transcription is purpose-built for high-volume asynchronous transcription of archived Blob audio files with speaker diarization, word timestamps, and economical batch throughput (and can also be orchestrated via Azure Speech MCP).

**Distractor Eliminations:**
- **A fails:** Voice Live API is engineered for interactive real-time conversational voice agents, not 4,000 archived recordings.
- **B fails:** Replaying 2,000 hours of audio in real time over speakers wastes weeks and degrades audio quality.
- **C fails:** Document Intelligence prebuilt-read performs OCR on documents and images, not audio transcription.

*Microsoft Learn Reference Topic:* Select Real-Time, Fast, vs Batch Speech-to-Text with diarization (D4.5)

---
### Q41 · Objective `D4.5` · Python / Bicep Code Completion

Your vessel bridge alert pipeline uses Azure AI Speech (`azure-cognitiveservices-speech`) for neural text to speech synthesis so officers hear clear spoken alerts. You must slow down the speaking rate slightly and force vessel identifier `IMO9482` to be pronounced character-by-character instead of as a single garbled word. Complete the SSML method and tag.

**Key Constraints:** `Azure AI Speech neural speech synthesis` · `pronounce character-by-character` · `SSML method`

```python
ssml = '''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
  <voice name="en-US-AndrewMultilingualNeural">
    <prosody rate="-10%">
      Alert for vessel <<BLANK_1> interpret-as="characters">IMO9482</<BLANK_1>>.
    </prosody>
  </voice>
</speak>'''
result = synthesizer.<BLANK_2>(ssml).get()
```

- **A.** <BLANK_1>: spell-code   |   <BLANK_2>: speak_text_async
- **B.** <BLANK_1>: phoneme-raw   |   <BLANK_2>: synthesize_plain
- **C.** <BLANK_1>: say-as   |   <BLANK_2>: speak_ssml_async
- **D.** <BLANK_1>: literal   |   <BLANK_2>: stream_audio_sync

**Correct Answer:** `C`

**Why It Wins:** In W3C SSML supported by Azure AI Speech, <say-as interpret-as="characters"> spells alphanumeric codes character-by-character, and SpeechSynthesizer.speak_ssml_async(ssml) renders SSML markup (whereas speak_text_async would literally read XML angle brackets aloud).

**Distractor Eliminations:**
- **A fails:** spell-code is not a valid SSML tag and speak_text_async ignores SSML markup.
- **B fails:** phoneme-raw and synthesize_plain do not exist in SSML or the Azure Speech SDK.
- **D fails:** literal and stream_audio_sync are fabricated names.

*Microsoft Learn Reference Topic:* Control Azure AI Speech synthesis pronunciation and prosody with SSML (D4.5)

---
### Q42 · Objective `D4.7` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

Offshore technicians upload 20-second engine-room voice notes. Rather than running a live conversational phone call, your backend must classify both the technician's stressed vocal tone AND an abnormal high-pitched turbine bearing whine in the background directly from the raw audio clip in one pass. Complete the multimodal audio payload fields.

**Key Constraints:** `NOT a live conversational call` · `stressed vocal tone AND bearing whine` · `direct raw audio multimodal reasoning`

```python
resp = openai_client.chat.completions.create(
    model="gpt-audio-mini",
    modalities=["text"],
    messages=[{
        "role": "user",
        "content": [
            {"type": "text", "text": "Assess crew urgency from vocal tone and classify background bearing noise."},
            {"type": "<BLANK_1>", "<BLANK_1>": {"data": b64_wav, "<BLANK_2>": "wav"}},
        ],
    }],
)
```

- **A.** <BLANK_1>: input_audio   |   <BLANK_2>: format
- **B.** <BLANK_1>: voice_live_vad   |   <BLANK_2>: codec_stream
- **C.** <BLANK_1>: stt_transcript   |   <BLANK_2>: encoding_type
- **D.** <BLANK_1>: audio_blob_sas   |   <BLANK_2>: mime_header

**Correct Answer:** `A`

**Why It Wins:** Direct multimodal audio reasoning (gpt-audio-mini / gpt-4o-audio with type='input_audio' and format='wav'/'mp3') inspects raw acoustic waveforms directly, preserving vocal tone and machinery noise that lossy text-only STT transcripts erase — whereas Voice Live API with azure_semantic_vad is for live full-duplex barge-in conversations.

**Distractor Eliminations:**
- **B fails:** voice_live_vad and codec_stream are not valid multimodal audio message keys; Voice Live API is for live full-duplex conversations.
- **C fails:** Text-only transcription loses vocal urgency cues and background bearing whine completely.
- **D fails:** audio_blob_sas and mime_header are fabricated payload fields.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `Azure OpenAI gpt-audio-mini input_audio format wav vs Foundry Voice Live API`  
> Target: *Azure AI Foundry — Multimodal Audio Inputs vs Voice Live API*  
> Verified Symbol: `type='input_audio', input_audio={'data': b64, 'format': 'wav'} (acoustic reasoning) vs Voice Live API (full-duplex barge-in)`  
> Strategy Note: Open Learn for 30 seconds to verify the exact input_audio schema keys when distinguishing direct audio reasoning from Voice Live WebSocket sessions.

*Microsoft Learn Reference Topic:* Direct audio multimodal reasoning (input_audio) vs Voice Live API and Custom Speech (D4.6, D4.7)

---
### Q43 · Objective `D4.8` · Single-Select

During a daily port safety muster, one English-speaking harbour master speaks into a single microphone and crew members on five vessel decks need simultaneous real-time translated captions in Spanish, Tagalog, Norwegian, Japanese, and Arabic with minimal custom glue code. Which Azure Speech workflow matches this one-to-many broadcast best?

**Key Constraints:** `single known English speaker` · `simultaneous real-time translated captions in 5 languages` · `minimal custom glue code`

- **A.** Run five separate Batch Transcription jobs overnight after the safety muster ends.
- **B.** Build five independent cascaded LLM translation pipelines manually polling a Blob Storage container.
- **C.** Use Azure AI Language Entity Recognition to translate spoken English into five languages.
- **D.** Azure AI Speech Translation (`SpeechTranslationConfig` + `TranslationRecognizer`) configured with `speech_recognition_language='en-US'` and five `add_target_language(...)` entries for native real-time multi-target fan-out.

**Correct Answer:** `D`

**Why It Wins:** Azure AI Speech Translation (`TranslationRecognizer` with multiple `add_target_language()` calls) natively performs one-to-many real-time speech-to-text translation across multiple target languages in a single streaming pass with minimal code (while Foundry Live Interpreter shines for unknown/mid-call language switching and speaker voice preservation).

**Distractor Eliminations:**
- **A fails:** Batch Transcription runs asynchronously after the fact and fails real-time muster captions.
- **B fails:** Five separate Blob-polled LLM pipelines add heavy latency, cost, and custom orchestration overhead.
- **C fails:** Azure AI Language NER extracts entities rather than translating real-time speech.

*Microsoft Learn Reference Topic:* Real-time multi-target Speech Translation (TranslationRecognizer) vs Live Interpreter (D4.8)

---

## D5 — Implement Information Extraction Solutions

### Q44 · Objective `D5.1` · Single-Select

Your Foundry IQ skillset splits 500-page maritime manuals into 12,000 searchable chunks using `SplitSkill`, `AzureOpenAIEmbeddingSkill`, and `indexProjections`. Currently, search queries return giant unchunked parent manuals alongside chunks, AND hyphenated `chunk_id` values fail exact key lookups during incremental re-indexing. Which two configuration fixes solve both issues?

**Key Constraints:** `giant parent manuals polluting results` · `hyphenated chunk_id fails exact lookup` · `indexProjections`

- **A.** Set `projectionMode = 'includeIndexingParentDocuments'` and assign `analyzer='standard.lucene'` on `chunk_id`.
- **B.** Delete `SplitSkill` so every 500-page manual stays in one vector.
- **C.** Set `parameters.projectionMode = 'skipIndexingParentDocuments'` in `indexProjections` and assign `analyzer='keyword'` on the `chunk_id` key field in the target index schema.
- **D.** Disable vector fields and use only Azure Blob tags.

**Correct Answer:** `C`

**Why It Wins:** Setting projectionMode='skipIndexingParentDocuments' keeps oversized parent blobs out of the chunk index, and setting analyzer='keyword' on chunk_id prevents the standard tokenizer from splitting hyphenated chunk keys so incremental parent-to-child updates stay consistent.

**Distractor Eliminations:**
- **A fails:** includeIndexingParentDocuments keeps parent documents in search results, and standard.lucene tokenizes hyphenated chunk keys.
- **B fails:** Removing SplitSkill overflows embedding token limits and ruins passage-level grounding.
- **D fails:** Blob tags do not support full-text, vector, or semantic passage retrieval.

*Microsoft Learn Reference Topic:* Foundry IQ indexProjections (skipIndexingParentDocuments) and keyword chunk_id analyzer (D5.1, D5.3, D5.4)

---
### Q45 · Objective `D5.2` · Single-Select

Marine engineers query your Foundry IQ knowledge base with both exact spare-part codes (like `PUMP-884-REV3`) and broad troubleshooting descriptions ('cavitation noise after ballast refill'). In addition to top-ranked chunks, the UI wants highlighted extractive passage captions and direct concise answers straight from the search response. Which search configuration delivers all three?

**Key Constraints:** `exact spare-part codes AND broad descriptions` · `extractive passage captions and direct answers` · `Foundry IQ / Azure AI Search`

- **A.** Pure BM25 keyword search with Semantic Ranker disabled.
- **B.** Hybrid Search (BM25 + Vector fused via Reciprocal Rank Fusion) combined with Semantic Ranker (L2 reranking) configured with `query_caption='extractive'` and `query_answer='extractive'`.
- **C.** Pure vector search with no keyword query and no semantic configuration.
- **D.** Azure Table Storage partition-key prefix scans.

**Correct Answer:** `B`

**Why It Wins:** Hybrid search merges exact BM25 part-code matches with vector semantic similarity via RRF, and the L2 Semantic Ranker both boosts top relevance and generates grounded extractive captions and extractive answers directly in the search response.

**Distractor Eliminations:**
- **A fails:** Pure BM25 misses conceptual synonyms and produces neither semantic L2 reranking nor extractive semantic answers.
- **C fails:** Pure vector search often misses exact alphanumeric codes like PUMP-884-REV3 and cannot emit semantic captions/answers.
- **D fails:** Azure Table Storage lacks full-text BM25, vector HNSW, and semantic reranking.

*Microsoft Learn Reference Topic:* Configure Hybrid Search (RRF) + Semantic Ranker with extractive captions and answers (D5.2)

---
### Q46 · Objective `D5.2` · Single-Select

Your global maritime archive now stores 12 million 3,072-dimensional vector chunks in Azure AI Search. Query latency must stay under 50 ms while cutting vector memory footprint substantially without sacrificing top-10 recall quality. Which vector index tuning strategy should you apply?

**Key Constraints:** `12 million 3,072-dim chunks` · `under 50 ms latency` · `cut vector memory footprint` · `preserve top-10 recall`

- **A.** Use HNSW approximate nearest-neighbor search combined with Scalar or Binary Quantization vector compression, Matryoshka/reduced dimensions where supported, and oversampling + rescoring against full-precision stored vectors.
- **B.** Switch to Exhaustive KNN brute-force scan across all 12 million uncompressed float32 vectors on every query.
- **C.** Delete all vector fields and rely solely on wildcard regex queries.
- **D.** Set top_k=100000 on every user turn to guarantee recall.

**Correct Answer:** `A`

**Why It Wins:** At 12M-chunk scale, HNSW delivers sub-50ms approximate search, Scalar/Binary Quantization slashes RAM usage dramatically, and oversampling with full-precision rescoring recovers near-lossless top-10 recall.

**Distractor Eliminations:**
- **B fails:** Exhaustive KNN computes exact distances against all 12M vectors on every call, destroying sub-50ms latency and exhausting memory.
- **C fails:** Wildcard regex queries lose semantic recall and run slowly at scale.
- **D fails:** Fetching 100,000 results per query causes severe latency and memory blowup.

*Microsoft Learn Reference Topic:* Tune HNSW vs Exhaustive KNN, vector quantization compression, and rescoring (D5.2)

---
### Q47 · Objective `D5.5` · Python / Bicep Code Completion

You are wiring your Foundry IQ index directly into a Microsoft Foundry Agent in Python so the agent runs Hybrid + Semantic Search restricted strictly to documents belonging to `vessel_class eq 'LNG-Carrier'`. Complete the two missing SDK tool settings.

**Key Constraints:** `AzureAISearchTool` · `Hybrid + Semantic Search` · `OData metadata filter`

```python
from azure.ai.agents.models import AzureAISearchTool, AzureAISearchQueryType

search_tool = AzureAISearchTool(
    index_connection_id=search_conn.id,
    index_name="cobalt-maritime-sops",
    query_type=AzureAISearchQueryType.<BLANK_1>,
    top_k=5,
    <BLANK_2>="vessel_class eq 'LNG-Carrier'",
)
```

- **A.** <BLANK_1>: SIMPLE_KEYWORD_ONLY   |   <BLANK_2>: sql_where
- **B.** <BLANK_1>: VECTOR_RAW   |   <BLANK_2>: regex_match
- **C.** <BLANK_1>: VECTOR_SEMANTIC_HYBRID   |   <BLANK_2>: filter
- **D.** <BLANK_1>: BM25_EXACT   |   <BLANK_2>: partition_key

**Correct Answer:** `C`

**Why It Wins:** AzureAISearchQueryType.VECTOR_SEMANTIC_HYBRID combines keyword, vector, and semantic L2 ranking inside the agent tool, and the filter parameter enforces OData metadata security/scoping predicates during retrieval.

**Distractor Eliminations:**
- **A fails:** SIMPLE_KEYWORD_ONLY omits vector and semantic ranking and sql_where is not an AzureAISearchTool parameter.
- **B fails:** VECTOR_RAW and regex_match are not valid AzureAISearchTool symbols.
- **D fails:** BM25_EXACT and partition_key do not exist on AzureAISearchTool.

*Microsoft Learn Reference Topic:* Connect Foundry IQ retrieval directly to Foundry agents with AzureAISearchTool (D5.5)

---
### Q48 · Objective `D5.6` · Python / Bicep Code Completion · **[OPEN-BOOK LEARN DRILL]**

Your shipping-compliance pipeline uses Azure AI Document Intelligence (`azure-ai-documentintelligence`) to extract multi-column cargo tables and reading-order Markdown from scanned PDFs for downstream RAG, escalating low-confidence fields (< 0.85) to human reviewers. Complete the model ID and Markdown output format enum.

**Key Constraints:** `DocumentIntelligenceClient` · `tables and reading-order Markdown` · `output_content_format`

```python
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import DocumentContentFormat

poller = doc_client.begin_analyze_document(
    model_id="<BLANK_1>",
    body=pdf_bytes,
    output_content_format=DocumentContentFormat.<BLANK_2>,
)
result = poller.result()
```

- **A.** <BLANK_1>: prebuilt-read   |   <BLANK_2>: HTML_TABLE
- **B.** <BLANK_1>: prebuilt-layout   |   <BLANK_2>: MARKDOWN
- **C.** <BLANK_1>: prebuilt-businessCard   |   <BLANK_2>: JSON_RAW
- **D.** <BLANK_1>: prebuilt-idDocument   |   <BLANK_2>: PLAIN_CSV

**Correct Answer:** `B`

**Why It Wins:** prebuilt-layout extracts structured tables, selection marks, section hierarchy, and reading order, and passing output_content_format=DocumentContentFormat.MARKDOWN emits clean Markdown tables ideal for chunking and RAG ingestion.

**Distractor Eliminations:**
- **A fails:** prebuilt-read performs OCR text extraction without full table/layout Markdown modeling, and HTML_TABLE is not a DocumentContentFormat enum.
- **C fails:** prebuilt-businessCard targets contact cards and JSON_RAW is invalid.
- **D fails:** prebuilt-idDocument targets passports/IDs and PLAIN_CSV is invalid.

> **Open-Book Microsoft Learn Drill (35s budget):**  
> Query: `azure-ai-documentintelligence begin_analyze_document prebuilt-layout DocumentContentFormat.MARKDOWN`  
> Target: *Azure AI Document Intelligence Python SDK — Layout Model Markdown Output*  
> Verified Symbol: `model_id='prebuilt-layout', output_content_format=DocumentContentFormat.MARKDOWN`  
> Strategy Note: Open Learn for 30 seconds to double-check exact SDK enum spelling (DocumentContentFormat.MARKDOWN) and model_id string ('prebuilt-layout' vs 'prebuilt-read').

*Microsoft Learn Reference Topic:* Extract tables and Markdown with Document Intelligence prebuilt-layout (D5.6)

---
### Q49 · Objective `D5.6` · Single-Select

A maritime freight forwarder receives bills of lading across 14 distinct shipping carriers — some with fixed grid forms and others with shifting multi-page table layouts. Downstream ERP code must call ONE single Document Intelligence model ID that automatically classifies each incoming PDF to the right custom extraction model and returns field confidence scores. What should you build?

**Key Constraints:** `14 distinct carrier layouts` · `fixed AND variable multi-page layouts` · `ONE single model ID auto-classifying`

- **A.** Use prebuilt-receipt for all 14 international maritime bills of lading.
- **B.** Train one rigid Custom Template model on all 14 unrelated layouts mixed together.
- **C.** Ask human operators to sort every PDF manually into 14 folders before API upload.
- **D.** Train custom models per carrier (Custom Template for fixed grids, Custom Neural for variable multi-page layouts) and combine them into one Document Intelligence Composed Model exposing a single model ID.

**Correct Answer:** `D`

**Why It Wins:** A Document Intelligence Composed Model aggregates multiple custom template and custom neural models behind one unified model ID, automatically routing each submitted document to the best-matching carrier model with field confidence scores.

**Distractor Eliminations:**
- **A fails:** prebuilt-receipt extracts retail receipts, not specialized international bills of lading.
- **B fails:** A single Custom Template model expects consistent visual coordinates and fails across 14 unrelated variable layouts.
- **C fails:** Manual folder sorting violates the automated single-model-ID requirement.

*Microsoft Learn Reference Topic:* Choose Document Intelligence Custom Template, Custom Neural, and Composed Models (D5.6)

---
### Q50 · Objective `D5.7` · Multi-Select (Choose TWO)

Your Foundry IQ RAG pipeline must ingest complex 60-page maritime vessel survey reports containing dense inspection tables, embedded sonar charts, and hull-corrosion photographs — producing clean Markdown representations AND schema-validated JSON fields with page-level provenance spans and confidence scores for downstream agent reasoning. Choose TWO Azure Content Understanding practices to apply.

**Key Constraints:** `tables, embedded sonar charts, and photos` · `Markdown AND schema-validated JSON` · `page-level provenance spans and confidence` · `Choose TWO`

- **A.** Run plain ASCII text extraction that discards all charts, tables, and photographs.
- **B.** Use Azure Content Understanding (`prebuilt-documentSearch` or a custom document analyzer) with figure/chart description enabled so embedded sonar charts and hull photos become semantic Markdown alongside structured tables.
- **C.** Disable source grounding spans and confidence estimation so agents cannot verify citations.
- **D.** Define a custom `field_schema` combining `extract`, `classify`, and `generate` fields with `estimate_field_source_and_confidence=True` so every structured JSON field emits exact source page/polygon provenance spans and confidence scores.
- **E.** Convert the 60-page survey PDF into a single unindexed JPEG thumbnail.

**Correct Answer:** `B, D`

**Why It Wins:** Azure Content Understanding bridges multimodal documents (tables + embedded sonar charts + photos) into clean RAG-ready Markdown AND custom structured JSON (`extract`/`classify`/`generate`) with `estimate_field_source_and_confidence=True` supplying exact page/polygon provenance spans for citation-grounded agents.

**Distractor Eliminations:**
- **A fails:** Discarding charts, tables, and photographs loses the most critical visual evidence in vessel surveys.
- **C fails:** Disabling source spans breaks regulatory auditability and confidence-based human escalation.
- **E fails:** Flattening 60 pages into one JPEG thumbnail makes the report unreadable and unsearchable.

*Microsoft Learn Reference Topic:* Content Understanding grounded Markdown & JSON analyzers with source provenance (D5.7, D5.8)

---
