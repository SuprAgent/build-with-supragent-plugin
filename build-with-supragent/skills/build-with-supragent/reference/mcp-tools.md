# MCP Tool Catalog

The complete set of **40 tools** exposed by the SuprAgent MCP server, grouped by area. Each is
gated on the listed scope (**default-deny** — a missing scope is a hard refusal) and org-isolated.
This is the reference you consult to pick the right tool. See [security](security.md) for the
scope model and secret rules, [connect-mcp](connect-mcp.md) for how to connect, and
[terminology](terminology.md) for UI Agent vs. App Agent.

> Argument notation: `?` = optional, `[str]` = list of strings, `a | b` = one of.
> Scope strings are exact (e.g. `agents:write`). Never invent tools or arguments beyond this list.

## Typical build sequence

**UI Agent** (chat widget running a workflow you design):
1. `list_tools`, `list_components`, `list_knowledge_bases` — see what already exists.
2. Create the pieces the workflow needs FIRST: `create_tool`, `create_component`, `create_knowledge_base`.
3. `create_agent_from_text` — pass the full `workflow_text` plus the tools/components/KBs by name/id. One-shot whole-agent build.
4. Refine the state machine surgically: `list_states` → `add_state` / `update_state` / `add_transition` / `wire_state_tool` / `wire_state_component` / `wire_state_knowledge_base` / `set_start_state` / `set_end_state`. No full regen needed.
5. Test: `get_test_link` (or chat-test). Then `get_embed_snippet` to install.

**App Agent** (copilot on an existing site):
1. `create_nav_config` (allowed_domains + global_sop) — auto-seeds pages from each domain's manifest/sitemap.
2. `get_configure_snippet` — hand to the user; **they** record a Configure-mode walkthrough of their site (a human, in-browser act).
3. `list_nav_routes` — routes exist only after recording.
4. `patch_nav_route` per route — author instructions + proactive-help (interrupt) rules. Edited fields LOCK against re-recording.
5. Install with the `copilot-loader.js` snippet (see [client-controls](client-controls.md)).

**Connect an external MCP's tools** (either agent type):
`connect_mcp` → `introspect_mcp_tools` → `attach_mcp_tool` (creates a local `adapter=mcp` tool) → wire it into a state / reference it by name.

---

## Agents (UI Agents)

