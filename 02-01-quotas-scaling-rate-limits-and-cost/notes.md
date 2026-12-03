# Exam AI-103 Study Notes — Domain 1.9: Quotas, Rate Limits, Scaling & AI Cost Footprints

## 1. Quotas & Capacity Hierarchy
- **TPM (Tokens-Per-Minute):** Caps combined input + output tokens per minute per deployment.
- **RPM (Requests-Per-Minute):** Paired automatically with TPM at **6 RPM per 1,000 TPM** (e.g., 50K TPM = 300 RPM).
- **Subscription Quota Pool (`Shared allocation`) vs. Deployment Cap (`Deployment allocation`):**
  - Subscription quota sets the ceiling per model family and scope (`Regional Standard`, `US Data Zone Standard`, `Global Standard`).
  - Deployment allocation carves a hard slice from that subscription pool so one noisy application cannot starve sibling deployments.
- **Dynamic Quota:** Standard pay-as-you-go tiers can opportunistically burst briefly above a deployment's cap when spare regional/global capacity exists, while protecting baseline allocation.
- **Provisioned Throughput Units (PTU):** Dedicated hourly reserved capacity for strict, predictable latency SLAs under steady high volume.
- **Spillover Deployment (`--spillover-deployment-name`):** Overflows saturated PTU bursts onto a Standard pay-per-token deployment in the **same Foundry/OpenAI resource**, preventing HTTP `429` errors during traffic spikes.
- **Multi-Region Failover:** Pair **Azure API Management (APIM)** or a **Foundry Gateway** across two regions (e.g., `eastus2` + `swedencentral`) to automatically route around regional throttling or outages.

## 2. Diagnosing HTTP 429 & Resilient Backoff
- Use `client.responses.with_raw_response.create(...)` to inspect response headers on every HTTP `200`:
  - `x-ratelimit-remaining-tokens`
  - `x-ratelimit-remaining-requests`
- On `openai.RateLimitError` (**HTTP 429 Too Many Requests**):
  1. Read `retry-after` (seconds) or `retry-after-ms` (milliseconds) first — Azure reports the exact token-bucket refill window.
  2. If omitted by an intermediate gateway, fall back to exponential backoff (`base_delay * 2**(attempt - 1)`).
  3. Always add **random jitter** (`random.uniform(0.25, 0.85)`) so throttled workers do not wake on the same millisecond and trigger a thundering-herd cascade.
- Set `max_retries=0` when implementing custom telemetry/retry logic so your handler sees every genuine `429` header directly.

## 3. Token Optimization & Model Right-Sizing
- **Prompt Caching:**
  - Activates automatically when a static leading prefix reaches **>= 1,024 identical tokens**, expanding in **128-token increments**.
  - Discounts cached input tokens by **75%** on GPT-4.1 models (e.g., `$2.00 -> $0.50` per 1M on `gpt-4.1`; `$0.40 -> $0.10` per 1M on `gpt-4.1-mini`).
  - Pass `prompt_cache_key` to pin replica affinity across Global Standard pools and maximize cache hit rates.
- **Output Token Budgeting (`max_output_tokens`):**
  - Output tokens cost **4x** more than input tokens (`$8.00` vs. `$2.00` on `gpt-4.1`). Always bound generation with `max_output_tokens`.
- **80/20 SLM-vs-Flagship Routing:**
  - Route routine classification and triage (~80% of traffic) to a small model (`gpt-4.1-mini`, 5x cheaper across input, cached input, and output) and reserve flagship models (`gpt-4.1`) for complex multi-step synthesis (~20%).
  - Combined with Prompt Caching, this cut 100K-request monthly spend from **$376.20 to $65.35 (82.6% savings)**.

## 4. Organizational FinOps & Governance
- **Microsoft Foundry Cost Controls:** Scope spending policies across **Project**, **Agent**, **Deployment**, and **Session** boundaries. Remember Azure Cost Management ingestion has up to a **24-hour delay**, so pair cloud controls with real-time Python token caps.
- **Azure Cost Management Budgets:** Configure layered alerts combining **Actual** thresholds (e.g., 50%, 80%) and **Forecasted** thresholds (e.g., 100%, which alerts *before* spend crosses the limit), and attach **Azure Monitor Action Groups** for automated webhooks or throttling.
- **Cost-Attribution Tagging (Classic Exam Trap):**
  - **Azure Resource Group tags do NOT auto-inherit to child resources.**
  - Apply attribution tags (`course`, `project`, `workload`, `cost-center`) directly onto the Foundry resource (`az cognitiveservices account update --tags ...`) so Cost Management tag filters accurately capture token spend for chargeback.
