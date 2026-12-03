# Lesson 5.1 — Multi-Agent Orchestration with Microsoft Agent Framework & Foundry Workflows

**Course:** Microsoft Exam AI-103 — Developing AI Apps and Agents on Azure  
**Objectives Covered:**
- **D2.10:** Implement orchestrated multi-agent solutions
- **D2.11:** Build autonomous or semiautonomous workflows with safeguards

---

## What Is in This Kit

| File | Purpose |
|---|---|
| `multi_agent_workflow.py` | Complete keyless Python workflow built with Microsoft Agent Framework (`FoundryChatClient`, `Executor`, `@handler`, `WorkflowContext` shared state, parallel Fan-Out/Fan-In, conditional edges, `EscalationFallbackExecutor`, `WorkflowConvergenceException` cycle breaker, and `--topology-audit`). |
| `meridian_ops_workflow.yaml` | Declarative Microsoft Foundry Workflow CSDL YAML definition (`OnConversationStart`, `InvokeAzureAgent`, `ConditionGroup`, `EndConversation`) for `MeridianOpsWorkflow`. |
| `.env.example` | Environment variable template (no API keys required — uses keyless Microsoft Entra ID via `DefaultAzureCredential`). |
| `notes.md` | Concise Exam AI-103 D2.10 & D2.11 study sheet: 5 canonical topologies, Agent Framework vs. Foundry Workflows comparison, safeguard constants, and exam decision matrix. |

---

## Prerequisites

1. **Python 3.11+** with `uv` (or `pip`)
2. **Azure CLI** signed in (`az login`) with **Azure AI User** / **Cognitive Services OpenAI User** RBAC on your Microsoft Foundry project
3. A Microsoft Foundry project with `gpt-4.1-mini` deployed (keyless Entra ID enabled)

---

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Foundry project endpoint and deployment name:
   ```bash
   cp .env.example .env
   ```
2. Install the required packages:
   ```bash
   uv pip install agent-framework-core agent-framework-foundry agent-framework-orchestrations azure-ai-projects azure-identity python-dotenv
   ```
3. Run the live multi-agent orchestration demo (Scenario A approved Fan-Out/Fan-In dispatch, Scenario B deterministic LOTO safety fallback, and the cyclic `WorkflowConvergenceException` breaker):
   ```bash
   uv run python multi_agent_workflow.py
   ```
4. Run the Exam AI-103 D2.10 topology and workflow graph audit:
   ```bash
   uv run python multi_agent_workflow.py --topology-audit
   ```

---

## Note on Declarative Microsoft Foundry Workflows

Microsoft Foundry retired hosted declarative workflows into **view-only mode on December 1, 2026** and directs teams to build all new production multi-agent workflows with **Microsoft Agent Framework**. Keep `meridian_ops_workflow.yaml` as a reference for comparing CSDL YAML branching against code-first Python graphs tested on Exam AI-103.
