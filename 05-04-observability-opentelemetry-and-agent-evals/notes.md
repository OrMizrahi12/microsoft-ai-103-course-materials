# Study Notes — Lesson 5.4: Production Observability, Token Analytics & Agent Error Analysis

**Exam AI-103 Objectives:**
- **D2.12:** Integrate monitoring into deployed agents, evaluate agent behavior, and perform error analysis
- **D2.15:** Set up observability (tracing, token analytics, safety signals, latency breakdowns)

---

## 1. OpenTelemetry Instrumentation & Privacy Controls (D2.15)

- **SDK & Exporter:** Wire `azure-monitor-opentelemetry` via `configure_azure_monitor(connection_string=..., sampling_ratio=1.0)` using the Application Insights connection string fetched keyless via `project_client.telemetry.get_application_insights_connection_string()`.
- **Sampling Ratio:** Use `sampling_ratio=1.0` (100% sampling) during verification and staging so test spans are never silently dropped; lower the ratio in high-volume production workloads to control ingestion cost.
- **Key Redaction:** Application Insights connection strings contain live `InstrumentationKey` secrets — regex-redact before printing to logs or stdout.
- **Content Recording Privacy Switch (`AZURE_TRACING_GEN_AI_CONTENT_RECORDING_ENABLED`):**
  - **`false` (Production Default):** Metadata-only spans. Records operation names, model names, token counts, p95 latency, finish reasons, and safety status without storing raw prompts or completions in shared Log Analytics workspaces.
  - **`true` (Isolated Staging / Debugging):** Captures `gen_ai.prompt` and `gen_ai.completion` attributes for reproducing edge cases inside access-controlled non-production workspaces.

### Core OpenTelemetry GenAI Semantic Conventions

| Attribute | Purpose |
|---|---|
| `gen_ai.system` | Provider / platform identifier (e.g., `az.ai.foundry`) |
| `gen_ai.operation.name` | Operation type (`invoke_agent`, `retrieval`, `execute_tool`, `chat`) |
| `gen_ai.agent.name` | Logical agent name |
| `gen_ai.request.model` / `gen_ai.response.model` | Requested and resolved model deployment |
| `gen_ai.usage.input_tokens` / `gen_ai.usage.output_tokens` | Token accounting per inference span |
| `gen_ai.response.finish_reasons` | Stop / length / content-filter termination signal |
| `meridian.safety.status` | Custom domain attribute recording safety filter status |

---

## 2. Distributed Execution Trace Tree & KQL Analytics (D2.15)

Opening child spans inside a root `tracer.start_as_current_span("invoke_agent ...", kind=SpanKind.CLIENT)` context manager links every step under a single `trace_id`:

```text
invoke_agent MeridianFieldOpsAgent (4,785 ms | 246 in / 52 out tok)
├─ retrieval    retrieve_sop_knowledge         (   40 ms)
├─ execute_tool lookup_loto_breaker            (   30 ms)
├─ execute_tool dispatch_maintenance_ticket    (   30 ms)
└─ chat         chat gpt-4.1-mini              (4,684 ms | 98% of latency)
```

### Live KQL Pattern (`AppDependencies` in Workspace-Based Application Insights)

```kusto
AppDependencies
| where TimeGenerated > ago(7d)
| where Properties has 'gen_ai'
| extend op = tostring(Properties['gen_ai.operation.name']),
         in_tok = tolong(Properties['gen_ai.usage.input_tokens']),
         out_tok = tolong(Properties['gen_ai.usage.output_tokens'])
| summarize spans=count(),
            in_tokens=sum(in_tok),
            out_tokens=sum(out_tok),
            p95_ms=percentile(DurationMs, 95),
            failed=countif(Success == false)
```

---

## 3. Agent Behavior Evaluators & Error Analysis (D2.12)

Configure `azure-ai-evaluation` keyless by passing `AzureOpenAIModelConfiguration(azure_endpoint=..., azure_deployment="gpt-4.1")` alongside `credential=DefaultAzureCredential()`.

| Evaluator | Scale / Threshold | What It Measures |
|---|---|---|
| `IntentResolutionEvaluator` | `1–5` (pass `>= 3`) | Did the agent correctly identify and resolve the user's goal? |
| `ToolCallAccuracyEvaluator` | `1–5` (pass `>= 3`) | Did the agent pick the right tools with grounded parameters and no missing or excess calls? |
| `TaskAdherenceEvaluator` | `0 / 1` binary gate | Did the agent follow system instructions, required workflow order, and safety boundaries? |

### Structured Root-Cause Error Taxonomy

| Failure Mode | Trigger Signal | Remediation Pattern |
|---|---|---|
| `MISSING_TOOL` (Tool Selection Error) | `missing_tool_calls` non-empty (e.g., skipped `lookup_loto_breaker`) | Enforce workflow/tool-call gating in orchestration code before downstream dispatch |
| `PARAM_MISMATCH` (Parameter Hallucination) | `correct_tool_calls_made_by_agent == 0` (fabricated asset/priority) | Add strict JSON schema enums and grounded parameter validation |
| `LOTO_SAFETY_DRIFT` (Safety / Instruction Drift) | `TaskAdherenceEvaluator` returns `0` / `FAIL` | Enforce deterministic policy guardrails + regression eval dataset in CI |

---

## 4. Microsoft Foundry Portal Inspection Workflow

1. **Observe -> Monitor:** Track project-wide active assets (agents & models), total agent runs, token usage, estimated cost, policy violations, and **Operational metrics** (`Agent runs` vs. `Gen AI errors`).
2. **Observe -> Traces:** Filter individual traces by `Status` (`Completed` vs. `Failed`), `Agent`, `Duration`, tokens, and cost. Use **Annotate** and **Add to dataset** to convert live production failures directly into regression evaluation datasets.
3. **Trajectories Waterfall:** Click a Trace ID to inspect summary pills (span count, chat calls, latency, tokens), parent-child span durations (`invoke_agent` -> `chat`), and side-by-side **Input + Output** payloads.
