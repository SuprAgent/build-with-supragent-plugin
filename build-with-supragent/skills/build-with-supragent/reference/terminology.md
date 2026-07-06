# Terminology: UI Agent vs App Agent

SuprAgent builds **two** kinds of agent. They are not variants of one thing — they live in
different places, are installed differently, and are authored differently. Read this doc
FIRST and explain the choice to the user before you scope or build anything.

> **Watch the naming.** "UI Agent" is the **chat widget**; "App Agent" is the **browser
> copilot**. This is the reverse of the intuitive guess. Never swap the two.

---

## The one-line decision rule

> **Does the assistant live in its own chat panel and run a workflow you design (→ UI Agent),
> or does it operate the buttons and forms of a site you already have (→ App Agent)?**

If the user can't answer immediately, offer example use-cases (below) until the fit is
obvious. When still ambiguous: a *new* conversational surface you're adding to a page is a
UI Agent; making an *existing* site drivable hands-free is an App Agent.

---

## UI Agent — the chat widget

**What it is.** A conversational **chat/voice widget** that owns its own panel (a launcher
button plus a chat UI in an iframe). It runs a **workflow = a state machine** you design: the
LLM is always "in" one state whose instructions say what to do, and transitions decide where
it can go next. Along the way it calls **tools** (your HTTP APIs), renders **components**
(forms, cards, charts), and answers from **knowledge bases**. All the voice controls —
mute/speaker, captions, voice mode, transcription, language — live here.

**How it's installed.** Drop `embed.js` onto your page with a `data-agent-id` and a
publishable embed key. Example:

```html
<script
  src="https://YOUR_FRONTEND_URL/embed.js"
  data-agent-id="YOUR_AGENT_ID"
  data-api-key="YOUR_EMBED_KEY"
  data-container="#supragent-chat"
  data-voice-mode="true"
  data-language="en">
</script>
```

Generate the exact snippet with the `get_embed_snippet` tool. Runtime control is via
`window.SupragentEmbed` (see [client-controls.md](client-controls.md)).

**How it's built.** Author `workflow_text` (per state: PURPOSE / PROCESS / EDGE CASES /
TRANSITIONS), create the tools/components/knowledge bases FIRST, then call
`create_agent_from_text` and refine the state machine surgically with `add_state` /
`update_state` / `add_transition` / `wire_state_*`. See
[ui-agent-build.md](ui-agent-build.md).

**When to use it.** You want to *add a new conversation* to your product — an assistant that
talks to users, collects structured input, calls your backend, and shows rich UI in its own
panel. You control the script.

**Example use-cases**
- **Support triage bot** — greets the user, classifies the issue, calls your ticketing API
  (a tool), and renders a status card (a component).
- **Guided quote/onboarding form** — walks a prospect through a multi-step intake, validates
  each answer, and posts the lead to your CRM.
- **Voice-enabled FAQ / product concierge** — answers from a knowledge base, speaks replies
  aloud, and offers language switching mid-conversation.

---

## App Agent — the browser copilot

**What it is.** A voice/text **copilot that mounts on your EXISTING website** and drives its
real DOM — it clicks buttons, fills forms, and navigates pages on the user's behalf. It has
**no workflow of its own**; its "program" is your site's route graph plus per-page
instructions, **learned by recording a walkthrough** (Configure mode). Per route you can add
proactive-help ("interrupt") rules that offer assistance at the right moment.

**How it's installed.** Load `copilot-loader.js` on your site with a Copilot embed key:

```html
<script
  src="https://YOUR_API_BASE/copilot-loader.js"
  data-api-key="YOUR_EMBED_KEY"
  data-api-base-url="https://api.supragent.ai"
  data-position="bottom-right"
  data-launcher-shape="pill">
</script>
```

Runtime hooks: `window.__SUPRAGENT_COPILOT__.setCustomerIdentifier(id)` and
`window.__SUPRAGENT_INPUT__.dispatch(text)`. Name the Copilot embed key exactly
`Copilot: <config name>` so it auto-links to the config.

**How it's built.** Create the config with `create_nav_config` (it auto-seeds pages from each
allowed domain's manifest/sitemap). Then the **human records** a Configure walkthrough (see
below); afterward you read routes with `list_nav_routes` and author per-route instructions +
interrupt rules with `patch_nav_route`. See [app-agent-build.md](app-agent-build.md).

**When to use it.** You already have a working web app and want to make it operable
hands-free or accessible-by-voice — without rebuilding any of its UI. The copilot rides on top
of the site you already shipped.

**Example use-cases**
- **"Do it for me" concierge on an existing app** — user says "file a claim for my phone" and
  the copilot navigates to the claim page, fills the form, and submits it.
- **Voice accessibility layer** — lets users operate a dense dashboard or checkout entirely by
  voice, driving the same buttons a mouse would.
- **Guided task walkthrough with proactive help** — offers a nudge when a user stalls on a
  configuration page ("Want me to set this up?") and completes the multi-step flow.

---

## What "training an App Agent on flows" means

This phrase always refers to **Configure-mode recording**, and it is a **human, in-browser
act — there is no server API that records it.** The operator:

1. Enables **Configure mode** — via the browser-extension toggle, or by adding the
   `configure.js` snippet returned by `get_configure_snippet`.
2. **Browses their own site once**, performing the flows the copilot should learn.
3. An analyzer derives each page's instructions and flow into **routes**.

Only **after** recording do routes exist (`list_nav_routes` returns nothing before then). At
that point the skill's job is to **refine** the derived route instructions and add
proactive-help (interrupt) rules with `patch_nav_route`. Fields you edit **lock** against
re-recording, so your refinements survive a later re-record.

> Set expectations clearly: **you set up the config and refine routes; the user records the
> walkthrough.** You cannot record it for them.

---

## Quick comparison

| | **UI Agent** (chat widget) | **App Agent** (browser copilot) |
|---|---|---|
| Surface | Its own chat/voice panel (iframe) | Rides on your existing site's DOM |
| "Program" | A **workflow / state machine** you design | Your site's **route graph** + per-page instructions |
| Authored by | `create_agent_from_text` + state-machine edits | **Recording a walkthrough** (Configure mode), then route refinement |
| Install | `embed.js` + `data-agent-id` | `copilot-loader.js` + Copilot key |
| Runtime API | `window.SupragentEmbed` | `window.__SUPRAGENT_COPILOT__` / `window.__SUPRAGENT_INPUT__` |
| Extra scopes | (builder bundle) | `nav:read` / `nav:write` |

Related: [intake.md](intake.md) · [ui-agent-build.md](ui-agent-build.md) ·
[app-agent-build.md](app-agent-build.md) · [mcp-tools.md](mcp-tools.md) ·
[client-controls.md](client-controls.md) · [security.md](security.md)
