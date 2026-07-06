# Building a UI Agent

A **UI Agent** is a conversational chat widget that runs a **workflow = a state machine** you design. The LLM is always "in" one state; the state's instructions tell it what to do, and its outgoing transitions decide where it can go next. States can call your HTTP tools, render rich components (forms/cards/charts), or answer from a knowledge base.

> Not sure this is the right surface? A UI Agent lives in **its own chat panel and runs a workflow you design**. If instead the assistant must operate the buttons and forms of a site you *already have*, that's an **App Agent** — see [app-agent-build.md](app-agent-build.md).

The build path, in order:

1. **Author `workflow_text`** — the whole conversation, state by state.
2. **Create tools / components / knowledge bases FIRST** — so you can reference them by name/id.
3. **`create_agent_from_text`** — AI builds the states, transitions, and wiring in one shot.
4. **Refine the state machine surgically** — `add_state` / `update_state` / `add_transition` / `wire_state_*`. No full regen.
5. **Chat-test** via `get_test_link`.
6. **Emit the install snippet** via `get_embed_snippet`.

All tool names, arguments, and scopes are in [mcp-tools.md](mcp-tools.md). Read [security.md](security.md) before any write.

---

## 1. Author `workflow_text`

`workflow_text` is a plain-English description of the entire conversation. `create_agent_from_text` turns it into a state machine, so the quality of the output tracks the quality of this text. Minimum **50 characters**; write far more.

Describe it **one state at a time**, and for each state cover four things:

- **PURPOSE** — what this state accomplishes (one line).
- **PROCESS** — what the agent says/does here: the question it asks, the tool it calls, the component it renders, or the knowledge it answers from.
- **EDGE CASES** — how to handle bad/empty/ambiguous input, retries, "I don't know", out-of-scope questions.
- **TRANSITIONS** — where the conversation goes next, and the condition for each path (happy path + at least one back/error/retry path).

Write in prose or as a labeled block per state. A block per state reads best:

```text
STATE: greet
PURPOSE: Welcome the user and find out what they need.
PROCESS: Greet warmly, ask whether they want to (a) check an order or (b) start a return.
EDGE CASES: If the message is unrelated small talk, answer briefly, then re-ask.
TRANSITIONS: -> lookup_order when they give/ask about an order number;
             -> start_return when they say they want a return.

STATE: lookup_order
PURPOSE: Fetch the order by its number.
PROCESS: Call the `get_order` tool with the order number. Read back status + ETA.
EDGE CASES: If the number isn't found, apologize and ask them to re-check it.
TRANSITIONS: -> offer_help on success; -> greet if not found after two tries.
...
```

Reference the tools/components/KBs you'll create **by the exact name** you give them, so the AI wires them to the right states. You also pass them explicitly in `selected_tools` / `selected_components` / `selected_knowledge_bases` (next section).

---

## 2. Create tools / components / knowledge bases FIRST

Create every dependency **before** `create_agent_from_text`, then pass them in. This lets the AI wire real, existing resources instead of inventing placeholders.

**Tools** (`create_tool`) — one per external HTTP endpoint your agent calls. Returns a `tool_id`; you pass tools to the agent **by name** (`selected_tools: ["get_order"]`).

```jsonc
create_tool({
  name: "get_order",
  description: "Look up an order by its number; returns status and ETA.",
  base_url: "https://api.YOUR-STORE.com",
  endpoint_path: "/orders/{order_number}",
  http_method: "GET",
  input_schema:  { order_number: { type: "string", required: true } },
  output_schema: { status: { type: "string" }, eta: { type: "string" } },
  auth_token: "YOUR_TOOL_AUTH_TOKEN",   // write-only, encrypted at rest, never returned
  timeout_seconds: 15
})
```

> `auth_token` is **write-only** — it is encrypted at rest and never returned by `get_tool`/`list_tools`. Never print, log, or echo it. See [security.md](security.md).

**Components** (`create_component`) — rich UI a state renders (a form, card, chart). `list_component_types` first to see the available `component_type`s. Returns an integer `id`; pass by id (`selected_components: [42]`).

```jsonc
create_component({
  component_type: "dynamic_form",
  name: "return_form",
  display_name: "Start a return",
  default_props: { fields: [ { id: "reason", label: "Reason", type: "select",
                              options: ["Damaged","Wrong item","No longer needed"] } ] }
})
```

