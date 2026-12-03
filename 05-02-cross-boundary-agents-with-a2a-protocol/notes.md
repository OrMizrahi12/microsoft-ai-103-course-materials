# Study Notes — Lesson 5.2: Cross-Boundary Multi-Agent Discovery & Delegation with A2A

**Exam AI-103 Objective D2.10:** Implement orchestrated multi-agent solutions

## Core Concepts

### 1. When to Choose MCP vs. Agent Framework Graphs vs. A2A
- **MCP (Model Context Protocol):** Use when an agent needs deterministic access to external tools, APIs, databases, or data resources via explicit tool schemas and Toolboxes.
- **Microsoft Agent Framework Workflows / Graphs:** Use when tightly coupled specialists live inside one application boundary and share typed workflow state, deterministic edges, or convergence caps.
- **A2A (Agent2Agent Protocol):** Use when autonomous peer agents owned by separate services, teams, or organizations must discover capabilities dynamically and delegate tasks without sharing internal prompts, tools, memory, or calibration thresholds.

### 2. Standards-Compliant A2A Agent Card (`/.well-known/agent-card.json`)
- Advertises `name`, `description`, `url`, `version`, `protocolVersion` (`"1.0"`), `capabilities`, `defaultInputModes`, `defaultOutputModes`, `skills`, and `securitySchemes` (such as `entra_bearer` HTTP Bearer JWT scoped to `https://ai.azure.com/.default`).
- Callers fetch the Agent Card at runtime to discover target URLs, skill IDs, and required authentication schemes without hardcoding remote internals.
- **Opacity guarantee:** Private system instructions, ISO-10816 thresholds, and internal model choices remain strictly hidden behind the specialist service boundary.

### 3. Cross-Boundary Security & JSON-RPC 2.0 Task Lifecycle
- **Authentication Gate:** Missing or invalid `Authorization: Bearer <jwt>` headers must be rejected immediately with `HTTP 401 Unauthorized` and a `WWW-Authenticate: Bearer` challenge before any LLM inference runs.
- **Durable Task States:** `message/send` creates a task ID and transitions through `submitted -> working -> completed`, persisting structured JSON artifacts for durable lookup via `tasks/get`.

### 4. Microsoft Foundry Native A2A Surfaces
- **Incoming A2A Endpoint:** A hosted Foundry Prompt Agent (e.g., `MeridianReliabilityA2A`) can expose both `Responses protocol` and `A2A protocol` (`Active`), serving `/agentCard/v1.0` and JSON-RPC behind Microsoft Entra ID Azure RBAC (returning `401` unauthenticated and `200 OK` with `DefaultAzureCredential`).
- **Outgoing Project Connection (`REMOTE_A2A`):** Stores the remote A2A base endpoint and `ProjectManagedIdentity` authentication cleanly in a named connection (`a2a-meridian-reliability`) separate from agent prompts.
- **Declarative GA `A2ATool` (`v1.0`):** Binds the remote connection to a coordinator agent (`MeridianA2ACoordinator`) with `type: a2a`, `a2a_version: "1.0"`, `project_connection_id`, `agent_card_path: /agentCard/v1.0`, and `send_credentials_for_agent_card: true`.

## Five Key Terms for Exam AI-103
1. **A2A Protocol:** Open standard for peer agent-to-agent discovery and task delegation across service and organizational boundaries.
2. **Agent Card:** JSON metadata contract (`/.well-known/agent-card.json` or `/agentCard/v1.0`) declaring skills, modes, capabilities, and security schemes while keeping internals opaque.
3. **MCP vs. A2A:** Architectural boundary separating agent-to-tool integration (MCP) from autonomous peer-to-peer delegation (A2A).
4. **A2A Task Lifecycle:** JSON-RPC 2.0 `message/send` and `tasks/get` progression (`submitted -> working -> completed`) returning structured artifacts.
5. **Microsoft Foundry Native A2A:** Built-in incoming RBAC-protected A2A agent endpoints paired with outgoing `REMOTE_A2A` project connections and GA `A2ATool` definitions.
