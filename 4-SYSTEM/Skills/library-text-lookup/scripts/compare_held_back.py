#!/usr/bin/env python3
"""Compare every held-back root text with the library text it matched.

For each root the status report marks "don't upload" with a library match, this
puts our side (the file's frontmatter and the parser's payloads) next to the
library's (text, editions, segments) and writes 0-INBOX/held-back-comparison.md:

  - metadata   — title, alt titles, category, tags, license, BDRC id, authors,
                 translations, and each edition's type / source / colophon
  - segments   — how many, of which type, how many lines each (one line, a
                 four-line stanza, …), the reference scheme, how many of our
                 lines and segments occur identically in the library edition

Read-only against the API. Our payloads come from the vault's linter and parser
(output folders only), run through root-text-upload's lint_and_parse.

    python -X utf8 4-SYSTEM/Skills/library-text-lookup/scripts/compare_held_back.py
"""
import argparse
import collections
import datetime
import difflib
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[3]
STATUS = VAULT / "0-INBOX/library-upload-status.json"
OUT = VAULT / "0-INBOX/held-back-comparison.md"
SKIP = "don't upload"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lk = load("lk", HERE / "lookup_texts.py")
ur = load("ur", VAULT / "4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py")


def read_fm(path):
    text = path.read_text(encoding="utf-8")
    fm = {}
    if text.startswith("---"):
        for line in text.split("---", 2)[1].splitlines():
            m = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
            if m:
                fm[m.group(1)] = m.group(2).strip().strip('"')
    return fm


def bo(v):
    """A title-like value as plain text."""
    if not v:
        return "—"
    if isinstance(v, list):
        return "; ".join(bo(x) for x in v) or "—"
    if isinstance(v, dict):
        return v.get("bo") or v.get("en") or next(iter(v.values()), "—")
    return str(v)


def key(s):
    """Line/segment text reduced to its letters, for an identity test."""
    return re.sub(r"[\s།༄༅༎༏༔་ ]+", "", s)


def seg_texts(content, segs):
    return [[content[l["start"]:l["end"]] for l in s["lines"]] for s in segs]


def verse_lines(lines):
    """Metrical lines in a segment: pieces closed by a double shad (། །), whatever the line spans say."""
    text = " ".join(lines)
    return len([p for p in re.split(r"།\s*།", text) if key(p)])


def shape(segs):
    """'60 × 4 lines, 4 × 1 line, 2 × 6 lines' — most common first."""
    c = collections.Counter(len(s["lines"]) for s in segs)
    return ", ".join(f"{n} × {k} line{'s' if k != 1 else ''}" for k, n in c.most_common())


def kind(segs, texts):
    """How a segment is cut: a stanza over several line spans, a stanza on one span, or a single line / paragraph."""
    labels = []
    for s, t in zip(segs, texts):
        spans, vl = len(s["lines"]), verse_lines(t)
        if spans >= 2:
            labels.append(f"{spans}-line stanza")
        elif vl >= 2:
            labels.append("stanza on one line")
        elif s.get("type") == "verse" and t and re.search(r"།\s*།\s*$", t[0]):
            labels.append("one verse line")
        else:
            labels.append("prose paragraph / line")
    c = collections.Counter(labels)
    (k, n), = c.most_common(1)
    return f"{k} per segment" + ("" if n / len(labels) >= 0.9 else f" ({n} of {len(labels)})")


def overlap(ours, theirs):
    """Share of `ours` items found among `theirs` (multiset)."""
    pool = collections.Counter(theirs)
    hit = 0
    for x in ours:
        if pool[x] > 0:
            pool[x] -= 1
            hit += 1
    return hit, len(ours)


def close(ours, theirs, at=0.8):
    """Share of `ours` items with a library item at least `at` similar (spelling variants tolerated)."""
    hit = 0
    for x in ours:
        sm = difflib.SequenceMatcher(None, b=x, autojunk=False)
        for y in theirs:
            sm.set_seq1(y)
            if sm.real_quick_ratio() >= at and sm.quick_ratio() >= at and sm.ratio() >= at:
                hit += 1
                break
    return hit, len(ours)


