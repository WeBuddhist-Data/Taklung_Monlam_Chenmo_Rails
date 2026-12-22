#!/usr/bin/env python3
"""upload_root_text.py — lint → parse → upload root texts to the WeBuddhist library.

The root-text counterpart of translation-upload. For each root text it runs the
vault's linter and parser (4-SYSTEM/scripts/linter-root-text, parser-root-text),
checks the payloads, and sends them to the v2 API:

    1. POST /v2/texts                                  <- <stem>.text.json     -> text_id
    2. POST /v2/texts/{text_id}/editions               <- <stem>.edition.json  -> edition_id
                                                          (content + segmentation)
    3. POST /v2/editions/{edition_id}/table-of-contents <- <stem>.toc.json     -> toc_id
    4. POST /v2/editions/{edition_id}/yigchungs        <- the list inside <stem>.yigchungs.json
    5. POST /v2/editions/{edition_id}/durchens         <- the list inside <stem>.durchens.json

Dry run is the DEFAULT: lint, parse, check and print the plan, sending nothing
but read-only GETs. --execute sends the calls. After each successful call the
new id is patched into the file's frontmatter (text_id, edition_id, toc_id)
and a receipt goes to the ledger, so an interrupted run resumes instead of
duplicating: a step whose id is already in the frontmatter is skipped, and
yigchungs/durchens are only posted to an edition that has none yet.

Guards (a file failing one is skipped, and the run stops on the first API error):
  - a file without text_id must be in the upload queue of
    0-INBOX/library-upload-status.json (upload == "queue");
  - no live text in the same language may already carry its title;
  - the payloads must be internally consistent (see check_payloads).

Credentials come from a git-ignored .env (vault root, then 4-SYSTEM/scripts/):
    api_key (or API_KEY / WEBUDDHIST_API_KEY)   sent as X-API-Key
    WEBUDDHIST_APP      X-Application, default "webuddhist" (the key is refused without it)
    WEBUDDHIST_API_BASE default https://library-prod.webuddhist.com
Real environment variables override .env. The key is never printed.

Usage (from the vault root):
    python 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py --queue              # dry run, whole queue
    python 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py "1-SOURCES/Text/03. ….md"
    python 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py --queue --only 03,05 --execute
    python 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py "1-SOURCES/Text/03. ….md" --verify
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

SKILL_DIR = pathlib.Path(__file__).resolve().parent
VAULT = pathlib.Path(os.environ.get("VAULT_ROOT", pathlib.Path.cwd()))
LINTER = pathlib.Path(os.environ.get("LINTER", VAULT / "4-SYSTEM/scripts/linter-root-text/lint_text_input.py"))
PARSER = pathlib.Path(os.environ.get("PARSER", VAULT / "4-SYSTEM/scripts/parser-root-text/parser.py"))
LINT_OUT = LINTER.parent / "output"
PARSE_OUT = PARSER.parent / "output"
STATUS = VAULT / "0-INBOX/library-upload-status.json"
STATUS_SCRIPT = VAULT / "4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py"
LEDGER = pathlib.Path(os.environ.get("LEDGER_PATH", SKILL_DIR / "upload_ledger.json"))
ENV_FILES = [VAULT / ".env", VAULT / "4-SYSTEM/scripts/.env"]
KEY_NAMES = ("api_key", "API_KEY", "WEBUDDHIST_API_KEY")
ID_FIELDS = ("text_id", "edition_id", "toc_id")
# tsheg, shad, head marks, spaces — ignored when comparing titles
TIB_PUNCT_RE = re.compile(r"[\sༀ-༔࿐-࿔]+")
TITLE_TAILS = ("ཞེས་བྱ་བ་བཞུགས་སོ", "ཅེས་བྱ་བ་བཞུགས་སོ", "བཞུགས་སོ", "ཞེས་བྱ་བ", "ཅེས་བྱ་བ")


class ApiError(RuntimeError):
    pass


class Skip(RuntimeError):
    """A guard failed for this file: report it and move on to the next file."""


# ---------------------------------------------------------------- config / http

def load_env():
    env = {}
    for path in ENV_FILES:
        if path.exists():
            for line in path.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env[k.strip().removeprefix("export ").strip()] = v.strip().strip('"').strip("'")
            break
    env.update({k: v for k, v in os.environ.items() if v})
    return env


ENV = load_env()
API_KEY = next((ENV[k] for k in KEY_NAMES if ENV.get(k)), "")
APP = ENV.get("WEBUDDHIST_APP", "webuddhist")
BASE = ENV.get("WEBUDDHIST_API_BASE", "https://library-prod.webuddhist.com").rstrip("/")


def call(method, path, body=None, **params):
    params = {k: v for k, v in params.items() if v is not None}
    url = f"{BASE}{path}" + (f"?{urllib.parse.urlencode(params)}" if params else "")
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json", "X-Application": APP, "X-API-Key": API_KEY}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw = resp.read()
            return json.loads(raw.decode("utf-8")) if raw else None
    except urllib.error.HTTPError as exc:
        if method == "GET" and exc.code == 404:
            return None
        raise ApiError(f"HTTP {exc.code} {method} {path}: {exc.read().decode('utf-8', 'replace')[:600]}") from None
    except urllib.error.URLError as exc:
        raise ApiError(f"network error {method} {path}: {exc.reason}") from None


def get_all(path, **params):
    out, off = [], 0
    while True:
        d = call("GET", path, limit=100, offset=off, **params) or {}
        items = d.get("items", []) if isinstance(d, dict) else d
        out += items
        if not (isinstance(d, dict) and d.get("has_more")) or not items:
            return out
        off += len(items)


# ---------------------------------------------------------------- files

def split_fm(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    if not lines or lines[0].strip() != "---":
        raise Skip("no frontmatter")
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        raise Skip("frontmatter not closed")
    return nl, lines, close


def read_fm(path):
    nl, lines, close = split_fm(path.read_text(encoding="utf-8-sig"))
    fm = {}
    for l in lines[1:close]:
        m = re.match(r"^([A-Za-z_]+)\s*:\s*(.*)$", l)
        if m:
            fm[m.group(1)] = m.group(2).strip().strip('"').strip("'")
    return fm


def patch_fm(path, key, value):
    """Set `key: value` in the frontmatter: replace the line, or insert it after
    the last of text_id/edition_id/toc_id/source. Keeps encoding and line endings."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    nl, lines, close = split_fm(raw.decode("utf-8-sig"))
    for i in range(1, close):
        if re.match(rf"^{key}\s*:", lines[i]):
            lines[i] = f"{key}: {value}"
            break
    else:
        anchor = max((i for i in range(1, close)
                      if re.match(r"^(source|text_id|edition_id|toc_id)\s*:", lines[i])), default=close - 1)
        lines.insert(anchor + 1, f"{key}: {value}")
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + nl.join(lines).encode("utf-8"))
    print(f"    PATCHED {key}: {value}")


