# Exam AI-103 Study Notes — Lesson 3.2 (Objectives D2.13 & D2.5)

## 1. Versioned Prompt Engineering with `.prompty`

- Store prompt definitions as `.prompty` files tracked in Git rather than hardcoded Python strings or ad-hoc portal boxes.
- **YAML front-matter** declares `name`, `description`, `model.api: responses`, environment-backed `deployment: ${env:FOUNDRY_MINI_DEPLOYMENT}`, default `parameters`, and typed `inputs:`.
- **Role separation** keeps `system:` instructions (persona, severity tiers, safety rules, anti-hallucination guardrails) isolated from untrusted runtime text inside `user:` Jinja2 variables (`{{ site_name }}`, `{{ max_safe_psi }}`, `{{ technician_report }}`).
- **Few-shot examples** inside the `system:` block steer edge-case classification much more reliably than prose instructions alone.

## 2. Generation Parameters: Standard vs. Reasoning Models (Objective D2.13)

| Control | Standard Models (`gpt-4.1-mini`) | Reasoning Models (`gpt-5.4-mini`) | Exam & Production Rule |
|---|---|---|---|
| `temperature` | Supported (`0.0` deterministic .. `2.0` diverse) | **Unsupported -> HTTP 400 `BadRequestError`** | Pin `temperature=0.0` for repeatable triage/extraction. |
| `top_p` | Supported (nucleus sampling) | **Unsupported** | **Tune `temperature` OR `top_p`, never both simultaneously.** |
| `max_output_tokens` | Caps visible output tokens | Caps **hidden reasoning tokens + visible output** combined | Always inspect `response.status == "incomplete"` and `response.incomplete_details.reason == "max_output_tokens"` before parsing. |
| `reasoning.effort` | Not applicable | `none`, `low`, `medium`, `high`, `xhigh` | Higher effort scales `usage.output_tokens_details.reasoning_tokens` and latency (e.g., `29` tokens at `low` vs. `139` tokens at `medium`). |

## 3. Guaranteed Structured Outputs vs. Legacy `json_object` (Objective D2.5)

- **Legacy `text={"format": {"type": "json_object"}}`**:
  - Guarantees **syntactically valid JSON only** (`json.loads()` succeeds).
  - Does **not** enforce field names, types, enums, or required keys—models can invent keys (such as `incident` / `equipment` / `issue`), causing downstream Pydantic `ValidationError` failures.
- **Structured Outputs `client.responses.parse(..., text_format=PydanticModel)`**:
  - Compiles your Pydantic v2 `BaseModel` (including `Literal` enums, nested models, and `Field` constraints) into a `strict: true` JSON Schema enforced via **constrained decoding** at token generation time.
  - Eliminates missing keys, invented fields, and invalid enum values.
  - Always check output items for a safety `refusal` (`refusal=None` on normal completion) before acting on `response.output_parsed`.
