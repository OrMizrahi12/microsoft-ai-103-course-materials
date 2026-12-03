# Lesson 4.1 Study Notes — Microsoft Foundry Agent Service (Exam AI-103 D2.7, D1.7, D1.4)

## 1. Three Agent Architectures (Exam AI-103 Decision Matrix)

| Architecture | Runtime & Hosting | Best Fit on Exam AI-103 | Idle Cost |
|---|---|---|---|
| **Prompt Agent** (`PromptAgentDefinition`) | Microsoft Foundry managed (no container image) | Declarative model + instructions + tools (`FunctionTool`, search, MCP) | `$0` (pay per token) |
| **Hosted Agent** (`HostedAgentDefinition`) | Microsoft Foundry managed container (`cpu`, `memory`, `protocol_versions`) | Custom agent frameworks or custom Python/C# control planes hosted in Foundry | Hourly container compute |
| **App-Managed Agent** | Your Python app / ACA / AKS / Functions | Full application-owned client-side loop and custom orchestration | Your app host |

**Rule of thumb:** Default to a **Prompt Agent** when declarative instructions and strict tools satisfy the workflow. Choose a **Hosted Agent** only when you need custom framework code running on Foundry's managed runtime.

## 2. Immutable Agent Versioning (`azure-ai-projects` v2)

- Register versions via `project_client.agents.create_version(agent_name=..., definition=PromptAgentDefinition(...))`.
- Every version (`MeridianTriageAgent:1`, `MeridianTriageAgent:2`) is **immutable**.
- Callers pin an exact snapshot via `extra_body={"agent_reference": {"name": ..., "version": ..., "type": "agent_reference"}}`.
- Upgrading or rolling back in production changes `agent_reference` without breaking services still pinned to `v1`.
- Verify live snapshots anytime with `project_client.agents.list_versions(agent_name=...)`.

## 3. Strict `FunctionTool` JSON Schema (Objective D2.7)

- Write concrete parameter descriptions with real examples (`"Canonical equipment ID such as P-14, C-05, or V-09."`).
- List every parameter in `"required"`.
- Set `"additionalProperties": False` inside `parameters` and `strict=True` on `FunctionTool(...)`.
- Match every returned `function_call` item's `call_id` in the corresponding `function_call_output` payload.

## 4. Conversation-Tracking Decision Guide (Objectives D2.7 & D1.4)

| Strategy | Best Fit | Persistence & Inspection |
|---|---|---|
| **Foundry Conversations** (`conversations.create()`) | Durable multi-turn & multi-version workflows (`v1 -> v2` handoff) | Stored server-side in Foundry; inspectable via `conversations.items.list()` |
| **`previous_response_id`** | Lightweight linear single-session chains | Linked response chain in Responses API |
| **Client-side `messages[]`** | Full application ownership of prompt array | Caller persists and resends history each turn |

## 5. Microsoft Foundry Agent Portal & Playground

- **New agent menu:** `Build an agent` maps to a declarative **Prompt Agent** (`$0` idle); `Code an agent` maps to a containerized **Hosted Agent**; `Link external agent` registers an external endpoint.
- **Version selector:** Switch live between `Version 1` and `Version 2` or open `Compare versions`.
- **Interactive Playground tool calls:** When a Prompt Agent invokes a client-side `FunctionTool`, the Playground pauses on the intermediate tool call card, lets you submit verified JSON output (`Output submitted`), and links directly to `Traces`.
