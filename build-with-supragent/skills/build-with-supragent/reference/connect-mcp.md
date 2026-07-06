# Connecting to the SuprAgent MCP

All build/configure/embed work goes through **one endpoint**:

```
POST {base}/api/v1/mcp
```

`{base}` is the customer's SuprAgent API host (e.g. `https://api.supragent.ai`). It speaks
**JSON-RPC 2.0** with the standard MCP methods: `initialize`, `tools/list`, `tools/call`,
`ping`. Every call resolves to a **scoped, org-isolated, default-deny** context — the same
whether you authenticate by OAuth or by API key.

There are two ways to connect. **Hosted OAuth is preferred.** If neither is set up, tell the
user how to connect and **stop** — do not try to work around a missing credential.

---

## Option 1 — Hosted OAuth login (preferred)

No key handling. The user adds the SuprAgent MCP server in their Claude client and signs in
with their SuprAgent account; a compliant MCP client discovers and completes the flow
automatically.

**How auto-discovery works.** An unauthenticated request to `POST {base}/api/v1/mcp` returns
**`401`** with a `WWW-Authenticate` header pointing at the resource metadata. The client then:

1. Reads discovery documents:
   - `{base}/.well-known/oauth-protected-resource`
   - `{base}/.well-known/oauth-authorization-server`
2. **Dynamic client registration (DCR):** `POST {base}/oauth/register`.
3. **PKCE (S256) authorization-code flow:**
   - `{base}/oauth/authorize` — the user logs in and consents.
   - `{base}/oauth/token` — exchanges the code (with the PKCE verifier) for tokens.

Access tokens are prefixed **`mcp_at_`**; refresh tokens (**`mcp_rt_`**) rotate on use. The
client attaches the access token as a bearer on every subsequent MCP call and refreshes when
it expires.

**What to tell the user:**
> In your Claude client, add the SuprAgent MCP server URL (`{base}/api/v1/mcp`) and sign in
> with your SuprAgent account when prompted. That's it — no key to copy.

You never see or handle the tokens. Treat `mcp_at_...` / `mcp_rt_...` as secrets — never print,
log, or echo them (see [security](security.md)).

---

## Option 2 — Scoped API key

For clients that can't do hosted login, authenticate with a **standard (server) API key**.
Send it on `POST {base}/api/v1/mcp` as **either** header (pick one):

```
Authorization: Bearer sk_live_YOUR_KEY
```
```
X-API-Key: sk_live_YOUR_KEY
```

Provide the key via an **environment variable / the client's secret store** — header-only, over
TLS. Never inline it in code, logs, or commits.

### The builder scope bundle

Keys are **default-deny**: every MCP tool is gated on a specific scope, and a call with a
missing scope is refused. To do the full build/configure/embed job, an org admin mints a
**standard** key with the **builder scope bundle**:

```
agents:read      agents:write
states:read      states:write
tools:read       tools:write
knowledge:read   knowledge:write
components:read   components:write
appearance:read  appearance:write
embed
```

Add scopes only when the work needs them:

- **`nav:read` + `nav:write`** — building an **App Agent** (browser copilot): `create_nav_config`,
  `list_nav_configs`, `list_nav_routes`, `patch_nav_route`, `get_configure_snippet`.
- **`mcp:read` + `mcp:write`** — connecting an **external MCP** so your agent can use its tools:
  `connect_mcp`, `list_mcp_connections`, `introspect_mcp_tools`, `attach_mcp_tool`,
  `delete_mcp_connection`.

Map every tool to its scope with the [tool catalog](mcp-tools.md).

### Key minting is dashboard-only

**The skill can never mint, reveal, rotate, or revoke a key.** Keys are issued as signed JWTs
in the SuprAgent **dashboard** (Settings → API Keys) by an org admin who selects the scopes
above. If the user lacks a key, direct them there:

> Ask an org admin to create a **standard** API key in the SuprAgent dashboard
> (Settings → API Keys) with the builder scope bundle (add `nav:*` for an App Agent, `mcp:*` to
> connect external MCPs), then set it as an environment variable for your client — e.g.
> `SUPRAGENT_API_KEY=sk_live_YOUR_KEY`.

See [security](security.md) for the full allow/deny list and secret-handling rules.

> **Not the same as an embed key.** The `sk_live_...` builder key authenticates *you* (the
> operator) to the MCP. The **publishable embed key** that ships inside the page (`data-api-key`
> on `embed.js` / `copilot-loader.js`) is a different, single-agent-scoped key, also created in
> the dashboard. See [client controls](client-controls.md).

---

## Verifying the connection

Once connected (either path), confirm access before building:

- `tools/list` should return the MCP tool catalog.
- Call `list_agents` (needs `agents:read`) — a clean success confirms the credential and its
  scopes resolve.

If a call returns a scope error, the key is missing that scope — the admin must re-mint it in
the dashboard with the added scope; the skill cannot upgrade a key in place.

If a call returns **`429`**, read `Retry-After` and back off; batch writes and avoid tight
loops (see [security](security.md) for the rate limits).

---

## Intake gate

Before any build work, confirm the credential first (**Q0** of the [intake](intake.md)):

> Are you connected via hosted OAuth, or do you have a scoped builder API key available?

If neither, explain the two options above and **stop** until one is in place.