The agent record: name, persona, and its workflow. Manages whole-agent lifecycle; the state
machine itself is edited by the [State machine](#state-machine) tools below.

### `list_agents`
- **Purpose:** List all UI Agents in the org.
- **Args:** none.
- **Scope:** `agents:read`
- **When:** Start of any build to see what exists / find an `agent_id`.

### `get_agent`
- **Purpose:** Fetch one agent's record.
- **Args:** `agent_id`
- **Scope:** `agents:read`
- **When:** Inspect an agent's current name/description/persona before editing.

### `create_agent_from_text`
- **Purpose:** AI-build a whole agent — states, transitions, and wiring — from a natural-language workflow description. **The primary UI-Agent build path.**
- **Args:** `workflow_text` (**>=50 chars**, required), `name?`, `description?`, `persona?`, `selected_tools[str]?`, `selected_components[int]?`, `selected_knowledge_bases[int]?`
- **Scope:** `agents:write`
- **When:** After creating the tools/components/KBs the workflow needs. Pass those by name/id in the `selected_*` args so the generator wires them in. Then refine with the state-machine tools.

### `create_agent`
- **Purpose:** Create an **empty** agent shell (no states).
- **Args:** `name`, `description?`, `persona?`
- **Scope:** `agents:write`
- **When:** Rare — only when hand-building the machine state-by-state instead of from text. Prefer `create_agent_from_text`.

### `update_agent`
- **Purpose:** Edit an agent's top-level fields.
- **Args:** `agent_id`, `name?`, `description?`, `persona?`
- **Scope:** `agents:write`
- **When:** Rename, tweak the description, or adjust the persona.

### `delete_agent`
- **Purpose:** Delete an agent.
- **Args:** `agent_id`
- **Scope:** `agents:write`
- **When:** Remove an agent the user no longer wants. Confirm first.

---

## State machine

The granular workflow editor — the capability that lets you refine a generated agent without
regenerating it. A workflow is **states joined by transitions**; the LLM is always "in" one
state. Each state holds **at most one** tool, one component, and one KB (schema-enforced). See
[ui-agent-build](ui-agent-build.md) for authoring rules.

### `list_states`
- **Purpose:** Return the full machine — every state, its transitions, and the start/end markers.
- **Args:** `agent_id`
- **Scope:** `states:read`
- **When:** Before any surgical edit, to get `state_id`s and the current graph.

### `get_state`
- **Purpose:** Fetch one state in detail.
- **Args:** `agent_id`, `state_id`
- **Scope:** `states:read`
- **When:** Inspect a state's `instructions_md` / wiring before updating it.

### `add_state`
- **Purpose:** Add a new state to the machine.
- **Args:** `agent_id`, `name`, `instructions_md`, `response_kind?`, `end_state_type?`, `model_pref?`
- **Scope:** `states:write`
- **When:** Extend a workflow with a new step. `response_kind` = `dialogue | tool | component | rag` (auto-reconciles to wiring). Remember every non-end state needs **>=2 outgoing transitions**.

### `update_state`
- **Purpose:** Edit an existing state.
- **Args:** `agent_id`, `state_id`, `name?`, `instructions_md?`, `response_kind?`, `end_state_type?`
- **Scope:** `states:write`
- **When:** Refine a state's instructions or change its kind.

### `delete_state`
- **Purpose:** Delete a state (**non-system states only**).
- **Args:** `agent_id`, `state_id`
- **Scope:** `states:write`
- **When:** Prune a step. Re-check transitions afterward so nothing dangles.

### `set_start_state`
- **Purpose:** Mark a state as the workflow's start.
- **Args:** `agent_id`, `state_id`
- **Scope:** `states:write`
- **When:** Set/change the entry point.

### `set_end_state`
- **Purpose:** Mark a state as an end (terminal) state.
- **Args:** `agent_id`, `state_id`
- **Scope:** `states:write`
- **When:** Designate a completion state. End states have no outgoing transitions.

### `wire_state_tool`
- **Purpose:** Attach a **single** tool to a state.
- **Args:** `agent_id`, `state_id`, `tool_id?` **|** `tool_name?`, `attach=true`
- **Scope:** `states:write`
- **When:** Give a state the ability to call one of your HTTP APIs. Setting a tool reconciles the state's `response_kind` to `tool`. One tool per state — this replaces any existing one.

### `wire_state_component`
- **Purpose:** Attach a **single** component to a state (`null` clears it).
- **Args:** `agent_id`, `state_id`, `component_id?`
- **Scope:** `states:write`
- **When:** Render a rich UI (form/card/chart) in a state. Reconciles `response_kind` to `component`. Pass no/`null` `component_id` to clear.

### `wire_state_knowledge_base`
- **Purpose:** Attach a **single** knowledge base to a state.
- **Args:** `agent_id`, `state_id`, `kb_id?`, `mode?`, `config?`
- **Scope:** `states:write`
- **When:** Let a state answer from a KB (RAG). Reconciles `response_kind` to `rag`.

### `add_transition`
- **Purpose:** Add an outgoing transition between two states.
- **Args:** `agent_id`, `from_state_id`, `to_state_id`, `guard_expr`, `priority?`
- **Scope:** `states:write`
- **When:** Wire routing. `guard_expr` MUST have a non-empty `condition` **and** `description` (the LLM's routing hint); empty guards are rejected. Shape: `{condition, description, language_patterns?[], context_requirements?[]}`. Give every non-end state a happy path **and** a back/error/retry path.

### `update_transition`
- **Purpose:** Edit a transition's guard or priority.
- **Args:** `agent_id`, `transition_id`, `guard_expr?`, `priority?`
- **Scope:** `states:write`
- **When:** Adjust routing logic or ordering.

### `delete_transition`
- **Purpose:** Remove a transition.
- **Args:** `agent_id`, `transition_id`
- **Scope:** `states:write`
- **When:** Prune a routing edge.

---

## Tools

Your HTTP APIs, registered so agent states can call them. A tool's `auth_token` is **write-only**
(never returned, encrypted at rest) — see [security](security.md).

### `list_tools`
- **Purpose:** List registered tools.
- **Args:** none.
- **Scope:** `tools:read`
- **When:** Before wiring — find a tool's id/name, or check what already exists.

### `create_tool`
- **Purpose:** Register an HTTP API as a callable tool.
- **Args:** `name`, `description?`, `base_url?`, `endpoint_path?`, `http_method?`, `input_schema?`, `output_schema?`, `auth_token?`, `timeout_seconds?`, `config?`
- **Scope:** `tools:write`
- **When:** Before `create_agent_from_text` / `wire_state_tool`, register each API the workflow needs. Provide `input_schema`/`output_schema` so the LLM knows how to call it. Never echo the `auth_token` back.

### `update_tool`
- **Purpose:** Edit a registered tool.
- **Args:** `tool_id`, plus any `create_tool` fields to change.
- **Scope:** `tools:write`
- **When:** Change an endpoint, schema, timeout, or rotate the (write-only) `auth_token`.

### `delete_tool`
- **Purpose:** Delete a tool.
- **Args:** `tool_id`
- **Scope:** `tools:write`
- **When:** Remove an unused tool. Unwire it from any state first.

---

## Components

Rich UI elements (forms, cards, charts) a state can render instead of plain text.

### `list_component_types`
- **Purpose:** List the available component **types** (the built-in kinds you can instantiate).
- **Args:** none.
- **Scope:** `components:read`
- **When:** Discover which `component_type` values `create_component` accepts.

### `list_components`
- **Purpose:** List component **instances** in the org.
- **Args:** none.
- **Scope:** `components:read`
- **When:** Find an existing component's id to reuse or wire.

### `create_component`
- **Purpose:** Create a component instance.
- **Args:** `component_type`, `name`, `display_name`, `description?`, `default_props?`
- **Scope:** `components:write`
- **When:** Before `wire_state_component` / `create_agent_from_text`, define the rich UI a state renders. Use `default_props` to prefill/configure it.

---

## Knowledge

Knowledge bases for RAG-answering states.

### `list_knowledge_bases`
- **Purpose:** List knowledge bases.
- **Args:** none.
- **Scope:** `knowledge:read`
- **When:** Find a KB id to wire, or check what exists.

### `create_knowledge_base`
- **Purpose:** Create a knowledge base.
- **Args:** `name`, `display_name?`, plus KB config fields.
- **Scope:** `knowledge:write`
- **When:** Set up a KB for a RAG state. **Honest limit:** document **ingestion via the API is not available** — create the KB here, then upload documents in the dashboard.

---

## Embed (UI Agent install)

### `get_embed_snippet`
- **Purpose:** Return the `embed.js` install snippet for a UI Agent.
- **Args:** `agent_id`, `api_endpoint?`, `frontend_url?`, `container?`
- **Scope:** `agents:read`
- **When:** After the agent tests clean, to give the user their install code. The snippet carries a `YOUR_EMBED_KEY` **placeholder** — the publishable embed key is minted in the dashboard, never by the skill. See [client-controls](client-controls.md) for the `data-*` attributes and runtime JS API.

---

## App Agents (nav)

Browser-copilot configs that ride an existing site. No workflow of their own — the "program" is
the site's route graph plus per-page instructions **learned by recording**. See
[app-agent-build](app-agent-build.md).

### `create_nav_config`
- **Purpose:** Create an App Agent (nav) config; auto-seeds pages from each domain's manifest/sitemap.
- **Args:** `name`, `allowed_domains[str]?`, `global_sop?`
- **Scope:** `nav:write`
- **When:** First step of an App Agent. `global_sop` = global standard-operating-procedure / instructions that apply everywhere.

### `list_nav_configs`
- **Purpose:** List App Agent configs.
- **Args:** none.
- **Scope:** `nav:read`
- **When:** Find a `config_id`.

### `list_nav_routes`
- **Purpose:** List the routes (per-page entries) in a config.
- **Args:** `config_id`
- **Scope:** `nav:read`
- **When:** After the user records a Configure walkthrough — **routes exist only after recording**. Use this to find each `route_id` before patching.

### `patch_nav_route`
- **Purpose:** Edit a route's instructions, actions, and proactive-help (interrupt) behavior.
- **Args:** `route_id`, `title?`, `description?`, `instruction?`, `available_actions?`, `states?`, `page_type?`, `mode?`, `is_direct_navigable?`, `route_acknowledge?`, `interrupt_enabled?`, `interrupt_instructions?`, `interrupt_idle_seconds?`, `unlock[]?`
- **Scope:** `nav:write`
- **When:** The core App-Agent refinement step — author per-page `instruction` + interrupt rules. **Edited fields LOCK against re-recording** (a later recording won't overwrite them); pass `unlock[]` to release specific fields back to re-recording.

### `get_configure_snippet`
- **Purpose:** Return the Configure-mode **recording** snippet.
- **Args:** `api_base?`
- **Scope:** `nav:read`
- **When:** Hand to the user so **they** record a walkthrough of their site (a human, in-browser act — no server API records it). After they record, use `list_nav_routes` + `patch_nav_route`.

### `get_test_link`
- **Purpose:** Return a link to test an agent.
- **Args:** `agent_name?`, `frontend_url?`
- **Scope:** `agents:read`
- **When:** Give the user a URL to try the agent before embedding.

---

## Connect external MCP

Let an agent use tools from **another** MCP server. Each attached MCP tool becomes a local tool
(`adapter=mcp`) usable exactly like a native tool.

### `connect_mcp`
- **Purpose:** Register a connection to an external MCP server (probes its `tools/list`).
- **Args:** `name`, `url`, `auth_type=none|bearer|oauth`, `token?`
- **Scope:** `mcp:write`
- **When:** First step to bring in a third-party MCP's tools. Provide `token` for `bearer`; never echo it back.

### `list_mcp_connections`
- **Purpose:** List external MCP connections.
- **Args:** none.
- **Scope:** `mcp:read`
- **When:** Find a `connection_id`.

### `introspect_mcp_tools`
- **Purpose:** List the tools exposed by a connected external MCP.
- **Args:** `connection_id`
- **Scope:** `mcp:read`
- **When:** After `connect_mcp`, to see which `mcp_tool_name`s you can attach.

### `attach_mcp_tool`
- **Purpose:** Attach one external MCP tool as a **local** tool (`adapter=mcp`) usable by agents.
- **Args:** `connection_id`, `mcp_tool_name`, `local_name?`, `description?`, `input_schema?`
- **Scope:** `mcp:write`
- **When:** After introspecting, expose a specific external tool so agents/states can call it. Then wire it with `wire_state_tool` or reference it by name in `create_agent_from_text`.

### `delete_mcp_connection`
- **Purpose:** Remove an external MCP connection.
- **Args:** `connection_id`
- **Scope:** `mcp:write`
- **When:** Tear down a connection the user no longer needs.

---

## Scope bundles (quick reference)

The dashboard **builder scope bundle** covers the standard UI-Agent build:
`agents:read, agents:write, states:read, states:write, tools:read, tools:write, knowledge:read,
knowledge:write, components:read, components:write, appearance:read, appearance:write, embed`.

Add-ons:
- **App Agents:** `nav:read`, `nav:write`.
- **Connect external MCPs:** `mcp:read`, `mcp:write`.

If a call is refused for a missing scope, the user's key lacks that scope — it must be re-minted
in the dashboard (the skill can never mint or reveal keys). See [security](security.md).
