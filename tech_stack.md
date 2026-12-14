# TECH_STACK.md — Unified Free/OSS VPS & AI Governance Architecture
**Rule for AI Coding Agents:** Use ONLY the pinned, cost-optimized stack below. Do NOT introduce paid SaaS bloat (Supabase, Pinecone, Vercel, Upstash, PostHog, Sentry) or heavy wrappers (LangChain/LlamaIndex).

---

## 1. Hosting & Zero-Port Edge Split (~$9–€13.50/mo Total)
- **Cloudflare (Free Tier):** DNS, TLS (`Full Strict`), DDoS/WAF, Rate Limiting, Pages (static marketing/docs), Workers (light edge routing), R2 (signed Compliance Passport PDFs/JSONs), Web Analytics.
- **Self-Hosted VPS (8 GB RAM):** Contabo Cloud VPS Plus 4 (`4 vCPU / 8 GB RAM / 150 GB NVMe`) or Hetzner CX33 (`~$8.49/mo, 8 GB RAM`). Zero open public ports—all traffic routed securely via **Cloudflare Tunnel (`cloudflared`)**.

---

## 2. Docker Compose Stack on 8 GB VPS (~6.2 GB Total Footprint)

| Service | Image / Build | Purpose | RAM Budget |
| :--- | :--- | :--- | :---: |
| **`api` (Core Engine)** | `./backend` (`FastAPI` + `Uvicorn`) | 3-pass statutory classifier, `BM25 + RRF + FlashRank`, `Pydantic v2` refusal gates, `Ed25519` Passport signing & remote `MCP` server (`B2A`) | `~450 MB` *(up to `1.4 GB` w/ local ONNX `bge-m3`)* |
| **`frontend`** | `./frontend` (`Next.js` App Router) | SaaS dashboard (`app.`), public Passport verifier (`passport.`), and booking UI | `~300 MB` |
| **`qdrant`** | `qdrant/qdrant` | Self-hosted vector store (`BAAI/bge-m3` dense embeddings over SHA-256 statutory corpus) | `~2.5–3.5 GB` |
| **`postgres`** | `postgres:16-alpine` | Multi-tenant workspaces, AI System Inventory, Risk Register, audit logs & Auth | `~300 MB` |
| **`redis`** | `redis:7-alpine` | Rate-limiting counters (`3 scans/day`), retrieval cache & background job queues | `~100 MB` |
| **`n8n`** | `n8nio/n8n` | Regulatory feed ingestion automation, Stripe/Vanta webhooks & Design Partner onboarding | `~500 MB` |
| **`cloudflared`** | `cloudflare/cloudflared` | Zero-trust outbound tunnel to Cloudflare edge (zero exposed VPS ports) | `~50 MB` |

---

## 3. Core AI, Retrieval & Verification Engine (Python 3.11+)
- **API & Validation:** `FastAPI` + `Pydantic v2` (strict schema-locked JSON outputs & `insufficient_context` refusal gates).
- **Hybrid Retrieval:** `BAAI/bge-m3` (dense multilingual embeddings stored in **Qdrant**) + `rank-bm25` (lexical search) fused via **Reciprocal Rank Fusion (`RRF`)** + **`FlashRank`** local cross-encoder reranking.
- **Model Routing (`llm_router.py`):**
  - *SaaS & Design Partner Tiers:* Anthropic **Claude API** (Zero-Data-Retention enabled) / Mistral Large API fallback.
  - *Enterprise / Sovereign Air-Gapped Tiers:* **NVIDIA NIM / vLLM** (`32B–70B+` or `8B–9B` QLoRA fine-tuned models).
- **Cryptography & Document Generation:** `cryptography` (`Ed25519` Passport signing), `hashlib` (`SHA-256` statutory record checksums), `python-docx` (`.docx` Annex IV packs), `WeasyPrint` / `ReportLab` (`.pdf`).
- **Agent Protocol:** Official Python `mcp` SDK (Model Context Protocol server for Claude Code, Cursor, VS Code & `B2A` autonomous agents).

---