def norm_title(t):
    t = TIB_PUNCT_RE.sub("", t or "")
    for tail in TITLE_TAILS:
        tail = TIB_PUNCT_RE.sub("", tail)
        if t.endswith(tail):
            return t[: -len(tail)]
    return t


def load_ledger():
    return json.loads(LEDGER.read_text(encoding="utf-8")) if LEDGER.exists() else {}


def save_ledger(ledger):
    tmp = LEDGER.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, LEDGER)


# ---------------------------------------------------------------- lint / parse / check

def lint_and_parse(src, skip_lint):
    stem = src.stem
    lint_json = LINT_OUT / f"{stem}.lint.json"
    out_dir = PARSE_OUT / stem
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    if not (skip_lint and lint_json.exists()):
        errors = LINT_OUT / f"{stem}.lint.errors.json"
        if errors.exists():
            errors.unlink()
        r = subprocess.run([sys.executable, str(LINTER), str(src)], cwd=VAULT, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or errors.exists() or not lint_json.exists():
            bad = [l.strip() for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l or "FAIL" in l]
            raise Skip("lint failed: " + "; ".join(bad[:4]))
    if not (skip_lint and (out_dir / f"{stem}.edition.json").exists()):
        r = subprocess.run([sys.executable, str(PARSER), str(src), str(lint_json)], cwd=VAULT, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0 or "ERROR" in r.stdout + r.stderr:
            bad = [l.strip() for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l]
            raise Skip("parse failed: " + "; ".join(bad[:4]))
    payloads = {}
    for kind in ("text", "edition", "toc"):
        p = out_dir / f"{stem}.{kind}.json"
        if not p.exists():
            raise Skip(f"parser wrote no {p.name}")
        payloads[kind] = json.loads(p.read_text(encoding="utf-8"))
    for kind in ("yigchungs", "durchens"):
        p = out_dir / f"{stem}.{kind}.json"
        payloads[kind] = json.loads(p.read_text(encoding="utf-8"))[kind] if p.exists() else []
    return payloads


def source_ids(src):
    """Content block IDs of the source, in order (headings excluded)."""
    ids = []
    for l in src.read_text(encoding="utf-8-sig").splitlines():
        if l.lstrip().startswith("#"):
            continue
        m = re.search(r"\s\^([\w-]+)\s*$", l)
        if m:
            ids.append(m.group(1))
    return ids


def check_payloads(src, p):
    problems = []
    text, ed, toc = p["text"], p["edition"], p["toc"]
    for k in ("title", "language", "category_id", "license"):
        if not text.get(k):
            problems.append(f"text.json has no {k}")
    content = ed.get("content", "")
    n = len(content)
    if not content.strip():
        problems.append("edition content is empty")
    if "<small" in content.lower():
        problems.append("edition content still contains <small> tags")
    segs = (ed.get("segmentation") or {}).get("segments", [])
    refs = [s.get("reference") for s in segs]
    if len(refs) != len(set(refs)):
        problems.append("duplicate segment references")
    if refs != source_ids(src):
        problems.append(f"segment references ({len(refs)}) differ from the source's block IDs ({len(source_ids(src))})")
    last = 0
    for s in segs:
        for sp in s["lines"]:
            if not (0 <= sp["start"] <= sp["end"] <= n) or sp["start"] < last:
                problems.append(f"segment {s['reference']}: span {sp} out of range or out of order")
                break
            last = sp["end"]

    def walk(sections):
        for sec in sections:
            sp = sec.get("span", {})
            if not (0 <= sp.get("start", -1) <= sp.get("end", -1) <= n):
                problems.append(f"toc span {sp} out of range")
            walk(sec.get("subsections") or [])
    walk(toc.get("sections", []))
    if len(toc.get("sections", [])) < 1:
        problems.append("toc has no sections")
    for kind in ("yigchungs", "durchens"):
        for y in p[kind]:
            sp = y["span"]
            if not (0 <= sp["start"] < sp["end"] <= n):
                problems.append(f"{kind} span {sp} out of range")
    return problems


def queue_files():
    rows = json.loads(STATUS.read_text(encoding="utf-8"))["results"]
    return {r["file"] for r in rows if r.get("upload") == "queue"}


# ---------------------------------------------------------------- per file

def run_file(src, args, queue, ledger):
    fm = read_fm(src)
    title = fm.get("title", src.stem)
    tid, eid, toc_id = (fm.get(k) or None for k in ID_FIELDS)
    print(f"\n== {src.name}")
    if not tid and src.name not in queue:
        raise Skip("not in the upload queue of 0-INBOX/library-upload-status.json (and no text_id)")

    payloads = lint_and_parse(src, args.skip_lint)
    problems = check_payloads(src, payloads)
    if problems:
        raise Skip("payload checks failed: " + "; ".join(problems[:5]))
    ed = payloads["edition"]
    n_segs = len(ed["segmentation"]["segments"])
    print(f"  payloads: {len(ed['content'])} chars, {n_segs} segments, "
          f"{len(payloads['yigchungs'])} yigchungs, {len(payloads['durchens'])} durchens — checks passed")

    # live, read-only checks
    lang = payloads["text"]["language"]
    if not tid:
        want = norm_title(title)
        hits = [t for t in get_all("/v2/texts", title=title.strip("།་ "), language=lang)
                if any(norm_title(v) == want for v in (t.get("title") or {}).values())]
        if hits:
            raise Skip(f"a live {lang} text already has this title: {', '.join(t['id'] for t in hits)}")
        print(f"  live: no {lang} text with this title ✓")
    else:
        if not call("GET", f"/v2/texts/{tid}"):
            raise Skip(f"frontmatter text_id {tid} does not exist on {BASE}")
        print(f"  live: text {tid} exists ✓")
    have_yig = have_dur = 0
    if eid:
        if not call("GET", f"/v2/editions/{eid}"):
            raise Skip(f"frontmatter edition_id {eid} does not exist on {BASE}")
        have_yig = len(call("GET", f"/v2/editions/{eid}/yigchungs") or [])
        have_dur = len(call("GET", f"/v2/editions/{eid}/durchens") or [])

    plan = [
        ("text", "POST /v2/texts", "skip (text_id present)" if tid else "create"),
        ("edition", f"POST /v2/texts/{tid or '{text_id}'}/editions", "skip (edition_id present)" if eid else "create"),
        ("toc", f"POST /v2/editions/{eid or '{edition_id}'}/table-of-contents", "skip (toc_id present)" if toc_id else "create"),
        ("yigchungs", f"POST /v2/editions/{eid or '{edition_id}'}/yigchungs",
         "none to send" if not payloads["yigchungs"] else (f"skip (edition already has {have_yig})" if have_yig else f"send {len(payloads['yigchungs'])}")),
        ("durchens", f"POST /v2/editions/{eid or '{edition_id}'}/durchens",
         "none to send" if not payloads["durchens"] else (f"skip (edition already has {have_dur})" if have_dur else f"send {len(payloads['durchens'])}")),
    ]
    for step, what, action in plan:
        print(f"  {step:<10} {what:<60} -> {action}")
    if not args.execute:
        return "planned"

    entry = ledger.setdefault(src.name, {})

    def receipt(step, **kw):
        entry.setdefault("log", []).append({"step": step, "ts": _dt.datetime.now().isoformat(timespec="seconds"),
                                            "base": BASE, **kw})
        save_ledger(ledger)

    if not tid:
        tid = call("POST", "/v2/texts", payloads["text"])["id"]
        entry["text_id"] = tid
        receipt("text", text_id=tid)
        patch_fm(src, "text_id", tid)
    if not eid:
        eid = call("POST", f"/v2/texts/{tid}/editions", ed)["id"]
        entry["edition_id"] = eid
        receipt("edition", edition_id=eid, segments=n_segs, chars=len(ed["content"]))
        patch_fm(src, "edition_id", eid)
    if not toc_id:
        res = call("POST", f"/v2/editions/{eid}/table-of-contents", payloads["toc"])
        toc_id = res.get("id") if isinstance(res, dict) else None
        entry["toc_id"] = toc_id
        receipt("toc", toc_id=toc_id)
        patch_fm(src, "toc_id", toc_id)
    for kind, have in (("yigchungs", have_yig), ("durchens", have_dur)):
        items = payloads[kind]
        if items and not have:
            ids = [r["id"] for r in (call("POST", f"/v2/editions/{eid}/{kind}", items) or [])]
            entry[kind] = len(ids)
            receipt(kind, count=len(ids))
            print(f"    {kind}: {len(ids)} created")
    return "uploaded"


def verify_file(src):
    fm = read_fm(src)
    tid, eid = fm.get("text_id"), fm.get("edition_id")
    print(f"\n== {src.name}\n  text_id {tid}  edition_id {eid}  toc_id {fm.get('toc_id')}")
    if not tid:
        print("  not uploaded")
        return
    t = call("GET", f"/v2/texts/{tid}") or {}
    print(f"  text: {t.get('title')} lang={t.get('language')} category={t.get('category_id')} "
          f"tags={t.get('tag_ids')} license={t.get('license')} editions={t.get('editions')}")
    if eid:
        segs = get_all(f"/v2/editions/{eid}/segmentation/segments")
        refs = [s["reference"] for s in segs]
        print(f"  segments: {len(segs)}; references equal the source's block IDs: {refs == source_ids(src)}")
        tocs = call("GET", f"/v2/editions/{eid}/table-of-contents") or []
        print(f"  tocs: {[x.get('id') for x in tocs]}")
        print(f"  yigchungs: {len(call('GET', f'/v2/editions/{eid}/yigchungs') or [])}  "
              f"durchens: {len(call('GET', f'/v2/editions/{eid}/durchens') or [])}")


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*", help="root-text files (default with --queue: the whole upload queue)")
    ap.add_argument("--queue", action="store_true", help="take the files from the upload queue in the status report")
    ap.add_argument("--only", help="with --queue: comma-separated file numbers, e.g. 03,05")
    ap.add_argument("--execute", action="store_true", help="send the requests (default: dry run)")
    ap.add_argument("--skip-lint", action="store_true", help="reuse existing lint/parse output when present")
    ap.add_argument("--verify", action="store_true", help="only GET back what is live for these files")
    ap.add_argument("--no-report", action="store_true", help="do not refresh the status report after --execute")
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not API_KEY:
        sys.exit("no API key: set api_key=… in .env at the vault root (or 4-SYSTEM/scripts/.env)")

    files = [pathlib.Path(f) for f in args.files]
    queue = queue_files() if STATUS.exists() else set()
    if args.queue:
        files += [VAULT / "1-SOURCES/Text" / f for f in sorted(queue)]
    if args.only:
        nums = {n.strip().zfill(2) for n in args.only.split(",")}
        files = [f for f in files if f.name.split(".", 1)[0] in nums]
    if not files:
        sys.exit("no files: pass root-text paths or --queue")

    print(f"library: {BASE}   mode: {'VERIFY' if args.verify else 'EXECUTE' if args.execute else 'DRY RUN'}   files: {len(files)}")
    if args.verify:
        for f in files:
            verify_file(f)
        return 0

    ledger = load_ledger()
    done, skipped = [], []
    try:
        for f in files:
            try:
                done.append((f.name, run_file(f, args, queue, ledger)))
            except Skip as exc:
                skipped.append((f.name, str(exc)))
                print(f"  SKIPPED: {exc}")
    except ApiError as exc:
        print(f"\nSTOPPED on an API error — ids assigned so far are in the files and {LEDGER.name}; re-run to resume.\n  {exc}",
              file=sys.stderr)
        return 1
    finally:
        print(f"\n{'uploaded' if args.execute else 'ready'}: {len(done)}   skipped: {len(skipped)}")
        for name, why in skipped:
            print(f"  skipped {name}: {why}")
        if args.execute and done and not args.no_report and STATUS_SCRIPT.exists():
            print("\nrefreshing the upload status report …")
            subprocess.run([sys.executable, str(STATUS_SCRIPT)], cwd=VAULT,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"}, capture_output=True)
            print(f"  {STATUS.with_suffix('.md').relative_to(VAULT)}")
    if not args.execute:
        print("\ndry run: nothing sent, no file changed. Re-run with --execute after confirmation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
