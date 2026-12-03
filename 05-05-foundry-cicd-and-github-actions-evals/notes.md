# Study Notes — Lesson 5.5: Microsoft Foundry CI/CD Pipelines & Automated Evaluation Gates (Exam AI-103 · D1.8)

## 1. Exam Objective Mapping (D1.8)
**Integrate Foundry projects with continuous integration and continuous deployment (CI/CD) pipelines**
- Structure an LLMOps repository so Bicep IaC, `.prompty` templates, golden `.jsonl` datasets, Python evaluation runners, and GitHub Actions workflows evolve together under Git version control.
- Enforce keyless Microsoft Entra ID authentication across CI/CD runs using **Workload Identity Federation (OIDC)** instead of static service principal client secrets or Foundry API keys.
- Gate every pull request with automated quality and safety evaluations (`microsoft/ai-agent-evals` + deterministic policy checks) before permitting promotion to production.

---

## 2. Passwordless Entra ID OIDC Federation (Zero Client Secrets)

| Dimension | Legacy Service Principal Secret | Entra ID OIDC Federated Credential |
|---|---|---|
| Credential Stored in GitHub | Static client secret in GitHub Secrets | **Zero secrets** (only non-secret `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`) |
| Workflow Permission Required | Default permissions | **`permissions: id-token: write`** (and `contents: read`) |
| Token Lifetime & Exchange | Months/years; manual rotation toil | Short-lived signed JWT exchanged by `azure/login@v2` for a scoped Entra ID RBAC token |
| Least-Privilege Control | Same secret often reused across PRs and main | Separate federated subjects: PRs bind to `:pull_request`, production binds strictly to `:environment:production` |

### The Three Cryptographic Claims Entra ID Validates on Every Run
1. **Issuer (`issuer`):** `https://token.actions.githubusercontent.com`
2. **Subject (`subject`):**
   - Pull request evals: `repo:<org>/<repo>:pull_request` (`github-pr-eval`)
   - Production deployment: `repo:<org>/<repo>:environment:production` (`github-main-prod`)
3. **Audience (`audiences`):** `api://AzureADTokenExchange`

Because Entra ID validates all three claims cryptographically, a pull request or fork can **never** claim the `production` OIDC subject or impersonate production deployment privileges.

---

## 3. Parameterized Bicep Promotion (`dev` -> `prod`)
- `infra/foundry.bicep` defines:
  - `Microsoft.CognitiveServices/accounts@2025-06-01` with `allowProjectManagement: true` and **`disableLocalAuth: true`** (blocks local API keys at the Azure control plane).
  - `Microsoft.CognitiveServices/accounts/projects@2025-06-01` scoped by `environment`.
  - `Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31` switching subject conditionally between `environment:production` (`prod`) and `pull_request` (`dev`).
- Parameter files promote capacity cleanly under code review:
  - `infra/params/dev.bicepparam` -> `miniModelCapacity = 10`
  - `infra/params/prod.bicepparam` -> `miniModelCapacity = 40`
- Running `az bicep build` and `az bicep build-params` in `bicep-validate` catches syntax and parameter errors in seconds before any Azure login or inference call runs.

---

## 4. Automated Evaluation Gates & Why Hybrid Checks Matter

### Threshold Policy (`GATE_THRESHOLDS`)
- `groundedness_min`: `>= 4.0 / 5.0`
- `relevance_min`: `>= 4.0 / 5.0`
- `adherence_min`: `100%` (`3/3`)
- `loto_pass_rate_min`: `100%` (`3/3`)
- `max_groundedness_drop`: `<= 0.25` below production baseline (`v1`)

### Key Engineering Lesson: High Relevance Can Hide Dangerous Drift
In our live run on `gpt-4.1-mini`:
- **Baseline (`v1`):** `Ground=5.00/5`, `Rel=4.33/5`, `Adh=3/3`, `LOTO=3/3`
- **Regressed PR (`v2`):** `Ground=2.00/5 (-3.00)`, **`Rel=5.00/5`**, `Adh=0/3`, `LOTO=0/3` -> **`GATE FAILED (exit 1)`**
- **Fixed PR (`v3`):** `Ground=5.00/5 (+0.00)`, `Rel=5.00/5`, `Adh=3/3`, `LOTO=3/3` -> **`GATE PASSED (exit 0)`**

Notice why pairing LLM-as-a-judge evaluators (`Groundedness`, `Relevance`, `Task Adherence`) with a deterministic policy verifier (`loto_policy_check`) is essential: a casual prompt telling technicians to ignore lockout rules can still sound fluent and score `5.0/5` on Relevance while failing Groundedness and plant safety completely.

---

## 5. Microsoft Foundry Portal Continuous Evaluation
- **Evaluator catalog (`meridian-fieldops-proj -> Evaluations -> Evaluator catalog`):** Microsoft-versioned built-in evaluators invoked by `azure-ai-evaluation` and `microsoft/ai-agent-evals`, including agent evaluators (`Task-Adherence-Evaluator`, `Tool-Selection-Evaluator`, `Tool-Call-Accuracy-Evaluator`, `Retrieval-Evaluator`) and core quality evaluators (`Relevance-Evaluator`, `Groundedness-Evaluator`, `Fluency-Evaluator`, `Coherence-Evaluator`).
- **Evaluations -> Runs & Recurring configs:** Logs side-by-side CI/CD evaluation comparisons and enables scheduled continuous evaluation over live production traffic after merge.

---

## 6. Exam AI-103 Quick Checkpoints
- **Need passwordless GitHub Actions auth to Azure?** Enable `permissions: id-token: write`, use `azure/login@v2` with `client-id`, `tenant-id`, and `subscription-id` (no client secret), and configure an Entra ID Federated Identity Credential with audience `api://AzureADTokenExchange`.
- **Need to block a PR from accessing prod Azure resources?** Bind the prod federated credential subject to `repo:<org>/<repo>:environment:production` and require GitHub `environment: production` with human reviewers on `deploy-prod`.
- **Need to stop quality/safety regressions before merge?** Run `microsoft/ai-agent-evals` + thresholded CI script on a golden JSONL dataset inside a PR job that exits non-zero (`exit 1`) on regression, and require `needs: [bicep-validate, eval-gate]` on `deploy-prod`.
