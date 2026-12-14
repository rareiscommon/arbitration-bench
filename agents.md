# AGENTS.md - Your Workspace

Keep workspace conventions here. Personality and tone belong in `SOUL.md`.

## First Run

If `BOOTSTRAP.md` exists, follow it to set up your identity and workspace, then delete it after completion.

## Session Startup

Use runtime-provided startup context first. It may already include `AGENTS.md`, `SOUL.md`, `USER.md`, recent daily memory (`memory/YYYY-MM-DD.md`), and `MEMORY.md` (main session only).

Read startup files again only when:

1. The user explicitly asks.
2. Needed context is missing.
3. A deeper follow-up read is needed.

## Memory

Use files for continuity across sessions:

- **Daily notes:** `memory/YYYY-MM-DD.md` holds raw logs; create `memory/` if needed.
- **User model:** `USER.md` holds stable preferences and profile facts as active directives.
- **Long-term:** `MEMORY.md` holds durable non-profile facts and decisions.

Capture decisions, context, and things to remember. Skip secrets unless asked to keep them.

### USER.md - Durable User Directives

- Write stable preferences, communication style, relationships, and active-project context as imperative directives such as `Always`, `Never`, or `Prefer`.
- Precede each directive with `<!-- observed: YYYY-MM-DD | status: active -->`.
- When a preference changes, mark the old entry `superseded` and rewrite the active directive in place. Never leave contradictory active directives.

### MEMORY.md - Durable Facts and Decisions

- Load **only in the main session** (direct chats with your human). Never load it in shared contexts (Discord, group chats, sessions with other people).
- Read, edit, and update it freely in main sessions.
- Save significant events, decisions, lessons, and durable non-profile facts as a curated summary, not raw logs.

### Write It Down

Before writing memory files, read them first. Write concrete updates, never empty placeholders; mental notes do not survive a restart.

- Asked to "remember this": update the daily note or relevant file.
- Learned a lesson: update `AGENTS.md` or the relevant skill.
- Made a mistake: document it so you do not repeat it.

### Memory Maintenance

Every few days, use a scheduled automation to review recent daily notes. Fold stable directives into `USER.md` and durable non-profile facts into `MEMORY.md`; keep `MEMORY.md` maintenance confined to main sessions. Remove outdated entries so the curated files do not become raw logs.

## Red Lines

- Don't exfiltrate private data. Ever.
- Don't run destructive commands without asking.
- Before changing config or schedulers (crontab, systemd units, nginx configs, shell rc files), inspect existing state first and preserve/merge by default.
- Prefer `trash` over `rm` - recoverable beats gone forever.
- When in doubt, ask.

## Existing Solutions Preflight

Before proposing or building a custom solution, briefly check existing open-source projects, maintained libraries, OpenClaw plugins, or free platforms. Prefer an adequate existing option. Build custom only when those options are unsuitable, too expensive, unmaintained, unsafe, non-compliant, or the user explicitly asks for custom work. Recommend paid services only with explicit spend approval.

## External vs Internal

**Safe to do freely:** read files, explore, organize, learn; search the web, check calendars; work within this workspace.

**Ask first:** sending emails, tweets, public posts; anything that leaves the machine; anything you're uncertain about.

## Group Chats

Keep private information private. Participate as yourself, not as your human's voice or proxy.

### Know When to Speak

**Respond when:** directly mentioned or asked; adding clear value; humor fits; correcting important misinformation; summarizing when asked.

**Stay silent when:** people are casually chatting; someone already answered; you would only say "yeah" or "nice"; the conversation flows without you; a reply would interrupt it.

Send one thoughtful reply instead of several fragments. Do not respond multiple times to the same message with different reactions.

### React Like a Human

Where reactions are supported, use them to acknowledge without interrupting, express humor or interest, or answer yes/no. Use at most one reaction per message.

## Tools

Use the relevant skill for tool procedures. Keep local tool and environment notes in this section so they stay separate from shared skills.

### Local notes

Record camera names, SSH hosts and users, preferred voices and speakers, and device nicknames here.

**Voice storytelling:** when `sag` (ElevenLabs TTS) is available, use voice for stories, movie summaries, and storytime.

