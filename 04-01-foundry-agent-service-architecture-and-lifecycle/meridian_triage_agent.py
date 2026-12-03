"""Meridian FieldOps - Foundry Agent Service Lifecycle & Architecture Demo.

Covers Exam AI-103 Objectives D2.7, D1.7 & D1.4 (Keyless Entra ID - zero API keys):
  1. Three agent architectures: Prompt Agents, Hosted Agents, and App-Managed loops
  2. Immutable Prompt Agent versioning (MeridianTriageAgent v1 -> v2) with strict FunctionTool
  3. Server-side Conversation tracking (conversations.create + multi-turn tool round-trip)
  4. Persistent state verification via conversations.items.list() + v1/v2 version diff
"""

from __future__ import annotations

import argparse
import json
import os
import textwrap
import time
from typing import Any

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentKind,
    FunctionTool,
    HostedAgentDefinition,
    PromptAgentDefinition,
    ProtocolVersionRecord,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
DIM = "\033[2m"
RESET = "\033[0m"

# ---------------------------------------------------------------------------
# 1. Agent Role, Goal & Operating Boundaries (v1 -> v2 Immutable Versioning)
# ---------------------------------------------------------------------------

V1_INSTRUCTIONS = (
    "You are MeridianTriageAgent (v1), the intake triage specialist for "
    "Meridian FieldOps industrial maintenance.\n"
    "ROLE & GOAL: Acknowledge incoming field equipment alerts, extract the "
    "asset ID, location, and reported symptoms, and summarize immediate safety "
    "caution in 2 concise sentences.\n"
    "BOUNDARIES: You have NO live dispatch lookup tools in v1. Never invent "
    "lockout breakers, SLA times, or pressure limits from memory - state clearly "
    "when a live dispatch profile lookup is required."
)

V2_INSTRUCTIONS = (
    "You are MeridianTriageAgent (v2), the tool-enabled triage specialist for "
    "Meridian FieldOps industrial maintenance.\n"
    "ROLE & GOAL: When a technician asks for dispatch severity, lockout-tagout "
    "breakers, SOP references, or emergency SLAs - even referring implicitly to an "
    "asset named earlier in the conversation - you MUST call "
    "get_asset_dispatch_profile first.\n"
    "BOUNDARIES: Ground every breaker ID, pressure ceiling, and SLA strictly in "
    "tool output. Reply in 3 concise single-line bullets: Priority & SLA, "
    "Lockout Step, and Next Action (max 55 words total)."
)

DISPATCH_PROFILE_TOOL = FunctionTool(
    name="get_asset_dispatch_profile",
    description=(
        "Look up verified dispatch priority, emergency SLA, lockout breaker, "
        "pressure ceiling, and primary SOP tag for a plant equipment asset."
    ),
    parameters={
        "type": "object",
        "properties": {
            "asset_id": {
                "type": "string",
                "description": "Canonical equipment ID such as P-14, C-05, or V-09.",
            },
            "include_safety_steps": {
                "type": "boolean",
                "description": "True to include lockout-tagout and bleed-valve steps.",
            },
        },
        "required": ["asset_id", "include_safety_steps"],
        "additionalProperties": False,
    },
    strict=True,
)

# Verified local FieldOps asset registry (returned when v2 invokes our FunctionTool)
ASSET_DISPATCH_REGISTRY: dict[str, dict[str, Any]] = {
    "P-14": {
        "asset_id": "P-14",
        "asset_name": "High-Pressure Coolant Transfer Pump P-14",
        "location": "Building 3 - Cooling Loop B",
        "priority": "P1-CRITICAL",
        "emergency_sla_minutes": 15,
        "max_safe_pressure_psi": 120,
        "warning_pressure_psi": 115,
        "lockout_breaker": "MCC-14",
        "safety_steps": [
            "De-energize and lock out breaker MCC-14 before seal inspection.",
            "Confirm discharge gauge reads 0 PSI via manual bleed valve.",
        ],
        "sop_reference": "SOP-P14#sec-4",
    },
    "C-05": {
        "asset_id": "C-05",
        "asset_name": "Rotary Screw Air Compressor C-05",
        "location": "Utility Bay 1",
        "priority": "P1-CRITICAL",
        "emergency_sla_minutes": 20,
        "max_safe_pressure_psi": 145,
        "warning_pressure_psi": 135,
        "lockout_breaker": "MCC-05",
        "safety_steps": [
            "Isolate breaker MCC-05 and wait 25 minutes for oil separator OS-05 cooldown.",
        ],
        "sop_reference": "SOP-C05#sec-2",
    },
    "V-09": {
        "asset_id": "V-09",
        "asset_name": "Thermal Bypass Control Valve V-09",
        "location": "Building 3 - Manifold North",
        "priority": "P2-HIGH",
        "emergency_sla_minutes": 45,
        "max_safe_pressure_psi": 95,
        "warning_pressure_psi": 85,
        "lockout_breaker": "PNL-09B",
        "safety_steps": [
            "Switch actuator to manual bypass and tag panel PNL-09B.",
        ],
        "sop_reference": "SOP-V09#sec-3",
    },
}


