#!/usr/bin/env python3
"""For an AI app that can only start a program on your own computer (stdio),
not connect to an address: this passes each message on to your adlerOS and
prints the answer. Python 3.9 or newer, nothing to install.

    ADLEROS_MCP_URL=http://<your adlerOS>:8686/mcp ADLEROS_MCP_KEY=adl_… python3 adleros-mcp.py
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.request

URL, KEY = os.environ.get("ADLEROS_MCP_URL", ""), os.environ.get("ADLEROS_MCP_KEY", "")


class Stay(urllib.request.HTTPRedirectHandler):
    """The key goes to the address you gave, nowhere it points on to."""
    def redirect_request(self, *_):
        return None


OPEN = urllib.request.build_opener(Stay).open
handshake = {}  # the version agreed on, for a client that begins with one


def headers(message):
    params = message.get("params") or {}
    version = (params.get("_meta") or {}).get("io.modelcontextprotocol/protocolVersion") or handshake.get("version")
    said = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Mcp-Method": str(message.get("method", ""))}
    if version and message.get("method") != "initialize":
        said["MCP-Protocol-Version"] = version
    name = params.get("uri") if message.get("method") == "resources/read" else params.get("name")
    if isinstance(name, str):
        plain = name.isascii() and name.isprintable() and name == name.strip() and not name.startswith("=?base64?")
        said["Mcp-Name"] = name if plain else f"=?base64?{base64.b64encode(name.encode()).decode()}?="
    return said


def passed_on(line):
    """The answer to one message, or None for one that wants none."""
    message = json.loads(line)
    try:
        with OPEN(urllib.request.Request(URL, data=line.encode(), headers=headers(message), method="POST"), timeout=120) as r:
            answer = r.read()
    except urllib.error.HTTPError as e:
        answer = e.read()
        if b'"jsonrpc"' not in answer:
            why = {401: "adlerOS doesn't know that key", 403: "that key has no access to this", 404: "there's no such app"}.get(e.code, f"adlerOS said {e.code}")
            answer = json.dumps({"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": why}}).encode()
    except OSError as e:
        answer = json.dumps({"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32603, "message": f"adlerOS doesn't answer at {URL} ({e})"}}).encode()
    if message.get("method") == "initialize":
        handshake["version"] = (json.loads(answer).get("result") or {}).get("protocolVersion")
    return answer.decode().strip() if "id" in message else None


if __name__ == "__main__":
    if not URL or not KEY:
        sys.exit("Set ADLEROS_MCP_URL and ADLEROS_MCP_KEY.")
    for line in sys.stdin:
        if line.strip():
            answer = passed_on(line)
            if answer:
                print(answer, flush=True)
