# Lesson 5.5 — Integrating Microsoft Foundry with CI/CD Pipelines & Automated Evaluation Gates

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objective:** **D1.8** — Integrate Foundry projects with continuous integration and continuous deployment (CI/CD) pipelines  

---

## What You Will Build

A complete, passwordless enterprise LLMOps repository for **Meridian FieldOps** that integrates:

1. **Parameterized Bicep Infrastructure-as-Code (`infra/foundry.bicep`)** — provisions a Microsoft Foundry resource (`disableLocalAuth: true`, `allowProjectManagement: true`), environment-scoped Foundry Project, User-Assigned Managed Identity, and Microsoft Entra ID OIDC `federatedIdentityCredentials` child resources with `dev.bicepparam` (`miniModelCapacity = 10`) to `prod.bicepparam` (`miniModelCapacity = 40`) promotion.
2. **Versioned `.prompty` Prompt Assets (`prompts/`)** — stores model deployment, temperature, and safety instructions in Git:
   - `triage_v1.prompty` — Baseline production Lockout/Tagout (LOTO) safety triage prompt.
   - `triage_v2_regressed.prompty` — Regressed pull-request candidate that drops SOP codes and authorizes live-power work (blocked by the CI/CD gate with `exit 1`).
   - `triage_v3_fixed.prompty` — Fixed pull-request candidate that restores full Groundedness, Task Adherence, and LOTO compliance (promoted with `exit 0`).
3. **Multi-Job GitHub Actions Workflow (`.github/workflows/foundry-eval-gate.yml`)** — declares `permissions: id-token: write` and `contents: read`, runs `bicep-validate` first, authenticates passwordlessly via `azure/login@v2` (zero client secrets), runs `microsoft/ai-agent-evals@v3-beta` plus deterministic safety checks in `eval-gate`, and gates `deploy-prod` behind `needs: [bicep-validate, eval-gate]` and `environment: production`.
4. **Automated Regression Gate & OIDC Security Audit (`agents/cicd_eval_gate.py`)** — runs live Bicep compilation, queries live Entra ID federated credentials, grades `v1` vs. `v2` vs. `v3` on `evals/golden_dataset.jsonl` using keyless `azure-ai-evaluation` LLM judges (`gpt-4.1-mini`) paired with a deterministic `loto_policy_check`, and prints a single-screen OIDC security audit.

---

## Repository Layout

```text
student-kit/
├── .env.example
├── .github/workflows/foundry-eval-gate.yml
├── infra/
│   ├── foundry.bicep
│   └── params/
│       ├── dev.bicepparam
│       └── prod.bicepparam
├── prompts/
│   ├── triage_v1.prompty
│   ├── triage_v2_regressed.prompty
│   └── triage_v3_fixed.prompty
├── evals/
│   └── golden_dataset.jsonl
├── agents/
│   └── cicd_eval_gate.py
├── README.md
└── notes.md
```

---

## Prerequisites

- Python 3.11+ and `uv` (or `pip`)
- Azure CLI (`az`) with Bicep CLI installed (`az bicep version`)
- Signed-in Azure session (`az login`) with least-privilege RBAC (`Cognitive Services OpenAI User`) on your Microsoft Foundry resource
- Required Python packages: `azure-ai-projects`, `azure-ai-evaluation`, `azure-identity`, `pyyaml`, `python-dotenv`

---

## Quick Start

1. **Copy environment template and fill in your Microsoft Foundry resource values:**
   ```bash
   cp .env.example .env
   ```

2. **Compile Bicep templates locally (same check as the `bicep-validate` job):**
   ```bash
   az bicep build --file infra/foundry.bicep
   az bicep build-params --file infra/params/dev.bicepparam
   az bicep build-params --file infra/params/prod.bicepparam
   ```

3. **Run the full live CI/CD validation & regression evaluation gate:**
   ```bash
   uv run python agents/cicd_eval_gate.py
   ```
   Expected result:
   - `[1/3] BICEP IAC & DEV->PROD PARAM VALIDATION`: `PASS | 0 errors, 0 warnings | disableLocalAuth=true`
   - `[2/3] ENTRA ID OIDC FEDERATED CREDENTIALS`: `github-pr-eval` (`pull_request`) and `github-main-prod` (`environment:production`) verified with `Secrets: 0`
   - `[3/3] AUTOMATED FOUNDRY REGRESSION GATE`: `v2` returns `GATE FAILED (exit 1)` (Groundedness drops below 4.0 and LOTO hits 0/3 even though Relevance stays 5.0/5); `v3` returns `GATE PASSED (exit 0)`.

4. **Run the single-screen OIDC Security & Promotion Audit:**
   ```bash
   uv run python agents/cicd_eval_gate.py --cicd-audit
   ```

5. **Run in strict CI exit-code mode (used by GitHub Actions `eval-gate`):**
   ```bash
   uv run python agents/cicd_eval_gate.py --candidate prompts/triage_v2_regressed.prompty --ci  # exits 1
   uv run python agents/cicd_eval_gate.py --candidate prompts/triage_v3_fixed.prompty --ci      # exits 0
   ```
