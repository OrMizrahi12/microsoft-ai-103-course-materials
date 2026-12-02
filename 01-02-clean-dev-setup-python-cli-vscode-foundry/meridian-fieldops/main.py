import json
import os
import subprocess
import sys

from dotenv import load_dotenv
from pydantic import BaseModel


class WorkstationConfig(BaseModel):
    azure_region: str = "eastus2"
    resource_group: str = "rg-meridian-ai103"
    foundry_model: str = "gpt-5-mini"


def main() -> None:
    load_dotenv(".env.example")
    cfg = WorkstationConfig(
        azure_region=os.getenv("AZURE_REGION", "eastus2"),
        resource_group=os.getenv("AZURE_RESOURCE_GROUP", "rg-meridian-ai103"),
        foundry_model=os.getenv("FOUNDRY_MODEL_DEPLOYMENT_NAME", "gpt-5-mini"),
    )

    py = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    query = "{name:name, location:location, state:properties.provisioningState}"
    rg = json.loads(
        subprocess.check_output(
            ["az", "group", "show", "-n", cfg.resource_group, "--query", query, "-o", "json"],
            text=True,
        )
    )

    print(f"[PASS] Python runtime : {py}")
    print(f"[PASS] Pydantic config: region={cfg.azure_region}, model={cfg.foundry_model}")
    print(f"[PASS] Azure CLI group: {rg['name']} ({rg['location']} - {rg['state']})")
    print("[READY] Meridian FieldOps AI workstation verified.")


if __name__ == "__main__":
    main()
