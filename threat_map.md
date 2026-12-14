# THREAT_MAP.md — Attack Surface Map & Pre-Launch Penetration Testing Gate

> **Mandatory Sequence:** **Threat Map -> Penetration Test -> Zero Open Issues -> Launch -> First Real Clients.** Never reverse this order.

## 1. Entry-Point Threat Matrix & Mitigations

| Entry Point | Threat Question | Risk Rating | Mandatory Control |
| :--- | :--- | :---: | :--- |
| **Login Page** | *How do we stop someone guessing passwords over and over?* | **High** | Rate limiting (throttle at 3 fails, lock at 5), Argon2id hashing, MFA on Admin/Team, generic error messages. |
| **Contact & Input Forms** | *What stops someone submitting code or junk?* | **High** | Server-side schema validation (`extra="forbid"`), length caps, parameterized queries, output escaping, bot/rate protection. |
| **File Uploads** | *What file types are allowed, and are uploads checked before anyone opens them?* | **Critical** | Strict MIME + magic-byte allowlist, size limit, filename sanitization, malware/content scan in isolated storage before serving. |
| **Admin Panel** | *Who can reach it, and is it protected more tightly than the rest?* | **Critical** | Admin role only + mandatory MFA + IP allowlist / Cloudflare Zero Trust Access + shorter session timeout. |
| **APIs & Webhooks** | *What can another system do through it, and does it check who is asking?* | **High** | Per-request auth token/key check, tenant scoping (`tenant_id`), webhook HMAC signature verification, per-key rate limits & spend caps. |

## 2. Penetration Test Verification Gate
- **What it is:** An authorized security tester uses real attacker tools against the staging/pre-launch system to prove what breaks.
- **When it runs:** **Before launch**, never after real clients onboard.
- **Sign-Off Record (Must be completed before launch):**
  - **Tester / Firm:** `[Name / Tooling]` | **Date:** `[YYYY-MM-DD]`
  - **Report Attached / Archived:** `[Link to Pen-Test Report]`
  - **Open High/Critical/Medium Issues Remaining:** **`0`** *(Launch blocked if > 0)*
