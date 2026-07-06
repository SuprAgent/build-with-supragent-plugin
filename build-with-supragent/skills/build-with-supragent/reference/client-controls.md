# Embedding + client-side controls

How to install a built agent on a page and drive it from JavaScript at runtime.

- **UI Agent** = the chat/voice **widget** (a workflow state machine in its own panel). Install with `embed.js`; control with `window.SupragentEmbed`.
- **App Agent** = the browser **copilot** that rides your existing site's DOM. Install with `copilot-loader.js`; control with `window.__SUPRAGENT_COPILOT__` / `window.__SUPRAGENT_INPUT__`.

Two things are **dashboard-only**, never settable from the page or the builder key:
- **Appearance** — colors, launcher icon, theme. (Runtime state like mute/captions IS controllable; the *look* is not.)
- **The publishable embed key** (`data-api-key`) — created in the dashboard. The builder credential cannot mint it. See [security](security.md).

Generate snippets with the MCP: `get_embed_snippet(agent_id)` for a UI Agent, `get_configure_snippet()` for App-Agent recording. See the [tool catalog](mcp-tools.md).

---

## UI Agent — install with `embed.js`

Drop one script tag. It creates a launcher + an iframe chat/voice panel.

```html
<script
  src="https://YOUR_FRONTEND_URL/embed.js"
  data-api-key="YOUR_EMBED_KEY"
  data-agent-id="YOUR_AGENT_ID"
  data-api-endpoint="https://api.supragent.ai"
  data-frontend-url="https://YOUR_FRONTEND_URL"
  data-conversation-type="production"
  data-voice-mode="true"
  data-language="en"
  async
></script>
```

### `data-*` attributes

| Attribute | Required | Value | Notes |
|---|---|---|---|
| `data-api-key` | yes | `YOUR_EMBED_KEY` | The **publishable embed key** (dashboard-created; auto-scoped to `[embed]` + this one agent). Not a `sk_live_` builder key. |
| `data-agent-id` | yes | agent id | The UI Agent to load. |
| `data-container` | no | CSS selector / element id | Mount inline into your DOM instead of the floating launcher. |
| `data-api-endpoint` | no | prod API URL | e.g. `https://api.supragent.ai`. |
| `data-frontend-url` | no | widget host URL | Where the iframe UI is served. |
| `data-conversation-type` | no | `production` \| `test` | `test` sessions don't count as real conversations. |
| `data-voice-mode` | no | `"true"` | Start in voice mode. |
| `data-language` | no | BCP-47 code e.g. `en`, `hi` | Initial language. |

### Alternative: `window.supragentConfig`

Set config before loading `embed.js` instead of `data-*` attributes. Same keys, camelCased:

```html
<script>
  window.supragentConfig = {
    apiKey: "YOUR_EMBED_KEY",
    agentId: "YOUR_AGENT_ID",
    container: "#supragent-panel",     // optional inline mount
    apiEndpoint: "https://api.supragent.ai",
    frontendUrl: "https://YOUR_FRONTEND_URL",
    conversationType: "production",    // or "test"
    voiceMode: true,
    language: "en"
  };
</script>
<script src="https://YOUR_FRONTEND_URL/embed.js" async></script>
```

### Runtime API — `window.SupragentEmbed`

Available once the widget is loaded (gate on the `ready` event). Grouped by concern; the **wired-status** column tells you what actually takes effect today vs. what is protocol-defined but best-effort.

| Method | Group | Status |
|---|---|---|
| `newConversation()` | session — start a fresh conversation | **wired** |
| `getSession()` | session — return the current session handle/id | wired (read) |
| `reload()` | session — reload the widget iframe | wired |
| `sendMessage(text)` | messaging — send a user message programmatically | **wired** |
| `setMuted(bool)` / `mute()` / `unmute()` | audio — the **agent TTS speaker** | **wired** |
| `setMicEnabled(bool)` | audio — user microphone capture | best-effort |
| `setCaptions(bool)` | captions — show/hide live captions | **wired** |
| `setVoiceMode(bool)` | voice — toggle voice vs. text mode | best-effort |
| `setLanguage(lang)` | language — switch conversation language | best-effort |
| `open()` / `close()` | launcher — open/close the panel | wired |
| `on(evt, cb)` / `off(evt, cb)` | events — subscribe/unsubscribe | **wired** |

**Wired vs. best-effort.** Fully wired today: `mute`/`setMuted`, `setCaptions`, `sendMessage`, `newConversation`, and the `muted` / `captions` / `ready` events. Protocol-defined but **best-effort** (may be a no-op until the widget ships the handler): `setVoiceMode`, `setLanguage`, `setMicEnabled`. Call them, but don't build UX that hard-depends on their effect — degrade gracefully.

> Note the naming: audio methods control the **agent's speaker** (mute = silence TTS). `setMicEnabled` controls the **user's mic**. Don't conflate them.

