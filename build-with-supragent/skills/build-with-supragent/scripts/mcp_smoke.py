#!/usr/bin/env python3
"""
SuprAgent MCP connectivity smoke test (stdlib only).

Confirms your credential + base URL reach the SuprAgent MCP and lists the tools
your key/token is allowed to see. Does NOT create or change anything.

Usage:
    export SUPRAGENT_MCP_URL="https://api.supragent.ai/api/v1/mcp"   # or your instance
    export SUPRAGENT_API_KEY="sk_live_..."                            # a standard builder key
    #   (or) export SUPRAGENT_OAUTH_TOKEN="mcp_at_..."                # a hosted-OAuth access token
    python3 mcp_smoke.py

Never prints your credential. Exit code 0 on success.
"""

import json
import os
import sys
import urllib.request
import urllib.error


def _redact(key: str) -> str:
    if not key or len(key) < 10:
        return "****"
    return f"{key[:7]}…{key[-4:]}"


def _rpc(url: str, headers: dict, method: str, params=None, req_id=1):
    body = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode() or "{}")


def main() -> int:
    url = os.environ.get("SUPRAGENT_MCP_URL", "https://api.supragent.ai/api/v1/mcp")
    api_key = os.environ.get("SUPRAGENT_API_KEY", "").strip()
    oauth = os.environ.get("SUPRAGENT_OAUTH_TOKEN", "").strip()

    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if oauth:
        headers["Authorization"] = f"Bearer {oauth}"
        cred_desc = f"OAuth token {_redact(oauth)}"
    elif api_key:
        headers["Authorization"] = f"Bearer {api_key}"  # sk_ keys work as Bearer or X-API-Key
        cred_desc = f"API key {_redact(api_key)}"
    else:
        print("ERROR: set SUPRAGENT_API_KEY or SUPRAGENT_OAUTH_TOKEN in the environment.", file=sys.stderr)
        return 2

    print(f"→ MCP: {url}")
    print(f"→ Credential: {cred_desc}")

    try:
        init = _rpc(url, headers, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}}, 1)
        info = (init.get("result") or {}).get("serverInfo") or {}
        print(f"✓ initialize OK — server: {info.get('name', '?')} v{info.get('version', '?')}")

        listed = _rpc(url, headers, "tools/list", {}, 2)
        tools = (listed.get("result") or {}).get("tools") or []
        print(f"✓ tools/list OK — {len(tools)} tools available to this credential:")
        for t in tools:
            print(f"    • {t.get('name')}")
        return 0
    except urllib.error.HTTPError as e:
        if e.code == 401:
            print("✗ 401 Unauthorized — the credential was rejected. Check the key/token and its scopes.", file=sys.stderr)
        else:
            print(f"✗ HTTP {e.code}: {e.reason}", file=sys.stderr)
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"✗ Connection failed: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
