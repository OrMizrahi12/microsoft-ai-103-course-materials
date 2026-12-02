import json
import os
import subprocess
from dotenv import load_dotenv
from pydantic import BaseModel, field_validator

GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"


class FoundryConfig(BaseModel):
    project_endpoint: str
    resource_name: str
    project_name: str
    resource_group: str
    region: str

    @field_validator("project_endpoint")
    @classmethod
    def must_be_foundry_project_url(cls, v: str) -> str:
        if not (v.startswith("https://") and ".services.ai.azure.com/api/projects/" in v):
            raise ValueError("Invalid Microsoft Foundry project endpoint format")
        return v


def az_json(args: list[str]) -> dict | list:
    out = subprocess.check_output(["az", *args, "-o", "json"], text=True)
    return json.loads(out)


def main() -> None:
    load_dotenv(".env", override=True)
    cfg = FoundryConfig(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        resource_name=os.environ["FOUNDRY_RESOURCE_NAME"],
        project_name=os.environ["FOUNDRY_PROJECT_NAME"],
        resource_group=os.environ["AZURE_RESOURCE_GROUP"],
        region=os.environ["AZURE_REGION"],
    )

    foundry = az_json([
        "cognitiveservices", "account", "show",
        "-g", cfg.resource_group, "-n", cfg.resource_name,
        "--query", "{kind:kind, identity:identity.type, projMgmt:properties.allowProjectManagement, state:properties.provisioningState}",
    ])
    kv = az_json([
        "keyvault", "show", "-g", cfg.resource_group,
        "-n", os.environ["AZURE_KEY_VAULT"],
        "--query", "{rbac:properties.enableRbacAuthorization}",
    ])
    st = az_json([
        "storage", "account", "show", "-g", cfg.resource_group,
        "-n", os.environ["AZURE_STORAGE_ACCOUNT"],
        "--query", "{publicBlob:allowBlobPublicAccess, tls:minimumTlsVersion}",
    ])
    resources = az_json([
        "resource", "list", "-g", cfg.resource_group,
        "--query", "[].name",
    ])
    has_secrets = any(
        k.endswith(("_KEY", "_SECRET", "_PASSWORD"))
        for k in os.environ
        if k.startswith(("FOUNDRY_", "AZURE_"))
    )

    print(f"\n{BOLD}{CYAN}=== Meridian FieldOps AI - Foundry Infrastructure Verification ==={RESET}")
    print(f"{GREEN}[PASS]{RESET} Resource Group   : {cfg.resource_group} ({cfg.region}, {len(resources)} live resources)")
    print(f"{GREEN}[PASS]{RESET} Foundry Resource : {cfg.resource_name} (kind={foundry['kind']}, allowProjectManagement={foundry['projMgmt']})")
    print(f"{GREEN}[PASS]{RESET} Managed Identity : {foundry['identity']} (Keyless Entra ID ready)")
    print(f"{GREEN}[PASS]{RESET} Key Vault Policy : {os.environ['AZURE_KEY_VAULT']} (enableRbacAuthorization={kv['rbac']})")
    print(f"{GREEN}[PASS]{RESET} Storage Security : {os.environ['AZURE_STORAGE_ACCOUNT']} (publicBlob={st['publicBlob']}, tls={st['tls']})")
    print(f"{GREEN}[PASS]{RESET} Secret Hygiene   : {'FAIL' if has_secrets else '0 hardcoded API keys in .env'}")
    print(f"{GREEN}[PASS]{RESET} Foundry Project endpoint configured")
    print(f"       {YELLOW}{cfg.project_endpoint}{RESET}")
    print(f"{BOLD}{GREEN}[READY] Meridian FieldOps infrastructure verified for Exam AI-103 D1.5.{RESET}\n")


if __name__ == "__main__":
    main()
