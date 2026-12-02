# Azure Onboarding & Guardrail Checklist (Lesson 1.1)

Complete every checkbox below before moving on to Lesson 1.2 (Local Environment Setup).

## Part A — Azure Account Verification
- [ ] Reviewed the official [Exam AI-103 Study Guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-103) and bookmarked it for open-book exam practice.
- [ ] Created an Azure account using **Azure Free Account** ($200/30-day credit), **Pay-As-You-Go**, or **Azure for Students** ($100 credit).
- [ ] Verified mobile SMS and payment card identity (if using Free/Pay-As-You-Go) using exact English billing details.
- [ ] *(Recommended if on Free Account)* Upgraded to **Pay-As-You-Go** inside the portal so you keep your remaining $200 credit while unlocking full Microsoft Foundry quotas.

## Part B — Azure Portal Verification (`portal.azure.com`)
- [ ] Signed into [portal.azure.com](https://portal.azure.com).
- [ ] Practiced global search shortcut **`G + /`**.
- [ ] Opened **Subscriptions** and confirmed your subscription status is **Active**.
- [ ] Opened **Microsoft Entra ID** and confirmed your active tenant/directory loads cleanly.
- [ ] Confirmed your primary region decision: **`East US 2` (`eastus2`)** (or **`Sweden Central`** if you prefer Europe).

## Part C — Cost Budget Guardrail
- [ ] Navigated to **Cost Management + Billing** -> **Budgets** -> **+ Add**.
- [ ] Set **Name** to `ai103-course-budget`.
- [ ] Set **Reset period** to `Monthly` and **Budget amount** to `$50` (or your preferred monthly ceiling).
- [ ] Configured three alert conditions:
  - [ ] `Actual` at `50%`
  - [ ] `Actual` at `80%`
  - [ ] `Forecasted` at `100%`
- [ ] Added your active email address under **Alert recipients (email)** and clicked **Create**.
- [ ] Confirmed `ai103-course-budget` appears live in the Budgets list.

## Part D — Capstone Resource Group
- [ ] Navigated to **Resource groups** -> **+ Create**.
- [ ] Selected your active subscription.
- [ ] Set **Resource group** name to `rg-meridian-ai103`.
- [ ] Set **Region** to `(US) East US 2`.
- [ ] Added tags on the **Tags** tab:
  - [ ] `course` = `ai-103`
  - [ ] `project` = `meridian-fieldops`
- [ ] Verified **Validation passed** on **Review + create** and clicked **Create**.
- [ ] Opened `rg-meridian-ai103` -> **Overview** and confirmed **Location: East US 2** and both tags appear under Essentials.

## Part E — Microsoft Foundry Access Check
- [ ] Opened [ai.azure.com](https://ai.azure.com) in the same browser session and confirmed you are signed into the same Azure account/tenant.

> **Ready for Lesson 1.2:** Do not install Python, `uv`, Azure CLI, or VS Code manually yet if you want to follow our clean, pinned setup step by step in Lesson 1.2.
