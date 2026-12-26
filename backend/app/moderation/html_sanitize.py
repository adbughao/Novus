"""Zero-dependency HTML sanitizer for rich-text social posts."""
from html import escape
from html.parser import HTMLParser
import re

ALLOWED_TAGS = {"p", "br", "b", "strong", "i", "em", "u", "ul", "ol", "li", "div"}
VOID_TAGS = {"br"}
ALIGN_RE = re.compile(r"text-align\s*:\s*(left|center|right|justify)", re.IGNORECASE)
DROP_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed", "svg", "math"}


class _SafeHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []
        self.drop_depth: int = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in DROP_CONTENT_TAGS:
            self.drop_depth += 1
            return
        if self.drop_depth or t not in ALLOWED_TAGS:
            return
        attr_str = ""
        if t in {"p", "div", "li"}:
            for k, v in attrs:
                if k.lower() == "style" and v:
                    m = ALIGN_RE.search(v)
                    if m:
                        attr_str = f' style="text-align: {m.group(1).lower()}"'
                        break
        if t in VOID_TAGS:
            self.out.append("<br>")
        else:
            self.out.append(f"<{t}{attr_str}>")
            self.stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in DROP_CONTENT_TAGS:
            if self.drop_depth:
                self.drop_depth -= 1
            return
        if self.drop_depth or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        if t in self.stack:
            while self.stack:
                top = self.stack.pop()
                self.out.append(f"</{top}>")
                if top == t:
                    break

    def handle_data(self, data: str) -> None:
        if not self.drop_depth:
            self.out.append(escape(data, quote=False))

    def get_html(self) -> str:
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        return "".join(self.out).strip()


def sanitize_post_html(raw: str) -> str:
    """Allow only safe formatting tags and text-align styles."""
    if not raw:
        return ""
    parser = _SafeHTMLParser()
    parser.feed(raw)
    parser.close()
    return parser.get_html()


def strip_html_tags(raw: str) -> str:
    """Extract plain text from HTML for profanity, link, and empty checks."""
    if not raw:
        return ""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.split())
