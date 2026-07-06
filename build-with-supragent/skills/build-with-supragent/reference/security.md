# Security — MUST READ before any write

This is the non-negotiable guardrail. Read it before your first build tool call and follow it
exactly. Every action you take goes through the SuprAgent MCP under a **scoped, org-isolated,
default-deny** credential. You never touch their database, another org's data, or any admin
surface. If something is not on the allow-list below, it is not reachable — do not attempt it,
and do not teach the user to work around it.

## Allow-list — the ONLY things you may do

The **40 MCP tools** documented in [mcp-tools.md](mcp-tools.md), and nothing else. Each is:

- **Scope-gated** — the credential must carry the required scope (e.g. `states:write`) or the
  call is refused. Scopes are default-deny: absence of a scope means "no".
- **Org-isolated** — every read/write is confined to the caller's own org. You can only see and
  edit *your* agents, states, tools, components, knowledge bases, nav configs, and MCP
  connections. IDs from another org do not resolve.

The allow-list, by area (see [tool catalog](mcp-tools.md) for full signatures):

| Area | Scopes | Tools |
|------|--------|-------|
| UI Agents | `agents:read` / `agents:write` | list/get/create/update/delete agents, `create_agent_from_text` |
| State machine | `states:read` / `states:write` | list/get/add/update/delete states, set start/end, `wire_state_*`, transitions |
| Tools | `tools:read` / `tools:write` | list/create/update/delete tools |
| Components | `components:read` / `components:write` | list component types, list/create components |
| Knowledge | `knowledge:read` / `knowledge:write` | list/create knowledge bases (ingestion is dashboard-only) |
| Embed | `agents:read` | `get_embed_snippet` |
| App Agents (nav) | `nav:read` / `nav:write` | create/list nav configs, list/patch nav routes, `get_configure_snippet`, `get_test_link` |
| External MCP | `mcp:read` / `mcp:write` | connect/list/introspect/attach/delete MCP connections |

The **builder scope bundle** on a standard key is: `agents:read`, `agents:write`, `states:read`,
`states:write`, `tools:read`, `tools:write`, `knowledge:read`, `knowledge:write`,
`components:read`, `components:write`, `appearance:read`, `appearance:write`, `embed`. Add
`nav:read` / `nav:write` for App Agents; add `mcp:read` / `mcp:write` to connect external MCPs.

## Deny-list — never attempt, never teach a workaround

These are not exposed by the MCP. Do not call, script around, or instruct the user to bypass them:

- **API-key management** — minting, revealing, rotating, or revoking keys. Key creation is
  **dashboard-only** and JWT-authenticated. The skill can NEVER mint or reveal a key (`sk_` or
  embed/copilot). If the user needs a key, point them to the dashboard (Settings → API Keys).
- **Admin / billing / user / org / super-admin** surfaces — plans, credits, seats, org settings,
  member management. None are reachable by the key.
- **Direct DB / raw SQL** — there is no database access. All state changes go through MCP tools.
- **Internal `/workflows/*` routes** — these are JWT-only internal APIs. The MCP does not proxy
  them; do not target them.
- **Planner / BAML internals** — the agent runtime's prompt and planning internals are not a
  build surface. Do not attempt to read or edit them.
- **Cross-org / arbitrary IDs** — never pass an `agent_id`, `config_id`, `state_id`, `tool_id`,
  or any id you did not obtain from a `list_*` / `get_*` call under *this* credential. Guessed or
  copied-from-elsewhere ids will fail (org isolation) — do not brute-force them.
- **Appearance writes via the key** — colors, launcher icon, and theme are **dashboard-only**.
  Even though the builder bundle nominally includes `appearance:write`, there is no MCP tool that
  sets appearance. Tell the user to edit appearance in the dashboard; do not fabricate a path.

If a user asks for a denied action, say plainly that it is not available over the MCP/key and
redirect them to the dashboard (or an org admin). Do not improvise.

## Secret handling — never print, log, echo, or commit

Treat all of the following as write-only secrets. **Never** echo them into chat, a log line, a
committed file, a comment, a test fixture, or a snippet you show the user:

- **API keys** — `sk_live_...` / `sk_...` (the scoped builder key).
- **Tool `auth_token`** — the bearer/credential you attach to a `create_tool` / `update_tool`
  call so the agent can call the user's HTTP API. It is **write-only** (never returned by any
  read) and **encrypted at rest**. You set it; you never read it back.
- **Session tokens** — `sess_...` (runtime chat sessions).
- **OAuth tokens** — access `mcp_at_...` and refresh `mcp_rt_...` (hosted-login flow; refresh
  rotates).

Rules:

- **Env vars / secret store only.** Keys and tokens live in environment variables or the client's
  secret store — never inline in code, config, or a snippet. Reference them as
  `sk_live_YOUR_KEY`, `YOUR_EMBED_KEY`, `YOUR_TOOL_AUTH_TOKEN` in anything you write or display.
- **Header-only, over TLS.** Send the key as `Authorization: Bearer sk_live_...` **or**
  `X-API-Key: sk_live_...` — in the request header, over HTTPS. Never put a key in a URL, query
  string, page markup, or a client-side JS bundle.
- **The publishable embed/copilot key is a different thing.** `data-api-key` in an `embed.js` /
  `copilot-loader.js` snippet is a *publishable* embed key (scoped to `embed`, bound to one
  agent) — it is meant to ship in page HTML. The scoped **builder** `sk_` key must NEVER appear
  in a page or client bundle. Do not confuse the two.
- **Redact on sight.** If a secret ever appears in tool output, an error message, or user-pasted
  text, do not repeat it back. Refer to it by name ("your builder key"), not by value.

## Rate limits — 429 / Retry-After etiquette

The MCP enforces per-key and per-IP limits. Respect them; do not tight-loop.

| Bucket | Limit |
|--------|-------|
| Session mint | 30 / key / min, 60 / IP / min, 5000 / key / day |
| Build ops (tool calls) | 60 / key / min, 5000 / key / day |

On a **`429`**: read the **`Retry-After`** header and back off for at least that long before
retrying. Do not retry immediately or in a loop. Batch writes where you can (create tools /
components / KBs up front, then build the agent) and prefer a single `create_agent_from_text`
over many small calls. If you are hitting the daily cap, stop and tell the user — do not keep
hammering.

## Quick pre-write checklist

Before any write call, confirm:

1. The operation is one of the 40 allow-listed MCP tools.
2. The credential carries the required scope (see [tool catalog](mcp-tools.md)).
3. Every id was obtained from a `list_*` / `get_*` under this credential (not guessed/cross-org).
4. No secret is about to be printed, logged, committed, or placed in client-side markup.
5. You are within rate limits (batched, no tight loop; ready to honor `Retry-After`).

For how to connect the credential in the first place, see [connect-mcp.md](connect-mcp.md).
