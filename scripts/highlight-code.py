#!/usr/bin/env python3
"""Highlight every code block under public/ that names its language.

A block opts in with a language class on its code element:

    <pre><code class="language-sh">rune install</code></pre>

The script reads the block's text, drops any spans an earlier run wrote,
splits the text into tokens with the grammar for that language, and writes
the tokens back as <span class="tok-*"> elements. The colours live in
public/shared/code.css. A run is idempotent: a second run changes nothing.

Languages: sh, yaml, md, output (terminal output, where a line that starts
with "$ " is a shell command), and text (no tokens). Run from the
repository root:

    python3 -I scripts/highlight-code.py           # rewrite the files
    python3 -I scripts/highlight-code.py --check   # exit 1 if a file would change
"""

from __future__ import annotations

import html
import re
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
SKIP = ("designs",)

BLOCK = re.compile(r'(<code class="language-([a-z]+)"[^>]*>)(.*?)(</code>)', re.DOTALL)
TAG = re.compile(r"<[^>]+>")

COMMANDS = {
    "rune", "brew", "git", "cargo", "cd", "ls", "cat", "echo", "mkdir", "find", "rm",
    "mv", "head", "uv", "python3", "curl", "sh", "bash", "gh", "jj", "npx", "trash",
}

Context = Callable[[str, int], bool]


def anywhere(_text: str, _at: int) -> bool:
    return True


def line_start(text: str, at: int) -> bool:
    return at == 0 or text[at - 1] == "\n"


def word_start(text: str, at: int) -> bool:
    return at == 0 or text[at - 1] in " \t\n("


def line_prefix(text: str, at: int) -> str:
    return text[text.rfind("\n", 0, at) + 1:at]


def command_start(text: str, at: int) -> bool:
    """True where a command name can start: the line start, after a "$ "
    prompt, or after a pipe, &&, or ;."""
    prefix = line_prefix(text, at).rstrip()
    return prefix in ("", "$") or prefix.endswith(("|", "&&", ";", "$"))


def after_rune(text: str, at: int) -> bool:
    return text[:at].endswith("rune ") and command_start(text, at - 5)


def yaml_key_start(text: str, at: int) -> bool:
    return re.fullmatch(r"[ \t]*(?:- )?", line_prefix(text, at)) is not None


Rule = tuple[str, re.Pattern[str], Context]

SH: list[Rule] = [
    ("comment", re.compile(r"#[^\n]*"), word_start),
    ("prompt", re.compile(r"\$ "), line_start),
    ("string", re.compile(r'"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\'|https?://[^\s"\']+'), anywhere),
    ("cmd", re.compile(r"[a-z][\w.-]*(?=\s|$)"), command_start),
    ("sub", re.compile(r"[a-z][\w-]*"), after_rune),
    ("flag", re.compile(r"--?[A-Za-z][\w-]*"), word_start),
    ("placeholder", re.compile(r"<[^<>\s]+>"), anywhere),
    ("path", re.compile(r"(?:~|\.{1,2})?/?[\w.@-]*/[\w./@*<>-]*"), word_start),
    ("punct", re.compile(r"\|\||&&|[|;>\\]"), anywhere),
]

YAML: list[Rule] = [
    ("comment", re.compile(r"#[^\n]*"), word_start),
    ("punct", re.compile(r"---(?=\n|$)"), line_start),
    ("key", re.compile(r"[\w.$@-]+(?=:(?:\s|$))"), yaml_key_start),
    ("string", re.compile(r'"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\'|https?://[^\s"\']+'), anywhere),
    ("number", re.compile(r"\b(?:[0-9a-f]{12,}…?|\d[\w.:+-]*|true|false|null)(?=\s|$)"), word_start),
    ("punct", re.compile(r"-(?=\s)"), lambda t, i: line_prefix(t, i).strip() == ""),
    ("punct", re.compile(r":(?=\s|$)|…"), anywhere),
]

MARKDOWN: list[Rule] = [
    ("punct", re.compile(r"---(?=\n|$)"), line_start),
    ("heading", re.compile(r"#{1,6} [^\n]*"), line_start),
    ("key", re.compile(r"[\w-]+(?=: )"), line_start),
    ("string", re.compile(r"`[^`\n]+`"), anywhere),
    ("strong", re.compile(r"\*\*[^*\n]+\*\*"), anywhere),
    ("punct", re.compile(r"(?:[-*]|\d+\.)(?= )"), lambda t, i: line_prefix(t, i).strip() == ""),
]

OUTPUT: list[Rule] = [
    ("ok", re.compile(r"✓[^\n]*"), anywhere),
    ("err", re.compile(r"✗[^\n]*"), anywhere),
    ("punct", re.compile(r"[┌└│├─]+"), anywhere),
    ("label", re.compile(r"[a-z]+(?= {2,})"), lambda t, i: line_prefix(t, i).strip() in ("", "│")),
]

GRAMMARS = {"sh": SH, "yaml": YAML, "md": MARKDOWN, "output": OUTPUT, "text": []}


def span(kind: str, text: str) -> str:
    return f'<span class="tok-{kind}">{html.escape(text, quote=False)}</span>'


def tokenize(text: str, grammar: list[Rule]) -> str:
    out: list[str] = []
    plain = ""
    at = 0
    while at < len(text):
        for kind, pattern, context in grammar:
            match = pattern.match(text, at)
            if match and match.end() > at and context(text, at):
                out.append(html.escape(plain, quote=False))
                out.append(span(kind, match.group(0)))
                plain = ""
                at = match.end()
                break
        else:
            plain += text[at]
            at += 1
    out.append(html.escape(plain, quote=False))
    return "".join(out)


def highlight(language: str, text: str) -> str:
    if language == "output":
        rows = text.split("\n")
        return "\n".join(tokenize(row, SH if row.startswith("$ ") else OUTPUT) for row in rows)
    return tokenize(text, GRAMMARS[language])


def rewrite(source: str, where: str) -> str:
    def replace(match: re.Match[str]) -> str:
        opening, language, body, closing = match.groups()
        if language not in GRAMMARS:
            raise SystemExit(f"{where}: unknown language {language!r}")
        text = html.unescape(TAG.sub("", body))
        return opening + highlight(language, text) + closing

    return BLOCK.sub(replace, source)


def main() -> int:
    check = "--check" in sys.argv[1:]
    stale = []
    for path in sorted(PUBLIC.rglob("*.html")):
        relative = path.relative_to(ROOT)
        if relative.parts[1] in SKIP:
            continue
        source = path.read_text(encoding="utf-8")
        result = rewrite(source, str(relative))
        if result != source:
            stale.append(relative)
            if not check:
                path.write_text(result, encoding="utf-8")
    for relative in stale:
        print(f"{'stale' if check else 'highlighted'} {relative}")
    return 1 if check and stale else 0


if __name__ == "__main__":
    sys.exit(main())
