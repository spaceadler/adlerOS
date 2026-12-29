"""One message taken apart: its text, its files, and its HTML made safe.

HTML mail comes from anyone, so it's shown behind three fences. It's
rewritten here (no scripts, frames, forms or remote pictures); it's sent with
a policy that lets nothing run or load (routes/mail.py); and the page shows
it in a sandboxed frame. The rewriting is the least of the three: it's
there so links behave and the reader can be told what was left out."""
import base64
import email
import html
import re
from html.parser import HTMLParser

from features.mail import decoded, header_facts, people, to_text

INLINE_BYTES = 12 * 1024 * 1024  # pictures inside a message shown in it, all together
PICTURES = ("image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp")
# Left out with everything in them.
GONE = {"script", "object", "applet", "iframe", "frameset", "svg", "math", "title", "template", "select", "audio", "video", "noembed", "noframes"}
# Only the tag: what's in it stays.
UNWRAPPED = {"meta", "link", "base", "form", "input", "button", "textarea", "embed", "frame", "source", "track", "param", "noscript", "plaintext",
             "xmp", "portal", "dialog", "label", "option", "bgsound"}
# Versions of a message's own text: never listed as files.
TEXTS = {"text/plain", "text/html", "text/enriched", "text/richtext", "text/x-amp-html", "text/watch-html"}
VOID = {"area", "br", "col", "hr", "img", "wbr"}
DROPPED = {"target", "ping", "srcset", "rel", "download", "action", "formaction", "autofocus", "contenteditable", "http-equiv", "is", "slot", "popover"}
REMOTE = re.compile(r"\s*(https?:)?//", re.I)
REMOTE_CSS = re.compile(r"(url\(|@import)\s*['\"]?\s*(https?:)?//", re.I)


class Clean(HTMLParser):
    """A message's HTML, rewritten. cids: {content id: data: address}."""

    def __init__(self, cids, pictures):
        super().__init__(convert_charrefs=True)
        self.cids, self.pictures = cids, pictures
        self.out, self.gone, self.style = [], [], False
        self.remote = False  # it wanted something from the internet

    def picture(self, address):
        """Where a picture may come from, or None."""
        address = address.strip()
        if address.lower().startswith("cid:"):
            return self.cids.get(address[4:].strip("<> "))
        if re.match(r"data:image/(png|jpe?g|gif|webp|bmp);", address, re.I):
            return address
        if REMOTE.match(address):
            self.remote = True
            return address if self.pictures else None
        return None

    def handle_starttag(self, tag, attrs):
        if self.gone:
            if tag == self.gone[-1]:
                self.gone.append(tag)
            return
        if tag in GONE:
            self.gone.append(tag)
            return
        if tag in UNWRAPPED or not re.fullmatch(r"[a-z][a-z0-9:-]*", tag):
            return
        kept = []
        for name, value in attrs:
            value = value or ""
            if name.startswith("on") or name in DROPPED or not re.fullmatch(r"[a-z][a-z0-9_-]*", name):
                continue
            if name in ("src", "background"):
                value = self.picture(value)
                if value is None:
                    continue
            elif name == "href":
                if tag not in ("a", "area") or not re.match(r"\s*(https?://|mailto:|tel:)", value, re.I):
                    continue
                kept.append(("rel", "noopener noreferrer"))
                kept.append(("title", value.strip()))  # where it really goes
            elif name == "title" and tag in ("a", "area"):
                continue
            elif name == "style" and REMOTE_CSS.search(value):
                self.remote = True
            kept.append((name, value))
        self.out.append("<" + tag + "".join(f' {n}="{html.escape(v)}"' for n, v in kept) + ">")
        self.style = tag == "style"

    def handle_startendtag(self, tag, attrs):
        if tag not in GONE:  # <svg/> has nothing in it to leave out
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.gone:
            if tag == self.gone[-1]:
                self.gone.pop()
            return
        if tag == "style":
            self.style = False
        if tag not in GONE and tag not in UNWRAPPED and tag not in VOID and re.fullmatch(r"[a-z][a-z0-9:-]*", tag):
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self.gone:
            return
        if self.style:
            if REMOTE_CSS.search(data):
                self.remote = True
            self.out.append(data.replace("</", "<\\/"))  # it's CSS: as it is, and it can't end early
        else:
            self.out.append(html.escape(data, quote=False))


class Words(HTMLParser):
    """An HTML message's words alone, for quoting."""
    LINES = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol", "blockquote", "hr", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.gone = [], ""

    def handle_starttag(self, tag, attrs):
        if not self.gone and tag in ("script", "style", "title"):
            self.gone = tag
        elif tag in self.LINES:
            self.out.append("\n- " if tag == "li" else "\n")

    def handle_endtag(self, tag):
        if tag == self.gone:
            self.gone = ""
        elif tag in ("p", "table", "ul", "ol", "blockquote"):
            self.out.append("\n")

    def handle_data(self, data):
        if not self.gone:
            self.out.append(re.sub(r"[\s\u200b-\u200f\u034f\ufeff]+", " ", data))

    def words(self):
        lines = [line.strip() for line in "".join(self.out).split("\n")]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


