# Lesson 2.1 — Managing Quotas, Rate Limits, Scaling & AI Cost Footprints

**Course:** Microsoft AI-103: Azure AI Apps & Agents Developer (Section 2, Lesson 1)  
**Exam Objective:** Domain 1.9 — Manage quotas, scaling, rate limits, and cost footprints for model and agent workloads

## Files in This Folder

- [`resilient_cost_router.py`](resilient_cost_router.py) — Keyless Entra ID (`DefaultAzureCredential`, `max_retries=0`) Responses API client demonstrating:
  1. Live HTTP `429 Too Many Requests` header inspection (`Retry-After`, `x-ratelimit-remaining-tokens`, `x-ratelimit-remaining-requests`) and jittered exponential backoff.
  2. Automatic Prompt Caching (`>= 1,024` identical leading tokens, 128-token increments, 75% input discount) with `prompt_cache_key`.
  3. Output token budgeting (`max_output_tokens`) and 80/20 SLM-vs-Flagship model right-sizing (`gpt-4.1-mini` vs. `gpt-4.1`) with monthly cost projection.
- [`quota_and_tags.sh`](quota_and_tags.sh) — Azure CLI commands for auditing regional TPM subscription quotas (`az cognitiveservices usage list`), listing deployment allocations, configuring PTU `--spillover-deployment-name`, and applying direct cost-attribution tags to your Foundry resource.
- [`.env.example`](.env.example) — Required environment variables (no API keys needed).
- [`notes.md`](notes.md) — Concise Exam AI-103 Domain 1.9 study notes and architectural checklist.

## Quick Start

1. **Authenticate keyless with Azure CLI:**
   ```bash
   az login
   ```
   Ensure your identity holds the **Cognitive Services OpenAI User** role on your Microsoft Foundry resource.

2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your Foundry resource name and deployment names
   ```

3. **Install dependencies (Python 3.12+):**
   ```bash
   uv pip install openai azure-identity python-dotenv
   ```

4. **Run the Prompt Caching & 80/20 Cost Router benchmark:**
   ```bash
   uv run python resilient_cost_router.py --mode optimize
   ```
   To also run the live HTTP `429` throttle recovery test (`--mode all`), temporarily deploy a low-capacity (`1` = 1K TPM) `gpt-4.1-mini-throttle` deployment, run the script, and delete that temporary deployment right afterward so only your canonical deployments remain.

5. **Audit quotas & apply direct cost-attribution tags via Azure CLI:**
   ```bash
   chmod +x quota_and_tags.sh
   ./quota_and_tags.sh
   ```
