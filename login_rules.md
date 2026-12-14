# LOGIN_RULES.md — Identity, Session Expiry & Least-Privilege Access Matrix

> **Core Principle (Least Privilege):** *Nobody sees more than their job needs.* If a role matrix cannot be shown as a simple table, permissions have not been decided yet.

## 1. Who Signs In & Session Enforcement

| Question | Mandatory Rule |
| :--- | :--- |
| **Who signs in?** | Distinct accounts for **Clients**, **Team Members**, and **Admin (Owner)**—no shared logins. |
| **How long before automatic sign-out?** | Idle timeout of **30 minutes** (max session **12 hours** for Admin/Team, **24 hours** for Clients). |
| **Is timeout enforced on the server?** | **Yes.** Server invalidates the session/JWT expiration (`exp` + server revocation store)—not just hiding UI in the browser. |
| **Who can change permissions?** | Only **Admin (Owner)** can assign or modify roles, with every role change written to an immutable audit log. |

## 2. Role-Based Access Control (RBAC) Table

| Role | Own Files & Workspace | All Clients' Data | Billing & Plans | System & Security Settings |
| :--- | :---: | :---: | :---: | :---: |
| **Client** | Read / Write | **Denied** | Own Invoices Only | **Denied** |
| **Team Member** | Read / Write | Assigned Clients Only | **Denied** | **Denied** |
| **Admin (Owner)** | Full Access | Full Access | Full Access | Full Access |

## 3. Password, MFA & Key Hygiene
- Passwords hashed with **Argon2id**; MFA required for **Admin (Owner)** and **Team Members**.
- Session cookies set `HttpOnly`, `Secure`, `SameSite=Lax`.
- BYOK customer API keys (`X-*-Key`) held strictly in request memory—never saved to disk or logs.