**Knowledge bases** (`create_knowledge_base`) — for `rag` states. Returns an integer `id`; pass by id (`selected_knowledge_bases: [7]`).

> **Honest limit:** you can create a KB over the API, but **document ingestion via the API is not available** — the user uploads documents to the KB in the dashboard. Create the KB, then tell them to upload.

To reuse resources that already exist, call `list_tools` / `list_components` / `list_knowledge_bases` and pass the existing ids.

---

## 3. `create_agent_from_text`

One call builds the whole agent — states, transitions, and wiring — from your `workflow_text`.

```jsonc
create_agent_from_text({
  workflow_text: "<the full per-state text from step 1>",   // >= 50 chars
  name: "Order & Returns Assistant",
  description: "Checks orders and starts returns.",
  persona: "Friendly, concise support rep. Never invents order data.",
  selected_tools: ["get_order"],
  selected_components: [42],
  selected_knowledge_bases: [7]
})
```

Returns the new `agent_id`. Immediately call `list_states(agent_id)` to see the generated machine (states, transitions, start/end) before refining.

---

## 4. Refine the state machine surgically

The AI build is a strong first draft, not the final word. Fix it **surgically** with the granular editor — no full regen. Inspect with `list_states` / `get_state`, then edit.

### `response_kind` — one per state, auto-reconciles to wiring

Every state has exactly one `response_kind`, which sets *how the state responds*:

| `response_kind` | State does | Wiring |
| --- | --- | --- |
| `dialogue` | Just talks (asks/answers in text) | nothing wired |
| `tool` | Calls an HTTP tool | one tool wired |
| `component` | Renders a rich component | one component wired |
| `rag` | Answers from a knowledge base | one KB wired |

**It auto-reconciles to the wiring** — you rarely set it by hand. `wire_state_tool` flips the state to `tool`; `wire_state_component` → `component`; `wire_state_knowledge_base` → `rag`; clearing all of them → `dialogue`. Set `response_kind` explicitly only to force a state back to `dialogue`.

### One tool / one component / one KB per state (schema-enforced)

A state holds **at most one** tool, **one** component, **one** KB. This is enforced by the schema. `wire_state_*` **sets or replaces** the single slot; pass a null/omitted id to clear it.

```jsonc
wire_state_tool({ agent_id, state_id, tool_name: "get_order", attach: true })
wire_state_component({ agent_id, state_id, component_id: 42 })     // null clears
wire_state_knowledge_base({ agent_id, state_id, kb_id: 7 })       // null clears
```

If a state needs to do two things (e.g. call a tool *and* show a card), split it into two states joined by a transition.

### Every non-end state needs ≥ 2 outgoing transitions

- A **non-end state MUST have ≥ 2 outgoing transitions** — at minimum a forward/happy path plus a back/error/retry path. A dead-end (one path only) traps the conversation.
- **End states have zero** outgoing transitions. Mark them with `set_end_state` (and `set_start_state` for the entry state).

### `guard_expr` shape — non-empty condition + description

`add_transition` / `update_transition` take a `guard_expr` that tells the LLM *when* to take that edge. **Both `condition` and `description` must be non-empty — empty guards are rejected.**

```jsonc
add_transition({
  agent_id,
  from_state_id: "<lookup_order>",
  to_state_id:   "<offer_help>",
  guard_expr: {
    condition: "the order was found and its status was read back",
    description: "Order lookup succeeded; move on to offer further help.",
    language_patterns: ["thanks", "what else"],   // optional
    context_requirements: ["order_number resolved"] // optional
  },
  priority: 10   // optional; higher wins when multiple guards match
})
```

`condition` is the routing logic; `description` is the human/LLM-readable hint. `language_patterns` and `context_requirements` are optional aids. Give every non-end state at least a success edge and a failure/retry edge.

### Adding / updating / deleting states

```jsonc
add_state({ agent_id, name: "confirm_return", instructions_md: "Summarize the return and ask the user to confirm.", response_kind: "dialogue" })
update_state({ agent_id, state_id, instructions_md: "…revised instructions…" })
delete_state({ agent_id, state_id })   // non-system states only
```

