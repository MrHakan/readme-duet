#!/usr/bin/env python3
"""Check README.md and README-forAI.md of a repository.

usage: check_readmes.py [repository] [--online] [--file NAME ...]

Errors (exit code 1): links, pictures and headings that do not exist, tokens and private keys.
Warnings (exit code 0): things a person has to look at.
Only the Python standard library is used. Nothing is changed. The network is used with --online only.
"""
import argparse
import fnmatch
import os
import posixpath
import re
import subprocess
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote, urlsplit

HUMAN, AGENT = "README.md", "README-forAI.md"
MAX_WORDS = 800

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
MD_LINK = re.compile(
    r"(!?)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(\s*(<[^>]*>|(?:[^\s()]|\([^\s()]*\))+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REF_LINK = re.compile(r"^ {0,3}\[[^\]^][^\]]*\]:\s*(\S+)", re.M)
HTML_TAG = re.compile(r"<(a|img|source|video)\b([^>]*)>", re.I)
HTML_ATTR = re.compile(r"([\w-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")
CODE_SPAN = re.compile(r"(?<![`])([`]+)(?![`])(.+?)(?<![`])\1(?![`])")  # [`]: see "Traps" in README-forAI.md

SECRETS = [
    ("a GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("an API key", re.compile(r"\b(?:sk-[A-Za-z0-9_-]{24,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{35}|xox[abprs]-[A-Za-z0-9-]{10,})")),
    ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]
HOME = re.compile(r"(?:/Users/|/home/|[A-Za-z]:\\+Users\\+)([^\s/\\`\"'<>|)]+)")
HOME_OK = {"you", "me", "user", "username", "name", "yourname", "your-name", "shared", "public", "runner", "$user"}
EMAIL = re.compile(r"\b[\w.+-]+@([\w-]+\.[\w.-]*[A-Za-z])\b")
EMAIL_OK = re.compile(r"(^|\.)(example\.(com|org|net)|noreply\.github\.com)$|^github\.com$|^gitlab\.com$", re.I)
FILE_NAME = re.compile(r"^\.?[\w-][\w.-]*\.[A-Za-z][A-Za-z0-9]{0,9}$")


def repo_files(root):
    """Files GitHub would have: tracked and new ones, without the ignored. Paths use '/'."""
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard", "-z"],
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return {f for f in out.split("\0") if f and os.path.lexists(os.path.join(root, f))}
    except (OSError, subprocess.CalledProcessError):
        found = set()
        for folder, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
            found.update(os.path.relpath(os.path.join(folder, n), root).replace(os.sep, "/") for n in names)
        return found


def blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


def without_code(text, spans=True):
    """Blank out fenced code, comments and (optionally) code spans, keeping the line numbers."""
    lines, fence = [], None
    for line in text.split("\n"):
        mark = FENCE.match(line)
        if fence:
            if mark and mark.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
            lines.append("")
        elif mark:
            fence = mark.group(1)
            lines.append("")
        else:
            lines.append(line)
    text = re.sub(r"<!--.*?-->", blank, "\n".join(lines), flags=re.S)
    return CODE_SPAN.sub(blank, text) if spans else text


def anchors(text):
    """Heading ids as GitHub makes them, plus ids written in HTML."""
    body, seen, ids = without_code(text, spans=False), {}, set()
    heads = re.findall(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", body, re.M)
    heads += re.findall(r"^(?! {0,3}(?:[#>|]|[-*+] ))(\S.*)\n {0,3}(?:=+|-+)[ \t]*$", body, re.M)
    heads += re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", body, re.S | re.I)
    for head in heads:
        head = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", head)
        head = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", head)
        head = re.sub(r"</?[A-Za-z][^>]*>", "", head)
        slug = re.sub(r"[^\w\- ]", "", head.strip().lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        ids.add(f"{slug}-{count}" if count else slug)
    for _, attrs in re.findall(r"<(\w+)([^>]*)>", body):
        ids.update((a or b).lower() for k, a, b in HTML_ATTR.findall(attrs) if k.lower() in ("id", "name"))
    return ids


def links(text):
    """Yield (line, target, is_picture, alt); alt is None when it is missing."""
    body = without_code(text)

    def line(pos):
        return body.count("\n", 0, pos) + 1

    def walk(part, offset):
        for m in MD_LINK.finditer(part):
            picture = m.group(1) == "!"
            yield line(offset + m.start()), m.group(3).strip("<>"), picture, m.group(2).strip() or None
            if not picture:
                yield from walk(m.group(2), offset + m.start(2))

    yield from walk(body, 0)
    for m in REF_LINK.finditer(body):
        yield line(m.start()), m.group(1).strip("<>"), False, ""
    for m in HTML_TAG.finditer(body):
        attrs = {k.lower(): a or b for k, a, b in HTML_ATTR.findall(m.group(2))}
        picture = m.group(1).lower() == "img"
        for key in ("href", "src"):
            if attrs.get(key):
                yield line(m.start()), attrs[key], picture, attrs.get("alt")


def check_links(root, name, text, files, folders, report, web):
    for line, target, picture, alt in links(text):
        where = f"{name}:{line}"
        if picture and alt is None:
            report("warning", where, f"picture without alt text: {target}")
        parts = urlsplit(target)
        if parts.scheme in ("http", "https") or target.startswith("//"):
            web.setdefault(target if parts.scheme else "https:" + target, where)
            continue
        if parts.scheme:
            continue
        path, anchor = unquote(parts.path), unquote(parts.fragment)
        if not path:
            full = name
        elif path.startswith("/"):
            full = posixpath.normpath(path.lstrip("/") or ".")
        else:
            full = posixpath.normpath(posixpath.join(posixpath.dirname(name), path))
        if full.startswith(".."):
            # GitHub pages such as ../../issues and ../../releases
            report("warning", where, f"link leaves the repository, open it on GitHub to check: {target}")
            continue
        if full not in files and full not in folders and full != ".":
            same = [f for f in files | folders if f.lower() == full.lower()]
            if same:
                report("error", where, f"wrong letter case: {target} (the file is {same[0]})")
            elif os.path.exists(os.path.join(root, full)):
                report("error", where, f"exists here but git ignores it: {target}")
            else:
                report("error", where, f"not found: {target}")
        elif anchor and full in files and full.lower().endswith((".md", ".markdown")):
            other = text if full == name else read(os.path.join(root, full))
            if anchor.lower() not in anchors(other) and not anchor.startswith("user-content-"):
                report("error", where, f"no such heading: {target}")


def check_private(name, text, report):
    for number, line in enumerate(text.split("\n"), 1):
        where = f"{name}:{number}"
        for label, pattern in SECRETS:
            if pattern.search(line):
                report("error", where, f"looks like {label}")  # the value is not printed
        for m in HOME.finditer(line):
            if m.group(1).lower() not in HOME_OK:
                report("warning", where, f"personal path: {m.group(0)}")
        for m in EMAIL.finditer(line):
            if not EMAIL_OK.search(m.group(1)):
                report("warning", where, f"e-mail address: {m.group(0)}")


def unknown_paths(text, files, folders):
    """Paths in code spans that match nothing in the repository."""
    known, missing = files | folders, []
    for m in CODE_SPAN.finditer(without_code(text, spans=False)):
        span = m.group(2).strip()
        if re.search(r"[\s<>{}$…=:\\@(),\[\]]|^[-/~]|\.\.\.", span) or span in missing:
            continue
        path = span.strip("/")
        if path.startswith("./"):
            path = path[2:]
        if not path or not ("/" in path or FILE_NAME.match(path)):
            continue
        if path in known or any(k.endswith("/" + path) for k in known):
            continue
        if "*" in path and any(fnmatch.fnmatchcase(k, p) for k in known for p in (path, "*/" + path)):
            continue
        missing.append(span)
    return missing


def fetch(url):
    """Return None when the address works, otherwise (level, text)."""
    problem = ("warning", "no answer")
    for method in ("HEAD", "GET"):
        request = urllib.request.Request(url, method=method, headers={
            "User-Agent": "Mozilla/5.0 (compatible; readme-duet link check)", "Range": "bytes=0-0"})
        try:
            with urllib.request.urlopen(request, timeout=20):
                return None
        except urllib.error.HTTPError as e:
            if e.code == 416:  # an empty file has no first byte
                return None
            problem = ("error" if e.code in (404, 410) else "warning", f"HTTP {e.code}")
        except Exception as e:  # DNS, TLS, timeout, malformed address
            problem = ("warning", str(getattr(e, "reason", e)) or type(e).__name__)
    return problem


def check_web(web, report):
    urls = [u for u in web if not re.search(r"//(localhost|127\.|0\.0\.0\.0|\[::1\]|([\w-]+\.)*example\.)", u)
            and not re.search(r"[<>{}…]", u)]
    with ThreadPoolExecutor(8) as pool:
        for url, problem in zip(urls, pool.map(lambda u: fetch(u.split("#")[0]), urls)):
            if problem:
                report(problem[0], web[url], f"{problem[1]}: {url}")
    return len(urls)


def read(path):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return f.read().replace("\r\n", "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check README.md and README-forAI.md of a repository.")
    parser.add_argument("repository", nargs="?", default=".")
    parser.add_argument("--online", action="store_true", help="also open the web links")
    parser.add_argument("--file", action="append", metavar="NAME",
                        help="check this file instead of the two READMEs; can be repeated")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

    root = os.path.abspath(args.repository)
    if not os.path.isdir(root):
        parser.error(f"not a folder: {args.repository}")
    files = repo_files(root)
    top = {f.lower(): f for f in sorted(files) if "/" not in f}  # README.md may be written readme.md
    human, agent = top.get(HUMAN.lower(), HUMAN), top.get(AGENT.lower(), AGENT)
    names = [n.replace(os.sep, "/") for n in args.file] if args.file else [n for n in (human, agent) if n in files]
    absent = [n for n in names if not os.path.isfile(os.path.join(root, n))]
    if absent or not names:
        parser.error(f"no {', '.join(absent) or HUMAN + ' or ' + AGENT} in {root}")

    folders = set()
    for f in files:
        while "/" in f:
            f = f.rsplit("/", 1)[0]
            folders.add(f)

    found = {"error": [], "warning": []}

    def report(level, where, message):
        found[level].append(f"{where}: {message}")

    web, texts = {}, {n: read(os.path.join(root, n)) for n in names}
    for name, text in texts.items():
        check_links(root, name, text, files, folders, report, web)
        check_private(name, text, report)
    if human in texts:
        words = len(re.sub(r"<[^>]+>|\]\([^)]*\)", " ", without_code(texts[human])).split())
        if words > MAX_WORDS:
            report("warning", human, f"{words} words is long for people; move details to docs/")
        if agent in files and not any(t.split("#")[0].endswith(agent) for _, t, _, _ in links(texts[human])):
            report("warning", human, f"no link to {agent}")
    if agent in texts:
        if any(picture for _, _, picture, _ in links(texts[agent])):
            report("warning", agent, f"has pictures; they belong in {human}")
        missing = unknown_paths(texts[agent], files, folders)
        if missing:
            report("warning", agent, "not in the repository, make sure that is intended: " + ", ".join(missing))
    opened = check_web(web, report) if args.online else 0

    for level in ("error", "warning"):
        for message in found[level]:
            print(f"{level}: {message}")
    state = f"{opened} web links opened" if args.online else f"{len(web)} web links not opened (use --online)"
    print(f"{', '.join(names)}: {len(found['error'])} errors, {len(found['warning'])} warnings, {state}")
    return 1 if found["error"] else 0


if __name__ == "__main__":
    sys.exit(main())
