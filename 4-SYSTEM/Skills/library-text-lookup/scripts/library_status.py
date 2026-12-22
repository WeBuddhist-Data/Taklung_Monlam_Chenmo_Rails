#!/usr/bin/env python3
"""library_status.py — write the upload-status report for every root text.

Read-only against the library; writes one markdown report (and a JSON
sidecar next to it). For each root text in the folder (default
1-SOURCES/Text) it records:

    upload        uploaded      the file's frontmatter carries a live text_id
                  queue         clean: nothing of this text is in the library
                                and no reason against it is recorded
                  don't upload  anything else — the lookup found the text (or
                                one with its title) in the library, or a reason
                                is recorded in the reasons file
    reason        why a text is not uploaded: the human reason from the
                  reasons file when there is one, else the lookup's finding
    library match SAME TEXT / OTHER EDITION / PARTIAL / INSIDE ANOTHER /
                  SAME TITLE ONLY / none — the lookup's verdict
    text          text_id, language (must be bo), translations (count + languages)
    edition       edition id(s), type, segmentation present
    toc           table-of-contents id(s) on the edition
    durchen       number of durchen notes on the edition
    yigchung      number of yigchung marks on the edition

The text_id comes from the file's frontmatter first. Files without one are
matched with lookup_texts.py (Tibetan only); the match is cached in the JSON
sidecar keyed by the file's content, so later runs only re-match files that
changed. --refresh re-matches everything; --no-lookup skips matching.

Re-run after every upload so the report stays current:
    python 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py
    python 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py --refresh
(matching includes the Liturgy content scan by default; --no-deep skips it)
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lookup_texts as lk  # noqa: E402

DEFAULT_SRC = "1-SOURCES/Text"
DEFAULT_OUT = "0-INBOX/library-upload-status.md"
DEFAULT_REASONS = "0-INBOX/library-upload-reasons.json"
DEFAULT_TRANSLATIONS = "1-SOURCES/Translations"
MIGRATION = pathlib.Path("0-INBOX/segment-migration")   # in-place re-cuts of library editions
# human decisions to upload a translation beside the library's own in that language
_DEC = pathlib.Path("0-INBOX/translation-upload-decisions.json")
DECISIONS = {k: v for k, v in json.loads(_DEC.read_text(encoding="utf-8")).items() if not k.startswith("_")} if _DEC.exists() else {}
MATCH_LABEL = {"UPLOADED": "SAME TEXT", "PARTIAL MATCH": "PARTIAL"}
QUEUE, SKIP, DONE = "queue", "don't upload", "uploaded"


def auto_reason(status, m):
    """The lookup's finding, phrased as the reason not to upload."""
    if not m:
        return ""
    ref = f"`{m['id']}` {m['title']}"
    return {
        "SAME TEXT": f"Already in the library as {ref} — near-identical (sim {m['similarity']:.2f}).",
        "OTHER EDITION": f"Another edition is already in the library: {ref} (sim {m['similarity']:.2f}).",
        "PARTIAL": f"Overlaps library text {ref} (sim {m['similarity']:.2f}, coverage {m['coverage']:.2f}).",
        "INSIDE ANOTHER": f"Already contained in library text {ref}.",
        "SAME TITLE ONLY": f"A library text with the same title exists ({ref}), though its content differs.",
    }.get(status, "")


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()[:16]


def edition_details(eid):
    e = lk.get(f"/v2/editions/{eid}") or {}
    seg = lk.get(f"/v2/editions/{eid}/segmentation")
    segments = lk.get_all(f"/v2/editions/{eid}/segmentation/segments") if seg else []
    tocs = lk.get(f"/v2/editions/{eid}/table-of-contents") or []
    durchens = lk.get(f"/v2/editions/{eid}/durchens") or []
    yigchungs = lk.get(f"/v2/editions/{eid}/yigchungs") or []
    return {"id": eid, "type": e.get("type"), "source": e.get("source"),
            "segmentation_id": (seg or {}).get("id"), "segments": len(segments),
            "segment_types": sorted({s.get("type") for s in segments if s.get("type")}),
            "toc_ids": [t.get("id") for t in tocs],
            "durchens": len(durchens), "yigchungs": len(yigchungs)}