Keep each state's `instructions_md` focused on **that** state's job (mirror its PURPOSE/PROCESS/EDGE CASES) — don't re-describe the whole flow inside one state.

---

## 5. Chat-test with `get_test_link`

Before embedding, get a shareable test-chat URL and click through every path — happy path, each edge case, each retry — to confirm transitions fire and tools/components/KBs resolve.

```jsonc
get_test_link({ agent_name: "Order & Returns Assistant" })
// → a URL that opens the agent in a test conversation
```

Iterate: fix instructions/guards with `update_state` / `update_transition`, then re-test. Transitions that never fire usually have a weak `guard_expr.condition` — sharpen it.

---

## 6. Emit the embed snippet with `get_embed_snippet`

When it behaves, generate the install snippet. It returns an `embed.js` `<script>` with a **`YOUR_EMBED_KEY` placeholder** — the user pastes their **publishable embed key** (created in the dashboard; the builder credential cannot mint it).

```jsonc
get_embed_snippet({ agent_id, api_endpoint: "https://api.supragent.ai", frontend_url: "https://app.supragent.ai" })
```

The snippet installs `embed.js` with `data-agent-id` set. The user swaps in their embed key and drops it into their page. Runtime controls (mute, captions, voice, `sendMessage`, events) via `window.SupragentEmbed` are covered in [client-controls.md](client-controls.md).

---

## Worked mini-example: "Order & Returns Assistant"

A 4-state UI Agent: greet → look up an order (tool) → or start a return (component) → confirm (end).

**1) Create dependencies:**

```jsonc
create_tool({ name: "get_order", description: "Look up an order by number.",
  base_url: "https://api.YOUR-STORE.com", endpoint_path: "/orders/{order_number}",
  http_method: "GET", input_schema: { order_number: { type: "string", required: true } },
  auth_token: "YOUR_TOOL_AUTH_TOKEN" })
// → tool "get_order"

create_component({ component_type: "dynamic_form", name: "return_form",
  display_name: "Start a return",
  default_props: { fields: [{ id: "reason", label: "Reason", type: "select",
    options: ["Damaged","Wrong item","No longer needed"] }] } })
// → component id 42
```

**2) Author `workflow_text`** (the four-block text from step 1 above, referencing `get_order` and `return_form`).

**3) Build:**

```jsonc
create_agent_from_text({
  workflow_text: "<the four STATE blocks>",
  name: "Order & Returns Assistant",
  persona: "Friendly, concise support rep. Never invents order data.",
  selected_tools: ["get_order"],
  selected_components: [42]
})
// → agent_id "ag_...";  list_states(agent_id) to inspect
```

**4) Refine** — suppose `lookup_order` came back with only a success edge. Add the retry edge so it has ≥ 2:

```jsonc
add_transition({ agent_id, from_state_id: "<lookup_order>", to_state_id: "<greet>",
  guard_expr: { condition: "the order number was not found after two attempts",
                description: "Order not found; return to greet and re-ask." } })
```

Confirm the return state renders the form:

```jsonc
wire_state_component({ agent_id, state_id: "<start_return>", component_id: 42 })  // → response_kind becomes 'component'
```

Mark the terminal state:

```jsonc
set_end_state({ agent_id, state_id: "<confirm>" })
```

**5) Test:** `get_test_link({ agent_name: "Order & Returns Assistant" })` — walk the found path, the not-found retry, and the return path.

**6) Ship:** `get_embed_snippet({ agent_id })` → hand the user the snippet + tell them to paste their publishable embed key.

---

## Checklist before you ship

- [ ] Tools/components/KBs created **first** and passed by name/id.
- [ ] Every non-end state has **≥ 2 outgoing transitions** (forward + back/error/retry).
- [ ] Every `guard_expr` has a **non-empty** `condition` **and** `description`.
- [ ] No state wires more than **one** tool / **one** component / **one** KB.
- [ ] Start state set; end state(s) marked and have **no** outgoing transitions.
- [ ] `response_kind` matches the wiring (auto-reconciled — verify with `get_state`).
- [ ] Chat-tested every path via `get_test_link`.
- [ ] No secret (API key, tool `auth_token`) ever printed — see [security.md](security.md).
