# build-with-supragent — Claude Code plugin

A Claude Code **plugin** that lets anyone build, configure, and embed **SuprAgent**
AI agents (chat **UI Agents** + browser-copilot **App Agents**) into their own app —
intake-first, over the SuprAgent MCP. Installing it wires up **both** layers at once:

- the **skill** (`build-with-supragent`) — the instructions/knowledge Claude uses, and
- the **SuprAgent MCP connector** (`supragent`) — the tools it calls, authenticated by
  **OAuth** (login in the browser; **no API key is ever handled by the model**).

## Install (for your team / a client)

```
# 1) add this marketplace (public or private GitHub repo both work)
/plugin marketplace add <owner>/build-with-supragent-plugin

# 2) install the plugin
/plugin install build-with-supragent@supragent

# 3) authenticate the MCP once (browser login)
/mcp        # → supragent → Authenticate
```

That's it — no keys to paste, nothing to configure. Ask Claude to *"build a SuprAgent
agent"* and the skill runs its intake, then builds via the MCP.

## Security model (why there are no keys here)

- **Authenticating the MCP → OAuth.** The bundled `.mcp.json` points at
  `https://api.supragent.ai/api/v1/mcp` with **no credential**. On first use Claude Code
  detects the `401` + discovery metadata and runs the OAuth login; the access token is
  stored in your **OS keychain** and is **never visible to the model** or committed
  anywhere. This is the "no keys, no push" path.
- **The embed key that ships in the target app.** When an agent is built, the customer
  app embeds it with a **publishable embed key** — a least-privilege key (opens a
  session for one agent on allow-listed domains only; it can't read/modify anything).
  The recommended handling: create it once in the SuprAgent dashboard and set it in the
  **target app's own env** (`SUPRAGENT_EMBED_KEY`); the generated embed code references
  `process.env.SUPRAGENT_EMBED_KEY` (or a build-time inject), so the **literal key is
  never in the model's context** and never committed to source.
- **Never** put a `sk_live_` builder/standard key in this plugin, its `.mcp.json`, or the
  marketplace. Use OAuth (above). A remote MCP cannot write to your local filesystem, so
  "the MCP writes the key to .env" isn't a thing — OAuth already removes the builder key
  from the model, and the embed key is set in the app's env by the app owner.

## Repo layout

```
.claude-plugin/marketplace.json     # the marketplace listing (this repo)
build-with-supragent/               # the plugin
├── .claude-plugin/plugin.json      # plugin manifest
├── .mcp.json                       # SuprAgent MCP connector (OAuth)
└── skills/build-with-supragent/    # the skill (SKILL.md + reference/ + scripts/)
```

## Publish / maintain

```
# validate before publishing
claude plugin validate ./build-with-supragent
claude plugin validate .

# test locally without publishing
claude --plugin-dir ./build-with-supragent

# publish = push this repo to GitHub; users add it with the marketplace command above.
# update = push a new commit + bump versions; users run:
/plugin marketplace update supragent
```

For a public community listing, run `claude plugin validate` then submit at
platform.claude.com/plugins/submit. For client-only distribution, a **private** GitHub
repo works identically (`/plugin marketplace add owner/private-repo`).
