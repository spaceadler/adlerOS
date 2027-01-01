"""Talking to a model over the address you gave: the two formats there are,
streamed. "openai" is POST {address}/chat/completions, which Ollama, LM Studio,
llama.cpp and most companies speak; "anthropic" is POST {address}/v1/messages.

    developers.openai.com/api/reference/resources/chat
    platform.claude.com/docs/en/build-with-claude/streaming

A conversation comes in as adlerOS keeps it (ai_chat.py) and is written in
either format here, so a chat can go on with another connection:

    {"role": "user", "text"}
    {"role": "assistant", "text", "calls": [{"id", "name", "args"}], "raw"}
    {"role": "tool", "call", "text", "error"}"""
import http.client
import ipaddress
import json
import re
import secrets
import socket
import ssl
import threading
import time
import urllib.parse
from contextlib import contextmanager

FORMATS = ("openai", "anthropic")
# Who plain http may go to: this machine, your network and your tailnet.
NEAR = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "::1/128", "fc00::/7")]
LOCAL_NAME = re.compile(r"[a-z0-9_-]+|([a-z0-9_-]+\.)+(local|lan|home|internal|localhost|home\.arpa|ts\.net)", re.I)
CONNECT = 10  # seconds to reach it
LONGEST, LINE, ANSWER = 16000, 4 * 1024 * 1024, 200_000  # tokens of one answer (Anthropic wants a number), bytes of a line, letters of an answer
CALL_ID = re.compile(r"[a-zA-Z0-9_-]{1,64}")
VERSION = "2026-10-21"


class Trouble(Exception):
    """What went wrong with the connection, in words for the person."""


class Stopped(Exception):
    """It was stopped from here: the page closed, or the time was up."""


class Stop:
    """Ends a request from another thread, also while it waits for a word."""

    def __init__(self):
        self.why, self.sock, self.lock = None, None, threading.Lock()

    def holds(self, sock):
        with self.lock:
            self.sock = sock
            if self.why:
                raise Stopped(self.why)

    def pull(self, why):
        with self.lock:
            self.why = self.why or why
            if self.sock:
                try:
                    self.sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass  # over already

    def check(self):
        if self.why:
            raise Stopped(self.why)


# ------------------------------------------------------------ the address

def near(address):
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return any(ip in network for network in NEAR if network.version == ip.version)


def good_address(text, kind):
    """The address as it's kept, without what this adds to it itself."""
    text = str(text or "").strip().rstrip("/")
    for end in ("/chat/completions",) if kind == "openai" else ("/v1/messages", "/v1"):
        text = text.removesuffix(end)
    try:
        url = urllib.parse.urlsplit(text)
        host, _ = url.hostname, url.port
    except ValueError:
        host = None
    if not host or url.scheme not in ("http", "https") or len(text) > 500 or not text.isascii() or not text.isprintable() or " " in text:
        raise ValueError("The address starts with http:// or https://, like http://192.168.1.20:11434/v1.")
    if url.username is not None or url.query or url.fragment or "?" in text or "#" in text:
        raise ValueError("Only the address, without a name, a password or anything after a ? or #. The key has its own field.")
    if url.scheme == "http":
        try:
            ipaddress.ip_address(host)
            fine = near(host)
        except ValueError:
            fine = bool(LOCAL_NAME.fullmatch(host)) and not host.isdigit()
        if not fine:
            raise ValueError("Over the internet it has to be https://, or your key and your words could be read on the way. http:// is for your own network and Tailscale.")
    return text


def origin(address):
    url = urllib.parse.urlsplit(address)
    return url.scheme, url.hostname, url.port or (443 if url.scheme == "https" else 80)


def reach(connection):
    """A socket to it. With plain http the name is looked up here, and the
    address that was checked is the one that's asked."""
    scheme, host, port = origin(connection["address"])
    if scheme == "https":
        link = http.client.HTTPSConnection(host, port, timeout=CONNECT, context=ssl.create_default_context())
        link.connect()
    else:
        found = list(dict.fromkeys(a[4][0] for a in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)))
        if not found or not all(near(a) for a in found):
            raise Trouble(f"{host} isn't on your own network, so it needs https://.")
        for i, address in enumerate(found):
            link = http.client.HTTPConnection(address, port, timeout=CONNECT)
            try:
                link.connect()
                break
            except OSError:
                if i == len(found) - 1:
                    raise
    return link