def text_details(tid):
    t = lk.fetch_text(tid)
    if not t:
        return None
    langs = []
    for xid in t.get("translations") or []:
        langs.append(lk.fetch_text(xid).get("language") or "?")
    return {"id": tid, "title": lk.show_title(t), "language": t.get("language"),
            "translations": len(t.get("translations") or []), "translation_languages": sorted(set(langs)),
            "editions": [edition_details(eid) for eid in t.get("editions") or []]}


def cell(items, empty="—"):
    items = [str(i) for i in items if i not in (None, "", 0)]
    return "<br>".join(items) if items else empty


def recut_note(num):
    """For a library edition re-cut in place with our text (4-SYSTEM/scripts/segment-migration):
    which of the library's own translations were re-aligned, and how many pairs each kept."""
    d = MIGRATION / num
    log_path = d / "recut-log.json"
    if not log_path.exists():
        return None
    log = json.loads(log_path.read_text(encoding="utf-8"))
    if not log.get("finished"):
        return f"Re-cut of the library edition started but not finished — see `{log_path.as_posix()}`."
    snap = json.loads((d / "library-snapshot.json").read_text(encoding="utf-8"))
    plan = json.loads((d / "segment-map.planned.json").read_text(encoding="utf-8"))
    mapped = {r["old_segment_id"] for r in plan["segment"] if r["new_reference"]}
    lang_of = {e: t["language"] for t in snap["translations"] for e in t.get("editions") or []}
    parts = []
    for c in snap["alignment_contexts"]:
        root_is_source = c["aligned_edition_id"] == snap["critical_edition_id"]
        other = c["target_edition_id"] if root_is_source else c["aligned_edition_id"]
        side = "source_segment_id" if root_is_source else "target_segment_id"
        kept = sum(1 for p in c["pairs"] if p[side] in mapped)
        parts.append(f"{lang_of.get(other, 'text ' + (c['target_text_id'] if root_is_source else c['aligned_text_id']))} {kept}/{len(c['pairs'])}")
    langs = sorted({lang_of[e] for e in lang_of})
    others = [l for l in langs if l != "en"]
    override = d / "realign-override.json"
    if override.exists():
        ov = json.loads(override.read_text(encoding="utf-8"))
        ctx = ov["contexts"]
        return (f"Re-cut in place with our text on {log['finished'][:10]} — same text and edition id; old → new segment ids in "
                f"`segment-migration/{num}/segment_map_{num}.json`. Every edition aligned to it was re-aligned to our blocks "
                f"by content (`segment-migration/{num}/realign-report.md`): translations through their old pairs, "
                f"commentaries by transclusion (each segment to the block it comments on). Pairs before → after: "
                + "; ".join(f"{c['label'].split(' — ')[0]} {c['label'].split(' — ')[-1][:40]} {c['old_pairs']} → {len(c['pairs'])}" for c in ctx)
                + f". Our blocks with no counterpart in the library's old text ({', '.join(ov.get('ours_only') or []) or 'none'}) "
                  "have no translation or commentary aligned.")
    return (f"Re-cut in place with our text on {log['finished'][:10]} — same text and edition id; old → new segment ids in "
            f"`segment-migration/{num}/segment_map_{num}.json`. The library's own translations "
            f"({', '.join(langs)}{' — not only English: ' + ', '.join(others) if others else ''}) were made from its earlier "
            f"wording and re-aligned through the 1:1 map (pairs kept: {', '.join(parts)}). "
            f"Their alignment needs proper fixing: our segments without an old partner "
            f"({', '.join(plan['new_without_old']) or 'none'}) have no translation, and dropped pairs are unaligned.")


