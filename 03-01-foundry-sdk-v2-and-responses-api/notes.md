# Exam AI-103 Study Notes — Lesson 3.1: Foundry SDK v2 & Responses API

**Objectives:** D2.1 · D2.5 · D2.6

---

## 1. Project Endpoint vs. Direct Azure OpenAI Endpoint (D2.6)

| Endpoint | URL Pattern | What It Unlocks |
|---|---|---|
| **Foundry Project Endpoint** | `https://<resource>.services.ai.azure.com/api/projects/<project>` | Full `AIProjectClient` control plane: `connections.list()`, `deployments.list()`, `get_openai_client()`, agents, evaluations |
| **Direct Azure OpenAI Endpoint** | `https://<resource>.openai.azure.com` | Raw model inference only (no project connection or deployment discovery) |

- Always pass the **Foundry Project Endpoint** and **`DefaultAzureCredential()`** into `AIProjectClient` when `disableLocalAuth: true` is enforced (zero API keys in code or `.env`).

---

## 2. Dynamic Discovery & Keyless OpenAI Client (D2.5)

```python
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
project_client = AIProjectClient(endpoint=endpoint, credential=credential)

connections = list(project_client.connections.list())
deployments = list(project_client.deployments.list())
openai_client = project_client.get_openai_client()
```

- `project_client.connections.list()` avoids hardcoding environment-specific Application Insights or Storage resource names.
- `project_client.deployments.list()` enumerates live deployed models, versions, SKUs, and TPM capacities.
- `project_client.get_openai_client()` returns a standard `openai.OpenAI` client pre-configured for `/openai/v1/` with automatic Entra ID bearer token refresh.

---

## 3. Responses API vs. Legacy Chat Completions (D2.1, D2.5)

| Capability | Legacy Chat Completions | Unified Responses API (`client.responses.create`) |
|---|---|---|
| System & user input | Nested `messages=[{"role": ...}]` array | Top-level `instructions` + `input` |
| Reading plain text output | `resp.choices[0].message.content` | `resp.output_text` |
| Multi-turn state | Client resends full conversation history | Server-side chaining via `previous_response_id` |
| Multimodal content blocks | `text` / `image_url` | `input_text` / `input_image` (`image_url: "data:image/png;base64,..."`) |
| Token streaming event | `chunk.choices[0].delta.content` | `event.type == "response.output_text.delta"` (`event.delta`) |

---

## 4. Routing Workloads Across Model Tiers (D2.1)

1. **Flagship LLM (`gpt-4.1`, Standard):** Complex root-cause engineering analysis and multimodal vision inspection (`input_image`).
2. **Small / Fast Model (`gpt-4.1-mini`, Global Standard):** High-throughput, low-latency severity triage and live streamed checklists (~3x faster than flagship at lower cost).
3. **Reasoning & Code Model (`gpt-5.4-mini`, Data Zone Standard):** Multi-step code generation with `reasoning={"effort": "low"}` and sufficient `max_output_tokens` headroom for both internal reasoning tokens and visible code output.
4. **Embeddings (`text-embedding-3-large`, Standard):** Semantic vector indexing and retrieval (covered in depth in RAG lessons).

---

## 5. Key Terms & Exam Traps

- **`AIProjectClient` (`azure-ai-projects` v2):** Unified keyless entry point for Microsoft Foundry projects.
- **`get_openai_client()`:** Preferred way to obtain an Entra-authenticated OpenAI Responses client inside Foundry apps (avoids manual bearer token provider wiring).
- **`input_text` / `input_image`:** Exact block type names inside `input=[{"role": "user", "content": [...]}]` for multimodal Responses API calls.
- **`previous_response_id`:** Chains Turn 2 directly to Turn 1's `resp.id` on the server without resending prior message arrays.
- **TTFT (Time-To-First-Token):** Measured on the first `response.output_text.delta` event when `stream=True`, cutting perceived wait time for operators.
