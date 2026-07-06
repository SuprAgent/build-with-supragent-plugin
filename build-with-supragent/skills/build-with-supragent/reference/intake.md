# Intake — the decision tree to run BEFORE building

Run this script top to bottom before you call any build tool. The goal is to settle
**credentials → goal → surface (UI vs App) → scope**, then confirm a short plan. Do not
create anything until the plan is confirmed.

Ask one cluster at a time, in your own words. Keep it collaborative — offer examples when the
user is unsure. When a branch is settled, hand off to the matching build guide:
[ui-agent-build.md](ui-agent-build.md) or [app-agent-build.md](app-agent-build.md).

---

## Q0 — Credential check (gate; do this first)

**Ask / verify:** Is the SuprAgent MCP connected — either via **hosted OAuth login** or a
**scoped builder API key**?

- If connected (OAuth session or `sk_live_...` builder key present) → continue to Q1.
- If **neither**, STOP and explain how to connect. Do not try to work around it:
  - **OAuth (preferred):** add the SuprAgent MCP server URL in the Claude client and sign in.
  - **Scoped key:** an org admin creates a **standard builder key** in the dashboard
    (Settings → API Keys) with the **builder scope bundle** and supplies it as an env var.
    The builder bundle is `[agents:read, agents:write, states:read, states:write, tools:read,
    tools:write, knowledge:read, knowledge:write, components:read, components:write,
    appearance:read, appearance:write, embed]`. For an **App Agent**, also request
    `nav:read` + `nav:write`. To connect an external MCP, also request `mcp:read` + `mcp:write`.
  - You can **never** mint, reveal, or rotate keys — that is dashboard/JWT-only. See
    [security.md](security.md).

Do a quick sanity call once connected (e.g. `list_agents`) to confirm the credential works
and see what already exists. Full catalog: [mcp-tools.md](mcp-tools.md); connection details:
[connect-mcp.md](connect-mcp.md).

---

## Q1 — Goal (one line)

**Ask:** In one sentence, what should this agent do for your users?

Capture the user-facing job (e.g. "book demos and answer pricing questions", "help shoppers
file a warranty claim on our site"). You'll reuse this as the seed for `workflow_text` or the
`global_sop`. Don't over-specify yet — the fork question shapes everything.

---

## Q2 — Surface (the fork): UI Agent or App Agent?

This is the pivotal question. Read [terminology.md](terminology.md) first, then decide with the
one-line test:

> **Does the assistant live in its own chat panel and run a workflow you design (→ UI Agent),
> or does it operate the buttons/forms of a site you already have (→ App Agent)?**

- **UI Agent** = a **chat widget** — its own launcher + panel, runs a **state-machine workflow
  you design**, calls your APIs, renders components, answers from knowledge bases. Installed with
  `embed.js`. → go to the **UI-Agent branch** below.
- **App Agent** = a **browser copilot** that mounts on your **existing** website and drives its
  real DOM (clicks, fills, navigates). No workflow of its own — its "program" is your site's
  routes + per-page instructions **learned by recording**. Installed with `copilot-loader.js`.
  → go to the **App-Agent branch** below.

If the user is unsure, give two concrete examples ("a support chatbot on your marketing site"
= UI Agent; "a voice helper that walks users through checkout on your live store" = App Agent)
and let them pick. Never swap the two names.

---

## UI-Agent branch — scope the workflow

Ask these, roughly in order. Everything here feeds the build in
[ui-agent-build.md](ui-agent-build.md).

1. **Conversation shape.** Walk me through the full conversation, start to finish — the states
   it moves through, what it says/asks in each, the happy path, and the edge cases (retries,
   "I don't know", handoff). This becomes `workflow_text` (needs **≥50 chars**; write per state:
   PURPOSE / PROCESS / EDGE CASES / TRANSITIONS).
2. **Tools (your APIs).** Does it need to call any of **your** HTTP APIs — look up an order,
   create a lead, check inventory? For each: base URL, endpoint path, method, and the
   input/output shape. (These become `create_tool` calls; one tool per state.)
3. **Rich components.** Does any step need a rich UI element — a form, card, chart, choice
   picker — instead of plain chat? (These become components; one per state.)
4. **Knowledge base.** Should it answer from your docs/FAQ/policies? Note this — you can
   `create_knowledge_base`, but **document ingestion via the API is not available**; the user
   uploads documents in the dashboard.
5. **Voice & languages.** Text only, or voice too? Which languages?
6. **Embed domain(s).** Which site/domain(s) will host the widget?
7. **External MCP tools?** (optional, both branches) — see below.

**Build order (preview, so the user knows the shape):** create tools/components/KBs first →
`create_agent_from_text` (passing them by name/id) → refine the state machine surgically with
`add_state` / `update_state` / `add_transition` / `wire_state_*` → chat-test (`get_test_link`)
→ `get_embed_snippet`.

---

## App-Agent branch — scope the copilot

Ask these, roughly in order. Everything here feeds the build in
[app-agent-build.md](app-agent-build.md).

1. **Site + domains.** What's the site URL, and which **`allowed_domains`** should the copilot
   run on? (Config auto-seeds pages from each domain's manifest/sitemap.)
2. **Global instructions.** Any site-wide behavior/persona/rules that apply on every page? This
   becomes the **`global_sop`**.
3. **Tasks / flows to support.** Which end-to-end flows should it drive (e.g. "file a claim",
   "complete checkout")? You'll refine the per-route instructions for these after recording.
4. **Proactive help (interrupts).** Should it proactively offer help on certain pages (idle,
   error states)? Note where — this becomes `interrupt_enabled` / `interrupt_instructions` on
   those routes.
5. **External MCP tools?** (optional, both branches) — see below.

**Set expectations clearly:** after you `create_nav_config`, **the user must record a Configure
walkthrough themselves** — it's a human, in-browser act (extension toggle or the
`get_configure_snippet` snippet). No server API records it. Routes only exist **after** recording.
Then you read routes (`list_nav_routes`) and author per-route instructions + proactive-help rules
(`patch_nav_route`) — note that **edited route fields LOCK against re-recording**.

**Build order (preview):** `create_nav_config` → hand over the Configure snippet
(**user records**) → `list_nav_routes` → `patch_nav_route` (instructions + interrupts) →
`copilot-loader.js` install snippet.

---

## Both branches — external MCP tools (optional)

Offer to give the agent tools from **another** MCP server. If yes, the flow is
`connect_mcp` → `introspect_mcp_tools` → `attach_mcp_tool` (creates a local tool the agent can
use by name). Requires `mcp:read` + `mcp:write` on the credential. See the connector section of
[mcp-tools.md](mcp-tools.md).

---

## Confirm a short plan before building

Summarize back, in ~5 lines, and get an explicit "go":

- **Type:** UI Agent or App Agent (and why).
- **Goal:** the one-liner from Q1.
- **Pieces:** the tools / components / knowledge bases / domains you'll create.
- **User-owned steps:** anything the user must do (KB document upload in dashboard;
  App-Agent Configure recording; creating the publishable embed/copilot key; appearance/theme).
- **Order:** the build sequence you'll follow.

Only after the user confirms do you start calling build tools.
