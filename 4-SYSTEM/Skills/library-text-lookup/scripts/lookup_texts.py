#!/usr/bin/env python3
"""lookup_texts.py — find which local source texts already exist in the WeBuddhist library.

Read-only. Only library texts in one language are considered (default bo,
Tibetan). For every markdown file given (a file or a folder of files), it
gathers candidate library texts and then compares their content with the file:

    1. text_id      the file's frontmatter already carries a text_id
    2. title        GET /v2/texts?title=<variant>&language=bo for the full title
                    and for the title without its formulaic ending (བཞུགས་སོ,
                    ཞེས་བྱ་བ …), plus a local fuzzy match against the whole
                    catalogue of texts in that language. Tsheg, shad and spaces
                    are ignored.
    3. content      GET /v2/content-search (exact) on up to three lines taken
                    from across the body; a text must contain at least two of
                    them (or the only one, for a one-line body). One shared
                    homage verse is not enough.
    4. --deep       compare the file against the content of every text of that
                    language in one category (default: Liturgy) — slower, but
                    finds a text filed under an unrelated title.

Each candidate's edition content is fetched and scored on Tibetan syllables:
    coverage    share of the file's syllable 4-grams found in the edition
    reverse     share of the edition's 4-grams found in the file
    similarity  difflib ratio of the two syllable sequences — tolerant of
                spelling variants, which break 4-grams

Verdicts (best candidate):
    UPLOADED         similarity >= 0.95 — this text, near-verbatim
    OTHER EDITION    similarity 0.85–0.95 — the same work in another edition
                     (variant spellings, a missing Sanskrit title or colophon)
    INSIDE ANOTHER   coverage >= 0.85 but the edition is much larger — the
                     text sits inside a compilation or commentary
    PARTIAL MATCH    similarity >= 0.6 or coverage >= 0.5 — a human decides
    SAME TITLE ONLY  a title matches exactly but the content does not
    not found

Nothing is written to the vault. With --json the full result set is saved to
the given path.

Credentials are read from a .env file — never printed, never passed on the
command line. The first file found wins:
    <vault>/.env, <vault>/4-SYSTEM/scripts/.env
Keys accepted (first one set wins): api_key, API_KEY, WEBUDDHIST_API_KEY.
Optional: WEBUDDHIST_API_BASE (default https://library-prod.webuddhist.com),
WEBUDDHIST_APP (sent as X-Application, default "webuddhist" — the key is
refused without it). Real environment variables override .env.

Usage (from the vault root):
    python 4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py 1-SOURCES/Text
    python 4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py 1-SOURCES/Text --deep
    python 4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py "1-SOURCES/Text/35. ….md" --all
    python 4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py 1-SOURCES/Text --json 0-INBOX/library-lookup.json
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

VAULT = pathlib.Path(os.environ.get("VAULT_ROOT", pathlib.Path.cwd()))
ENV_FILES = [VAULT / ".env", VAULT / "4-SYSTEM" / "scripts" / ".env"]
KEY_NAMES = ("api_key", "API_KEY", "WEBUDDHIST_API_KEY")
LITURGY_CATEGORY = "LCorCb2K98p3TICt3UCDm"

YAML_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?", re.DOTALL)
BLOCK_ID_RE = re.compile(r"\s*\^[\w-]+\s*$")
# formulaic title endings that one copy of a title carries and another omits
TITLE_TAILS = ("ཞེས་བྱ་བ་བཞུགས་སོ", "ཅེས་བྱ་བ་བཞུགས་སོ", "བཞུགས་སོ", "ཞེས་བྱ་བ", "ཅེས་བྱ་བ")
# tsheg, shad, head marks, spaces, Latin punctuation — ignored when comparing
TIB_PUNCT_RE = re.compile(r"[\sༀ-༔࿐-࿔.,;:!?'\"“”‘’()\[\]-]+")
SYLLABLE_RE = re.compile(r"[༕-࿏]+")

SAME, EDITION, PARTIAL_SIM = 0.95, 0.85, 0.6  # similarity thresholds
FULL, HALF, WIDE = 0.85, 0.5, 0.5             # coverage / reverse thresholds
TITLE_FUZZ = 0.8
PROBE_CHARS = 150  # content-search runs over GET; keep the URL short
VERDICT_RANK = ["UPLOADED", "OTHER EDITION", "INSIDE ANOTHER", "PARTIAL MATCH", "SAME TITLE ONLY", "ERROR", "not found"]


class ApiError(RuntimeError):
    pass


# ---------------------------------------------------------------- config

def load_env():
    """Merge the first .env found under the real environment (environment wins)."""
    env = {}
    for path in ENV_FILES:
        if path.exists():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip().removeprefix("export ").strip()
                env[k] = v.strip().strip('"').strip("'")
            break
    env.update({k: v for k, v in os.environ.items() if v})
    return env


ENV = load_env()
API_KEY = next((ENV[k] for k in KEY_NAMES if ENV.get(k)), "")
BASE = ENV.get("WEBUDDHIST_API_BASE", "https://library-prod.webuddhist.com").rstrip("/")
# the key is bound to an application; without this header every call is a 401
APP = ENV.get("WEBUDDHIST_APP", "webuddhist")


def headers():
    h = {"Accept": "application/json", "X-Application": APP}
    if API_KEY:
        h["X-API-Key"] = API_KEY
    return h


def get(path, **params):
    params = {k: v for k, v in params.items() if v is not None}
    url = f"{BASE}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
    req = urllib.request.Request(url, method="GET", headers=headers())
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        detail = exc.read().decode("utf-8", "replace")[:300]
        raise ApiError(f"HTTP {exc.code} GET {path}: {detail}") from None
    except urllib.error.URLError as exc:
        raise ApiError(f"network error GET {path}: {exc.reason}") from None


def get_all(path, **params):
    """Every item of a paginated list endpoint."""
    out, off = [], 0
    while True:
        d = get(path, limit=100, offset=off, **params) or {}
        items = d.get("items", [])
        out += items
        if not d.get("has_more") or not items:
            return out
        off += len(items)


# ---------------------------------------------------------------- text helpers

def read_note(path):
    text = path.read_text(encoding="utf-8")
    fm, body = {}, text
    m = YAML_RE.match(text)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            km = re.match(r"^([A-Za-z_]+)\s*:\s*(.*)$", line)
            if km:
                fm[km.group(1)] = km.group(2).strip().strip('"').strip("'")
    return fm, body


def content_lines(body):
    """Lines of original content: no headings, transclusions or block IDs."""
    out = []
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("!["):
            continue
        line = BLOCK_ID_RE.sub("", line).strip()
        if line:
            out.append(line)
    return out


def probe_lines(lines):
    """Up to three long-enough lines spread across the body (25 %, 50 %, 75 %)."""
    usable = [l.strip(" །") for l in lines if len(norm(l)) >= 12]
    if len(usable) <= 3:
        picks = usable
    else:
        picks = [usable[int(len(usable) * f)] for f in (0.25, 0.5, 0.75)]
    return [p[:PROBE_CHARS].rsplit("་", 1)[0] if len(p) > PROBE_CHARS else p for p in picks]


def norm(s):
    return TIB_PUNCT_RE.sub("", s or "")


def strip_tail(title):
    t = title.strip().rstrip("།་ ")
    for tail in TITLE_TAILS:
        if t.endswith(tail):
            return t[: -len(tail)].rstrip("།་ ")
    return t


def title_variants(title):
    out = []
    for v in (title.strip().rstrip("།་ "), strip_tail(title)):
        if len(norm(v)) >= 2 and v not in out:
            out.append(v)
    return out


def syllables(text):
    return SYLLABLE_RE.findall(text or "")


def shingles(syl, n=4):
    if isinstance(syl, str):
        syl = syllables(syl)
    return {tuple(syl[i:i + n]) for i in range(max(len(syl) - n + 1, 1))} if syl else set()


# ---------------------------------------------------------------- library helpers

_texts, _contents = {}, {}


def fetch_text(tid):
    if tid not in _texts:
        _texts[tid] = get(f"/v2/texts/{tid}") or {}
    return _texts[tid]


def fetch_content(eid):
    if eid not in _contents:
        _contents[eid] = get(f"/v2/editions/{eid}/content") or ""
    return _contents[eid]


def all_titles(t):
    out = []
    val = t.get("title") or {}
    out += list(val.values()) if isinstance(val, dict) else [val]
    for alt in t.get("alt_titles") or []:
        out += list(alt.values()) if isinstance(alt, dict) else [alt]
    return [s for s in out if isinstance(s, str)]


def show_title(t):
    val = t.get("title") or {}
    if isinstance(val, dict):
        return val.get("bo") or next(iter(val.values()), "")
    return str(val)


class Library:
    """Catalogue of one language, loaded once, plus an optional deep-scan pool."""

    def __init__(self, language="bo", deep_category=None):
        self.language = language
        self.catalogue = get_all("/v2/texts", language=language)
        for t in self.catalogue:
            _texts.setdefault(t["id"], t)
        self.deep = {}  # text id -> {edition id: (syllables, shingles)}
        if deep_category:
            for t in get_all("/v2/texts", language=language, category_id=deep_category):
                for eid in t.get("editions") or []:
                    syl = syllables(fetch_content(eid))
                    self.deep.setdefault(t["id"], {})[eid] = (syl, shingles(syl))

    def title_candidates(self, title):
        """Texts whose title equals, contains, is contained in, or closely resembles ours."""
        want = norm(strip_tail(title))
        out = {}
        pool = list(self.catalogue)
        for variant in title_variants(title):
            pool += (get("/v2/texts", title=variant, language=self.language, limit=100) or {}).get("items", [])
        for t in pool:
            if t.get("language") != self.language:
                continue
            _texts.setdefault(t["id"], t)
            for s in all_titles(t):
                theirs = norm(strip_tail(s))
                if not theirs:
                    continue
                if theirs == want:
                    out[t["id"]] = "exact"
                    break
                if len(theirs) >= 6 and (want in theirs or theirs in want):
                    out.setdefault(t["id"], "contains")
                elif difflib.SequenceMatcher(None, want, theirs).ratio() >= TITLE_FUZZ:
                    out.setdefault(t["id"], "fuzzy")
        return out

    def content_candidates(self, probes):
        """Texts containing at least two of the probe lines (or the only one)."""
        need = 1 if len(probes) == 1 else 2
        counts = {}
        for p in probes:
            seen = set()
            for r in get("/v2/content-search", query=p, search_type="exact", limit=50) or []:
                tid = r.get("text_id")
                if tid and tid not in seen:
                    seen.add(tid)
                    counts[tid] = counts.get(tid, 0) + 1
        return {tid: n for tid, n in counts.items()
                if n >= need and fetch_text(tid).get("language") == self.language}

    def deep_candidates(self, ours):
        out = []
        for tid, eds in self.deep.items():
            for _, sh in eds.values():
                if ours and sh and len(ours & sh) / len(ours) >= 0.3:
                    out.append(tid)
                    break
        return out


# ---------------------------------------------------------------- scoring

def score(our_syl, our_sh, eid):
    live_syl = syllables(fetch_content(eid))
    live_sh = shingles(live_syl)
    if not our_sh or not live_sh:
        return 0.0, 0.0, 0.0
    shared = len(our_sh & live_sh)
    cov, rev = shared / len(our_sh), shared / len(live_sh)
    sim = 0.0
    # the sequence ratio is quadratic; only run it where the sizes are comparable
    if cov >= 0.3 and len(live_syl) <= 3 * len(our_syl) and len(our_syl) <= 3 * len(live_syl):
        sim = difflib.SequenceMatcher(None, our_syl, live_syl, autojunk=False).ratio()
    return round(cov, 3), round(rev, 3), round(sim, 3)


def verdict_of(c):
    if c["similarity"] >= SAME:
        return "UPLOADED"
    if c["similarity"] >= EDITION:
        return "OTHER EDITION"
    if c["coverage"] >= FULL and c["reverse"] < WIDE:
        return "INSIDE ANOTHER"
    if c["similarity"] >= PARTIAL_SIM or c["coverage"] >= HALF:
        return "PARTIAL MATCH"
    if "title:exact" in c["via"]:
        return "SAME TITLE ONLY"
    return "not found"


def check(path, lib):
    fm, body = read_note(path)
    title = fm.get("title") or path.stem
    lines = content_lines(body)
    our_syl = syllables("\n".join(lines))
    our_sh = shingles(our_syl)
    row = {"file": path.name, "title": title, "local_text_id": fm.get("text_id") or None,
           "candidates": [], "errors": [], "verdict": "not found", "best": None}
    try:
        cands = {}
        if row["local_text_id"]:
            cands[row["local_text_id"]] = {"via": ["frontmatter"]}
        for tid, how in lib.title_candidates(title).items():
            cands.setdefault(tid, {"via": []})["via"].append(f"title:{how}")
        probes = probe_lines(lines)
        row["probes"] = probes
        for tid, n in lib.content_candidates(probes).items():
            cands.setdefault(tid, {"via": []})["via"].append(f"content:{n}/{len(probes)}")
        for tid in lib.deep_candidates(our_sh):
            cands.setdefault(tid, {"via": []})["via"].append("deep")

        for tid, c in cands.items():
            t = fetch_text(tid)
            c.update({"id": tid, "title": show_title(t), "language": t.get("language"),
                      "editions": t.get("editions") or [], "edition_id": None,
                      "coverage": 0.0, "reverse": 0.0, "similarity": 0.0})
            for eid in c["editions"]:
                cov, rev, sim = score(our_syl, our_sh, eid)
                if (sim, cov) > (c["similarity"], c["coverage"]):
                    c.update({"edition_id": eid, "coverage": cov, "reverse": rev, "similarity": sim})
            c["verdict"] = verdict_of(c)
            row["candidates"].append(c)
    except ApiError as exc:
        row["errors"].append(str(exc))

    row["candidates"].sort(key=lambda c: (VERDICT_RANK.index(c["verdict"]), -c["similarity"], -c["coverage"]))
    best = row["candidates"][0] if row["candidates"] else None
    row["best"] = best
    if best:
        row["verdict"] = best["verdict"]
    if row["verdict"] == "not found" and row["errors"]:
        row["verdict"] = "ERROR"
    return row


def collect(paths):
    files = []
    for p in map(pathlib.Path, paths):
        files += sorted(p.glob("*.md")) if p.is_dir() else [p]
    return [f for f in files if f.suffix == ".md" and not f.name.startswith("About ")]


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="+", help="markdown files or folders of them")
    ap.add_argument("--language", default="bo", help="library language to search (default bo)")
    ap.add_argument("--deep", nargs="?", const=LITURGY_CATEGORY, metavar="CATEGORY_ID",
                    help="also compare against every text of the language in this category (default: Liturgy)")
    ap.add_argument("--json", help="also write the full results to this path")
    ap.add_argument("--all", action="store_true", help="list every candidate, not only the best three")
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not API_KEY:
        sys.exit("no API key: set api_key=… in .env at the vault root (or 4-SYSTEM/scripts/.env)")
    files = collect(args.paths)
    if not files:
        sys.exit("no markdown files found")

    lib = Library(args.language, args.deep)
    print(f"library: {BASE}   language: {args.language}   catalogue: {len(lib.catalogue)} texts"
          f"{f'   deep pool: {len(lib.deep)}' if args.deep else ''}   files: {len(files)}\n")
    rows = []
    for f in files:
        row = check(f, lib)
        rows.append(row)
        print(f"[{row['verdict']}] {f.name}")
        shown = row["candidates"] if args.all else [c for c in row["candidates"] if c["verdict"] != "not found"][:3]
        for c in shown:
            print(f"    {c['id']}  sim={c['similarity']:.2f} cov={c['coverage']:.2f} rev={c['reverse']:.2f}  "
                  f"{c['verdict']:<15} via={','.join(c['via'])}  {c['title']}")
        for e in row["errors"]:
            print(f"    !! {e}")

    summary = {}
    for r in rows:
        summary[r["verdict"]] = summary.get(r["verdict"], 0) + 1
    print("\nsummary: " + ", ".join(f"{k}: {summary[k]}" for k in VERDICT_RANK if k in summary))
    if args.json:
        out = pathlib.Path(args.json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"base": BASE, "language": args.language, "results": rows},
                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"results: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
