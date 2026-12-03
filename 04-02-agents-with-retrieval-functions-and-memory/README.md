# Lesson 4.2 — Equipping Agents with Retrieval, Function Calling & Conversation Memory

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objective:** **D2.8** — Build agents that integrate retrieval, function-calling, and conversation memory  
**Agent Built:** `FieldTechnicianCopilot` (Keyless Microsoft Entra ID via `DefaultAzureCredential`, zero API keys)

## What Is Included
- `field_technician_copilot.py` — Complete keyless Python implementation using `azure-ai-projects` and `openai`:
  - **Foundry File Search (`FileSearchTool`)**: Provisions/reuses vector store `meridian-fieldops-sops` over plant SOP Markdown files with server-side chunking, embeddings, and `file_citation` grounding.
  - **Strict Custom Function Calling (`FunctionTool`)**: Defines `save_technician_profile` and `update_work_order_ticket` with `strict=True` and `additionalProperties: False`, executed inside a bounded multi-turn loop (`max_rounds=4`) with graceful ambiguity recovery.
  - **Native Foundry Memory (`beta.memory_stores` + `MemorySearchPreviewTool`)**: Provisions `meridian-tech-memory` (`gpt-4.1-mini` + `text-embedding-3-large`, `user_profile_enabled=True`, `chat_summary_enabled=True`) scoped per technician (`scope="tech_maya_chen"`, `max_memories=5`).
  - **Dual-Session Proof & Audit Mode**: Demonstrates short-term per-session `Conversation` isolation (`Session 1` -> `Session 2`) plus a `--memory-audit` mode inspecting live memory items, semantic search hits, vector store files, and attached tools.
- `.env.example` — Environment template (no API keys required).

## Quick Start
1. Sign in to Azure with your Microsoft Entra ID account:
   ```bash
   az login
   ```
   Ensure your user principal and your Microsoft Foundry project's managed identity have **Azure AI User** (Foundry User) and **Cognitive Services OpenAI User** RBAC roles on the Foundry resource.

2. Copy `.env.example` to `.env` and fill in your Microsoft Foundry project endpoint and deployed model names:
   ```bash
   cp .env.example .env
   ```

3. Run the live dual-session demo (ambiguity recovery, File Search SOP grounding, strict work-order creation, and cross-session memory recall):
   ```bash
   uv run python field_technician_copilot.py
   ```

4. Run the Exam AI-103 D2.8 memory and state audit:
   ```bash
   uv run python field_technician_copilot.py --memory-audit
   ```

## Exam AI-103 Objective D2.8 Cheat Sheet
| Layer | Scope & Lifetime | Context / Token Behavior | Microsoft Foundry API |
|---|---|---|---|
| **Short-Term Conversation** | Single active session (`conv_...`) | Grows with every turn; manage with rolling summaries or window caps | `openai_client.conversations.create()` + `items.list()` |
| **Long-Term Memory Store** | Cross-session, isolated by `scope` (user/technician) | Bounded top-K semantic recall (`max_memories`), keeping prompt tokens flat | `project_client.beta.memory_stores` + `MemorySearchPreviewTool` |
| **File Search Vector Store** | Managed RAG index over uploaded documents | Server-side chunking & retrieval (`max_num_results`) with `file_citation` | `openai_client.vector_stores` + `FileSearchTool` |
| **Strict Function Calling** | Structured external tool actions | Exact JSON Schema enforcement (`strict=True`, `additionalProperties: False`) | `FunctionTool` + `function_call_output` on matching `call_id` |

## Key Design Patterns to Remember
- **Graceful Ambiguity Recovery:** Persist durable user profile facts immediately, block state-changing tools (`update_work_order_ticket`) when critical identifiers (such as an asset ID) are missing, and ask one concise clarifying question.
- **Bounded Multi-Turn Tool Loops:** Cap tool-execution rounds (`max_rounds`) and always submit `function_call_output` on the same `conversation_id` with the matching `call_id`.
- **Tenant / User Scope Isolation:** Always pass a per-user `scope` to `MemorySearchPreviewTool` so one operator's profile never leaks into another user's session.
