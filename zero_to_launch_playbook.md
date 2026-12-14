# Zero-to-Launch Playbook — Validation, Corporate, Billing & Go-Live Gate (`0/45`)

**Scope:** Tier 0 (`0 -> 100` Users) · Pre-LLC Validation, Entity/Credits, Monetization, Security/AI Guardrails & Staggered Launch  
**Unlocks:** Post-Launch Operations (`POST_LAUNCH_OPS.md`) & **10-Pillar Operations Blueprint** (`LAUNCH_CHECKLIST.md`)

---

### Stage 0: Pre-LLC Demand Validation & Waitlist Gate *(Execute Before Paying for LLC)*
- [ ] **1. ICP, Painful Problem & Value-Metric Hypothesis (Stage 0 Audit Prompt):** Define one budget-holding buyer, one urgent problem, and an irresistible beta offer:

  === BEGIN STAGE 0 AUDIT PROMPT ===
  Act as a brutally honest B2B SaaS & AI GTM strategist. Audit this project idea against Stage 0 of a lean zero-to-launch pipeline (validating demand and getting paid BEFORE incorporating an entity or finishing the full product).
  Provide:
  1. Verdict: Paid Concierge Pilot, Founding Member Pre-Sale, Open-Core + Cloud Waitlist, or Pure Waitlist? Rate buyer urgency (1–10) and flag any "wrapper" traps.
  2. ICP & Value Metric: Exact budget-holder, pricing model, and test price point ($/mo, usage/tokens, or pilot fee).
  3. 30-Second Proof Demo Script: Exact before-and-after workflow to screen-record for a 1-page landing page.
  4. Ready-to-Use Stage 0 Assets: Landing page copy (headline, subheadline, 3 bullets, CTA), 4-sentence cold outreach script, and manual concierge delivery plan for the first 3 paying clients.
  5. Solo-Founder Guardrails: Compliance/API-cost traps and exact "LLC Trigger Metric" (e.g., 100 waitlist signups or 3–5 signed LOIs) before spending $1 on entity formation.
  === END STAGE 0 AUDIT PROMPT ===

- [ ] **2. Competitive Landscape & Differentiation Lock:** Map 3–5 alternatives, live pricing, and review signals (G2/Reddit/X/HN); lock 2 USP gaps and a one-sentence positioning hook.
- [ ] **3. Interactive Waitlist Page & 30-Second Demo:** Ship a 1-page site with a 30-second before/after demo, **channel toggle (`WhatsApp` vs. `Email`)**, instant signup reward, and MiroFish swarm stress-test.
- [ ] **4. Build-in-Public Content Cadence (`Postiz MCP`):** Publish 3–5x/week on X and LinkedIn (demo clips, build logs, architecture teardowns) driving traffic to the waitlist.
- [ ] **5. Dual-Track Lead List (`200–500` Prospects):** Segment `200–500` leads: **decision-makers via LinkedIn/Email** and **operators via WhatsApp/X DMs**.
- [ ] **6. Discovery Calls & Concierge / LOI Pre-Sales ("Sell Before Build"):** Run 5–10 screen-share calls, secure **3–5 signed LOIs** or paid pilots, and deliver the first pilot manually/remotely (Loom + PDF/Notion + payment link).
- [ ] **7. LLC Trigger Gate & Single-Core MVP Lock:** Confirm validation threshold (*100+ waitlist signups* OR *3–5 signed LOIs*) and lock MVP scope to **one core working feature**.

---

### Stage 1: Corporate, Financial, Startup Credits & Legal Compliance
- [ ] **8. Entity Formation, Registered Agent & IP Assignment:** Register entity (`Wyoming`/`New Mexico` US LLC or local commercial registration), obtain tax ID (`EIN`), and sign IP assignment.
- [ ] **9. Dedicated Business Banking & Treasury Rails:** Open operating + tax-reserve accounts (`Mercury` / `Relay` / local corporate bank) and separate personal funds.
- [ ] **10. Cloud & AI Startup Credits Stack (`$5K–$20K` Non-Dilutive):** Apply with entity + corporate email + live domain to **Cloudflare for Startups** (up to `$10K`), **Microsoft Founders Hub** (`$1K–$5K+`), **AWS Activate** (`$1K–$5K`), **Google Cloud** (`$2K`), and **NVIDIA Inception**.
- [ ] **11. Bookkeeping & Tax Compliance (`Form 5472` / `ZATCA`):** Connect accounting feeds, automate tax-reserve transfers, and calendar mandatory **IRS Form 5472 + pro-forma Form 1120** (for US non-resident LLCs) and local tax/VAT filings.
- [ ] **12. Auto-Updating Legal Disclosures & Consent Banner (`Termageddon`):** Publish live `Privacy Policy`, `Terms of Service`, `Cookie Policy`, `Disclaimer`, `EULA`, and EU/UK opt-in cookie consent banner.
- [ ] **13. AI Output IP, Hallucination & Zero-Training Disclaimers:** Assign AI output rights to customers, disclaim probabilistic AI errors, and document zero-training guarantees.
- [ ] **14. Global Privacy & DPA Baseline (`PDPL` / `GDPR` / `UK GDPR` / `LGPD` / `PIPEDA`):** Publish Data Processing Agreements (DPAs), data export/deletion endpoints, and subprocessor list.

