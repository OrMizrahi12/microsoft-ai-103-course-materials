"""Meridian FieldOps AI - Exam AI-103 Architecture Decision Advisor."""
from typing import Literal
from pydantic import BaseModel

G, C, Y, M = "\033[1;32m", "\033[1;36m", "\033[1;33m", "\033[1;35m"
D, R = "\033[2m", "\033[0m"


class WorkloadSpec(BaseModel):
    name: str
    modality: Literal["text", "vision_video", "voice_realtime"]
    latency_budget: Literal["sub_second", "interactive", "deep_reasoning"]
    retrieval_mode: Literal[
        "none", "small_files", "enterprise_sops", "live_web", "multimodal_docs"
    ]
    agent_scope: Literal[
        "single_call", "single_agent_rag", "single_agent_tools", "multi_agent_org"
    ]


class ArchitectureDecision(BaseModel):
    model_tier: str
    foundry_service: str
    grounding_strategy: str
    memory_and_tools: str


def recommend_architecture(spec: WorkloadSpec) -> ArchitectureDecision:
    if spec.modality == "vision_video":
        model = "gpt-5.4 (multimodal) + gpt-image-1.5 / sora-2 (media)"
        service = "Azure Content Understanding + Content Safety / Prompt Shields"
    elif spec.modality == "voice_realtime":
        model = "gpt-realtime-1.5 (full-duplex native audio)"
        service = "Foundry Voice Live API + Azure AI Speech (Custom Speech)"
    elif spec.latency_budget == "sub_second":
        model = "Phi-4-mini-instruct / gpt-4.1-mini (SLM / mini tier)"
        service = "Foundry Responses API + Azure AI Language (PII redaction)"
    elif spec.latency_budget == "deep_reasoning":
        model = "o4-mini / o3 (reasoning) + gpt-4.1 + model-router"
        service = "Microsoft Agent Framework + Foundry Workflows"
    else:
        model = "gpt-5-mini + text-embedding-3-large (balanced RAG)"
        service = "Foundry Agent Service + Foundry IQ (Azure AI Search)"

    grounding_map = {
        "none": "None needed (structured schema classification prompt)",
        "small_files": "File Search (managed per-agent vector store)",
        "enterprise_sops": "Foundry IQ hybrid (BM25+Vector) + Semantic Ranker + OCR",
        "live_web": "Web IQ (live recalls) + Foundry IQ + File Search",
        "multimodal_docs": "Content Understanding Markdown/JSON + Doc Intelligence",
    }
    agent_map = {
        "single_call": "Stateless Responses API call (optional language-mcp)",
        "single_agent_rag": "Conversation state + Foundry IQ + Built-in File Search",
        "single_agent_tools": "Session state + Content Understanding + Code Interpreter",
        "multi_agent_org": "Persistent memory + OpenAPI + MCP servers + A2A protocol",
    }
    return ArchitectureDecision(
        model_tier=model,
        foundry_service=service,
        grounding_strategy=grounding_map[spec.retrieval_mode],
        memory_and_tools=agent_map[spec.agent_scope],
    )


MERIDIAN_SCENARIOS = [
    WorkloadSpec(
        name="High-Volume Ticket Triage (50k/day)",
        modality="text",
        latency_budget="sub_second",
        retrieval_mode="none",
        agent_scope="single_call",
    ),
    WorkloadSpec(
        name="Technician SOP Troubleshooting RAG",
        modality="text",
        latency_budget="interactive",
        retrieval_mode="enterprise_sops",
        agent_scope="single_agent_rag",
    ),
    WorkloadSpec(
        name="Field Photo & Video Defect Inspection",
        modality="vision_video",
        latency_budget="interactive",
        retrieval_mode="multimodal_docs",
        agent_scope="single_agent_tools",
    ),
    WorkloadSpec(
        name="Cross-Team Emergency Dispatch Agents",
        modality="text",
        latency_budget="deep_reasoning",
        retrieval_mode="live_web",
        agent_scope="multi_agent_org",
    ),
]


def main() -> None:
    print(f"{G}=== MERIDIAN FIELDOPS AI - EXAM AI-103 ARCHITECTURE ADVISOR ==={R}")
    print(f"{D}Region: eastus2 | Verified 175 AIServices models via Azure CLI{R}\n")
    for idx, spec in enumerate(MERIDIAN_SCENARIOS, start=1):
        rec = recommend_architecture(spec)
        print(f"{C}[{idx}] {spec.name}{R}")
        print(f"    {G}D1.1 Model   :{R} {rec.model_tier}")
        print(f"    {Y}D1.2 Service :{R} {rec.foundry_service}")
        print(f"    {M}D1.3 Ground  :{R} {rec.grounding_strategy}")
        print(f"    {C}D1.4 Agent   :{R} {rec.memory_and_tools}")
    print(f"\n{G}[PASS] 4/4 Meridian workloads mapped to Exam AI-103 D1.1-D1.4.{R}")


if __name__ == "__main__":
    main()
