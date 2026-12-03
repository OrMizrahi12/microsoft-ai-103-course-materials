# Exam AI-103 Study Notes — Lesson 3.4 (Objective D2.3)

**Objective D2.3:** Design workflows, tool-augmented flows, and multistep reasoning pipelines on Microsoft Foundry.

---

## 1. Strict JSON Tool Schemas (Closed Contracts)

Always lock Responses API function definitions with:
- `"type": "function"`
- `"strict": True`
- `"additionalProperties": False`
- Explicit `"required"` arrays listing every property
- Explicit `"enum"` constraints for IDs, modes, warehouses, and part codes

**Why it matters:** Structured decoding prevents the model from inventing extra keys or passing malformed arguments before your Python tool code ever runs.

---

## 2. Parallel Tool Calling & Server-Side State Chaining

- Enable `parallel_tool_calls=True` inside a bounded loop (`MAX_TOOL_ROUNDS = 4`) so runaway loops cannot occur.
- When the model returns multiple `function_call` items in a single turn, execute them concurrently with `ThreadPoolExecutor` so wall-clock latency tracks the slowest tool rather than the sum of all tools.
- Return every tool result as a `{"type": "function_call_output", "call_id": ..., "output": ...}` item paired with `previous_response_id=resp.id` so Microsoft Foundry preserves multi-turn tool state server-side.

---

## 3. Deterministic Tool Error Recovery

Prefer returning structured error JSON over raising an unhandled Python exception inside a tool handler:

```json
{
  "status": "ERROR",
  "code": "SENSOR_TIMEOUT",
  "retryable": false,
  "fallback_tool": "get_backup_manifold_reading",
  "fallback_bus": "B-NORTH",
  "hint": "Primary transducer timed out. Query backup manifold bus B-NORTH."
}
```

- An unhandled exception aborts the pipeline.
- `retryable: false` stops useless retry loops.
- `fallback_tool` + `fallback_bus` give the model deterministic routing instructions so it calls the approved backup tool instead of fabricating numbers.

---

## 4. Built-In Responses API Tools vs. Custom Functions

- **Custom Functions:** Best for private SCADA telemetry, ERP inventory, internal databases, and custom Azure AI Search Hybrid RRF queries.
- **Built-In Code Interpreter (`{"type": "code_interpreter", "container": {"type": "auto"}}`):** Use with `tool_choice="required"` and `include=["code_interpreter_call.outputs"]` whenever quantitative engineering math, financial totals, or statistical calculations require auditable Python execution instead of LLM mental arithmetic.
- **Built-In File Search:** Pairs cleanly with custom tools when you want hosted vector retrieval over uploaded documents without managing your own search index.

---

## 5. Four-Stage Multi-Step Reasoning Pattern

| Stage | Model / Tool | Output Contract | Responsibility |
|---|---|---|---|
| **1. Plan** | `gpt-4.1-mini` (`temperature=0.0`) | `DiagnosticPlan` (`responses.parse`) | Lock incident ID, asset literal, hypotheses, and 4 ordered stages |
| **2. Retrieve** | `gpt-4.1-mini` + `ThreadPoolExecutor` + `idx-meridian-sops-rag` | `function_call_output` + `previous_response_id` | Gather telemetry, inventory, live Hybrid RRF SOPs, and recover from timeouts |
| **3. Compute** | Responses API Built-In Code Interpreter | Audited Python code + exact JSON stdout | Calculate NPSH margin, RMS vibration, and parts kit totals with zero mental math |
| **4. Synthesize** | `gpt-5.4-mini` (`reasoning={"effort": "low"}`) | `DiagnosticWorkOrder` (`responses.parse`) | Merge provenance, exact metrics, and verified `[SOP-...]` citations into a work order |

---

## 6. Exam AI-103 D2.3 Decision Matrix: Workflow Pipeline vs. Autonomous Agent

| Criterion | Workflow-Controlled Pipeline | Open-Ended Autonomous Agent Loop |
|---|---|---|
| **Control flow** | Fixed stage sequence enforced in Python (`Plan -> Retrieve -> Compute -> Synthesize`) | Model decides next action dynamically across open-ended turns |
| **Tooling** | Bounded tool rounds, strict closed schemas, deterministic fallback contracts | Dynamic tool discovery (MCP, OpenAPI) and flexible exploration |
| **Audit & Compliance** | High — guaranteed stage ordering, mandatory Code Interpreter math, repeatable audit trail | Lower predictability — requires runtime guardrails and oversight |
| **Azure Implementation** | Microsoft Foundry Responses API + Python orchestration | Microsoft Foundry Agent Service (threads, persistent memory, dynamic tools) |
| **When to choose** | Regulated operations, safety diagnostics, strict SLAs, repeatable multi-step pipelines | Ambiguous user requests, open-ended research, multi-session conversational assistants |
