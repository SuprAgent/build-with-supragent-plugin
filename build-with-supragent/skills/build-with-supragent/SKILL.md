---
name: build-with-supragent
description: >-
  Build, configure, and embed SuprAgent AI agents into your own app or website.
  Use when the user wants to create a SuprAgent agent, add a chat assistant or voice
  copilot to their site, design an agent's conversation/state machine, wire
  tools/knowledge/components into an agent, connect an external MCP to an agent, or
  generate the embed snippet and control it (mute, captions, voice) from JavaScript.
  Triggers - "build a SuprAgent agent", "add SuprAgent to my app", "embed a
  chat/voice assistant", "create a copilot for my website", "SuprAgent MCP".
---

# Build with SuprAgent

Help a customer design, create, configure, and embed **SuprAgent** agents into their own
application — over tool calling, using only a scoped credential. You never touch their
database; every action goes through the SuprAgent MCP (or the scoped public API).

## The golden rule: explain, then scope, THEN build

Do **not** start creating anything until you have run the intake. First **teach the user
the two kinds of agent** and help them decide what to build. Only once the type and scope
are settled do you call build tools. This is a constructive, collaborative process.

**Step 1 — always read [reference/terminology.md](reference/terminology.md)** and explain, in your own words:
- **UI Agent** — a chat assistant in a panel you drop onto your page (its own conversation
  surface, a workflow/state machine you design, tools, knowledge, rich components, voice).
- **App Agent** — a voice/text copilot that rides on your *existing* website and drives its
  real buttons and forms; it's **trained by recording** a walkthrough of your site.

Then ask which fits — or offer examples until it's clear. The one-line test:
> *Does the assistant live in its own chat panel and run a workflow you design (→ UI Agent),
> or does it operate the buttons/forms of a site you already have (→ App Agent)?*

**Step 2 — run the intake in [reference/intake.md](reference/intake.md)** to scope the build
(goal, surface, tools/knowledge/components, domains, voice/languages). Confirm a short plan
back to the user before building.

## Connecting (do this once, at the start)

The build tools are exposed by the **SuprAgent MCP server**. See
[reference/connect-mcp.md](reference/connect-mcp.md). Two ways to connect:
1. **Hosted login (OAuth)** — add the SuprAgent MCP server URL in your Claude client and sign
   in with your SuprAgent account. No key handling. *Preferred.*
2. **Scoped API key** — an org admin creates a **standard builder key** in the SuprAgent
   dashboard (Settings → API Keys) with the builder scope bundle, and provides it as an env
   var. The skill can never mint keys itself.

If the MCP is not connected, tell the user how to connect (don't try to work around it).

## Building

- **UI Agent:** [reference/ui-agent-build.md](reference/ui-agent-build.md) — write the
  workflow, create tools/components/knowledge first, `create_agent_from_text`, then refine
  the **state machine** surgically (`add_state` / `update_state` / `add_transition` /
  `wire_state_*`). Chat-test, then emit the embed snippet.
- **App Agent:** [reference/app-agent-build.md](reference/app-agent-build.md) — create the
  config, seed pages, hand the user the **Configure-mode recording** snippet (a human step),
  then read routes and author per-route instructions + proactive-help rules.
- **External MCP tools:** an agent can use tools from *another* MCP. Use `connect_mcp` →
  `introspect_mcp_tools` → `attach_mcp_tool`, then reference the attached tool by name. See
  the connector section of [reference/mcp-tools.md](reference/mcp-tools.md).

The full tool catalog (name → what it does → scope) is in
[reference/mcp-tools.md](reference/mcp-tools.md).

## Embedding + client-side controls

After building, generate the install snippet (`get_embed_snippet` for a UI Agent,
`get_configure_snippet` for an App Agent) and help the user wire the runtime controls —
mute/speaker, captions, voice mode, language, send-message, events — via
`window.SupragentEmbed`. See [reference/client-controls.md](reference/client-controls.md).

## Security — non-negotiable

Read [reference/security.md](reference/security.md) before any write and follow it exactly:
- **Never** print, log, echo, or commit a credential (API key, tool `auth_token`, session
  token, OAuth token). Keys live in env vars / the client's secret store only.
- Only ever perform the **allow-listed** operations (the MCP tools). Never attempt admin,
  billing, user/key management, direct DB, or another org's data — none are reachable, and
  you must not try.
- Respect rate limits: on `429`, read `Retry-After` and back off; batch writes, no tight loops.

## Honest limits to state up front
- **Knowledge bases:** you can create them, but document ingestion via the API isn't available
  yet — upload documents in the dashboard.
- **App Agent recording** is a human, in-browser act — you set up config + refine routes, but
  the user records the walkthrough.
- **Appearance/theme** (colors, launcher icon) is edited in the dashboard, not via the key.
- **Embed keys** (the publishable key in the page) are created in the dashboard; the builder
  credential cannot mint them.