### Events — `on(evt, cb)` / `off(evt, cb)`

| Event | Fires when | Status |
|---|---|---|
| `ready` | widget finished loading, API is safe to call | **wired** |
| `message` | a message is sent/received | protocol |
| `transcript` | a speech transcript arrives | protocol |
| `muted` | speaker mute state changes | **wired** |
| `captions` | caption visibility changes | **wired** |
| `language` | conversation language changes | protocol |
| `voice_mode` | voice/text mode changes | protocol |
| `state` | workflow state changes | protocol |
| `*` | wildcard — every event | — |

### Copy-paste: control panel

```html
<script src="https://YOUR_FRONTEND_URL/embed.js"
        data-api-key="YOUR_EMBED_KEY"
        data-agent-id="YOUR_AGENT_ID"
        data-api-endpoint="https://api.supragent.ai" async></script>

<button id="ask">Ask about pricing</button>
<button id="mute">Mute</button>
<button id="cc">Captions</button>

<script>
  function wire() {
    var A = window.SupragentEmbed;

    A.on("ready", function () { console.log("SuprAgent ready"); });

    // reflect wired state changes in your own UI
    A.on("muted",    function (isMuted)  { document.getElementById("mute").textContent = isMuted ? "Unmute" : "Mute"; });
    A.on("captions", function (isOn)     { document.getElementById("cc").textContent = isOn ? "Hide captions" : "Captions"; });

    document.getElementById("ask").onclick  = function () { A.open(); A.sendMessage("What are your pricing plans?"); };
    document.getElementById("mute").onclick = function () { A.mute(); /* or A.setMuted(true) */ };
    document.getElementById("cc").onclick   = function () { A.setCaptions(true); };
  }

  // SupragentEmbed may not exist until embed.js runs — poll briefly, then wire.
  (function waitFor() {
    if (window.SupragentEmbed) return wire();
    setTimeout(waitFor, 50);
  })();
</script>
```

Other common calls:

```js
window.SupragentEmbed.newConversation();          // reset the thread
window.SupragentEmbed.setLanguage("hi");          // best-effort
window.SupragentEmbed.setVoiceMode(true);         // best-effort
window.SupragentEmbed.setMicEnabled(false);       // best-effort (user mic)
var s = window.SupragentEmbed.getSession();        // current session
```

---

## App Agent — install with `copilot-loader.js`

The App Agent mounts on your existing site and drives its real DOM. It has no workflow of its own — its behavior comes from the recorded route graph + per-route instructions (see [app-agent-build](app-agent-build.md)). Install its loader on the pages it should operate.

```html
<script
  src="https://YOUR_FRONTEND_URL/copilot-loader.js"
  data-api-key="YOUR_EMBED_KEY"
  data-api-base-url="https://api.supragent.ai"
  data-position="bottom-right"
  data-launcher-shape="pill"
  data-customer-id="user_123"
  async
></script>
```

### `data-*` attributes

| Attribute | Required | Value | Notes |
|---|---|---|---|
| `data-api-key` | yes | `YOUR_EMBED_KEY` | The **Copilot embed key** (dashboard-created). Name it exactly `Copilot: <config name>` so it auto-links to the nav config. |
| `data-api-base-url` | no | API URL | e.g. `https://api.supragent.ai`. |
| `data-position` | no | `bottom-left` \| `bottom-right` \| `center` | Launcher placement. |
| `data-launcher-shape` | no | `circle` \| `pill` \| `square` \| `squircle` | Launcher shape. |
| `data-customer-id` | no | your user id | Ties the session to a known end user (see runtime below). |
| `data-widget-version` | no | pinned version | Pin the widget build. |

### Runtime API

**`window.__SUPRAGENT_COPILOT__.setCustomerIdentifier(id)`** — set/update the current end-user identifier at runtime (e.g. after your app authenticates the user). Equivalent to `data-customer-id`, but dynamic.

```js
// after your app knows who the user is
window.__SUPRAGENT_COPILOT__.setCustomerIdentifier("user_123");
```

**`window.__SUPRAGENT_INPUT__.dispatch(text)`** — programmatically send text to the copilot's shared input (e.g. wire your own "Ask the assistant" button into it).

```js
document.getElementById("help").onclick = function () {
  window.__SUPRAGENT_INPUT__.dispatch("Where do I file a claim?");
};
```

---

## Quick reference

- UI Agent snippet → `get_embed_snippet(agent_id)` (returns `embed.js` with a `YOUR_EMBED_KEY` placeholder).
- App Agent recording snippet → `get_configure_snippet()`; test link → `get_test_link()`. See [mcp-tools](mcp-tools.md).
- Publishable embed/copilot key + appearance/theme → **dashboard only**. See [security](security.md).
- Never place a `sk_live_` builder key or a tool `auth_token` in page HTML — the page key is the scoped `YOUR_EMBED_KEY`, and only that. See [security](security.md).