class Message:
    """raw: the message as the server has it."""

    def __init__(self, raw):
        self.mail = email.message_from_bytes(raw)
        self.leaves = []
        self.find_leaves(self.mail)
        self.body = self.bodies(self.mail)

    def find_leaves(self, part):
        if part.is_multipart() and part.get_content_maintype() == "multipart":
            for inside in part.get_payload():
                self.find_leaves(inside)
        else:
            self.leaves.append(part)

    @staticmethod
    def is_file(part):
        return part.get_content_disposition() == "attachment" or bool(part.get_filename())

    def bodies(self, part):
        """The parts that are the message's words, in order: of each choice
        of formats, the HTML one, else the last that's text."""
        if part.is_multipart() and part.get_content_maintype() == "multipart":
            each = [self.bodies(inside) for inside in part.get_payload()]
            if part.get_content_type() == "multipart/alternative":
                each = [found for found in each if found]
                rich = [found for found in each if any(p.get_content_type() == "text/html" for p in found)]
                plain = [found for found in each if any(p.get_content_type() == "text/plain" for p in found)]
                return (rich or plain or each or [[]])[-1]
            return [p for found in each for p in found]
        if part.get_content_type() in ("text/plain", "text/html") and not self.is_file(part):
            return [part]
        return []

    @staticmethod
    def words(part):
        return to_text(part.get_payload(decode=True) or b"", part.get_content_charset())

    @staticmethod
    def content(part):
        """A file's bytes; a message sent along as one is its own text."""
        if part.is_multipart():
            return b"".join(inside.as_bytes() for inside in part.get_payload())
        return part.get_payload(decode=True) or b""

    @property
    def is_html(self):
        return any(p.get_content_type() == "text/html" for p in self.body)

    def text(self):
        return "\n\n".join(self.words(p) for p in self.body).replace("\r\n", "\n").strip("\n")

    def quote(self):
        """Its words as plain text, to quote."""
        return self.plainly(self.mail) if self.is_html else self.text()

    def plainly(self, part):
        """A part's words: where there's a choice its plain version, else the
        HTML's."""
        if part.is_multipart() and part.get_content_maintype() == "multipart":
            if part.get_content_type() != "multipart/alternative":
                return "\n\n".join(filter(None, map(self.plainly, part.get_payload())))
            each = [self.bodies(inside) for inside in part.get_payload()]
            plain = [found for found in each if found and all(p.get_content_type() == "text/plain" for p in found)]
            said = "\n\n".join(self.words(p) for p in plain[-1]).replace("\r\n", "\n").strip() if plain else ""
            return said or "\n\n".join(filter(None, map(self.plainly, self.bodies(part))))
        if part not in self.body:
            return ""
        if part.get_content_type() == "text/plain":
            return self.words(part).replace("\r\n", "\n").strip()
        words = Words()
        words.feed(self.words(part))
        words.close()
        return words.words()

    @staticmethod
    def cid(part):
        return str(part.get("Content-ID") or "").strip().strip("<>")

    def files(self, inside=False):
        """[(number, part)]: what's attached. The pictures its HTML shows
        itself are only among them when asked for (inside)."""
        source = "".join(self.words(p) for p in self.body if p.get_content_type() == "text/html")
        found = []
        for n, part in enumerate(self.leaves):
            shown = part.get_content_type() in PICTURES and self.cid(part) and f"cid:{self.cid(part)}" in source
            if shown:
                if inside:
                    found.append((n, part))
            elif self.is_file(part) or part.get_content_type() not in TEXTS:
                found.append((n, part))
        return found

    def file_name(self, n, part):
        name = decoded(part.get_filename())
        if not name and part.get_content_type() == "message/rfc822" and part.is_multipart():
            name = (decoded(part.get_payload(0)["Subject"]) or "message") + ".eml"
        if not name and part.get_content_type() == "text/calendar":
            name = "invitation.ics"
        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', " ", name).strip(" .")
        return name[:200] or f"attachment-{n}"

    def about(self):
        """The message for the page: who, when, its files, and its text when
        that's all it is."""
        every = [{"n": n, "name": self.file_name(n, p), "type": p.get_content_type(), "size": len(self.content(p))} for n, p in self.files(inside=True)]
        listed = {n for n, _ in self.files()}
        said = {**header_facts(self.mail), "files": [f for f in every if f["n"] in listed], "keep": every,
                "html": self.is_html, "quote": self.quote(),
                "replyTo": people(self.mail.get_all("Reply-To")), "bcc": people(self.mail.get_all("Bcc")),  # a draft's, to go on with it
                "thread": {"reply": str(self.mail["In-Reply-To"] or ""), "references": str(self.mail["References"] or "")},
                "encrypted": self.mail.get_content_type() == "multipart/encrypted"}
        if self.is_html:
            said["pictures"] = self.page(False)[1]
        else:
            said["text"] = self.text()
        return said

    def page(self, pictures):
        """(the message as a page of its own, whether it wants pictures from
        the internet)."""
        cids, room = {}, INLINE_BYTES
        for part in self.leaves:
            if part.get_content_type() in PICTURES and self.cid(part):
                data = self.content(part)
                if len(data) <= room:
                    room -= len(data)
                    cids[self.cid(part)] = f"data:{part.get_content_type()};base64,{base64.b64encode(data).decode()}"
        out, remote = [], False
        for part in self.body:
            if part.get_content_type() == "text/html":
                clean = Clean(cids, pictures)
                clean.feed(self.words(part))
                clean.close()
                out += clean.out
                remote = remote or clean.remote
            else:
                out.append(f"<pre>{html.escape(self.words(part))}</pre>")
        head = ('<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><base target="_blank">'
                "<style>body{margin:16px;background:#fff;color:#1c1c1e;font:15px/1.5 -apple-system,system-ui,sans-serif;overflow-wrap:break-word}"
                "img{max-width:100%}pre{white-space:pre-wrap;font:inherit}</style></head><body>")
        return head + "".join(out) + "</body></html>", remote