def translation_rows(rows, tdir):
    """One row per translation. Its upload state follows its root text: queued once the
    root is uploaded, held back with the root's reason while the root is not."""
    by_file = {r["file"]: r for r in rows}
    out = []
    for f in lk.collect([tdir]):
        fm, _ = lk.read_note(f)
        root = by_file.get(pathlib.Path(fm.get("root_text", "")).name)
        tr = {"file": f.name, "num": f.name.split(".", 1)[0], "title": fm.get("title") or f.stem,
              "root_file": root["file"] if root else None, "text": None, "notes": [],
              "root_text_id": (root.get("text") or {}).get("id") if root and root["upload"] == DONE else None}
        try:
            if fm.get("text_id"):
                tr["text"] = text_details(fm["text_id"])
                tr["upload"], tr["reason"] = (DONE, "") if tr["text"] else (SKIP, f"frontmatter text_id `{fm['text_id']}` does not exist in the library")
            elif root is None:
                tr["upload"], tr["reason"] = SKIP, f"root_text `{fm.get('root_text')}` does not resolve to a root text"
            elif (root["upload"] == DONE and (fm.get("lang_tag") or "") in ((root.get("text") or {}).get("translation_languages") or [])
                  and (DECISIONS.get(tr["num"]) or {}).get("allow_language") == fm.get("lang_tag")):
                # a human decided this translation goes up beside the library's own (translation-upload-decisions.json)
                tr["upload"], tr["reason"] = QUEUE, ""
                tr["notes"].append(f"The library text `{root['text']['id']}` already has a `{fm['lang_tag']}` translation; "
                                   f"ours is queued beside it by decision ({DECISIONS[tr['num']]['decided']}): "
                                   f"{DECISIONS[tr['num']]['why']}")
            elif root["upload"] == DONE and (fm.get("lang_tag") or "") in ((root.get("text") or {}).get("translation_languages") or []):
                # the root is a library text that already carries a translation in this language
                tr["upload"] = SKIP
                tr["reason"] = (f"The library text `{root['text']['id']}` already has a `{fm['lang_tag']}` translation, "
                                "aligned to its edition — uploading ours would add a second one.")
            elif root["upload"] == DONE:
                tr["upload"], tr["reason"] = QUEUE, ""
            else:
                tr["upload"] = SKIP
                tr["reason"] = f"Root text #{root['num']} is not uploaded ({root['upload']}): {root['reason']}"
        except lk.ApiError as exc:
            tr["upload"], tr["reason"] = SKIP, f"lookup failed: {exc}"
        out.append(tr)
        print(f"  T{tr['num']:>3}  {tr['upload']:<13} {(tr['text'] or {}).get('id') or ''}")
    return out


