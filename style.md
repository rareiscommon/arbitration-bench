# STYLE.md — Bespoke Visual & Component Reskin Specification

## 1. Curated Component & Visual References
- **Primitives (`://shadcn.com` / `beui.dev` / `rareui.com`):** Fetch raw `button`, `input`, `card`, `nav`, and `dialog` primitives, then strip and replace every default token (font, color, radius, shadow, spacing) with the tokens below before placing anything.
- **Visual Direction (`60fps.design` / `fontsinuse.com` / `re.na` / `siteinspire.com`):** High-craft institutional software aesthetic inspired by our top B2A/A2A & enterprise compliance competitors (`Vanta`, `Drata`, `Delve`, `Credo AI`, `Lakera`). The parts are standard; the look is strictly ours.

## 2. Strict Typography Rules (Max 4 Scales · 2 Weights Only)
- **Font Family:** `Plus Jakarta Sans` (NEVER `Inter`, `Instrument Serif`, `Geist`, or decorative monospace).
- **Weights Allowed:** `400` (Regular) and `700` (Bold) ONLY.
- **4 Type Scales Only:**
  1. `48px` (`3rem`, Bold `700`, tracking `-0.03em`, line-height `1.08`) — Page Hero Headline
  2. `28px` (`1.75rem`, Bold `700`, tracking `-0.02em`, line-height `1.2`) — Major View Heading
  3. `18px` (`1.125rem`, Bold `700`, line-height `1.35`) — Subheading / Table Header
  4. `15px` (`0.9375rem`, Regular `400`, line-height `1.55`) — All Body, Controls & Data (`tabular-nums`)

## 3. Strict 3-Color System (Max 3 Shades)
- **Color 1 (Canvas & Surface — 3 Shades):** `#FAFAFA` (Light Canvas) / `#FFFFFF` (Elevated Surface) / `#F3F4F6` (Subtle Divider Fill) — Dark mode: `#0B0D10` / `#12151B` / `#1A1F28`
- **Color 2 (Primary Ink):** `#111827` (Light) / `#F9FAFB` (Dark)
- **Color 3 (Brand Accent):** `#0052FF` (Precision Cobalt)
- Use clean `1px` structural dividers (`#E5E7EB` light / `#1F242D` dark) instead of wrapping every element in bordered boxes.

## 4. Hard Anti-Slop Blacklist (Zero Exceptions)
- NEVER use eyebrow text above headlines
- NEVER use pulse icons or glowing text
- NEVER use section-naming labels or decorative pills/badges
- NEVER use section separator lines or hr clutter
- NEVER mix serif and sans-serif
- NEVER use emojis or loose side icons
- NEVER write walls of text or micro-text below UI components
- NEVER use purple gradients, fake hero dashboards, or poetic color names ("Ink, Paper, Ember")
- NEVER use em-dashes (`—`) anywhere in UI copy
- NEVER render generic 3-card feature grids
- NEVER add borders all over the place or gratuitous animations or complex line art

## 5. Mandatory 4-Step Visual Execution Loop
1. **Write Layout Spec in Words First:** Describe spatial hierarchy, grid proportions, and interactive states in plain prose before writing JSX.
2. **Build Second:** Reskin primitives with exact `STYLE.md` tokens and wire live `/api/grc/...` endpoints.
3. **Inspect & Critique Third:** Render/inspect the live page and list 5 visual traits that still look like a default `shadcn/ui` page.
4. **Fix & Repeat:** Eliminate all 5 default traits and re-verify until the list is empty.

## 6. Approved Design-Engineering & Anti-Slop Skill Repositories
- **`pbakaus/impeccable` (`Apache-2.0`):** Design-critique and anti-slop skill suite (`critique`, `distill`, `clarify`, `polish`, `typeset`, `colorize`) used during every UI review pass to strip generic AI/shadcn defaults.
- **`origin-space/originui` (`MIT`):** Clean, token-replaceable Tailwind/Radix form, input, table, and navigation primitives.
- **`magicuidesign/magicui` (`MIT`) & `ibelick/ui-snippets` (`MIT`):** Subtle `1px` border beams, live JSON/Ed25519 verification cards, and crisp `60fps` micro-transitions.
