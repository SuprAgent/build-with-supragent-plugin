# App Agent build guide

An **App Agent** is a voice/text browser copilot that mounts on the customer's **existing**
website and drives its real DOM — clicks buttons, fills forms, navigates pages. It has no
workflow of its own. Its "program" is the site's route graph plus per-page instructions,
**learned by recording a walkthrough** (Configure mode). For chat-panel agents that run a
workflow you design, use the [UI Agent build guide](ui-agent-build.md) instead — never swap
the two.

All tools here require **nav** scopes (`nav:read` / `nav:write`) on top of the builder scope
bundle. If they're missing, the key isn't provisioned for App agents — see
[connect-mcp.md](connect-mcp.md) and have an org admin add them in the dashboard.

The build has five phases:

1. `create_nav_config` — the config + allowed domains + global SOP (auto-seeds pages).
2. **Human records** the site walkthrough in Configure mode (`get_configure_snippet`). There
   is **no server API** to record — it's an in-browser act the user performs.
3. `list_nav_routes` — read the routes the recording produced (with their ids).
4. `patch_nav_route` — author per-route instructions + proactive-help (interrupt) rules.
5. Install the **copilot-loader** snippet on the site (+ the `"Copilot: <name>"` key rule).

---

## 1. Create the config

```
create_nav_config(
  name="Acme Store Copilot",
  allowed_domains=["shop.acme.com", "acme.com"],
  global_sop="You help shoppers find products, apply coupons, and check out. "
             "Be concise. Never invent stock or prices — read them off the page. "
             "Ask before submitting any payment or irreversible action."
)   # [nav:write]
```

- **`name`** — the config's display name. **Write it down verbatim** — the publishable copilot
  embed key must be named exactly `"Copilot: <name>"` to auto-link (see phase 5).
- **`allowed_domains[]`** — every host the copilot is allowed to mount on and drive. On create,
  SuprAgent **auto-seeds page entries** from each domain's manifest/sitemap so the site
  structure is known before any recording. Routes themselves do **not** exist yet — they're
  produced by recording.
- **`global_sop`** — global standing instructions that apply on **every** page (tone, hard
  guardrails, "ask before X"). Per-page nuance goes on individual routes later, not here.

Confirm the config with `list_nav_configs` (`[nav:read]`) if you need its `config_id` for the
next steps.

---

## 2. Hand off the Configure-mode recording (a HUMAN step)

Routes are derived by **recording a walkthrough** of the live site. This is a human,
in-browser act — **you cannot do it and there is no server API that records it.** Your job is
to fetch the snippet and explain the step clearly.

```
get_configure_snippet(api_base="https://api.supragent.ai")   # [nav:read]
```

Give the returned snippet to the user with instructions like:

> **To train your App Agent, you record it once.**
> 1. Add the Configure snippet to your site (or toggle Configure mode in the SuprAgent
>    browser extension) so the recorder is active.
> 2. Browse your site the way a user would complete the key task(s) — visit each important
>    page, open the flows you want the copilot to run, fill representative forms.
> 3. Stop when you've covered the pages/flows you care about.
>
> An analyzer then derives each visited page's instructions and flow into **routes**. Cover a
> page during recording or the copilot won't have a route for it.

Wait for the user to confirm they've recorded before moving on — `list_nav_routes` returns
nothing useful until the walkthrough exists.

---

## 3. Read the recorded routes

```
list_nav_routes(config_id=CONFIG_ID)   # [nav:read]
```

Returns one route per recorded page/flow, each with a `route_id` and the analyzer's
first-pass `title` / `description` / `instruction` / `available_actions` / `page_type`.
Read them, then refine the ones that matter. **Routes exist only after recording** — an empty
result means the walkthrough hasn't been captured (or reached this config) yet.

---

## 4. Author instructions + proactive help

```
patch_nav_route(
  route_id=ROUTE_ID,
  title="Checkout",
  description="Cart review + shipping + payment.",
  instruction="Guide the user through review → shipping → payment. Read totals off the page; "
              "never guess. Ask for explicit confirmation before clicking Place Order.",
  available_actions=["edit quantity", "apply coupon", "change address", "place order"],
  page_type="form",
  interrupt_enabled=True,
  interrupt_instructions="If the user idles on an unfilled required field, offer to help fill it.",
  interrupt_idle_seconds=25
)   # [nav:write]
```

Editable fields on `patch_nav_route` (all optional — patch only what you change):
`title`, `description`, `instruction`, `available_actions`, `states`, `page_type`, `mode`,
`is_direct_navigable`, `route_acknowledge`, `interrupt_enabled`, `interrupt_instructions`,
`interrupt_idle_seconds`, `unlock[]`.