def pct(h, n):
    return f"{h}/{n} ({100 * h / n:.0f}%)" if n else "—"


def same_title(a, b):
    """Titles equal once the closing shad and spaces are ignored."""
    return a != "—" and b != "—" and key(a) == key(b)


def example(lines, width=70):
    out = [l.strip() for l in lines[:6]]
    return "<br>".join((l[:width] + "…") if len(l) > width else l for l in out)


def first_stanza(texts):
    return next((t for t in texts if len(t) >= 2), texts[0] if texts else [])


def compare(row, cats, tags):
    src = next((VAULT / "1-SOURCES/Text").glob(f"{row['num']}.*.md"))
    fm = read_fm(src)
    p = ur.lint_and_parse(src, skip_lint=True)
    ed = p["edition"]
    our_segs = ed["segmentation"]["segments"]
    our_texts = seg_texts(ed["content"], our_segs)

    lib_id = row["match"]["id"]
    t = lk.get(f"/v2/texts/{lib_id}")
    langs = []
    for tid in t.get("translations") or []:
        langs.append((lk.get(f"/v2/texts/{tid}") or {}).get("language") or "?")
    cat = lambda i: f"{cats.get(i, '?')} (`{i}`)" if i else "—"
    tag = lambda ids: "<br>".join(f"{tags.get(i, '?')} (`{i}`)" for i in ids) if ids else "—"
    authors = "; ".join(f"{bo(c.get('name'))} ({c.get('role')})" for c in t.get("contributions") or []) or "—"
    our_tags = re.findall(r"[A-Za-z0-9_-]{15,}", fm.get("tag_ids", ""))
    meta = [
        ("title", fm.get("title", "—"), bo(t.get("title"))),
        ("alt_titles", fm.get("alt_titles", "—").strip("[]\"") or "—", bo(t.get("alt_titles"))),
        ("category", cat(fm.get("category_id")), cat(t.get("category_id"))),
        ("tags", tag(our_tags), tag(t.get("tag_ids") or [])),
        ("license", fm.get("license", "—"), t.get("license") or "—"),
        ("bdrc", fm.get("bdrc_work_id") or fm.get("bdrc") or "—", t.get("bdrc") or "—"),
        ("authors / contributions", fm.get("author") or (f"compiler: {fm['compiler']}" if fm.get("compiler") else "—"), authors),
        ("translations", "en (in `1-SOURCES/Translations/`, not uploaded)", ", ".join(sorted(langs)) or "—"),
    ]

    editions = []
    for eid in t.get("editions") or []:
        e = lk.get(f"/v2/editions/{eid}") or {}
        content = lk.get(f"/v2/editions/{eid}/content") or ""
        segs = lk.get_all(f"/v2/editions/{eid}/segmentation/segments")
        texts = seg_texts(content, segs)
        our_l, lib_l = [key(l) for s in our_texts for l in s], [key(l) for s in texts for l in s]
        our_s, lib_s = [key("".join(s)) for s in our_texts], [key("".join(s)) for s in texts]
        editions.append({"id": eid, "meta": e, "segs": segs, "texts": texts,
                         "line_hit": overlap(our_l, lib_l), "line_close": close(our_l, lib_l),
                         "seg_hit": overlap(our_s, lib_s), "seg_close": close(our_s, lib_s)})
    our_meta = ed.get("metadata", {})
    return {"row": row, "src": src, "fm": fm, "meta": meta, "our_segs": our_segs, "our_texts": our_texts,
            "our_meta": our_meta, "lib": t, "editions": editions}


def mark(field, a, b):
    """'' when equal, ≈ when only the closing shad / spacing differs, ⚑ otherwise."""
    if a == b:
        return ""
    if field in ("title", "alt_titles") and same_title(a, b):
        return " ≈"
    return " ⚑"


