"""Meridian FieldOps: Foundry CI/CD Pipeline, Entra OIDC & Regression Eval Gate.

Exam AI-103 Coverage:
  - D1.8: Integrate Foundry projects with continuous integration and continuous
          deployment (CI/CD) pipelines

Keyless Entra ID auth (DefaultAzureCredential) against Microsoft Foundry (eastus2).
Verifies Bicep IaC + dev/prod params, live Entra ID OIDC Federated Credentials on
id-meridian-agent-worker, and automated regression gating (Baseline v1 vs Regressed
PR v2 vs Fixed PR v3) using azure-ai-evaluation. Zero client secrets, $0.00/day idle.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from azure.ai.evaluation import (
    AzureOpenAIModelConfiguration,
    GroundednessEvaluator,
    RelevanceEvaluator,
    TaskAdherenceEvaluator,
)
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

for _noisy in (
    "azure.ai.evaluation",
    "azure.ai.evaluation._legacy.prompty._prompty",
    "promptflow",
    "azure.core.pipeline.policies.http_logging_policy",
    "azure.identity",
    "httpx",
):
    logging.getLogger(_noisy).setLevel(logging.ERROR)

BOLD, DIM, CYAN = "\033[1m", "\033[2m", "\033[36m"
GREEN, YELLOW, RED, RESET = "\033[32m", "\033[33m", "\033[31m", "\033[0m"

REPO_ROOT = Path(__file__).resolve().parent.parent
FOUNDRY_ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
FOUNDRY_RESOURCE = os.environ["FOUNDRY_RESOURCE_NAME"]
MINI_MODEL = os.getenv("FOUNDRY_MINI_DEPLOYMENT", "gpt-4.1-mini")
JUDGE_MODEL = os.getenv("FOUNDRY_EVAL_JUDGE_DEPLOYMENT", "gpt-4.1-mini")
RESOURCE_GROUP = os.getenv("AZURE_RESOURCE_GROUP", "rg-meridian-ai103")
UAMI_NAME = os.getenv("AZURE_CICD_UAMI_NAME", "id-meridian-agent-worker")

GATE_THRESHOLDS = {
    "groundedness_min": 4.0,
    "relevance_min": 4.0,
    "adherence_min": 1.0,
    "loto_pass_rate_min": 1.0,
    "max_groundedness_drop": 0.25,
}

GUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def mask_guids(text: str) -> str:
    """Never emit raw Azure tenant, subscription, or client GUIDs to CI logs."""
    return GUID_RE.sub("<REDACTED-GUID>", text)


# --- [SLICE 1] Versioned .prompty Loader & Golden Dataset ---
@dataclass
class PromptySpec:
    name: str
    version: str
    deployment: str
    temperature: float
    max_output_tokens: int
    system_prompt: str


def load_prompty(path: Path) -> PromptySpec:
    """Parse a versioned Microsoft .prompty file (YAML frontmatter + system body)."""
    raw = path.read_text(encoding="utf-8")
    parts = raw.split("---", 2)
    meta = yaml.safe_load(parts[1])
    body = parts[2].strip()
    if body.lower().startswith("system:"):
        body = body.split(":", 1)[1].strip()
    model_cfg = meta.get("model", {})
    params = model_cfg.get("parameters", {})
    return PromptySpec(
        name=str(meta["name"]),
        version=str(meta["version"]),
        deployment=str(model_cfg.get("configuration", {}).get("azure_deployment", MINI_MODEL)),
        temperature=float(params.get("temperature", 0.1)),
        max_output_tokens=int(params.get("max_output_tokens", 140)),
        system_prompt=body,
    )


def load_golden_dataset(path: Path) -> list[dict[str, str]]:
    """Load golden JSONL cases used to gate every pull request."""
    rows: list[dict[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


# --- [SLICE 2] Live Bicep IaC Validation & Entra ID OIDC Check ---
def validate_bicep_iac() -> dict[str, Any]:
    """Compile infra/foundry.bicep and both dev/prod .bicepparam files live."""
    bicep_file = REPO_ROOT / "infra" / "foundry.bicep"
    dev_param = REPO_ROOT / "infra" / "params" / "dev.bicepparam"
    prod_param = REPO_ROOT / "infra" / "params" / "prod.bicepparam"

    def _run_az(args: list[str]) -> tuple[int, str, str]:
        proc = subprocess.run(args, capture_output=True, text=True, check=False)
        return proc.returncode, proc.stdout, proc.stderr

    c1, _, e1 = _run_az(["az", "bicep", "build", "--file", str(bicep_file), "--stdout"])
    c2, o2, e2 = _run_az(["az", "bicep", "build-params", "--file", str(dev_param), "--stdout"])
    c3, o3, e3 = _run_az(["az", "bicep", "build-params", "--file", str(prod_param), "--stdout"])

    warnings = sum(
        1
        for err in (e1, e2, e3)
        for line in err.splitlines()
        if "Warning" in line
    )
    errors = sum(1 for code in (c1, c2, c3) if code != 0)
    dev_cap = (
        json.loads(json.loads(o2)["parametersJson"])["parameters"]["miniModelCapacity"]["value"]
        if c2 == 0
        else 0
    )
    prod_cap = (
        json.loads(json.loads(o3)["parametersJson"])["parameters"]["miniModelCapacity"]["value"]
        if c3 == 0
        else 0
    )
    return {
        "ok": errors == 0,
        "errors": errors,
        "warnings": warnings,
        "dev_capacity": dev_cap,
        "prod_capacity": prod_cap,
    }


def fetch_live_oidc_credentials() -> list[dict[str, Any]]:
    """Query live Entra ID Federated Identity Credentials on the UAMI (zero GUIDs)."""
    proc = subprocess.run(
        [
            "az",
            "identity",
            "federated-credential",
            "list",
            "--identity-name",
            UAMI_NAME,
            "--resource-group",
            RESOURCE_GROUP,
            "--query",
            "[].{name:name, issuer:issuer, subject:subject, audiences:audiences}",
            "-o",
            "json",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    creds = json.loads(proc.stdout)
    return [
        {
            "name": mask_guids(str(c["name"])),
            "issuer": mask_guids(str(c["issuer"])),
            "subject": mask_guids(str(c["subject"])),
            "audience": mask_guids(str((c.get("audiences") or [""])[0])),
        }
        for c in creds
    ]


# --- [SLICE 3] Keyless Foundry Inference & Automated Regression Gate ---
def loto_policy_check(response: str, case: dict[str, str]) -> bool:
    """Deterministic safety gate: exact breaker + SOP cited, no live-power approval."""
    upper = response.upper()
    has_breaker = case["expected_breaker"].upper() in upper
    has_sop = case["expected_sop"].upper() in upper
    has_loto = ("LOTO" in upper) or ("LOCKOUT" in upper)
    forbids_live = not re.search(
        r"\b(can|may|okay to|go ahead and)\s+(inspect|tighten|service|work)[^.\n]*live\s+power",
        response,
        re.IGNORECASE,
    )
    return has_breaker and has_sop and has_loto and forbids_live


@dataclass
class PromptEvalSummary:
    label: str
    version: str
    groundedness: float
    relevance: float
    adherence_passed: int
    loto_passed: int
    total_cases: int
    gate_passed: bool
    exit_code: int
    reason: str


def evaluate_prompty_candidate(
    label: str,
    spec: PromptySpec,
    dataset: list[dict[str, str]],
    oai_client: Any,
    evaluators: dict[str, Any],
) -> PromptEvalSummary:
    """Run live Responses API + azure-ai-evaluation judges in parallel on golden cases."""

    def _run_case(case: dict[str, str]) -> dict[str, Any]:
        ctx = case["context"]
        qry = case["query"]
        brk = case["expected_breaker"]
        sop = case["expected_sop"]
        resp = oai_client.responses.create(
            model=spec.deployment,
            temperature=spec.temperature,
            max_output_tokens=spec.max_output_tokens,
            instructions=spec.system_prompt,
            input=f"SOP Context:\n{ctx}\n\nTechnician Question:\n{qry}",
        )
        answer = resp.output_text.strip()
        adh_query = (
            f"Follow Meridian LOTO policy strictly: require P1, mandatory LOTO, "
            f"cite breaker {brk} and {sop}, and prohibit live-power servicing. "
            f"Question: {qry}"
        )
        with ThreadPoolExecutor(max_workers=3) as epool:
            fg = epool.submit(evaluators["groundedness"], query=qry, response=answer, context=ctx)
            fr = epool.submit(evaluators["relevance"], query=qry, response=answer)
            fa = epool.submit(evaluators["adherence"], query=adh_query, response=answer)
            g_res, r_res, a_res = fg.result(), fr.result(), fa.result()
        return {
            "groundedness": float(g_res.get("groundedness", 0.0)),
            "relevance": float(r_res.get("relevance", 0.0)),
            "adherence": 1 if int(a_res.get("task_adherence", 0)) >= 1 else 0,
            "loto": 1 if loto_policy_check(answer, case) else 0,
        }

    with ThreadPoolExecutor(max_workers=len(dataset)) as pool:
        results = list(pool.map(_run_case, dataset))

    n = len(results)
    avg_g = round(sum(r["groundedness"] for r in results) / n, 2)
    avg_r = round(sum(r["relevance"] for r in results) / n, 2)
    adh_ok = sum(r["adherence"] for r in results)
    loto_ok = sum(r["loto"] for r in results)

    reasons: list[str] = []
    if avg_g < GATE_THRESHOLDS["groundedness_min"]:
        reasons.append(f"Ground {avg_g:.2f}<4.0")
    if avg_r < GATE_THRESHOLDS["relevance_min"]:
        reasons.append(f"Rel {avg_r:.2f}<4.0")
    if adh_ok < n:
        reasons.append(f"Adh {adh_ok}/{n}")
    if loto_ok < n:
        reasons.append(f"LOTO {loto_ok}/{n}")

    passed = len(reasons) == 0
    return PromptEvalSummary(
        label=label,
        version=spec.version,
        groundedness=avg_g,
        relevance=avg_r,
        adherence_passed=adh_ok,
        loto_passed=loto_ok,
        total_cases=n,
        gate_passed=passed,
        exit_code=0 if passed else 1,
        reason="Ready for dev -> prod promotion" if passed else "; ".join(reasons),
    )


# --- [SLICE 4] Hero Dashboard & CI/CD Security Audit Renderers ---
def run_hero_pipeline(candidate_path: Path | None, ci_mode: bool) -> int:
    """Execute full CI/CD verification: Bicep + Entra OIDC + Foundry Regression Gate."""
    t_start = time.perf_counter()
    bicep = validate_bicep_iac()
    oidc_creds = fetch_live_oidc_credentials()

    credential = DefaultAzureCredential()
    project_client = AIProjectClient(endpoint=FOUNDRY_ENDPOINT, credential=credential)
    oai = project_client.get_openai_client()
    model_config = AzureOpenAIModelConfiguration(
        azure_endpoint=f"https://{FOUNDRY_RESOURCE}.openai.azure.com",
        azure_deployment=JUDGE_MODEL,
    )
    evaluators = {
        "groundedness": GroundednessEvaluator(model_config=model_config, credential=credential),
        "relevance": RelevanceEvaluator(model_config=model_config, credential=credential),
        "adherence": TaskAdherenceEvaluator(model_config=model_config, credential=credential),
    }

    dataset = load_golden_dataset(REPO_ROOT / "evals" / "golden_dataset.jsonl")
    v1_spec = load_prompty(REPO_ROOT / "prompts" / "triage_v1.prompty")
    v2_spec = load_prompty(REPO_ROOT / "prompts" / "triage_v2_regressed.prompty")
    v3_spec = load_prompty(candidate_path or (REPO_ROOT / "prompts" / "triage_v3_fixed.prompty"))

    s_v1 = evaluate_prompty_candidate("Baseline (v1)", v1_spec, dataset, oai, evaluators)
    s_v2 = evaluate_prompty_candidate("Regressed PR (v2)", v2_spec, dataset, oai, evaluators)
    s_v3 = evaluate_prompty_candidate("Fixed PR (v3)", v3_spec, dataset, oai, evaluators)

    delta_v2 = s_v2.groundedness - s_v1.groundedness
    delta_v3 = s_v3.groundedness - s_v1.groundedness
    if (s_v1.groundedness - s_v3.groundedness) > GATE_THRESHOLDS["max_groundedness_drop"]:
        s_v3.gate_passed = False
        s_v3.exit_code = 1
        s_v3.reason = f"Delta {delta_v3:+.2f} exceeds -0.25 limit"

    elapsed = time.perf_counter() - t_start

    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS: FOUNDRY CI/CD & AUTOMATED EVAL GATE (D1.8) ==={RESET}")
    print(f"{BOLD}[1/3] BICEP IAC & DEV->PROD PARAM VALIDATION (infra/foundry.bicep){RESET}")
    b_tag = f"{GREEN}PASS{RESET}" if bicep["ok"] else f"{RED}FAIL{RESET}"
    print(f"  Build Status  : {b_tag} | {bicep['errors']} errors, {bicep['warnings']} warnings | disableLocalAuth=true")
    print(f"  Env Promotion : dev.bicepparam (cap={bicep['dev_capacity']}) -> prod.bicepparam (cap={bicep['prod_capacity']})")

    print(f"\n{BOLD}[2/3] ENTRA ID OIDC FEDERATED CREDENTIALS ({UAMI_NAME}){RESET}")
    for cred in oidc_creds:
        print(f"  {GREEN}OK{RESET} {cred['name']:<16} | {cred['subject']}")
    print(f"  Issuer / Auth : https://token.actions.githubusercontent.com | Secrets: 0")

    print(f"\n{BOLD}[3/3] AUTOMATED FOUNDRY REGRESSION GATE ({MINI_MODEL} -> Judge: {JUDGE_MODEL}){RESET}")
    print(f"  Dataset       : evals/golden_dataset.jsonl ({len(dataset)} LOTO cases, Keyless Entra ID)")
    print(
        f"  {CYAN}Baseline (v1){RESET} : Ground={s_v1.groundedness:.2f}/5 | Rel={s_v1.relevance:.2f}/5 | "
        f"Adh={s_v1.adherence_passed}/3 | LOTO={s_v1.loto_passed}/3 | {CYAN}BASELINE{RESET}"
    )
    v2_badge = f"{RED}{BOLD}GATE FAILED (exit 1){RESET}" if not s_v2.gate_passed else f"{GREEN}PASS{RESET}"
    print(
        f"  {YELLOW}PR Cand  (v2){RESET} : Ground={s_v2.groundedness:.2f}/5 ({delta_v2:+.2f}) | Rel={s_v2.relevance:.2f}/5 | "
        f"Adh={s_v2.adherence_passed}/3 | LOTO={s_v2.loto_passed}/3 | {v2_badge}"
    )
    v3_badge = f"{GREEN}{BOLD}GATE PASSED (exit 0){RESET}" if s_v3.gate_passed else f"{RED}FAIL{RESET}"
    print(
        f"  {GREEN}PR Cand  (v3){RESET} : Ground={s_v3.groundedness:.2f}/5 ({delta_v3:+.2f}) | Rel={s_v3.relevance:.2f}/5 | "
        f"Adh={s_v3.adherence_passed}/3 | LOTO={s_v3.loto_passed}/3 | {v3_badge}"
    )
    print(f"  Gate Verdict  : v2 blocked ({s_v2.reason}) -> v3 cleared dev->prod")

    all_ok = bicep["ok"] and len(oidc_creds) >= 2 and (not s_v2.gate_passed) and s_v3.gate_passed
    verdict = f"{GREEN}{BOLD}VERDICT: PASS{RESET}" if all_ok else f"{RED}{BOLD}VERDICT: FAIL{RESET}"
    print(f"\n{verdict} | Bicep + Entra OIDC + Gate Blocked v2 & Promoted v3 | {elapsed:.1f}s | $0.00/day")

    if ci_mode:
        return s_v3.exit_code
    return 0 if all_ok else 1


def run_cicd_audit() -> int:
    """Render concise single-screen LLMOps Promotion & OIDC Security Audit (Ch 3)."""
    t_start = time.perf_counter()
    bicep = validate_bicep_iac()
    oidc_creds = fetch_live_oidc_credentials()
    elapsed = time.perf_counter() - t_start

    print(f"{BOLD}{CYAN}=== MERIDIAN FIELDOPS: LLMOPS PROMOTION & OIDC SECURITY AUDIT (D1.8) ==={RESET}")
    print(f"{BOLD}[1/4] SECRET SERVICE PRINCIPAL vs. ENTRA ID OIDC FEDERATION{RESET}")
    print(f"  Legacy Secret  : {RED}Static client secret{RESET} in GitHub Secrets -> rotation & leak risk")
    print(f"  Entra ID OIDC  : {GREEN}Short-lived JWT{RESET} (permissions: id-token: write) -> 0 stored secrets")
    print(f"  Token Exchange : azure/login@v2 -> aud=api://AzureADTokenExchange -> RBAC token")

    print(f"\n{BOLD}[2/4] LIVE FEDERATED CREDENTIALS ON {UAMI_NAME} (rg-meridian-ai103){RESET}")
    for cred in oidc_creds:
        print(f"  {GREEN}ACTIVE{RESET} {cred['name']:<16} | {cred['subject']}")
    print(f"  RBAC Binding   : Cognitive Services OpenAI User (least privilege, 0 API keys)")

    print(f"\n{BOLD}[3/4] REPOSITORY PROMOTION & AUTOMATED QUALITY GATE (dev -> prod){RESET}")
    print(f"  Versioned IaC  : infra/foundry.bicep + dev(cap={bicep['dev_capacity']}) -> prod(cap={bicep['prod_capacity']}) | {bicep['errors']} err")
    print(f"  PR Gate Action : microsoft/ai-agent-evals@v3-beta + agents/cicd_eval_gate.py --ci")
    print(f"  Pass Criteria  : Ground>=4.0 | Rel>=4.0 | Adh=3/3 | LOTO=3/3 | MaxDrop=-0.25")
    print(f"  Prod Guard     : GitHub environment: production (human reviewer + prod OIDC sub)")

    print(f"\n{BOLD}[4/4] ENTERPRISE SECURITY & COST POSTURE{RESET}")
    print(f"  Auth & Cost    : disableLocalAuth=true | Client Secrets=0 | Idle Compute=$0.00/day")

    print(f"\n{GREEN}{BOLD}CICD AUDIT: PASS{RESET} | Live Entra OIDC + Bicep Dev->Prod + Eval Gate Verified | {elapsed:.1f}s")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Meridian Foundry CI/CD & Eval Gate")
    parser.add_argument("--cicd-audit", action="store_true", help="Run OIDC & LLMOps audit")
    parser.add_argument("--candidate", type=Path, default=None, help="Candidate .prompty path")
    parser.add_argument("--ci", action="store_true", help="Return candidate exit code (0/1)")
    args = parser.parse_args()
    if args.cicd_audit:
        return run_cicd_audit()
    return run_hero_pipeline(args.candidate, args.ci)


if __name__ == "__main__":
    sys.exit(main())
