# Lesson 5.2 — Cross-Boundary Multi-Agent Discovery & Delegation with A2A (Agent2Agent)

**Course:** Microsoft Exam AI-103: Developing AI Apps and Agents on Azure  
**Exam Objective:** D2.10 — Implement orchestrated multi-agent solutions (cross-boundary multi-agent discovery & delegation with A2A vs. MCP vs. in-process Agent Framework workflows)

## What You Will Build

A complete, keyless cross-boundary Agent2Agent (A2A) architecture on Microsoft Foundry using Microsoft Entra ID (`DefaultAzureCredential`, zero API keys):

1. **Decoupled A2A Specialist Server (`a2a_reliability_server.py`):**
   - Publishes a standards-compliant A2A v1.0 Agent Card at `/.well-known/agent-card.json` (`MeridianReliabilitySpecialist`, `protocolVersion: "1.0"`, `capabilities`, `defaultInputModes`, `defaultOutputModes`, `skills`, and `entra_bearer` `securitySchemes`).
   - Enforces Microsoft Entra ID Bearer JWT validation (`verify_entra_bearer` inspecting issuer, audience `https://ai.azure.com`, and expiry), returning `HTTP 401 Unauthorized` + `WWW-Authenticate` on missing or invalid tokens before any model executes.
   - Executes A2A JSON-RPC 2.0 `message/send` and `tasks/get` lifecycles (`submitted -> working -> completed`) with structured Pydantic JSON artifacts (`ReliabilityAssessment`) powered live by keyless Microsoft Foundry `gpt-4.1-mini` while keeping internal prompts and ISO-10816 vibration thresholds strictly opaque.
2. **Keyless A2A Coordinator & Foundry Native Integration (`a2a_delegation_lab.py`):**
   - Dynamically discovers the remote Agent Card without hardcoding internal prompts or endpoints.
   - Proves live `HTTP 401 Unauthorized` blocking on anonymous calls and authenticated task delegation with `DefaultAzureCredential`.
   - Exercises Microsoft Foundry's native incoming A2A v1.0 endpoint (`MeridianReliabilityA2A` at `/agentCard/v1.0` via `agent-framework-a2a` `A2AAgent`) and verifies the outgoing `REMOTE_A2A` project connection (`a2a-meridian-reliability`) wired to `MeridianA2ACoordinator` via GA `A2ATool` (`type: a2a`, `a2a_version: "1.0"`).
   - Runs `--a2a-audit` to compare **MCP** vs. **A2A** vs. **Microsoft Agent Framework Graphs** side by side and verify zero prompt leakage and `$0.00/day` idle cost.

## Files Included

- [`a2a_reliability_server.py`](a2a_reliability_server.py) — Decoupled Starlette/Uvicorn A2A specialist server with `/.well-known/agent-card.json`, Entra ID Bearer JWT verification, JSON-RPC 2.0 `message/send` + `tasks/get`, and keyless Foundry `gpt-4.1-mini` execution.
- [`a2a_delegation_lab.py`](a2a_delegation_lab.py) — Keyless Python coordinator lab running dynamic card discovery, `401` security verification, authenticated task delegation, Foundry native A2A invocation, and `--a2a-audit` protocol boundary checks.
- [`.env.example`](.env.example) — Environment variable template for keyless Microsoft Entra ID authentication (no API keys).
- [`notes.md`](notes.md) — Concise Exam AI-103 Objective D2.10 study notes, protocol boundary matrix, and key terms.

## Quick Start

1. Copy `.env.example` to `.env` and fill in your Microsoft Foundry project endpoint, resource name, and project name.
2. Sign in via Azure CLI (`az login`) using an identity with Azure RBAC access to your Microsoft Foundry project.
3. Install dependencies:
   ```bash
   uv pip install azure-ai-projects azure-identity a2a-sdk agent-framework-a2a starlette uvicorn pyjwt pydantic httpx python-dotenv
   ```
4. Place both scripts under `agents/` and run the live end-to-end lab and protocol audit:
   ```bash
   uv run python agents/a2a_delegation_lab.py
   uv run python agents/a2a_delegation_lab.py --a2a-audit
   ```

## Exam AI-103 D2.10 Protocol Boundary Reference

| Pattern | Connects | Contract & Auth | State & Opacity |
|---|---|---|---|
| **MCP (Agent-to-Tool)** | Agent -> Deterministic tools, APIs & resources | Tool schemas & Foundry Toolboxes | Stateless tool invocation |
| **Agent Framework Graph** | Tightly coupled in-process specialists | Typed Python graph / workflow edges | Shared typed state & convergence caps |
| **A2A (Agent-to-Agent)** | Autonomous peer agents across service/org boundaries | `/.well-known/agent-card.json` + Entra ID RBAC/JWT + JSON-RPC 2.0 | Opaque internal prompts/tools; durable task lifecycle (`submitted -> working -> completed`) |