def short(url, n=60):
    return url if not url or len(url) <= n else url[:n] + "…"


def render(results):
    today = datetime.date.today().isoformat()
    out = ["---", "title: Held-back texts — our files vs the library", f"generated: {today}",
           "generator: 4-SYSTEM/Skills/library-text-lookup/scripts/compare_held_back.py", "---", "",
           "# Held-back texts — our files vs the library", "",
           f"Generated {today}. For every root text held back in "
           "[library-upload-status](library-upload-status.md), our file is set against the library text it matched: "
           "first the metadata (our frontmatter vs the library's text and edition records), then the segmentation "
           "(how the text is cut into segments, and how many lines each segment holds). "
           "Read-only: nothing was changed in the library or in the files.", "",
           "**How to read the segmentation columns**", "",
           "- **Line spans** — a segment is stored as a list of line spans. Ours follow the file: one block = one segment, one line of the block = one span.",
           "- **Verse lines** — the metrical lines actually in the text, counted at each double *shad* (`། །`). "
           "A stanza can sit on four spans (one per verse line) or squeezed onto one span; this count is the same either way.",
           "- **Cut** — the usual shape of a segment: *4-line stanza* (a quatrain over four spans), *stanza on one line* "
           "(a quatrain on a single span), *one verse line*, or *prose paragraph / line*. A count in brackets means not every segment has that shape.",
           "- **Lines found** — how many of our line spans occur in the library edition, *exact* (letter for letter, spaces, *tsheg* and *shad* ignored) "
           "and *close* (≥ 80 % similar, so spelling variants still count). Low *close* means the line breaks fall in different places.",
           "- **Segments found** — the same test on whole segments: does the library segment start and end where ours does?", "",
           "## Summary", "",
           "| # | Library edition | Segments ours / library | Verse lines ours / library | Our cut | Library cut | Lines found exact · close | Segments found exact · close |",
           "|---|---|---|---|---|---|---|---|"]
    for r in results:
        our_vl = sum(verse_lines(t) for t in r["our_texts"])
        for i, e in enumerate(r["editions"]):
            first = i == 0
            lib_vl = sum(verse_lines(t) for t in e["texts"])
            out.append(
                f"| {r['row']['num'] if first else ''} | `{e['id']}` ({e['meta'].get('type') or '?'}) | "
                f"{len(r['our_segs'])} / {len(e['segs'])} | {our_vl} / {lib_vl} | "
                f"{kind(r['our_segs'], r['our_texts']) if first else '″'} | "
                f"{kind(e['segs'], e['texts']) if e['segs'] else '—'} | "
                f"{pct(*e['line_hit'])} · {pct(*e['line_close'])} | {pct(*e['seg_hit'])} · {pct(*e['seg_close'])} |")
    out += ["", "## Metadata — what differs", "",
            "Fields where our frontmatter and the library record differ (⚑), or differ only by the closing *shad* (≈). "
            "The full side-by-side is under each text below. *translations* is left out here: ours exist only as files.", ""]
    for r in results:
        diffs = [f"{f}{mark(f, a, b)}" for f, a, b in r["meta"] if a != b and f != "translations"]
        out.append(f"- **{r['row']['num']}** — " + (", ".join(diffs) if diffs else "no difference"))

    for r in results:
        lib = r["lib"]
        out += ["", f"## {r['row']['num']} — {r['fm'].get('title', '')}", "",
                f"Our file: [[{r['src'].relative_to(VAULT).as_posix()[:-3]}]] · library: `{lib['id']}` {bo(lib.get('title'))} · "
                f"match: {r['row'].get('status')} — {r['row'].get('reason') or ''}", "",
                "| Field | Our frontmatter | Library |", "|---|---|---|"]
        for f, a, b in r["meta"]:
            out.append(f"| {f}{mark(f, a, b)} | {a} | {b} |")
        for e in r["editions"]:
            m = e["meta"]
            out.append(f"| edition `{e['id']}` | type {r['our_meta'].get('type', '—')}, source {r['our_meta'].get('source', '—')} | "
                       f"type {m.get('type') or '—'}, source {short(m.get('source')) or '—'}"
                       + (f", colophon {m['colophon'][:60]}…" if m.get("colophon") else "")
                       + (f", incipit {bo(m.get('incipit_title'))}" if m.get("incipit_title") else "") + " |")
        out += ["", "| Segmentation | Ours | " + " | ".join(f"Library `{e['id']}` ({e['meta'].get('type') or '?'})" for e in r["editions"]) + " |",
                "|---|---|" + "---|" * len(r["editions"])]
        types = lambda segs: ", ".join(f"{n} {k}" for k, n in collections.Counter(s.get("type") for s in segs).most_common())
        refs = lambda segs: f"`{segs[0]['reference']}` … `{segs[-1]['reference']}`" if segs else "—"
        vl = lambda texts: str(sum(verse_lines(t) for t in texts))
        rows = [
            ("segments", str(len(r["our_segs"])), [str(len(e["segs"])) for e in r["editions"]]),
            ("cut", kind(r["our_segs"], r["our_texts"]), [kind(e["segs"], e["texts"]) if e["segs"] else "—" for e in r["editions"]]),
            ("line spans per segment", shape(r["our_segs"]), [shape(e["segs"]) if e["segs"] else "—" for e in r["editions"]]),
            ("line spans in all", str(sum(len(s["lines"]) for s in r["our_segs"])), [str(sum(len(s["lines"]) for s in e["segs"])) for e in r["editions"]]),
            ("verse lines (at `། །`)", vl(r["our_texts"]), [vl(e["texts"]) for e in r["editions"]]),
            ("segment types", types(r["our_segs"]), [types(e["segs"]) or "—" for e in r["editions"]]),
            ("references", refs(r["our_segs"]), [refs(e["segs"]) for e in r["editions"]]),
            ("our lines found — exact", "—", [pct(*e["line_hit"]) for e in r["editions"]]),
            ("our lines found — close", "—", [pct(*e["line_close"]) for e in r["editions"]]),
            ("our segments found — exact", "—", [pct(*e["seg_hit"]) for e in r["editions"]]),
            ("our segments found — close", "—", [pct(*e["seg_close"]) for e in r["editions"]]),
            ("first segment of 2+ spans", example(first_stanza(r["our_texts"])), [example(first_stanza(e["texts"])) if e["texts"] else "—" for e in r["editions"]]),
        ]
        for name, ours, libs in rows:
            out.append(f"| {name} | {ours} | " + " | ".join(libs) + " |")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated numbers, e.g. 25,28")
    ap.add_argument("--out", type=pathlib.Path, default=OUT)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    side = json.loads(STATUS.read_text(encoding="utf-8-sig"))
    rows = [r for r in side["results"] if r.get("upload") == SKIP and (r.get("match") or {}).get("id")]
    if args.only:
        want = {n.strip().zfill(2) for n in args.only.split(",")}
        rows = [r for r in rows if r["num"] in want]
    cats = {c["id"]: bo(c.get("title")) if not isinstance(c.get("title"), dict) else c["title"].get("en") or bo(c["title"])
            for c in lk.get("/v2/categories") or []}
    tags = {t["id"]: (t.get("title") or {}).get("en") or bo(t.get("title")) for t in lk.get("/v2/tags") or []}
    results = []
    for row in rows:
        print(f"  {row['num']} vs {row['match']['id']} …")
        results.append(compare(row, cats, tags))
    args.out.write_text(render(results), encoding="utf-8")
    print(f"wrote {args.out.relative_to(VAULT) if args.out.is_relative_to(VAULT) else args.out}  ({len(results)} texts)")


if __name__ == "__main__":
    main()
