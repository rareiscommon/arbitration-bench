# LAUNCH_CHECKLIST.md — Pre-Launch Proof Gate & 10-Pillar Operations Blueprint

> **Golden Rule:** An app that works in a demo is **not** the same as an app that is safe with your clients' details. **Do not launch until every single box below is ticked—not most of it, all of it—before the first real client signs in.**

## Part A — The 5 Mandatory Pre-Build & Pre-Launch Proof Gates
- [ ] **1. Questions Sent Before Code Is Signed:** All 5 specification docs handed to the builder before implementation.
- [ ] **2. Written Answers Locked In:** All 5 short documents (`SECURITY_RULES.md`, `LOGIN_RULES.md`, `DATA_RULES.md`, `THREAT_MAP.md`, `LAUNCH_CHECKLIST.md`) completed and stored in the repo.
- [ ] **3. Security Rules Built & Shown Working:** Server-side validation, XSS/SQLi neutralization, secret vault (`gitleaks` = 0), brute-force lockout, encryption, and patch schedule demonstrated live.
- [ ] **4. Login Rules Built & Tested Across All Roles:** Verified **Client**, **Team Member**, and **Admin** accounts individually (confirming least-privilege table + server-enforced sign-out).
- [ ] **5. Data Rules & Pen-Test Verified (`0` Open Issues):** Minimal data fields, zero card numbers in DB, 30-day deletion workflow + jurisdiction compliance (`PDPL`, `GDPR`, `UK GDPR`, `LGPD`, `PIPEDA`/provincial), and pre-launch pen-test report with **0 open issues**.

---

## Part B — Complete 10-Pillar Operations Blueprint (0% to 100% Scale)

| # | Pillar | What 100% Operations Guarantees | Gate |
| :--- | :--- | :--- | :--- |
| 1 | **Product & Market (Business / GTM)** | Validated ICP, clear positioning, canonical branding, and repeatable acquisition channels. | [ ] |
| 2 | **Design & User Experience (UI/UX)** | Frictionless onboarding, clean responsive UI, clear CTAs, and zero broken states. | [ ] |
| 3 | **Software Development (SDLC)** | Core features complete, automated tests passing (`pytest` / `cargo test`), linter clean, CI/CD active. | [ ] |
| 4 | **Data & AI/ML (DataOps & LLMOps)** | Deterministic schemas, verified datasets/indexes, latency targets met, and eval benchmarks passing. | [ ] |
| 5 | Infrastructure & Reliability (DevOps / SRE) | Production hosting live, /health & /readyz probes, automated backups, uptime alerts, and DR plan. | [ ] |
| 6 | Security Engineering (AppSec, CloudSec, AISec) | All 5 security/threat/login/data gates verified live with 0 open pen-test issues. | [ ] |
| 7 | Distribution & Monetization | Published on target channels (Web, MCP/Package Registries, Stores) with live PCI-compliant billing & tax/VAT webhooks. | [ ] |
| 8 | Governance, Legal & Trust (GRC) | Privacy Policy, Terms of Service, DPA, and regional compliance (PDPL, GDPR, UK GDPR, LGPD, PIPEDA) live. | [ ] |
| 9 | Customer Success & Support | Quickstart docs, troubleshooting guide, support inbox/ticketing, and public status visibility. | [ ] |
| 10 | Corporate, Finance & People Ops | Legal entity registered, business banking, bookkeeping, and tax compliance (ZATCA / corporate tax). | [ ] |