def render_translations(trows, tdir):
    counts = {}
    for r in trows:
        counts[r["upload"]] = counts.get(r["upload"], 0) + 1
    out = [
        "",
        "## Translations",
        "",
        f"From `{tdir}`. A translation follows its root text: it is **queued** once the root is uploaded "
        "(it is uploaded as a translation of the root's live text), and held back while the root is.",
        "",
        f"**Upload queue: {counts.get(QUEUE, 0)}** · don't upload: {counts.get(SKIP, 0)} · uploaded: {counts.get(DONE, 0)}",
        "",
        "| # | Translation | Upload | Reason | Root text_id | text_id | Edition | Segmentation | TOC |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in trows:
        t = r.get("text") or {}
        eds = t.get("editions") or []
        upload = f"**{r['upload']}**" if r["upload"] == QUEUE else r["upload"]
        out.append("| " + " | ".join([
            r["num"], f"[[{tdir}/{r['file'][:-3]}\\|{r['title']}]]", upload,
            r["reason"].replace("|", "\\|") or "—",
            f"`{r['root_text_id']}`" if r.get("root_text_id") else "—",
            f"`{t['id']}`" if t.get("id") else "—",
            cell([f"`{e['id']}` ({e['type']})" for e in eds]),
            cell([f"{e['segments']} ({'/'.join(e['segment_types'])})" if e["segmentation_id"] else "no" for e in eds]),
            cell([", ".join(f"`{x}`" for x in e["toc_ids"]) or "no" for e in eds])]) + " |")
    return out


def render(rows, src, args, trows=None):
    now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    counts = {}
    for r in rows:
        counts[r["upload"]] = counts.get(r["upload"], 0) + 1
    out = [
        "---",
        "title: Library upload status — root texts",
        f"generated: {now}",
        f"library: {lk.BASE}",
        "language: bo",
        "generator: 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py",
        "---",
        "",
        "# Library upload status — root texts",
        "",
        f"Generated {now} from `{src}` against `{lk.BASE}` (Tibetan texts only). "
        "**Do not edit by hand** — re-run the generator after every upload:",
        "",
        "```bash",
        "python 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py",
        "```",
        "",
        f"**Upload queue: {counts.get(QUEUE, 0)}** · don't upload: {counts.get(SKIP, 0)} · "
        f"uploaded: {counts.get(DONE, 0)}",
        "",
        "| Upload | Meaning |",
        "|---|---|",
        "| **queue** | clean — nothing of this text is in the library; upload it |",
        "| don't upload | the library already has this text in some form (see Library match), or a reason is recorded in "
        f"`{args.reasons}` |",
        "| uploaded | the file's frontmatter carries this live `text_id` |",
        "",
        "| Library match | Meaning |",
        "|---|---|",
        "| SAME TEXT | a near-verbatim copy is in the library |",
        "| OTHER EDITION | the same work in another edition (variant spellings, different opening/closing lines) |",
        "| INSIDE ANOTHER | the text appears only inside a larger compilation |",
        "| PARTIAL | substantial overlap |",
        "| SAME TITLE ONLY | a text with the same title, but different content |",
        "",
        "Columns from *text_id* on describe the library text that was matched (or, once uploaded, ours).",
        "",
        "| # | Root text | Upload | Reason | Library match | text_id | Edition | Segmentation | TOC | Durchen | Yigchung | Translations | Match score |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        t = r.get("text") or {}
        eds = t.get("editions") or []
        link = f"[[{src}/{r['file'][:-3]}\\|{r['title']}]]"
        trans = (f"{t['translations']} ({', '.join(t['translation_languages'])})"
                 if t.get("translations") else "—")
        score = (f"sim {r['match']['similarity']:.2f} · cov {r['match']['coverage']:.2f}"
                 if r.get("match") else ("frontmatter" if r["upload"] == DONE else "—"))
        upload = f"**{r['upload']}**" if r["upload"] == QUEUE else r["upload"]
        library_match = r["status"] if r["status"] not in ("UPLOADED", "not uploaded") else "—"
        out.append("| " + " | ".join([
            r["num"], link, upload, r["reason"].replace("|", "\\|") or "—", library_match,
            f"`{t['id']}`" if t.get("id") else "—",
            cell([f"`{e['id']}` ({e['type']})" for e in eds]),
            cell([f"{e['segments']} ({'/'.join(e['segment_types'])})" if e["segmentation_id"] else "no" for e in eds]),
            cell([", ".join(f"`{x}`" for x in e["toc_ids"]) or "no" for e in eds]),
            cell([e["durchens"] or "0" for e in eds]),
            cell([e["yigchungs"] or "0" for e in eds]),
            trans, score]) + " |")
    if trows is not None:
        out += render_translations(trows, args.translations)
    # every held-back text gets its lookup scores, then the recorded evidence when there is one
    held = [r for r in rows if r["upload"] == SKIP]
    if held:
        out += ["", f"## Evidence — why these {len(held)} are held back", "",
                "Scores compare the file with the matched library edition on Tibetan syllables: "
                "**similarity** = sequence match of the two texts (tolerates spelling variants); "
                "**coverage** = share of the file found in the library text; "
                "**reverse** = share of the library text found in the file.", ""]
        if (pathlib.Path(args.out).parent / "held-back-comparison.md").exists():
            out += ["Metadata and segmentation (lines per segment, stanza or line) set against the library: "
                    "[held-back-comparison](held-back-comparison.md), written by `compare_held_back.py`.", ""]
        for r in held:
            m = r.get("match") or {}
            scores = (f"`{m['id']}` {m['title']} · {r['status']} · similarity **{m['similarity']:.2f}** · "
                      f"coverage **{m['coverage']:.2f}** · reverse **{m['reverse']:.2f}**" if m
                      else "; ".join(r.get("notes") or []) or "no lookup match")
            out.append(f"- **{r['num']}** — {scores}" + (f"<br>{r['verified']}" if r.get("verified") else ""))
    notes = [r for r in rows if r.get("notes")]
    if notes:
        out += ["", "## Notes", ""]
        for r in notes:
            for n in r["notes"]:
                out.append(f"- **{r['num']}** — {n}")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=DEFAULT_SRC, help=f"folder of root texts (default {DEFAULT_SRC})")
    ap.add_argument("--out", default=DEFAULT_OUT, help=f"report path (default {DEFAULT_OUT})")
    ap.add_argument("--reasons", default=DEFAULT_REASONS,
                    help=f"human reasons not to upload, keyed by file number (default {DEFAULT_REASONS})")
    ap.add_argument("--translations", default=DEFAULT_TRANSLATIONS,
                    help=f"folder of translations, reported after the root texts (default {DEFAULT_TRANSLATIONS}; '' to skip)")
    ap.add_argument("--refresh", action="store_true", help="re-match every file without a text_id, ignoring the cache")
    ap.add_argument("--no-lookup", action="store_true", help="use frontmatter text_ids only")
    # deep is the default: some matches (e.g. a text filed under an unrelated title) are only
    # found by scanning content, and a re-match after a frontmatter edit must not get weaker
    ap.add_argument("--deep", nargs="?", const=lk.LITURGY_CATEGORY, default=lk.LITURGY_CATEGORY, metavar="CATEGORY_ID",
                    help="matching also scans every Tibetan text in this category (default: Liturgy)")
    ap.add_argument("--no-deep", dest="deep", action="store_const", const=None, help="skip the content scan")
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not lk.API_KEY:
        sys.exit("no API key: set api_key=… in .env at the vault root (or 4-SYSTEM/scripts/.env)")
    src = pathlib.Path(args.src)
    files = lk.collect([src])
    if not files:
        sys.exit(f"no markdown files in {src}")
    out = pathlib.Path(args.out)
    sidecar = out.with_suffix(".json")
    cache = {}
    if sidecar.exists() and not args.refresh:
        cache = {r["file"]: r for r in json.loads(sidecar.read_text(encoding="utf-8")).get("results", [])}
    reasons_path = pathlib.Path(args.reasons)
    reasons = {}
    if reasons_path.exists():
        reasons = {k: v for k, v in json.loads(reasons_path.read_text(encoding="utf-8")).items()
                   if not k.startswith("_")}

    lib = None
    rows = []
    for f in files:
        fm, _ = lk.read_note(f)
        row = {"file": f.name, "num": f.name.split(".", 1)[0], "title": fm.get("title") or f.stem,
               "digest": digest(f), "status": "not uploaded", "text": None, "match": None, "notes": []}
        try:
            tid = fm.get("text_id") or None
            if tid:
                row["text"] = text_details(tid)
                if not row["text"]:
                    row["status"] = "ERROR"
                    row["notes"].append(f"frontmatter text_id `{tid}` does not exist in the library")
                else:
                    row["status"] = "UPLOADED"
                    if fm.get("edition_id") and fm["edition_id"] not in [e["id"] for e in row["text"]["editions"]]:
                        row["notes"].append(f"frontmatter edition_id `{fm['edition_id']}` is not an edition of `{tid}`")
            elif not args.no_lookup:
                prev = cache.get(f.name)
                if prev and prev.get("digest") == row["digest"] and "match" in prev:
                    match = prev["match"]
                else:
                    if lib is None:
                        print("loading the Tibetan catalogue for matching…")
                        lib = lk.Library("bo", args.deep)
                    best = lk.check(f, lib)["best"]
                    match = None
                    if best and best["verdict"] != "not found":
                        match = {k: best[k] for k in ("id", "title", "edition_id", "verdict", "similarity", "coverage", "reverse")}
                row["match"] = match
                if match:
                    row["status"] = MATCH_LABEL.get(match["verdict"], match["verdict"])
                    # a same-title text is a different work: keep its id out of the columns
                    if row["status"] != "SAME TITLE ONLY":
                        row["text"] = text_details(match["id"])
            if row["text"] and row["text"]["language"] != "bo":
                row["notes"].append(f"library text language is `{row['text']['language']}`, not bo")
        except lk.ApiError as exc:
            row["status"] = "ERROR"
            row["notes"].append(str(exc))

        # only a clean text joins the queue; anything found, recorded or unresolved is held back
        given = reasons.get(row["num"]) or {}
        if row["status"] == "UPLOADED":
            row["upload"], row["reason"] = DONE, ""
        elif row["status"] == "not uploaded" and not given:
            row["upload"], row["reason"] = QUEUE, ""
        else:
            row["upload"] = SKIP
            row["reason"] = (given.get("reason") or auto_reason(row["status"], row["match"])
                             or ("Lookup failed — re-run before uploading." if row["status"] == "ERROR" else ""))
            row["verified"] = given.get("verified")
        note = recut_note(row["num"])          # whether or not the file carries its ids yet
        if note:
            row["notes"].append(note)
        rows.append(row)
        print(f"  {row['num']:>3}  {row['upload']:<13} {row['status']:<15} {(row['text'] or {}).get('id') or ''}")

    trows = None
    if args.translations and pathlib.Path(args.translations).is_dir():
        print("translations:")
        trows = translation_rows(rows, pathlib.Path(args.translations))

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(rows, src.as_posix(), args, trows), encoding="utf-8")
    sidecar.write_text(json.dumps({"generated": _dt.datetime.now().isoformat(timespec="seconds"),
                                   "base": lk.BASE, "results": rows, "translations": trows or []},
                                  ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
    print(f"\nreport: {out}\nsidecar: {sidecar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
