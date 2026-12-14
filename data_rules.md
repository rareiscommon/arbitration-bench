# DATA_RULES.md — Data Minimization, Storage Limitation & Global Privacy Law

> **Core Principle:** Keep **only** what the service actually needs, and keep it **only** for as long as needed (*Data Minimization* & *Storage Limitation*).

## 1. Data Inventory, Payment Isolation & Encryption

| Question | Mandatory Rule |
| :--- | :--- |
| **What client information is kept, and does the service actually need every item?** | Only account email, workspace metadata, and active workflow inputs. Any field without a documented functional purpose is removed. |
| **Does any credit card number touch our database?** | **Never.** Card numbers are handled exclusively by PCI-DSS Level 1 payment processors (e.g., Stripe / PayTabs); we store only processor customer/subscription IDs. |
| **Is data encrypted from form to database, and where is the database located?** | Encrypted end-to-end via HTTPS/TLS 1.3 in transit and AES-256 at rest in a pinned cloud region (e.g., **Riyadh `me-central-1`** or **EU Frankfurt**). |
| **When is data deleted after a client leaves, and who checks that it happened?** | Soft-deleted immediately on cancellation and **permanently purged within 30 days** (including backups cycle), verified monthly by the **Data Owner / Admin** via deletion audit logs. |

## 2. Applicable Privacy Laws by Client Jurisdiction
Check the law where **each client lives**, not only where you operate:
- **Saudi Arabia:** Personal Data Protection Law (**PDPL** — Royal Decree M/19)
- **European Union:** **GDPR** (Regulation (EU) 2016/679)
- **United Kingdom:** **UK GDPR** & Data Protection Act 2018
- **Brazil:** **LGPD** (Lei Geral de Proteção de Dados)
- **Canada:** **PIPEDA** + provincial laws (**Alberta PIPA**, **British Columbia PIPA**, **Quebec Law 25**)