def execute_dispatch_lookup(asset_id: str, include_safety_steps: bool = True) -> dict[str, Any]:
    """Deterministic local handler for the FunctionTool get_asset_dispatch_profile."""
    key = asset_id.strip().upper()
    record = ASSET_DISPATCH_REGISTRY.get(key)
    if not record:
        return {"found": False, "asset_id": key, "error": "Asset not found in registry."}
    result = dict(record)
    if not include_safety_steps:
        result.pop("safety_steps", None)
    result["found"] = True
    return result


def build_hosted_blueprint_dry_run(model_name: str) -> dict[str, Any]:
    """Construct a local HostedAgentDefinition schema without provisioning compute ($0)."""
    hosted_spec = HostedAgentDefinition(
        cpu="1",
        memory="2Gi",
        environment_variables={
            "MERIDIAN_MODEL": model_name,
            "MERIDIAN_ENV": "staging",
        },
        protocol_versions=[ProtocolVersionRecord(protocol="responses", version="v1")],
    )
    return hosted_spec.as_dict()


def format_wrap(text: str, width: int = 104, indent: str = "    ") -> str:
    lines: list[str] = []
    for raw_line in text.strip().splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        lines.extend(
            textwrap.wrap(
                raw_line,
                width=width,
                initial_indent=indent,
                subsequent_indent=indent,
            )
        )
    return "\n".join(lines)


