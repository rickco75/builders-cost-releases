"""Read each configured original report and publish only complete, dated tier tables."""
import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
MARKETS = ("southeast", "national")
TIERS = ("basic", "midRange", "luxury")


class ReportText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.hidden = True

    def handle_endtag(self, tag):
        if tag in ("style", "script"):
            self.hidden = False

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def capture(pattern, text):
    matches = list(re.finditer(pattern, text, re.IGNORECASE))
    if len(matches) != 1:
        raise ValueError("Expected exactly one match for a configured report field")
    return matches[0].groupdict()


def extract(source, previous, text):
    # Maintainers bind these selectors to the original publisher's format.
    # Ambiguous/missing rows or dates leave the last good edition intact.
    edition_date = capture(source["datePattern"], text)["asOf"]
    if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", edition_date):
        raise ValueError("Expected a report year, month or ISO date")
    date.fromisoformat((edition_date + "-01-01")[:10])
    if edition_date < previous["asOf"]:
        raise ValueError("Report predates the published edition")
    candidate = dict(previous, asOf=edition_date, source=source["name"], url=source["url"])
    for tier in TIERS:
        row = capture(source["tierPatterns"][tier], text)
        low = float(row["low"].replace(",", ""))
        high = float(row["high"].replace(",", ""))
        plus = row["plus"] or ""
        if not (0 < low <= high < 100_000) or plus not in ("", "+"):
            raise ValueError("Invalid benchmark band")
        candidate[tier] = dict(low=low, high=high, plus=bool(plus))
    if candidate != previous:
        candidate["revision"] += 1
    return candidate


def fetch_text(source):
    url = source["url"]
    if urlsplit(url).scheme != "https":
        raise ValueError("Expected an HTTPS report")
    request = Request(url, headers={"User-Agent": "Builders-Cost-Benchmark-Reader/1.0"})
    with urlopen(request, timeout=25) as res:
        if urlsplit(res.geturl()).scheme != "https":
            raise ValueError("Expected an HTTPS report")
        mime = res.headers.get_content_type()
        if mime not in ("text/html", "text/plain", "application/xhtml+xml"):
            raise ValueError("Unsupported original report format")
        data = res.read(4_000_001)
        if len(data) > 4_000_000:
            raise ValueError("Report exceeds the download limit")
        text = data.decode(res.headers.get_content_charset() or "utf-8")
    if mime != "text/plain":
        parsed = ReportText()
        parsed.feed(text)
        parsed.close()
        text = " ".join(parsed.parts)
    return " ".join(text.split())


def refresh(edition, sources, fetch=fetch_text):
    updated = dict(edition)
    errors = []
    for market in MARKETS:
        source = sources[market]
        if source is None:
            continue
        try:
            updated[market] = extract(source, edition[market], fetch(source))
        except (ValueError, OSError, LookupError) as exc:
            errors.append(f"{market}: {exc}")
    return updated, errors


if __name__ == "__main__":
    path = ROOT / "current.json"
    current = json.loads(path.read_text())
    updated, errors = refresh(current, json.loads((ROOT / "sources.json").read_text()))
    if updated != current:
        path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n")
    for error in errors:
        print(error, file=sys.stderr)
    sys.exit(1 if errors else 0)