---

### Stage 2: Monetization, Pricing & Payment Rails
- [ ] **15. Value-Metric & Outcome Pricing Validation:** Run 5–10 paid-pilot price-anchoring calls (Van Westendorp) and lock the value metric (per-scan / per-report / per-agent-call) before tier packaging.
- [ ] **16. Tiered Packaging & Annual Incentives:** Lock tiers (`Free / Instant Trial` vs. `Pro` vs. `Enterprise ACV`), usage caps, and **annual prepay incentives** (`~2 months free`).
- [ ] **17. Billing Architecture & Global Tax/VAT (`Stripe` / Merchant of Record):** Configure recurring/metered price IDs, self-serve portal, and **MoR (`Polar.sh` / `Stripe Managed Payments`)** or **Stripe Tax** for global VAT/sales tax.
- [ ] **18. Webhook Idempotency & Entitlement Sync:** Verify webhook signatures (`checkout.session.completed`, `invoice.paid`, `customer.subscription.deleted`) and update entitlements atomically.
- [ ] **19. 1-Click Cancellation, Refund Policy & Chargeback Defense:** Enable self-serve cancellation, display refund rules at checkout, and configure `Stripe Radar` 3DS/card-testing rules.
- [ ] **20. Sandbox Checkout & Dunning Drill:** Verify upgrade, downgrade, failed-payment retry, grace-period suspension, and refund flows in staging.
- [ ] **21. Live $1 Real-Card Production Test:** Execute and refund a live $1 production payment to verify bank settlement, tax calculation, receipt email, and webhook entitlement grant.

---

### Stage 3: Technical, Edge, Security & AI Guardrails
- [ ] **22. Technical, Minification & Edge Foundation:** Delete unused draft pages/test records, enable asset minification/compression, validate `.env` at boot (`staging` vs. `production`), configure custom DNS, enforce `Cloudflare` Strict `SSL/TLS` + `HSTS`, wire `PgBouncer`, and verify reversible DB migrations.
- [ ] **23. Application Security & Bot Defense:** Confirm `0` secrets in Git (`gitleaks`), server-side schema validation (`Pydantic`/`Serde`/`Zod`), parameterized SQL, strict `CORS` + `HttpOnly`/`Secure`/`SameSite` cookies, and `Cloudflare WAF` + `Turnstile` + `Redis` rate limiting.
- [ ] **24. AI Safety, ZDR Privacy, Evals & Cost Caps:** Enable upstream LLM **Zero-Data-Retention (ZDR)**, set hard daily/monthly LLM spend caps + per-agent token quotas, activate prompt/tool injection guardrails, verify golden-dataset `Evals`, publish `/.well-known/agent.json`, and configure model fallbacks.
- [ ] **25. Observability, Health Probes & Backups:** Expose `/healthz` + `/readyz` endpoints, PII-scrubbed structured JSON logs, error/uptime alerts (`Sentry`/`OpenTelemetry`), and automated daily DB backups + timed restore drill.
- [ ] **26. Automated Unit/Integration Tests & `k6` Load Gate:** Pass all `pytest`/`cargo test` + linter suites and baseline `Grafana k6` load test (`<5ms` core latency).
- [ ] **27. Cross-Browser E2E Smoke Suite (Playwright):** Pass headless Playwright tests (`signup -> onboarding -> core AI action -> billing portal -> logout`) across desktop and mobile viewports.
- [ ] **28. Support, Status Page & Incident Runbooks:** Deploy public status page, support ticketing/routing + 1-click feedback widget, and P1/P2 on-call runbooks.

---