@contextmanager
def asked(connection, method, path, body, stop, seconds):
    """with asked(…) as said: its answer, still to be read. No redirect is followed, so the key goes
    nowhere but to the address you gave."""
    url = urllib.parse.urlsplit(connection["address"])
    headers = {"Host": url.netloc, "Accept": "text/event-stream, application/json", "Accept-Encoding": "identity", "User-Agent": "adlerOS"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    if connection["format"] == "anthropic":
        headers["anthropic-version"] = VERSION
    if connection.get("key"):
        headers |= {"x-api-key": connection["key"]} if connection["format"] == "anthropic" else {"Authorization": f"Bearer {connection['key']}"}
    stop.check()
    link = None
    try:
        try:
            link = reach(connection)
        except UnicodeError:
            raise Trouble("There's nothing by that name. Check the address.") from None
        link.sock.settimeout(seconds)
        stop.holds(link.sock)
        link.request(method, url.path + path, None if body is None else json.dumps(body).encode(), headers)
        said = link.getresponse()
        if said.status != 200:
            raise Trouble(words_for(connection, said.status, said.read(64 * 1024)))
        with said:
            yield said
    except (OSError, http.client.HTTPException) as e:
        raise lost(e, stop) from None
    except (Trouble, ValueError):
        # Stopped from here, it looks like an answer that ends too early.
        stop.check()
        raise
    finally:
        if link:
            link.close()


def lost(e, stop):
    if stop.why:
        return Stopped(stop.why)
    if isinstance(e, ssl.SSLCertVerificationError):
        return Trouble("Its certificate isn't valid, so nothing was sent.")
    if isinstance(e, ssl.SSLError):
        return Trouble("No safe connection could be made. Is it http:// instead of https://?")
    if isinstance(e, socket.gaierror):
        return Trouble("There's nothing by that name. Check the address.")
    if isinstance(e, TimeoutError):
        return Trouble("It took too long to answer.")
    if isinstance(e, ConnectionRefusedError):
        return Trouble("Nothing answers at that address. Is the server running there, and may other machines reach it?")
    return Trouble("The connection broke off.")


def its_words(connection, raw):
    """What the server itself says is wrong, without your key in it."""
    try:
        said = json.loads(raw)
        said = said.get("error", said) if isinstance(said, dict) else said
        said = (said.get("message") or said.get("type") or "") if isinstance(said, dict) else said
    except (ValueError, UnicodeDecodeError):
        return ""
    said = " ".join(str(said or "").split())
    if connection.get("key"):
        said = said.replace(connection["key"], "(your key)")
    return said[:300]


def words_for(connection, status, raw=b""):
    said = its_words(connection, raw)
    if 300 <= status < 400:
        return "That address sends on to another one, and your key isn't sent along. Give the address it ends up at."
    if status in (401, 403):
        what = "It refused the key." if connection.get("key") else "It wants a key."
    elif status == 402:
        what = "The account there has no credit left."
    elif status == 404:
        what = (f"It doesn't know the model {connection['model']}, or the address is wrong." if connection["model"] else "There's nothing at that address.") + (" For Ollama and most others the address ends in /v1." if connection["format"] == "openai" and not connection["address"].endswith("/v1") else "")
    elif status == 413:
        what = "The chat is too long for it. Begin a new one."
    elif status == 429:
        what = "It's had too many requests, or the account's limit is reached."
    elif status >= 500:
        what = "The server there has trouble."
    else:
        what = f"It didn't accept the request ({status})."
    return f"{what} It says: {said}" if said else what


# ------------------------------------------------------- the conversation

def call_id(given, used):
    """A call's id as both formats take it, once per answer."""
    given = given if isinstance(given, str) and CALL_ID.fullmatch(given) and given not in used else f"call_{secrets.token_hex(8)}"
    used.add(given)
    return given


def joined(messages):
    """Two messages of yours in a row are sent as one: many models want turns."""
    out = []
    for m in messages:
        if m["role"] == "user" and out and out[-1]["role"] == "user":
            out[-1] = {**m, "text": f"{out[-1]['text']}\n\n{m['text']}"}
        elif m["role"] != "assistant" or m["text"].strip() or m.get("calls"):
            out.append(m)
    return out


def openai_body(connection, system, tools, messages):
    out = [{"role": "system", "content": system}] if system else []
    for m in joined(messages):
        if m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": m["call"], "content": m["text"]})
        elif m["role"] == "assistant" and m.get("calls"):
            out.append({"role": "assistant", "content": m["text"], "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["args"] or {}, ensure_ascii=False)}} for c in m["calls"]]})
        else:
            out.append({"role": m["role"], "content": m["text"]})
    return {"model": connection["model"], "stream": True, "messages": out,
            **({"tools": [{"type": "function", "function": {"name": t["name"], "description": t["about"], "parameters": t["takes"]}} for t in tools]} if tools else {})}


def anthropic_body(connection, system, tools, messages):
    """raw: an answer's own blocks, which have to come back as they were while
    its thinking is in them."""
    out = []

    def add(role, blocks):
        if out and out[-1]["role"] == role:
            out[-1]["content"] += blocks
        else:
            out.append({"role": role, "content": blocks})

    for m in joined(messages):
        if m["role"] == "tool":
            add("user", [{"type": "tool_result", "tool_use_id": m["call"], "content": m["text"], **({"is_error": True} if m.get("error") else {})}])
        elif m["role"] == "user":
            add("user", [{"type": "text", "text": m["text"]}])
        else:
            add("assistant", list(m.get("raw") or [*([{"type": "text", "text": m["text"]}] if m["text"].strip() else []),
                                                   *({"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["args"] or {}} for c in m.get("calls") or [])]))
    return {"model": connection["model"], "max_tokens": LONGEST, "stream": True, "messages": out, **({"system": system} if system else {}),
            **({"tools": [{"name": t["name"], "description": t["about"], "input_schema": t["takes"]} for t in tools]} if tools else {})}


def events(said):
    """A stream's events, each one's JSON."""
    data = []
    while line := said.readline(LINE + 1):
        if len(line) > LINE:
            raise Trouble("It answered with something else than expected.")
        line = line.decode("utf-8", "replace").rstrip("\r\n")
        if line.startswith("data:"):
            data.append(line[5:].removeprefix(" "))
        elif not line and any(data):
            yield "\n".join(data)
            data = []
    if any(data):
        yield "\n".join(data)


def arguments(text):
    """(the arguments, or None and what was wrong with them)."""
    if isinstance(text, dict):
        return text, ""
    try:
        got = json.loads(text) if str(text or "").strip() else {}
    except (ValueError, RecursionError) as e:
        return None, f"that isn't valid JSON ({e})"[:200]
    return (got, "") if isinstance(got, dict) else (None, "they have to be one JSON object")


def call(given, name, text, used):
    args, bad = arguments(text)
    return {"id": call_id(given, used), "name": str(name or "")[:100], "args": args, **({"bad": bad} if bad else {})}


def openai_says(said, connection):
    text, size, calls, why, whole = [], 0, [], None, False
    plain = "json" in said.headers.get("Content-Type", "") and "ndjson" not in said.headers.get("Content-Type", "")
    for data in [said.read(LINE)] if plain else events(said):  # a server that can't stream answers all at once
        if data == "[DONE]":
            whole = True
            break
        got = json.loads(data)
        if got.get("error"):
            raise Trouble(words_for(connection, 500, json.dumps(got).encode()))
        for choice in (got.get("choices") or [])[:1]:
            said_now = choice.get("delta") or choice.get("message") or {}
            why = choice.get("finish_reason") or why
            if thought := said_now.get("reasoning_content") or said_now.get("reasoning"):
                yield "thinking", thought if isinstance(thought, str) else ""
            for part in (said_now.get("content"), said_now.get("refusal")):
                if isinstance(part, str) and part:
                    size += len(part)
                    text.append(part)
                    yield "text", part
            for c in said_now.get("tool_calls") or []:
                f, at = c.get("function") or {}, c.get("index")
                # Some count them all as 0, and some don't count.
                this = next((k for k in reversed(calls) if k["at"] == at), None) if at is not None else calls[-1] if calls and not f.get("name") else None
                if not this or c.get("id") and this["id"] and c["id"] != this["id"] and f.get("name"):
                    this = {"at": at, "id": None, "name": "", "args": ""}
                    calls.append(this)
                this["id"], this["name"] = this["id"] or c.get("id"), this["name"] or f.get("name") or ""
                more = f.get("arguments")
                if isinstance(more, dict):
                    this["args"] = more
                elif isinstance(more, str) and isinstance(this["args"], str):
                    this["args"] += more
                    size += len(more)
        if size > ANSWER:
            why = "length"
            break
    if not why and not whole:
        raise Trouble("It stopped in the middle of its answer.")
    used = set()
    yield "done", {"text": "".join(text), "calls": [call(c["id"], c["name"], c["args"], used) for c in calls],
                   "why": {"length": "length", "content_filter": "declined"}.get(why, "done"), "raw": None}


def anthropic_says(said, connection):
    blocks, parts, why, size = {}, {}, None, 0
    for data in events(said):
        got = json.loads(data)
        kind, at = got.get("type"), got.get("index")
        if kind == "error":
            raise Trouble(words_for(connection, 500, json.dumps(got).encode()))
        if kind == "content_block_start":
            blocks[at], parts[at] = dict(got["content_block"]), []
            if blocks[at].get("type") == "text" and blocks[at].get("text"):
                yield "text", blocks[at]["text"]
        elif kind == "content_block_delta" and at in blocks:
            delta, block = got["delta"], blocks[at]
            if delta["type"] == "text_delta":
                block["text"] = block.get("text", "") + delta["text"]
                size += len(delta["text"])
                yield "text", delta["text"]
            elif delta["type"] == "thinking_delta":
                block["thinking"] = block.get("thinking", "") + delta["thinking"]
                yield "thinking", delta["thinking"]
            elif delta["type"] == "signature_delta":
                block["signature"] = delta["signature"]
            elif delta["type"] == "input_json_delta":
                parts[at].append(delta["partial_json"])
                size += len(delta["partial_json"])
        elif kind == "message_delta":
            why = got["delta"].get("stop_reason") or why
        elif kind == "message_stop":
            break
        if size > ANSWER:
            why = "max_tokens"
            break
    if not why:
        raise Trouble("It stopped in the middle of its answer.")
    used, calls, raw = set(), [], []
    for at in sorted(blocks):
        block = blocks[at]
        if block.get("type") == "tool_use":
            calls.append(call(block.get("id"), block.get("name"), "".join(parts[at]) or block.get("input"), used))
            block |= {"id": calls[-1]["id"], "input": calls[-1]["args"] or {}}
        if block.get("type") != "text" or block.get("text", "").strip():
            raw.append(block)
    yield "done", {"text": "".join(b.get("text", "") for b in blocks.values() if b.get("type") == "text"), "calls": calls, "raw": raw,
                   "why": {"max_tokens": "length", "model_context_window_exceeded": "length", "refusal": "declined"}.get(why, "done")}


def talk(connection, system, tools, messages, stop, seconds):
    """("text", …) and ("thinking", …) as they come, then ("done", the whole
    answer: text, calls, raw, and why it ended: done, length or declined)."""
    if connection["format"] == "anthropic":
        path, body, says = "/v1/messages", anthropic_body, anthropic_says
    else:
        path, body, says = "/chat/completions", openai_body, openai_says
    try:
        with asked(connection, "POST", path, body(connection, system, tools, messages), stop, seconds) as said:
            for event in says(said, connection):
                stop.check()
                yield event
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise Trouble("It answered with something else than expected. Is it the right format?") from e


def models(connection):
    """The models it has, by name."""
    path = "/v1/models?limit=1000" if connection["format"] == "anthropic" else "/models"
    try:
        with asked(connection, "GET", path, None, Stop(), 20) as said:
            got = json.loads(said.read(LINE))
        return sorted({str(m["id"])[:200] for m in got["data"] or []})[:1000]
    except (ValueError, KeyError, TypeError):
        raise Trouble("It doesn't say which models it has. Write the name yourself.") from None


TRY = [{"name": "ready", "about": "Says you're ready.", "takes": {"type": "object", "properties": {}}}]


def tried(connection, seconds=120):
    """A tiny request, over at its first word. It offers a tool, since a model
    that can't use any is no help here. The seconds it took."""
    began = time.monotonic()
    answer = talk(connection, "", TRY, [{"role": "user", "text": "Say ok."}], Stop(), seconds)
    next(answer)
    answer.close()
    return round(time.monotonic() - began, 1)