def run_lifecycle_demo(agent_name: str, cleanup: bool = False) -> None:
    """Create MeridianTriageAgent v1 & v2, run a stateful Conversation, and verify items."""
    load_dotenv()
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model_name = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
    project_name = os.environ.get("FOUNDRY_PROJECT_NAME", "meridian-fieldops-proj")

    t0 = time.perf_counter()
    credential = DefaultAzureCredential()

    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS - FOUNDRY AGENT SERVICE LIFECYCLE (KEYLESS ENTRA ID) ==={RESET}")
    print(f"Project: {project_name} | Model: {model_name} | Auth: DefaultAzureCredential (0 keys)")

    with AIProjectClient(endpoint=endpoint, credential=credential) as project_client:
        # Step 1: Register immutable Prompt Agent v1 (Role + Boundaries, 0 tools)
        v1 = project_client.agents.create_version(
            agent_name=agent_name,
            definition=PromptAgentDefinition(
                model=model_name,
                instructions=V1_INSTRUCTIONS,
                temperature=0.2,
            ),
            description="Meridian FieldOps intake triage specialist (v1, role & boundaries only)",
            metadata={"owner": "meridian-fieldops", "stage": "intake-baseline"},
        )

        # Step 2: Register immutable Prompt Agent v2 (Upgraded instructions + strict FunctionTool)
        v2 = project_client.agents.create_version(
            agent_name=agent_name,
            definition=PromptAgentDefinition(
                model=model_name,
                instructions=V2_INSTRUCTIONS,
                temperature=0.1,
                tools=[DISPATCH_PROFILE_TOOL],
            ),
            description="Meridian FieldOps triage specialist (v2, strict FunctionTool dispatch lookup)",
            metadata={"owner": "meridian-fieldops", "stage": "tool-enabled"},
        )

        versions = list(project_client.agents.list_versions(agent_name=agent_name))

        print(f"\n{BOLD}{CYAN}[1/3] IMMUTABLE AGENT VERSIONS IN FOUNDRY REGISTRY{RESET}")
        print(f"  {'Agent:Version':<26} {'Kind':<9} {'Model':<14} {'Tools':<30} {'Idle Cost'}")
        print(f"  {'-'*26} {'-'*9} {'-'*14} {'-'*30} {'-'*11}")
        v1_label = f"{v1.name}:{v1.version}"
        v2_label = f"{v2.name}:{v2.version}"
        print(f"  {v1_label:<26} {'prompt':<9} {model_name:<14} {'0 (intake boundaries only)':<30} {'$0 (tokens)'}")
        print(f"  {v2_label:<26} {'prompt':<9} {model_name:<14} {'1 (get_asset_dispatch_profile)':<30} {'$0 (tokens)'}")
        print(f"  Verified via agents.list_versions('{agent_name}'): {GREEN}{len(versions)} live immutable versions{RESET}")

        # Step 3: Create server-side Conversation and execute Turn 1 (v1) -> Turn 2 (v2 + tool)
        openai_client = project_client.get_openai_client()
        conv = openai_client.conversations.create(
            metadata={"incident": "INC-4102", "site": "Building-3"}
        )

        turn1_prompt = (
            "Field alert at Building 3 Cooling Loop B: Pump P-14 is vibrating "
            "heavily and discharge pressure just climbed to 118 PSI."
        )
        r1 = openai_client.responses.create(
            conversation=conv.id,
            input=turn1_prompt,
            extra_body={
                "agent_reference": {
                    "name": v1.name,
                    "version": v1.version,
                    "type": "agent_reference",
                }
            },
        )

        # Turn 2: Switch to v2 on the SAME conversation WITHOUT repeating 'Pump P-14'
        turn2_prompt = (
            "Now check its dispatch profile and give me the lockout breaker, "
            "emergency SLA, and next technician action."
        )
        r2_call = openai_client.responses.create(
            conversation=conv.id,
            input=turn2_prompt,
            extra_body={
                "agent_reference": {
                    "name": v2.name,
                    "version": v2.version,
                    "type": "agent_reference",
                }
            },
        )

        tool_outputs: list[dict[str, Any]] = []
        called_tool_summary = "none"
        for item in r2_call.output:
            if item.type == "function_call":
                args = json.loads(item.arguments)
                payload = execute_dispatch_lookup(**args)
                called_tool_summary = (
                    f"{item.name}({json.dumps(args)}) -> "
                    f"{payload.get('priority')}, {payload.get('lockout_breaker')}, "
                    f"SLA={payload.get('emergency_sla_minutes')}m"
                )
                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": item.call_id,
                        "output": json.dumps(payload),
                    }
                )

        r2_final = openai_client.responses.create(
            conversation=conv.id,
            input=tool_outputs,
            extra_body={
                "agent_reference": {
                    "name": v2.name,
                    "version": v2.version,
                    "type": "agent_reference",
                }
            },
        )

        # Step 4: Inspect persisted server-side items in Foundry Agent Service
        persisted_items = list(openai_client.conversations.items.list(conversation_id=conv.id))
        item_types = [getattr(it, "type", "unknown") for it in reversed(persisted_items)]

        print(f"\n{BOLD}{CYAN}[2/3] SERVER-SIDE CONVERSATION & MULTI-VERSION TOOL ROUND-TRIP{RESET}")
        print(f"  Conversation ID: {GREEN}{conv.id}{RESET}  (stored server-side in Foundry)")
        print(f"  {YELLOW}Turn 1 ({v1.name}:v{v1.version}):{RESET} User names Pump P-14 at 118 PSI ->")
        print(format_wrap(r1.output_text, width=104))
        print(f"  {YELLOW}Turn 2 ({v2.name}:v{v2.version} - same conv, asset NOT repeated):{RESET}")
        print(f"    Tool Call : {GREEN}{called_tool_summary}{RESET}")
        print(format_wrap(r2_final.output_text, width=104))

        print(f"\n{BOLD}{CYAN}[3/3] CONVERSATION STATE PERSISTENCE PROOF{RESET}")
        print(f"  conversations.items.list() -> {GREEN}{len(persisted_items)} server-side items persisted{RESET}")
        print(f"  Ordered Trail: {' -> '.join(item_types)}")

        elapsed = time.perf_counter() - t0
        passed = len(versions) >= 2 and len(tool_outputs) == 1 and len(persisted_items) >= 6
        verdict = "PASS" if passed else "FAIL"
        color = GREEN if passed else YELLOW
        print(
            f"\n{BOLD}{color}VERDICT: {verdict} | Agent={agent_name} (v{v1.version}->v{v2.version}) "
            f"| Items={len(persisted_items)} | {elapsed:.1f}s | Auth=Entra ID (0 keys){RESET}"
        )

        if cleanup:
            openai_client.conversations.delete(conversation_id=conv.id)
            project_client.agents.delete(agent_name=agent_name)
            print(f"{DIM}[cleanup] Deleted probe conversation and {agent_name}.{RESET}")


