"""Read complete agenda sections in saved CSSWG scribe minutes, without fetching URLs."""
from hashlib import sha256
from html.parser import HTMLParser
import re

FORMAT = "csswg-scribe-html-v1"
HEADING = {"h2", "h3", "h4"}
NON_AGENDA = {"end", "summary of resolutions", "topics", "meeting minutes"}


class Minutes(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.title_open = False
        self.main_count = 0
        self.in_main = False
        self.depth = 0
        self.rows = []
        self.row = None
        self.heading_open = False
        self.skip = None
        self.is_scribe = False
        self.has_css_irc = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "title":
            self.title_open = True
        href = values.get("href") or ""
        if tag == "link" and href == "https://www.w3.org/StyleSheets/scribe2/public.css":
            self.is_scribe = True
        if tag == "a" and re.fullmatch(r"https://www\.w3\.org/[0-9]{4}/[0-9]{2}/[0-9]{2}-css-irc", href):
            self.has_css_irc = True
        if tag in {"script", "style"}:
            self.skip = tag
        if self.skip:
            return
        if tag == "main" and values.get("id") == "meeting":
            self.main_count += 1
            self.in_main = True
        if not self.in_main:
            return
        if tag == "section":
            if self.depth == 0:
                self.row = {"anchor":None,"heading":[],"content":[]}
            self.depth += 1
        if self.row is not None and self.depth == 1 and tag in HEADING and not self.row["heading"]:
            self.heading_open = True
            self.row["anchor"] = values.get("id")

    def handle_endtag(self, tag):
        if tag == "title":
            self.title_open = False
        if tag == self.skip:
            self.skip = None
            return
        if self.skip or not self.in_main:
            return
        if tag in HEADING:
            self.heading_open = False
        if tag == "section" and self.depth:
            self.depth -= 1
            if not self.depth and self.row:
                self.rows.append(self.row)
                self.row = None
        if tag == "main":
            self.in_main = False

    def handle_data(self, data):
        if self.skip:
            return
        content = data.strip()
        if not content:
            return
        if self.title_open:
            self.title.append(content)
        if self.row is not None:
            self.row["content"].append(content)
            if self.heading_open:
                self.row["heading"].append(content)


def parse(text):
    parser = Minutes()
    parser.feed(text)
    parser.close()
    title = " ".join(parser.title)
    css_title = re.search(r"\bCascading Style Sheets \(CSS\) Working Group\b", title, re.I)
    css_scribe = parser.is_scribe and parser.has_css_irc
    if (not (css_title or css_scribe) or parser.main_count != 1 or parser.in_main or parser.depth):
        raise ValueError("需要完整的 W3C CSS 工作组纪要 HTML（含已闭合的会议正文）")
    rows = []
    anchors = set()
    for row in parser.rows:
        heading = " ".join(" ".join(row["heading"]).split())
        if not heading or heading.lower() in NON_AGENDA:
            continue
        anchor = row["anchor"]
        if not anchor or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,80}", anchor) or anchor in anchors:
            raise ValueError("W3C 议程标题缺少唯一的段落编号")
        anchors.add(anchor)
        raw = " ".join(" ".join(row["content"]).split())
        if not raw.startswith(heading):
            raise ValueError("W3C 议程标题与段落起点不符")
        rows.append({"raw":raw,"start":None,"end":None,
                     "agenda":{"format":FORMAT,"anchor":anchor,"title":heading,
                               "position":len(rows),"complete":True,
                               "source_sha256":sha256(raw.encode()).hexdigest()}})
    if not rows:
        raise ValueError("W3C 纪要没有完整议程")
    return rows


def imported_agenda(ledger, index):
    """The text path and transient draft cannot supply a trusted section end."""
    if ledger.get("origin", {}).get("engine") != FORMAT:
        return None
    rows = ledger["segments"]
    seen = set()
    for pos, row in enumerate(rows):
        m = row.get("agenda") or {}
        anchor = m.get("anchor")
        if (m.get("format") != FORMAT or m.get("position") != pos or m.get("complete") is not True
                or not isinstance(anchor,str) or anchor in seen or not m.get("title")
                or not row["raw"].startswith(m["title"])
                or m.get("source_sha256") != sha256(row["raw"].encode()).hexdigest()):
            return None
        seen.add(anchor)
    return rows[index]["agenda"]
