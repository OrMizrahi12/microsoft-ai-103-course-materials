# Lesson 1.1 Notes — Exam AI-103 Roadmap, Azure Setup & Cost Guardrails

## 1. The Exam AI-103 Architecture & Capstone
Microsoft Exam **AI-103** (*Developing AI Apps and Agents on Azure*) earns the **Microsoft Certified: Azure AI Apps and Agents Developer Associate** certification. Rather than building isolated throwaway demos, every section of this course extends a single production-style application: **Meridian FieldOps AI** — an AI-assisted field operations platform for utility and infrastructure technicians.

- **Exam Logistics:**
  - Passing score: **700 / 1000**
  - Format: Multiple-choice, case studies, drag-and-drop architecture/code ordering, and interactive scenarios
  - Open-book policy: Live read-only access to **Microsoft Learn** documentation during the exam (no external search engines)
  - Language track in this course: **Python** (Azure SDK for Python, Microsoft Foundry SDK, OpenAI Python SDK)

## 2. Opening an Azure Account from Zero
| Option | Upfront Credit | Credit Card Required? | Best For |
|---|---|---|---|
| **Azure Free Account** | **$200** for 30 days + 12 months popular free services | Yes (identity verification only; $0 charge unless you upgrade) | First-time Azure learners starting from zero |
| **Pay-As-You-Go** | Metered per-token / per-call usage (most course labs cost pennies) | Yes | Unlocking full Microsoft Foundry model quotas and continuing past day 30 |
| **Azure for Students** | **$100** for 12 months (renewable while enrolled) | No (`.edu` or academic email verification) | Accredited university/college students |

> **Important Tip:** If you start with the **Azure Free Account**, upgrading to **Pay-As-You-Go** inside the first 30 days **keeps your remaining $200 credit** while removing free-tier quota limits on Microsoft Foundry model deployments.

### Four-Step Verification Sequence
1. **Microsoft Account** — Sign in with an Outlook, Gmail, or work email you control.
2. **SMS Phone Verification** — Use a standard mobile carrier line (VoIP / virtual numbers are routinely rejected).
3. **Card Identity Verification** — Use a standard international credit or debit card (prepaid/virtual cards often fail verification) and enter your legal name and billing address in exact English characters matching your bank statement.
4. **Agreement & Portal Entry** — Accept the subscription agreement to land directly in `portal.azure.com`.

## 3. Azure Portal Mental Model & Hierarchy
Understanding Azure's four-level scope hierarchy prevents permission and billing confusion throughout the exam:

```text
Microsoft Entra ID Tenant  (Identity boundary — users, service principals, managed identities)
  └── Subscription         (Billing, quota, and RBAC boundary)
        └── Resource Group (Logical lifecycle container for related resources)
              └── Resources (Foundry hubs/projects, AI Search, Storage, Key Vault, OpenAI models)
```

### Fast Portal Navigation
- Press **`G + /`** anywhere in the Azure Portal to jump straight to the global search bar.
- Check **Subscriptions** first to verify your subscription status is **Active** and confirm your RBAC role (**Owner** or **Contributor**).
- Check **Microsoft Entra ID** to confirm which directory/tenant you are signed into — later, all keyless authentication (`DefaultAzureCredential` and Managed Identities) flows through Entra ID.

## 4. Standard Region Choice: East US 2 (`eastus2`)
Regional availability is one of the most common pitfalls when preparing for AI-103. Not every Azure region hosts the latest Microsoft Foundry models and agent capabilities.

- **Primary Course Region:** **`East US 2` (`eastus2`)**
  - Broadest support for **Microsoft Foundry Agent Service**, reasoning and multimodal models, **`gpt-image`**, **Sora**, **Azure AI Content Understanding**, **Voice Live API**, and **Foundry IQ**.
- **European Fallback Region:** **`Sweden Central` (`swedencentral`)**
  - Strong European alternative with broad Foundry model and agent feature parity.
- **Rule of Thumb:** Pick **one** primary region on Day 1 and keep your Resource Group, Microsoft Foundry project, Storage, and Azure AI Search in that same region to avoid cross-region latency, egress charges, and unsupported feature links.

## 5. Cost Guardrail First (`ai103-course-budget`)
Before deploying any AI model, create a subscription-scoped budget in **Cost Management + Billing -> Budgets**:
- **Budget Name:** `ai103-course-budget`
- **Reset Period:** `Monthly`
- **Budget Amount:** `$50.00` (adjust lower or higher to match your personal comfort level)
- **Alert Thresholds:**
  - `50%` of budget — **Actual** (`$25.00`)
  - `80%` of budget — **Actual** (`$40.00`)
  - `100%` of budget — **Forecasted** (`$50.00`)
- **Important Reminder:** An Azure Budget sends email alerts (and can optionally trigger Azure Action Groups / automation), **but it does not automatically stop or delete running resources**. Always verify cleanup at the end of hands-on labs.

## 6. Clean Resource Group (`rg-meridian-ai103`)
Create one dedicated Resource Group for the course capstone:
- **Resource Group Name:** `rg-meridian-ai103`
- **Region:** `(US) East US 2`
- **Tags:**
  - `course` = `ai-103`
  - `project` = `meridian-fieldops`

Putting every course resource inside `rg-meridian-ai103` lets you inspect costs by resource group or tag and tear down your entire lab environment cleanly with a single delete operation when you finish the certification.

## Key Terms Introduced
- **Microsoft Foundry** (`ai.azure.com`) — Unified Azure platform for models, agents, evaluations, guardrails, and observability.
- **Subscription** — The billing and quota boundary in Azure.
- **Microsoft Entra ID** — Cloud identity provider managing users, RBAC roles, and keyless Managed Identities.
- **Resource Group** — Logical lifecycle container for deploying, tagging, and deleting related Azure resources together.
- **Cost Budget** — Automated spending threshold monitor with actual and forecasted email alerts.
- **East US 2 (`eastus2`)** — Standardized primary region for Exam AI-103 labs and Microsoft Foundry features.
