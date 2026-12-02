# Exam AI-103 Blueprint & Meridian FieldOps AI Mapping

**Certification:** Microsoft Certified: Azure AI Apps and Agents Developer Associate  
**Exam Code:** AI-103 (*Developing AI Apps and Agents on Azure*)  
**Official Study Guide:** [Microsoft Learn — Exam AI-103 Study Guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103)

## Exam Snapshot
| Metric | Detail |
|---|---|
| **Passing Score** | **700 / 1000** |
| **Primary Platform** | **Microsoft Foundry** (`ai.azure.com`), Azure AI services, Azure AI Search |
| **SDK Track (This Course)** | **Python** (`azure-ai-projects`, `azure-identity`, `openai`, `azure-search-documents`, Azure AI Vision / Language / Speech / Content Understanding SDKs) |
| **Open-Book Access** | Yes — read-only **Microsoft Learn** is available inside the exam interface |
| **Core Security Pattern** | Keyless authentication via **Microsoft Entra ID**, RBAC, Managed Identities, and Azure Key Vault |

## Five Official Domains & Weights

| # | Official Exam Domain | Exam Weight | Key Azure Services & Skills | Meridian FieldOps AI Capstone Role |
|---|---|---|---|---|
| **1** | **Plan and manage an Azure AI solution** | **25–30%** | Microsoft Foundry hubs/projects, model selection & deployment, RBAC, Entra ID keyless auth, Key Vault, Content Safety guardrails, OpenTelemetry tracing, evaluations, cost & quota management | Sets up `rg-meridian-ai103`, cost guardrails, secure Foundry project architecture, safety filters, red-teaming, and automated quality/groundedness evaluations |
| **2** | **Implement generative AI and agentic solutions** | **30–35%** | Prompt engineering, structured outputs, RAG with Azure AI Search & Foundry IQ, Foundry Agent Service, tool/function calling, MCP tools, multi-agent orchestration, multimodal & image/video generation | Builds the core **FieldOps Copilot & Triage Agent** that answers technician queries grounded in SOP manuals, calls live dispatch tools, and coordinates specialist agents |
| **3** | **Implement computer vision solutions** | **10–15%** | Azure AI Vision (Image Analysis 4.0), OCR / Read, custom object detection & image classification, multimodal vision chat, video indexing | Inspects field equipment photos and site imagery to detect damaged hardware, read serial plates, and flag safety hazards |
| **4** | **Implement natural language processing and speech solutions** | **10–15%** | Azure AI Language (NER, PII redaction, key phrases, sentiment, custom classification), Azure AI Translator, Azure AI Speech (speech recognition, speech synthesis, Voice Live API) | Redacts customer PII from field incident logs, translates multilingual technician notes, and enables hands-free voice reporting in the field |
| **5** | **Implement knowledge mining and information extraction solutions** | **10–15%** | Azure AI Content Understanding, Document Intelligence (prebuilt & custom models), Azure AI Search indexing pipelines, custom skills, hybrid/semantic/vector search | Extracts structured fields from work orders, inspection forms, and schematics and indexes them into Meridian's searchable knowledge base |

## Study Strategy Takeaways
1. **Domains 1 and 2 account for 55–65% of the entire exam.** Master Microsoft Foundry project management, Entra ID keyless auth, evaluations, RAG, and Foundry Agent Service first and deepest.
2. **Domains 3, 4, and 5 carry 10–15% each (30–45% combined).** Together they make the difference between a borderline score and a comfortable pass above 800+.
3. **Practice navigating Microsoft Learn fast.** Because the exam is open-book to Microsoft Learn, knowing exact service names, SDK packages, and REST/Python patterns saves minutes on detailed parameter questions.