## 4. Build Tools & Zero-Cost SaaS Replacements ($0 Dev Stack)
- **IDEs & Coding Agents:** Google Anti-Gravity (Claude + Gemini models), Claude Code, Mistral Vibe / Devstral 2 (`~1B tokens/mo` free tier).
- **Competitive Extraction:** REA (`npx -y rea-agents@latest inspect-web-page`).
- **Replaced Paid SaaS -> Free / Self-Hosted Equivalent:**
  - `Supabase` -> Self-hosted **Postgres 16** + **Auth.js / Better Auth**
  - `Vercel` -> **Cloudflare Pages** (marketing/docs) + **Docker Next.js** (dynamic app)
  - `Pinecone` -> Self-hosted **Qdrant**
  - `Upstash` -> Self-hosted **Redis 7**
  - `PostHog` -> **Cloudflare Web Analytics** + self-hosted **Umami**
  - `Sentry` -> Self-hosted **GlitchTip** (Sentry-compatible)
  - `Resend` -> Keep (**3,000 emails/mo free**)
  - `Stripe` -> Keep (**$0/mo**, pay-per-transaction only)


### Payment Processing & Global Merchant-of-Record (Rwanda RDB Compatible)
- **Primary Global SaaS Checkout:** **Paddle** or **Lemon Squeezy** (Merchant of Record — supports Rwanda entity payouts, handles global EU VAT/sales tax automatically, zero Stripe country restriction) + **Stripe Atlas (Delaware C-Corp)** upon VC/YC financing.
- **Enterprise / B2G / High-Ticket Services ($3.5K–$1M+):** Direct USD/EUR SWIFT wire invoicing via Rwanda RDB multicurrency corporate account.

### Autonomous Front-Runner Radar ($0 Self-Hosted Regulatory & Standards Watcher)
- **Automated Change & RSS Ingestion (`changedetection.io` + `n8n`):** Self-hosted `changedetection.io` (`~80 MB` RAM) + `n8n` monitors official statutory & standards feeds (`EUR-Lex`, `NIST`, `SDAIA`, `IMDA`, `OWASP`, `MCP/AAIF`) every 6 hours, extracting clean diffs and queuing `SHA-256` candidate records for human-approved ingestion.
- **Agent Web-to-Markdown Scraper (`Crawl4AI` / `@modelcontextprotocol/server-fetch`):** 100% free open-source MCP tool allowing coding agents to fetch and convert live regulatory/technical pages into clean Markdown with zero paid scraping APIs.

---

## Verified Prompt, Rule, Security & UI Component Registries ($0 Reference Stack)
- **Rules & Agent Prompts (`AGENTS.md` / `CLAUDE.md`):** `cursor.directory`, `agents.md`, `PatrickJS/awesome-cursorrules`, and `hesreallyhim/awesome-claude-code`.
- **AppSec & Red-Team Prompt Kits:** `trailofbits/skills`, `genai.owasp.org` (OWASP Agentic Security), and `promptfoo.dev/docs/red-team`.
- **UI/UX Component Prompt Libraries:** `21st.dev` (1-click Copy Prompt + CLI), `magicui.design`, `originui.com`, and `://shadcn.com`.

---

## Hybrid Python + Rust Data-Plane Architecture & Quantitative Rust Hot-Path Trigger (Stage 3+)
- **Control Plane (Python `FastAPI` + `uvloop` + `orjson`):** 3-Pass Classifier (`bge-m3` ONNX + BM25 + RRF + `FlashRank`), Annex IV / DPIA / AIA Document Generator, `MCP` & `A2A` Server, `Ed25519` Passport Signer, Hash-Chained Audit Logger, and Double-Entry Exact-Integer Ledger.
- **Data Plane (Rust / C++ Engines + Conditional Stage 3+ Rust Proxy):** `Qdrant`, `FAISS`, `ONNX Runtime`, and `Pydantic v2` (`pydantic-core`) run native Rust/C++ today.
- **Quantitative Rust Hot-Path Trigger (Stage 3+):**
  - **Triggered ONLY when:** FastAPI `p99` latency exceeds `200ms` at sustained `50+ req/min` OR inline runtime proxy SLA (`<150ms` end-to-end) cannot be met in Python.
  - **In-Scope for Rust (`Axum` + `Tokio` + `Pingora`):** Rate limiter, PII scrubber, auth/entitlement gate, and inline runtime guardrail proxy (`Layer 2` hot path only).
  - **Strictly Out of Scope (Stays Python):** 3-pass classifier, document generator, MCP/A2A server, `Ed25519` signer, and double-entry ledger.
  - **Mandatory Verification Gate:** Same `11/11` retrieval regression suite + `24/24` zero-hallucination prohibition trap suite must pass with zero regression.


---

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
