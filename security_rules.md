# SECURITY_RULES.md — Server-Side Validation, Secrets & Patching Baseline

> **Core Principle (OWASP):** Browser checks can be bypassed in seconds. Input validation, rate limiting, and encryption only count when enforced on the **server**.

## Mandatory Verification Questions & Hard Rules

| # | Question to Hold the Build Against | Mandatory Standard | Proof Required Before Launch |
| :--- | :--- | :--- | :--- |
| **1** | **Is every field checked on the server before anything is saved (not just in the browser)?** | Reject unknown fields (`extra="forbid"` / Zod `.strict()`), enforce types, lengths, and formats on every API route before DB writes. | Automated test sending raw invalid payloads directly to API (bypassing UI) returning `400/422`. |
| **2** | **What happens when someone types code (`<script>`, SQL, shell) into a form instead of a message?** | Input is rejected or neutralized via parameterized SQL queries and strict output encoding/CSP—never executed or rendered as raw HTML. | Test payload (`<script>alert(1)</script>`, `' OR 1=1--`) stored safely as inert text or blocked. |
| **3** | **Where do passwords and API keys live? Are they absent from the code?** | Stored exclusively in a secret vault / environment variables—never pasted into Git, frontend bundles, or logs. | `gitleaks` scan across full Git history returns `0` findings. |
| **4** | **How many wrong passwords before a login is slowed down or locked?** | Progressive throttling after **3 failed attempts** and temporary lockout / CAPTCHA after **5 failed attempts** (per IP and per account). | Live brute-force test confirming `429 Too Many Requests` / lockout triggers at attempt #5. |
| **5** | **Is client data encrypted at rest and in transit?** | TLS 1.2/1.3 in transit (`HSTS` enabled) and AES-256 encryption at rest for databases, backups, and object storage. | TLS/SSL check + database/storage encryption config screenshot. |
| **6** | **Who installs security updates and how often?** | Named owner (Founder / DevOps) runs automated dependency & OS security patches **weekly**, and **within 24 hours** for critical CVEs. | Automated Dependabot/Renovate/patch schedule active in repo. |
