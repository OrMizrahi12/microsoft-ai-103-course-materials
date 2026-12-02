# Meridian FieldOps AI - Exam AI-103 Architecture Matrix

| Domain | Decision Question | Primary Foundry Choice | When to Pick Alternative |
| :--- | :--- | :--- | :--- |
| **D1.1** | Model per task | `Phi-4-mini` / `gpt-4.1-mini` (triage), `gpt-5-mini` (RAG), `o4-mini` (audit), `gpt-5.4` (vision) | `gpt-5.3-codex` (code), `sora-2` / `gpt-image-1.5` (media), `model-router` (dynamic) |
| **D1.2** | Foundry services | Responses API, Foundry Agent Service, Agent Framework, Content Understanding | Azure AI Language (deterministic PII), Speech / Voice Live API, Content Safety |
| **D1.3** | Retrieval & indexing | Foundry IQ (hybrid BM25 + vector + semantic ranker + OCR skillsets) | File Search (small per-agent files), Web IQ (live web), Doc Intelligence (forms) |
| **D1.4** | Agent memory & tools | Conversation state (short-term) + Persistent memory (cross-session) | Custom functions, OpenAPI 3.0 (REST), MCP (agent-to-tool), A2A (agent-to-agent) |