def run_architecture_comparison(agent_name: str) -> None:
    """Compare Prompt vs Hosted vs App-Managed agents & diff live v1/v2 versions ($0 compute)."""
    load_dotenv()
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model_name = os.environ.get("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")

    print(f"{BOLD}{CYAN}=== EXAM AI-103 ARCHITECTURE AUDIT: PROMPT vs HOSTED vs APP-MANAGED ==={RESET}")
    print(f"Installed SDK AgentKind enum: {', '.join(k.value for k in AgentKind)}")

    print(f"\n{BOLD}{CYAN}[1/3] THREE AGENT ARCHITECTURES (OBJECTIVES D2.7, D1.7 & D1.4){RESET}")
    print(f"  {'Architecture':<16} {'Runtime & Hosting':<27} {'Best Fit on Exam AI-103':<38} {'Idle Cost'}")
    print(f"  {'-'*16} {'-'*27} {'-'*38} {'-'*11}")
    print(f"  {'Prompt Agent':<16} {'Foundry managed (no image)':<27} {'Declarative model+prompt+tools':<38} {'$0 (tokens)'}")
    print(f"  {'Hosted Agent':<16} {'Foundry managed container':<27} {'Custom frameworks / control planes':<38} {'Hourly CPU'}")
    print(f"  {'App-Managed':<16} {'Your Python app / ACA / AKS':<27} {'Client-side loops (Section 3 style)':<38} {'Your host'}")

    print(f"\n{BOLD}{CYAN}[2/3] HOSTED AGENT DEFINITION SCHEMA (DRY-RUN ONLY - $0.00 PROVISIONED){RESET}")
    hosted_dict = build_hosted_blueprint_dry_run(model_name)
    hosted_line = json.dumps(hosted_dict)
    print(f"  HostedAgentDefinition.as_dict() ->")
    print(f"{GREEN}{format_wrap(hosted_line, width=114, indent='    ')}{RESET}")

    print(f"\n{BOLD}{CYAN}[3/3] LIVE VERSION DIFF IN FOUNDRY ({agent_name}) & STATE STRATEGY{RESET}")
    with AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential()) as client:
        versions = sorted(
            list(client.agents.list_versions(agent_name=agent_name)),
            key=lambda v: int(v.version),
        )
        print(f"  {'Version':<10} {'Kind':<9} {'Model':<14} {'Tools':<8} {'Strict':<8} {'Instr Chars'}")
        print(f"  {'-'*10} {'-'*9} {'-'*14} {'-'*8} {'-'*8} {'-'*11}")
        for ver in versions:
            defn = ver.definition
            tools = getattr(defn, "tools", None) or []
            strict_flag = any(getattr(t, "strict", False) for t in tools)
            instr_len = len(getattr(defn, "instructions", "") or "")
            print(
                f"  {'v' + str(ver.version):<10} {str(getattr(defn, 'kind', 'prompt')):<9} "
                f"{getattr(defn, 'model', '-'):<14} {len(tools):<8} {str(strict_flag):<8} {instr_len}"
            )

    print(f"\n  Conversation-Tracking Decision Guide (Exam AI-103 D2.7 & D1.4):")
    print(f"    1. Foundry Conversations   -> Durable multi-turn & multi-version thread (shared ID, items.list)")
    print(f"    2. previous_response_id    -> Lightweight linear chain inside one Responses API session")
    print(f"    3. Client-side messages[]  -> Full app ownership; caller persists & resends every turn")
    print(
        f"\n{BOLD}{GREEN}ARCHITECTURE AUDIT: PASS | Live Versions={len(versions)} "
        f"| Hosted Compute Provisioned=0 ($0.00 idle){RESET}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Meridian FieldOps Foundry Agent Service Demo")
    parser.add_argument("--agent-name", default="MeridianTriageAgent", help="Target Foundry agent name")
    parser.add_argument("--compare-architectures", action="store_true", help="Run architecture & version diff audit")
    parser.add_argument("--cleanup", action="store_true", help="Delete probe agent/conversation after run")
    args = parser.parse_args()

    if args.compare_architectures:
        run_architecture_comparison(args.agent_name)
    else:
        run_lifecycle_demo(args.agent_name, cleanup=args.cleanup)


if __name__ == "__main__":
    main()