### Writing good instructions
- **`instruction`** is the per-page brief the copilot follows on that route — the most
  important field. Say what the page is for, the happy path, edge cases, and any per-page
  guardrails (e.g. "ask before submitting"). Keep site-specific guidance here, not in
  `global_sop`.
- **`available_actions[]`** — the concrete things the copilot can do on this page (button/flow
  labels). Helps it plan and stay on-page.
- **`page_type`** classifies the page (e.g. a form vs. a listing vs. a detail page) so the
  copilot handles it appropriately.
- **`route_acknowledge`** — a short spoken line when the copilot lands on the route.
- **`is_direct_navigable`** — whether the copilot may navigate straight to this route's URL.

### Proactive help (interrupts)
An **interrupt** lets the copilot proactively offer help instead of only reacting to the user.
Enabling it makes the route *eligible* — the model still decides whether to actually fire
based on live conditions.

- **`interrupt_enabled`** (`true`/`false`) — turn proactive help on for this route.
- **`interrupt_instructions`** — when/what to offer (e.g. "if a required field is empty after
  the user pauses, offer to fill it").
- **`interrupt_idle_seconds`** — how long the user must be idle before the copilot may
  interrupt. Keep it generous (~20–30s) so the copilot isn't naggy.

Only enable interrupts where proactive help genuinely adds value (a complex form, a page users
get stuck on). Leave them off on simple pages.

---

## Locked fields (edited fields resist re-recording)

Any field you set via `patch_nav_route` becomes a **locked field** on that route. Locking
protects your hand-authored copy: when the user **re-records** the walkthrough, the analyzer
**will not overwrite** locked fields — your `instruction`, `interrupt_instructions`, etc.
survive the next recording pass.

To let the analyzer take a field back over (accept fresh recorded values on the next pass),
pass that field name in **`unlock[]`**:

```
patch_nav_route(
  route_id=ROUTE_ID,
  unlock=["description", "available_actions"]   # let re-recording refresh these two
)   # [nav:write]
```

Rule of thumb: keep your `instruction` and interrupt fields locked (they're bespoke); unlock
descriptive/structural fields (`description`, `available_actions`, `page_type`) when the site
changes and you want the recorder to re-derive them.

---

## 5. Install the copilot-loader

App Agents install with **`copilot-loader.js`** (not `embed.js` — that's the UI Agent widget).

```html
<script
  src="https://api.supragent.ai/copilot-loader.js"
  data-api-key="YOUR_COPILOT_EMBED_KEY"
  data-api-base-url="https://api.supragent.ai"
  data-position="bottom-right"
  data-launcher-shape="pill"
  async
></script>
```

`copilot-loader.js` data-* attributes:
- **`data-api-key`** — the publishable **copilot embed key** (see the naming rule below).
- **`data-api-base-url`** — the SuprAgent API base.
- **`data-position`** — `bottom-left` | `bottom-right` | `center`.
- **`data-launcher-shape`** — `circle` | `pill` | `square` | `squircle`.
- **`data-customer-id`** — optional end-user identifier.
- **`data-widget-version`** — optional pin.

Runtime JS (available after load):
- `window.__SUPRAGENT_COPILOT__.setCustomerIdentifier(id)` — attach/refresh the end-user id.
- `window.__SUPRAGENT_INPUT__.dispatch(text)` — send text into the copilot programmatically.

### Key-naming requirement (this is load-bearing)

The **copilot embed key is created in the dashboard** — the builder credential can **never**
mint it. **Name that key exactly `"Copilot: <config name>"`** so it auto-links to this config.
For the example above (`name="Acme Store Copilot"`), the key must be named:

```
Copilot: Acme Store Copilot
```

If the key isn't named that way, the loader won't resolve to the config and the copilot won't
know its routes. Tell the user to create the key with this exact name in the dashboard, then
paste it into `data-api-key`.

---

## Honest limits to state up front

- **Recording is the user's job.** You create the config and refine routes; the human records
  the walkthrough in the browser. There's no API to record for them.
- **Routes require a recording.** `list_nav_routes` is empty until the walkthrough exists.
- **Embed keys are dashboard-only** and must be named `"Copilot: <config name>"`.
- **Appearance** (launcher colors/icon/theme) is edited in the dashboard, not via the key.

## Related
- [Terminology](terminology.md) — UI Agent vs. App Agent, so you never mix them up.
- [Tool catalog](mcp-tools.md) — every nav tool, its args, and its scope.
- [Client-side controls](client-controls.md) — runtime JS for both surfaces.
- [Security](security.md) — never print/log keys; allow/deny + rate limits.
