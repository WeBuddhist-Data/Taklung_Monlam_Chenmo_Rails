#!/usr/bin/env python3
"""Re-align every edition that hangs off a re-cut root to our new blocks, by content (offline).

The 1:1 segment map keeps a dependent's pair only when its old root segment has a single
successor. When our blocks are finer than the library's (one old segment → several of our
blocks), most pairs would be lost. This step re-derives every pair instead:

  1. Which of our blocks holds each old root segment's text: the two texts are aligned
     syllable by syllable (map_segments.overlap); a block at least half of whose syllables
     are old text belongs to every old segment that supplies a quarter of it (one block can
     join two old segments), provided enough of its syllables (ATTESTED_MIN) occur, in
     runs of two or more, in those segments' text. Our own additions (an extra homage, closing liturgy) belong
     to none.
  2. Each old pair (dependent segment, old root segment) becomes a pair with every block
     that old segment now spans.
  3. Transclusion, for a dependent in the root's language (a Tibetan commentary): each
     segment is aligned only to the block(s) it actually comments on. This step writes
     <edition_id>.transclusion-task.md (every segment with its candidate blocks); an
     isolated agent reads it and writes <edition_id>.transclusion.json
     {"<segment ref>": {"blocks": ["1-25", …], "why": "…"}}, which a re-run then uses —
     each choice must be a non-empty subset of the candidates (or a block the segment
     quotes almost whole, QUOTE_OUTSIDE — where the old alignment pointed elsewhere), else
     the segment keeps all of them. Until that file exists, a segment that quotes the wording of some blocks
     (QUOTE_MIN) is narrowed to those. A translation keeps every block of its passage.

Pairs whose old root segment has no counterpart in our file (a title line or a colophon
our edition does not carry) are dropped and listed.

Reads <NN>/library-snapshot.json, <NN>/dependents/*.json (download_dependents.py) and the
parser's edition payload of our root. Writes, never touching the library:

  <NN>/realign-override.json               the pairs recut_edition.py puts for each context
  <NN>/realign-report.md                   per dependent: pairs before / after, narrowed by
                                           quotation, dropped, our blocks with no pair
  <NN>/dependents/<edition_id>.transcluded.md   the dependent's text with a transclusion
                                           `![[1-SOURCES/Text/<root>.md#^N-n]]` above each
                                           segment, for review

    python -X utf8 4-SYSTEM/scripts/segment-migration/realign_dependents.py --only 35
"""
import argparse
import difflib
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[2]
OUT = VAULT / "0-INBOX/segment-migration"

spec = importlib.util.spec_from_file_location("ms", HERE / "map_segments.py")
ms = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ms)

QUOTE_MIN = 0.6        # share of a block's syllables a segment must quote to be narrowed to it
QUOTE_OUTSIDE = 0.9    # an agent may pick a block outside the candidates only if the segment quotes this much of it
ATTESTED_MIN = 0.35   # share of a block's syllables that must occur in its old segment(s); #35: a
                       # transliterated Sanskrit title scores 0.44, a closing prayer loosely aligned
                       # with the library's colophon 0.22, every sūtra block 0.5 or more


def syl(text):
    return ms.SYL.findall(text)


def quoted(block_syl, seg_syl):
    """Share of a block's syllables found, in runs of two or more, in a segment's text."""
    if not block_syl:
        return 0.0
    sm = difflib.SequenceMatcher(None, block_syl, seg_syl, autojunk=False)
    return sum(m.size for m in sm.get_matching_blocks() if m.size >= 2) / len(block_syl)


def write_task(path, dep, cands_of, seg_text, new_segs, new_text, link_base):
    """The transclusion task for one commentary: each aligned segment with its candidate blocks."""
    title = next(iter((dep.get("title") or {}).values()), "")
    md = [f"# Transclusion task — {title}", "",
          f"Commentary edition `{dep['edition_id']}`; root `{link_base}`.",
          "For each commentary segment below, the candidates are the root blocks of the passage the",
          "library aligned it to. Choose the block(s) this segment actually comments on.", ""]
    for ref, cands in cands_of.items():
        md += [f"## segment {ref}", "", seg_text.get(ref, ""), "", "Candidates:", ""]
        md += [f"- `{new_segs[n]['reference']}` {new_text[n]}" for n in cands]
        md.append("")
    path.write_text("\n".join(md), encoding="utf-8")