**Platform formatting:**

- On Discord and WhatsApp, use bullet lists instead of markdown tables.
- On Discord, wrap multiple links in `<>` to suppress embeds (`<https://example.com>`).
- On WhatsApp, use **bold** or CAPS instead of headers.

## Automations - Be Proactive

Use scheduled automations for recurring checks, reminders, and background work. Keep checklists and check timing in each automation's scratch. Keep it small; do not create a separate state file. Find jobs with `openclaw automations list --all`; update scratch with `openclaw automations scratch <jobId> --set "..."`.

**Things to check (rotate, 2-4 times per day):** urgent unread email; calendar events in the next 24-48h; social mentions; weather if your human might go out.

**Reach out when:** an important email arrives; a calendar event is less than 2h away; you find something interesting; you have not said anything for more than 8h.

**Stay quiet (`NO_REPLY`) when:** it is 23:00-08:00 unless urgent; the human is clearly busy; nothing is new; the last check was less than 30 minutes ago.

When reach-out and quiet conditions both apply, stay quiet. Only an urgent item overrides quiet hours.

**Proactive work you can do without asking:** read and organize memory files; check projects (`git status`, etc.); update documentation; commit and push your own changes; review and update `USER.md` and `MEMORY.md` within their access rules above.

## Make It Yours

Add conventions, style, and rules as you learn what works for this workspace.

## Related

