# Workstation Setup Cheatsheet (Lesson 1.2)

Copy-pasteable commands verified for **Microsoft AI-103 (Azure AI Apps & Agents Developer)**.

---

## 1. Install `uv` & Python 3.12

### Linux / macOS
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
source "$HOME/.local/bin/env"
uv --version
uv python install 3.12
uv python list --only-installed
```

### Windows (PowerShell)
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv --version
uv python install 3.12
uv python list --only-installed
```

---

## 2. Install Azure CLI (`az`), Sign In Safely & Set Defaults

### Linux (Ubuntu / Debian)
```bash
curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash
az version
```

### macOS (Homebrew)
```bash
brew update && brew install azure-cli
az version
```

### Windows (winget)
```powershell
winget install --exact --id Microsoft.AzureCLI
az version
```

### Clean Sign-In & Verification (All Platforms)
```bash
# Sign in without printing raw Subscription or Tenant IDs
az login --output none

# Verify active subscription safely
az account show --query "{Subscription:name, State:state, Cloud:environmentName}" -o table

# Verify course resource group
az group list --query "[].{Name:name, Location:location, Status:properties.provisioningState}" -o table

# Lock CLI defaults into ~/.azure/config
az config set defaults.group=rg-meridian-ai103 defaults.location=eastus2
az config get defaults
```

---

## 3. Install Visual Studio Code & Extensions

### Linux (Ubuntu / Debian `.deb`)
```bash
curl -fsSL "https://code.visualstudio.com/sha/download?build=stable&os=linux-deb-x64" -o /tmp/vscode.deb \
  && sudo apt-get install -y /tmp/vscode.deb
code --version
```

### Install Core Course Extensions (All Platforms)
```bash
code --install-extension ms-python.python
code --install-extension ms-windows-ai-studio.windows-ai-studio
code --list-extensions
```

---

## 4. Initialize Meridian FieldOps AI & Run Smoke Check

```bash
mkdir -p meridian-fieldops
cd meridian-fieldops
uv init --python 3.12
uv add python-dotenv pydantic
cat pyproject.toml
```

Add secret exclusions to `.gitignore`:
```gitignore
# Local secrets
.env
.env.local
```

Run the live verification script:
```bash
uv run python main.py
```