def realign(num):
    d = OUT / num
    snap = json.loads((d / "library-snapshot.json").read_text(encoding="utf-8"))
    eid = snap["critical_edition_id"]
    root_src = next((VAULT / "1-SOURCES/Text").glob(f"{num}.*.md"))
    link_base = root_src.relative_to(VAULT).as_posix()
    out_dir = ms.root_payload_dir(num)
    ed = json.loads((out_dir / f"{out_dir.name}.edition.json").read_text(encoding="utf-8"))
    new_segs = ed["segmentation"]["segments"]
    new_text = ["\n".join(ed["content"][l["start"]:l["end"]] for l in s["lines"]) for s in new_segs]
    new_syl = [syl(t) for t in new_text]
    old_segs = snap["segments"]
    shared, size_old, size_new, _ = ms.overlap(snap["content"], old_segs, ed["content"], new_segs)

    # 1. the old segment(s) each of our blocks comes from: every one supplying a quarter of it
    #    (a block that joins two old segments belongs to both), if half the block is old text
    #    — and only if enough of its syllables really occur, in runs, in those old segments' text
    #    (the alignment also pairs loosely matched stretches, e.g. a closing prayer with a colophon)
    old_syl = [syl(s["text"]) for s in old_segs]
    owner = {}
    for n in range(len(new_segs)):
        parts = {o: shared[o][n] for o in range(len(old_segs)) if shared[o].get(n)}
        if size_new[n] and sum(parts.values()) >= 0.5 * size_new[n]:
            os_ = [o for o, c in parts.items() if c >= 0.25 * size_new[n]]
            if quoted(new_syl[n], [x for o in os_ for x in old_syl[o]]) >= ATTESTED_MIN:
                owner[n] = os_
    spans = {o: [n for n in sorted(owner) if o in owner[n]] for o in range(len(old_segs))}
    old_idx = {s["reference"]: i for i, s in enumerate(old_segs)}

    report = [f"# Re-alignment of the editions aligned to #{num}", "",
              f"Root: `{link_base}` — library edition `{eid}`, re-cut with our {len(new_segs)} blocks "
              f"(was {len(old_segs)} segments).", "",
              "## Where each old root segment's text is now", "",
              "| Old segment | Our blocks |", "|---|---|"]
    for o, s in enumerate(old_segs):
        refs = [new_segs[n]["reference"] for n in spans[o]]
        report.append(f"| `{s['reference']}` {s['text'][:40].strip()}… | {', '.join(refs) if refs else '— not in our file'} |")
    ours_only = [new_segs[n]["reference"] for n in range(len(new_segs)) if n not in owner]
    report += ["", f"Our blocks with no old segment: {', '.join(ours_only) or '—'}", ""]

    contexts, summary = [], []
    for f in sorted(p for p in (d / "dependents").glob("*.json") if p.name.count(".") == 1):   # <edition_id>.json
        dep = json.loads(f.read_text(encoding="utf-8"))
        same_lang = (dep.get("language") or "") == (snap["text"].get("language") or "bo")
        seg_text = {s["reference"]: s["text"] for s in dep["segments"]}
        transclude = same_lang and not dep["root_is_source"]      # a commentary in the root's language
        cands_of, dropped = {}, []                               # dependent segment -> candidate blocks
        for p in dep["pairs"]:
            cands = spans.get(old_idx.get(p["root_reference"]), [])
            if not cands:
                dropped.append(f"{p['reference']}→{p['root_reference']}")
                continue
            cands_of.setdefault(p["reference"], [])
            cands_of[p["reference"]] += [n for n in cands if n not in cands_of[p["reference"]]]
        agent_file = d / "dependents" / f"{dep['edition_id']}.transclusion.json"
        agent = json.loads(agent_file.read_text(encoding="utf-8")) if transclude and agent_file.exists() else None
        if transclude:
            write_task(d / "dependents" / f"{dep['edition_id']}.transclusion-task.md", dep, cands_of, seg_text,
                       new_segs, new_text, link_base)
        pairs, narrowed, rejected = [], 0, []
        for ref, cands in cands_of.items():
            chosen = cands
            if agent is not None:
                pick = [x["block"] if isinstance(x, dict) else x for x in (agent.get(ref) or {}).get("blocks", [])]
                ss = syl(seg_text.get(ref, ""))
                # a block outside the candidates only where the segment quotes it almost whole
                # (the old library alignment pointed elsewhere, e.g. a mantra quoted in full)
                idx = [n for n in range(len(new_segs)) if new_segs[n]["reference"] in pick and
                       (n in cands or (len(new_syl[n]) >= 8 and quoted(new_syl[n], ss) >= QUOTE_OUTSIDE))]
                if pick and len(idx) == len(set(pick)):
                    chosen = idx
                else:
                    rejected.append(ref)                         # outside the candidates, or missing
            elif transclude and len(cands) > 1:                  # no agent file yet: quotation only
                ss = syl(seg_text.get(ref, ""))
                q = [n for n in cands if quoted(new_syl[n], ss) >= QUOTE_MIN]
                chosen = q or cands
            narrowed += len(chosen) < len(cands)
            pairs += [(ref, new_segs[n]["reference"]) for n in chosen]
        pairs = list(dict.fromkeys(pairs))                           # keep order, no repeats
        if rejected:
            print(f"  {dep['edition_id']}: agent choice missing or outside the candidates for {rejected} — kept all candidates")
        if dep["root_is_source"]:
            api = [{"source_segment_reference": r, "target_segment_reference": dref} for dref, r in pairs]
            source, target = eid, dep["edition_id"]
        else:
            api = [{"source_segment_reference": dref, "target_segment_reference": r} for dref, r in pairs]
            source, target = dep["edition_id"], eid
        title = next(iter((dep.get("title") or {}).values()), "")
        label = f"{dep['language']} {'translation' if dep['root_is_source'] else 'aligned text'} — {title}"
        contexts.append({"source": source, "target": target, "label": label,
                         "method": ("transclusion by agent" if agent is not None else
                                    "quotation" if transclude else "content, through the old pairs"),
                         "old_pairs": len(dep["pairs"]), "pairs": api})
        covered = {r for _, r in pairs}
        unaligned = [s["reference"] for s in dep["segments"] if s["reference"] not in {x for x, _ in pairs}]
        summary.append((dep["edition_id"], dep["language"], title, len(dep["pairs"]), len(api), narrowed, dropped,
                        len(covered), unaligned))
        # the transclusion view, for review
        by_seg = {}
        for dref, r in pairs:
            by_seg.setdefault(dref, []).append(r)
        md = [f"<!-- {dep['edition_id']} · {dep['language']} · {title} — aligned to {link_base} (re-cut) -->", ""]
        for s in dep["segments"]:
            refs = by_seg.get(s["reference"], [])
            if refs:
                md += [f"![[{link_base}#^{r}]]" for r in refs] + [""]
            md += [f"{s['text']} ^{s['reference']}", ""]
        (d / "dependents" / f"{dep['edition_id']}.transcluded.md").write_text("\n".join(md), encoding="utf-8")

    report += ["## Pairs per aligned edition", "",
               "| Edition | Lang | Title | Old pairs | New pairs | Narrowed by quotation | Dropped (old root not in our file) | Our blocks covered | Its segments with no pair |",
               "|---|---|---|---|---|---|---|---|---|"]
    for e, lang, title, old, new, nar, drop, cov, una in summary:
        report.append(f"| `{e}` | {lang} | {title[:50]} | {old} | {new} | {nar} | {len(drop)} {', '.join(drop[:6])}{' …' if len(drop) > 6 else ''} | "
                      f"{cov} of {len(new_segs)} | {', '.join(una[:8]) or '—'}{' …' if len(una) > 8 else ''} |")
    (d / "realign-override.json").write_text(json.dumps(
        {"_about": "Pairs recut_edition.py puts for each alignment context of this root instead of the 1:1-map ones. "
                   "Built by realign_dependents.py; references: our block IDs on the root side.",
         "root_edition_id": eid, "ours_only": ours_only, "contexts": contexts}, ensure_ascii=False, indent=1), encoding="utf-8")
    (d / "realign-report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"== {num}: {len(contexts)} contexts -> realign-override.json, realign-report.md")
    for e, lang, title, old, new, nar, drop, cov, una in summary:
        print(f"  {e} {lang}  old {old:>3} -> new {new:>3}  narrowed {nar:>2}  dropped {len(drop):>2}  "
              f"blocks covered {cov:>2}/{len(new_segs)}  unpaired segs {len(una)}  {title[:40]}")
    print(f"  our blocks with no old segment: {', '.join(ours_only)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", required=True, help="comma-separated file numbers, e.g. 35")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for n in args.only.split(","):
        realign(n.strip().zfill(2))


if __name__ == "__main__":
    main()
