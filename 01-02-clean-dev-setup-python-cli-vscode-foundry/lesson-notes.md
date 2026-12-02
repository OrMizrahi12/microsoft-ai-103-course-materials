# Lesson 1.2 Notes — Clean Developer Workstation Setup

## Learning Outcomes
By the end of this lesson, you will have:
1. **Python 3.12 + `uv` and Azure CLI (`az`)** installed and verified on your PATH.
2. **Visual Studio Code + Foundry Toolkit for VS Code** configured with the live Model Catalog.
3. **The Meridian FieldOps AI starter workspace** initialized with lockfile reproducibility, secret hygiene, and a passing end-to-end smoke check against live Azure.

---

## Architecture: The 4-Layer Local AI Workstation Stack

| Layer | Component | Verified In Lesson | Purpose |
|---|---|---|---|
| **01** | Python 3.12.16 + `uv` (`0.13.12`) | `uv --version`, `uv python list --only-installed` | Standalone CPython runtime, isolated `.venv`, deterministic `uv.lock` |
| **02** | Azure CLI (`2.94.0`) | `az version`, `az account show`, `az group list`, `az config get defaults` | Cloud resource management, safe auth (`--output none`), local Python SDK credentials |
| **03** | VS Code (`1.149.0`) + Foundry Toolkit | `code --version`, `code --list-extensions`, live Model Catalog | Code editor, Pylance/debugging, Model Catalog & Agent/Model Playgrounds |
| **04** | Meridian FieldOps Workspace | `uv init`, `uv add`, `uv run python main.py` | Reproducible project scaffold, `.gitignore` + `.env.example` secret hygiene, live smoke test |

---

## Chapter-by-Chapter Summary

### Chapter 1 — GitHub Account, `uv`, and Python 3.12
- **GitHub prerequisite:** Create a free personal GitHub account (`https://github.com/signup`) with a verified email address and username so you can clone course starter kits and run GitHub Actions evaluations later.
- **Install `uv`:** Use Astral's official installer, reload your shell PATH (`source $HOME/.local/bin/env`), and verify with `uv --version`.
- **Pin Python 3.12:** Run `uv python install 3.12`. Because `uv` fetches a prebuilt standalone CPython binary instead of compiling from source, installation finishes in seconds.
- **Engineering Decision — Why `uv` over plain `pip` + `venv`:** One deterministic `uv.lock` file keeps every lesson's dependencies identical across Windows, macOS, and Linux, eliminating package drift.

### Chapter 2 — Azure CLI Installation, Clean Sign-In & CLI Defaults
- **Install Azure CLI:** Use Microsoft's official Linux installer (`curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash`) or the official macOS/Windows installer, then verify with `az version`.
- **Clean Authentication:** Always run `az login --output none` instead of bare `az login` so raw Subscription and Tenant IDs are never printed to your terminal when screen-sharing or recording.
- **Filtered Verification:** Use JMESPath `--query` with `-o table` on `az account show` and `az group list` to verify your subscription (`Enabled`, `AzureCloud`) and `rg-meridian-ai103` (`eastus2`, `Succeeded`) without exposing raw IDs.
- **Engineering Decision — Lock CLI Defaults Early:** Run `az config set defaults.group=rg-meridian-ai103 defaults.location=eastus2` so every future command targets the right resource group and region automatically without manual `-g` / `-l` typos.

### Chapter 3 — Visual Studio Code & Foundry Toolkit
- **Install VS Code:** Install the official stable package and verify with `code --version`.
- **Readable Editor Settings:** Use a legible editor font size (e.g., 26 px for demos or your comfortable reading size), a dark theme, minimap off, and startup popups disabled.
- **Install Extensions from the CLI:**
  - `code --install-extension ms-python.python` (Python, Pylance, debugging)
  - `code --install-extension ms-windows-ai-studio.windows-ai-studio` (Foundry Toolkit for Visual Studio Code — Microsoft kept the original publisher namespace after rebranding AI Toolkit)
- **Foundry Toolkit Tour:**
  - **My Resources:** Set Foundry Project, Models, Agents, Tools, Knowledge, Evaluations.
  - **Developer Tools:** Discover (Model Catalog, Tool Catalog) and Build (Create Agent, Agent Inspector, Hosted Agent Playground, Model Playground).
  - **Model Catalog:** Verify live catalog loading (215+ models including frontier OpenAI models, GPT-Image-2, Phi-4, and Microsoft Foundry Hosted Models).

### Chapter 4 — Meridian FieldOps AI Workspace & Smoke Check
- **Scaffold Workspace:** Create `meridian-fieldops`, run `uv init --python 3.12`, and add base dependencies with `uv add python-dotenv pydantic`.
- **Secret Hygiene:**
  - Update `.gitignore` to exclude `.env` and `.env.local` under a `# Local secrets` section.
  - Commit `.env.example` with safe placeholder values only (`FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL_DEPLOYMENT_NAME=gpt-5-mini`, `AZURE_REGION=eastus2`, `AZURE_RESOURCE_GROUP=rg-meridian-ai103`).
- **End-to-End Smoke Check:** Run `uv run python main.py` to validate Python 3.12, Pydantic configuration loading, and live Azure CLI access to `rg-meridian-ai103` in one command.

---

## Key Terms
- **`uv`:** Fast Rust-based Python runtime and package manager.
- **Azure CLI (`az`):** Command-line tool for managing Azure resources and authenticating local Python SDKs.
- **Foundry Toolkit:** Official VS Code extension (`ms-windows-ai-studio.windows-ai-studio`) for browsing models, testing playgrounds, and inspecting agents beside your code.
- **`uv.lock`:** Lockfile pinning exact resolved package versions and hashes for reproducible installs across operating systems.
- **`.env.example`:** Safe committable configuration template paired with a gitignored `.env` file for real local secrets.

---

## Recall Check
**Question:** Which file holds safe placeholder variables that you commit to Git, and which file holds real secrets that `.gitignore` blocks?

**Answer:** `.env.example` is the safe template you commit so teammates see what environment variables the application requires, whereas `.env` holds real local credentials and stays ignored by Git so secrets never leave your machine.

---

## Primary Sources
- GitHub Docs — Creating an account on GitHub: https://docs.github.com/en/get-started/start-your-journey/creating-an-account-on-github
- Astral `uv` Documentation: https://docs.astral.sh/uv/
- Microsoft Learn — Install the Azure CLI on Linux: https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux
- Visual Studio Code Linux Setup: https://code.visualstudio.com/docs/setup/linux
