#!/usr/bin/env python3
"""Check every internal link and anchor under public/.

Usage: python3 -I scripts/check-links.py [public]

Exit 1 when a link points at a missing file or a missing id. External links
are listed but not fetched. Standard library only.
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "public").resolve()
ATTRS = {("a", "href"), ("link", "href"), ("img", "src"), ("script", "src"), ("iframe", "src")}
SRCSET = re.compile(r"\s*([^\s,]+)")


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for element, attribute in ATTRS:
            if tag == element and attrs.get(attribute):
                self.refs.append(attrs[attribute])
        if tag == "img" and attrs.get("srcset"):
            for part in attrs["srcset"].split(","):
                match = SRCSET.match(part)
                if match:
                    self.refs.append(match.group(1))


def resolve(page, target):
    """Map a link target to a file under ROOT, or None when it is external."""
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    if not parts.path:
        return page
    base = ROOT if parts.path.startswith("/") else page.parent
    path = (base / parts.path.lstrip("/")).resolve()
    if path.is_dir():
        path = path / "index.html"
    elif not path.suffix and not path.exists() and path.with_suffix(".html").exists():
        path = path.with_suffix(".html")
    return path


def main():
    pages = {}
    for page in sorted(ROOT.rglob("*.html")):
        collector = Collector()
        collector.feed(page.read_text(encoding="utf-8"))
        pages[page] = collector
    external = set()
    failures = []
    for page, collector in pages.items():
        for ref in collector.refs:
            if ref.startswith(("mailto:", "data:")):
                continue
            path = resolve(page, ref)
            if path is None:
                external.add(ref)
                continue
            fragment = urlsplit(ref).fragment
            if not path.exists():
                failures.append(f"{page.relative_to(ROOT)}: {ref} -> missing {path.relative_to(ROOT)}")
                continue
            if fragment and path.suffix == ".html":
                ids = pages[path].ids if path in pages else set()
                if fragment not in ids:
                    failures.append(f"{page.relative_to(ROOT)}: {ref} -> no id '{fragment}' in {path.relative_to(ROOT)}")
    for failure in failures:
        print(failure)
    print(f"pages {len(pages)}, external links {len(external)}, failures {len(failures)}")
    for ref in sorted(external):
        print(f"external {ref}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