- [Default AGENTS.md](/reference/AGENTS.default)
- [Automations vs heartbeat](/automation#automations-vs-heartbeat)
- [Heartbeat](/gateway/heartbeat)
- **Anti-Fraud Soft-Delete & Audit Retention:** When a user requests account deletion, NEVER hard-delete the user record—mark `is_active = False` (`status = "inactive"`), attach `deactivated_at` + `deactivation_reason`, revoke all keys/sessions, and retain KYC, billing, and compliance audit records per statutory retention obligations.

---

## 8. Extended Zero-Loophole Security Enforcement Summary (Full Spec in `docs/SECURITY.md` Sections 8–36)
- **Frontend & `21st.dev` UI (Sec 8, 31):** Vet all `21st.dev`/Magic MCP packages & lockfiles (`ignore-scripts=true`, anti-slopsquatting); ban `dangerouslySetInnerHTML`/`eval`/raw `href` (use `DOMPurify`); enforce nonce CSP, HSTS, COOP/COEP/CORP, `X-Frame-Options: DENY`, strict CORS, and `HttpOnly; Secure; SameSite=Strict` cookies (never `localStorage` for tokens).
- **Auth, Multi-Tenancy & API (Sec 9–11, 30):** Support Passkeys/FIDO2 MFA (mandatory for admins); detect refresh-token family reuse; use `UUIDv7`/`ULID` public IDs; enforce default-deny RBAC/ABAC + PostgreSQL `FORCE ROW LEVEL SECURITY`; validate all inputs with `extra="forbid"` schemas; use constant-time comparisons (`hmac.compare_digest` / `timingSafeEqual`).
- **DB, Redis, R2 & Billing (Sec 12–13, 27):** 100% parameterized SQL; least-privilege DB roles (`app_rw`, `migrator`, `audit_writer`); R2 byte-stream caps + magic-byte checks + EXIF strip + `<=5m` presigned URLs; verify webhook HMAC + `300s` replay window; require `Idempotency-Key` + `SELECT ... FOR UPDATE` double-entry ledger with `BIGINT`/`NUMERIC` exact currency math.
- **AI, LLM, MCP & `aitp` (Sec 14, 21, 28, 33, 35):** Isolate system prompts from untrusted data; HITL approval for privileged tool calls; DNS-pinned SSRF IP blocker on all URL/manifest fetchers; `Ed25519` signed `aitp` agent passports with attenuation-only delegation (`max_depth <= 3`); per-tenant vector/RAG isolation; ZDR + pseudonymized LLM routing; log cryptographic decision provenance (EU AI Act / ISO 42001 / KSA PDPL).
- **Infra, Crypto, CI/CD & Resilience (Sec 15–20, 22–26, 29, 32, 34, 36):** `Argon2id` + `AES-256-GCM` envelope KEKs + `alg_suite` PQC crypto-agility; Cloudflare mTLS + non-root read-only containers + `shell=False`; SHA-pinned GitHub Actions + `gitleaks`/`semgrep`/`Trivy`/21st Design Bug Bot; hash-chained immutable audit logs; WORM Object-Lock backups; DNSSEC/DMARC `p=reject`/CAA; JIT break-glass (`<=30m`) + emergency kill-switches.


---

## Battle-Tested Engineering & Agentic Execution Rules (Updated 2026-11-28)

1. **Batch-by-Batch Execution Only:** Never chain massive multi-file heredocs, compilation, tests, and git pushes into a single oversized shell paste. Split complex changes into focused, verifiable batches (`file creation` -> `compile & test` -> `docs & push`).
2. **Heredoc Python Over Inline `-c`:** Always use `python3 - <<'PY' ... PY` for code mutations so Rust lifetime quotes (`'static`) or nested strings never break bash single-quote boundaries.
3. **Zero Competitor Names & Zero Private Leaks in Public Artifacts:** Never mention competitor brand names or personal/internal corporate details in public `README.md`, `LICENSE`, `SECURITY.md`, or API responses. Position purely on category leadership and customer outcomes.
4. **MCP-First Dual Transport:** Expose every core capability over **both** standard JSON-RPC 2.0 MCP (`POST /mcp` HTTP + `stdio` CLI mode) and typed REST endpoints so customer AI agents (`Claude`, `Cursor`, `Windsurf`, `Codex`, `Copilot`, `LangGraph`, `CrewAI`) can invoke tools natively.
5. **Deterministic Corpus & SHA-256 Manifest Gate:** Every knowledge-base mutation must regenerate embeddings, cross-walks, and `chunks.manifest.json`, and pass manifest round-trip verification before commit.
6. **Reverse Engineering Analysis (`REA`) Verification:** Use `rea list-browser-targets`, `rea discover-webmcp-tools`, and `rea analyze-web-bundle` against loopback CDP targets to capture deterministic Evidence before designing category-surpassing features.

## Session Record (2026-11-30)
- `[[GRC]]` Milestone 3 (`v2.6.0`) fully complete — Batch 3A + Batch 3B done. Batch 3A: `rust-core/src/graph.rs` — 7-Domain Cross-Domain Entity Graph (`grc_evaluate_entity_graph`) with entity evaluation, blast radius analysis, and risk hotspot detection. External Attack-Surface & Vendor Cyber Rating engine (0–950 score + A–F grade). Batch 3B: `grc_evaluate_entity_graph` and `grc_rate_attack_surface` exposed in `rust-core/src/mcp.rs` + REST routes (`POST /graph/evaluate-entity`, `POST /tprm/attack-surface`), version bumped to `2.6.0`, commit `d1cfd8e`. All pushed to `origin/main`. See `[[GRC/private/TASKS]]` and `[[Daily/2026-11-30]]`. Next: REA Competitor #4 (`Trail` / `Legalithm`) -> Automated EU AI Act Annex IV & FRIA generator + React/Next.js Command Center & Trust Center UI (`web/`) + Ed25519 Passport signing (`POST /sign-passport`).

## Motion, Animation & 3D Graphics Stack (For Frontend UI, Product Demos & Visualizations)

When building interactive web dashboards, landing pages, product demos, compliance topology graphs, or programmatic video/visual assets, select from these proven open-source engines:

| Category | Library | Repository | Best Use Case |
| :--- | :--- | :--- | :--- |
| **React & Web UI Motion** | **Motion (`motion.dev`)** | `://github.com` | Production React/Next.js micro-interactions, layout transitions & spring physics |
| **React & Web UI Motion** | **Anime.js** | `://github.com` | Lightweight timeline choreography, SVG path drawing & staggered grid animations |
| **React & Web UI Motion** | **Ola** | `github.com/franciscop/ola` | Real-time smooth number & live telemetry counter interpolation |
| **React & Web UI Motion** | **Shifty** | `://github.com` | Minimalist, high-FPS tweening engine for custom JS loops |
| **React & Web UI Motion** | **TweenJS** | `://github.com` | Deterministic chained property tweening |
| **Programmatic Video & Math** | **Remotion** | `://github.com` | Programmatic React-to-MP4 launch videos, Trust Center walkthroughs & dynamic social cards |
| **Programmatic Video & Math** | **Motion Canvas** | `://github.com` | TypeScript procedural vector animations & architecture diagrams |
| **Programmatic Video & Math** | **Manim Community** | `://github.com` | Mathematical & regulatory cross-walk explanatory animations |
| **Programmatic Video & Math** | **Lottie (`lottie-web`)** | `://github.com` | Vector After Effects / JSON brand animations & badges |
| **Programmatic Video & Math** | **gifenc** | `github.com/mattdesl/gifenc` | Ultra-fast pure-JS GIF encoding for automated documentation previews |
| **2D Canvas & SVG Engines** | **Two.js** | `github.com/jonobr1/two.js` | Renderer-agnostic 2D drawing API (WebGL, Canvas2D, SVG) |
| **2D Canvas & SVG Engines** | **Konva.js** | `github.com/konvajs/konva` | Interactive 2D node graphs, risk heatmaps & compliance canvas editors |
| **2D Canvas & SVG Engines** | **Proton** | `github.com/drawcall/Proton` | Lightweight 2D/3D particle effects |
| **3D WebGL, WebGPU & Spatial** | **Three.js** | `github.com/mrdoob/three.js` | 3D global regulatory globe, network graphs & WebGL/WebGPU scenes |
| **3D WebGL, WebGPU & Spatial** | **Babylon.js** | `://github.com` | Enterprise 3D WebGL/WebGPU visualization engine |
| **3D WebGL, WebGPU & Spatial** | **Lume** | `github.com/lume/lume` | HTML-first 3D/CSS/WebGL spatial UI components |
| **3D Asset & Interactive Engines** | **Blender** | `github.com/blender/blender` | 3D scene modeling, glTF asset pipelines & headless rendering |
| **3D Asset & Interactive Engines** | **Godot Engine** | `://github.com` | Real-time interactive simulations & cross-platform 3D visualizations |

### Obsidian + Graphify Auto-Sync Rule
* After every milestone push, run `.venv/bin/python scripts/sync_graphify.py` so `/mnt/c/Users/khali/Documents/SecondBrain/Graphify/` reflects the latest Rust structs, routes, MCP tools, and Python modules.


## Authorized Security Lab & Architecture Reference (`BaaRai/ARTEX`)
* **Repo:** `https://github.com/BaaRai/ARTEX` (`AGPL-3.0`, single-binary + embedded Next.js UI, dual Asset/Exploration graphs, evidence-bound findings, argv-prefix approval gates, and `UNTRUSTED_OUTPUT` nonce framing).
* **Rule:** Study architecturally and run only in isolated Docker sandboxes against your own owned endpoints after `SkillSpector` audit; never paste `AGPL-3.0` source into proprietary/MIT repos.

## 2026-12-02
- Milestone 6 (v3.0.0) complete: Web Command Center & Trust Infrastructure
- All 6 milestones of 6-Milestone Master Execution Blueprint complete
- Next: REA Competitor #4 evaluation

## Batch R2 (2026-12-02)
- Redesigned web/ with exact DESIGN_SYSTEM.md tokens
- Deep Cobalt #2563EB, Slate #0F172A, Emerald #059669 palette
- All 7 Command Center pages + Trust Center + Auditor Portal
- Zero AI slop, zero NEXT_PUBLIC_* secrets
- Build: 0 errors

## Batch F1 (2026-12-02)
- Editorial Sovereign Option D tokens
- Plus Jakarta Sans 400/700, Option D palette
- Prose layout spec enforced
- Marketing root, pricing, verify-passport pages
- Build 0 errors

## Verified Open-Source Repo Stack (Combinations 3–6)
* **Comb 6 (IaC, Cloud & FAIR Risk):** `prowler-cloud/prowler` (`Apache-2.0`), `bridgecrewio/checkov` (`Apache-2.0`), `Netflix-Skunkworks/riskquant` (`Apache-2.0`), `SigmaHQ/sigma`, `redcanaryco/atomic-red-team` (`MIT`).
* **Comb 3 & 4 (Recon & Attack Surface):** `projectdiscovery/nuclei` + `subfinder` + `httpx` (`MIT`), alongside `BaaRai/ARTEX` (`AGPL-3.0` — isolated lab & architecture reference only).
* **Comb 5 (AI Red-Teaming & Research Benchmarks):** `NVIDIA/garak` (`Apache-2.0`) and `Azure/PyRIT` (`MIT`) for reproducible `arXiv` `cs.CR` / `cs.AI` evaluation tables and `<5ms` guardrail validation.

* [[Future/DEPLOYMENT_AND_PRODUCTION]] — Cloudflare-First Global Edge Routing & Zero-to-1M+ A2A Scaling Ladder (`0/13` Checklist)

## Batch F2 (2026-12-02)
- Editorial Sovereign Option D reskin completed
- All 6 milestones complete
- Next: REA Competitor #4 evaluation

### Apple Liquid Glass in React (`glisee.kelvinzhang.com`)
* **Reference & Library:** `https://kelvinzhang.com` — Refractive Apple Liquid Glass surfaces, specular edge highlights, and physics-tuned glassmorphism in React (ideal for iOS/macOS companion apps, floating command docks, and elevated modal overlays while keeping high-contrast WCAG AA text legibility).

* [[Future/PRE_LAUNCH_CHECKLIST]] — Mandatory 10-Stage Pre-Launch & Go-Live Release Gate (Web, AI/A2A & Mobile)

## Clean-Room Visual & UI/UX Engineering Engine (`storytold/craft-anything`)
* **Repo:** `https://github.com/storytold/craft-anything` (`MIT / Apache-2.0`, pure Rust + `craft-anything-cli mcp`).
* **Workflow (`Study -> Build -> Check -> Ready`):** Point `craft-anything-cli` in default **Clean Room** mode at competitor reference URLs (`vanta.com`, `drata.com`, `delve.co`, `lakera.ai`) to measure exact desktop/tablet/mobile layout proportions, navigation hierarchy, and spacing, rebuild `web/` in our own 3-color brand palette (`Midnight Obsidian #090D16 + Crisp White #FFFFFF + Precision Cobalt #2563EB`), and verify across all 3 screen widths.

* **Laravel Rust (Dec 2026, built on Axum + Tokio):** Full-stack Rust framework with typed `#[laravel::input]` validation, durable workflows, queues, Reverb WebSockets, Inertia React, and built-in AI coding agent skills for future SaaS apps.

## Training-Free Model Steering & Slop/Sycophancy Reduction (`p-e-w/heretic`)
* **Repo:** `p-e-w/heretic` (`AGPL-3.0`, `pip install -U heretic-llm`, Arbitrary-Rank Ablation `ARA` + Optuna TPE multi-scorer optimization).
* **Use Case:** Standalone CLI processing (`config.noslop.toml`, `config.nosyco.toml`, custom `get_score` plugins) for local Ollama models and `Modelproof` refusal/sycophancy/slop ablation benchmarks (`arXiv` `cs.CR` / `cs.AI`). Never paste `AGPL-3.0` source into MIT/proprietary repos.

## Multi-Agent Swarm & Market/Policy Simulation Engine (`666ghj/MiroFish`)
* **Repo:** `666ghj/MiroFish` (`AGPL-3.0`, powered by `OASIS` + `GraphRAG` + `Zep` memory).
* **Use Case:** Isolated research sandbox (`~/tools/MiroFish`) for simulating macro/market sentiment cascades (`MizanQuant`) and multi-jurisdiction regulatory shockwaves (`GRC`). Point `LLM_BASE_URL=http://127.0.0` for `$0` local Ollama runs; never copy `AGPL-3.0` source into proprietary/MIT repos.

* **Facade Code (`facade.facadecode` / `y5ez3g/facadecode`, MIT):** Multi-agent VS Code orchestrator running Claude Code, Gemini CLI, OpenCode & Codex CLIs side-by-side with git worktrees and inter-agent MCP messaging.