### Stage 4: Design, Content QA, SEO, AI Search Visibility & GTM Readiness
- [ ] **29. Design, Branding, Accessibility & UX Polish:** Verify mobile/desktop responsiveness, `WCAG 2.1 AA` contrast/keyboard navigation, custom `404` page, favicon, clean loading/empty/error states, and zero console errors.
- [ ] **30. Production Copy, Spelling QA & Social Metadata:** Replace all placeholder text, run full-site spelling/grammar QA (`Spling` + `Claude`), and configure OpenGraph (`OG`) + X preview cards.
- [ ] **31. Search, Redirects & Technical Indexing (`SEO`):** Configure `301` redirects, semantic `<h1>`–`<h3>`, unique `<title>` + meta descriptions, `ALT` tags, `robots.txt`, dynamic `sitemap.xml`, canonical tags, and Core Web Vitals.
- [ ] **32. AI Search Visibility & GEO Audit (`llms.txt` + Structured Schema):** Query ChatGPT, Perplexity, Claude, and Google AI Overviews for top 5 category prompts; publish `/llms.txt`, embed `JSON-LD` schema (`SoftwareApplication` + `FAQPage` + `Organization`), and seed 5–10 comparison/Q&A pages.
- [ ] **33. Self-Serve Onboarding & "Aha!" Moment Flow:** Build guided first-run onboarding (sample data, templates, quickstart wizard) reaching core value in under 3 minutes.
- [ ] **34. Lifecycle Email & Transactional Messaging:** Wire domain-authenticated (`SPF`, `DKIM`, `DMARC`) welcome sequences, usage nudges, and payment receipts.
- [ ] **35. Enterprise Sales Enablement Kit:** Package 90-second Pyramid Principle pitch deck, 4-stage ROI Discovery sheet, security/architecture one-pager, and proposal template.

---

### Stage 5: Beta Validation, Manual Rehearsal, Store Gates & Staggered Go-Live (`Go / No-Go`)
- [ ] **36. Pre-Launch Directory & Media Asset Kit:** Prepare high-res screenshots, 30-second demo GIFs/clips, maker profile, tagline variants, and exclusive launch promo codes.
- [ ] **37. Design Partner / Closed Beta Cohort (5–10 Users):** Onboard initial alpha/beta users, watch session replays (`PostHog`), and fix top UX friction.
- [ ] **38. Manual Concierge Delivery Rehearsal (Remote / Async):** Deliver the core outcome to 3–5 paying pilot users remotely (Loom + Notion/PDF + Stripe Payment Link) to validate value and edge cases before full automation.
- [ ] **39. Product Telemetry & Conversion Funnel Verification:** Confirm signup, activation, feature adoption, paywall hit, and checkout conversion events fire accurately in `PostHog` without PII leaks.
- [ ] **40. Web Domain Cutover & Google Search Console Indexing:** Connect custom domain behind `Cloudflare`, unpublish temporary staging URLs, and submit `sitemap.xml` in Google Search Console.
- [ ] **41. Apple App Store Release Gate (`iOS`, When Applicable):** Clear all App Store Connect review, privacy nutrition label, and HIG checks.
- [ ] **42. Google Play Store Release Gate (`Android`, When Applicable):** Complete Google Play Console declarations and pass automated Pre-launch report.
- [ ] **43. Staggered Waitlist Rollout & 6-Channel Launch (`Postiz MCP` + Directories):** Invite waitlist in batches (`20–50/day`) alongside coordinated launches across direct outbound, X/LinkedIn, Show HN/Reddit/Indie Hackers, and directories:
  - **Launchpads:** BetaList, Product Hunt, Uneed, MicroLaunch, Peerlist
  - **AI & MCP Registries:** There's An AI For That, Futurepedia, Toolify, and `mcp.so` / `Smithery` / `Glama.ai` / `PulseMCP`
  - **B2B Review Platforms:** AlternativeTo, G2, Capterra
- [ ] **44. First-48-Hour Launch War Room & Rapid Patch Loop:** Monitor error logs, LLM spend caps, and checkout webhooks in real time and ship daily hotfixes.
- [ ] **45. Final Go / No-Go Launch Gate Sign-Off:** Confirm 100% pass across Validation, Legal, Billing, Security, AI Guardrails, SEO, AI Visibility, and Support prior to full public release.

---

### Unified Commercial Launch Gate (`45/45` Complete):
- **Unlocks Post-Launch Scaling (`100 -> Billions`):** Transition into `POST_LAUNCH_OPS.md` and full **10-Pillar Operations Blueprint** (`LAUNCH_CHECKLIST.md`).
- **Reusable Studio Gate:** Execute **Stage 0 (1–7) + Stages 3–5 (22–45)** per new product while reusing **Stages 1–2 (8–21)** (entity, banking, startup credits, tax compliance, and shared billing rails) across your studio.
