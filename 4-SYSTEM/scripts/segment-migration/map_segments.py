#!/usr/bin/env python3
"""Map each old library segment to the segment(s) of our re-cut text that replace it.

Two stages:

  plan     (default)  old segment id -> new segment *reference* (our block ID), from
                      the snapshot and the parser's edition payload. Nothing on the
                      library needs to have changed yet.
                      Writes 0-INBOX/segment-migration/<NN>/segment-map.planned.json
  resolve  (--resolve) after the new segmentation is live: looks up each new
                      reference's segment id on the library and writes the final map
                      0-INBOX/segment-migration/<NN>/segment_map_<NN>.json:
                          {"segment": [{"old_segment_id": "...", "new_segment_id": "..."}]}

How segments are matched — by content, one to one: both texts are cut into Tibetan
syllables and aligned with difflib, so spelling variants and shifted numbering are
tolerated. Each (old, new) pair gets a Dice similarity from the syllables they share,
and the order-preserving one-to-one pairing with the greatest total similarity is
kept, using only pairs at or above --min-sim. An old segment with no partner — the
old edition has more segments, or its segment was split, merged or dropped — maps
to null. Each new segment is used at most once.

    python -X utf8 4-SYSTEM/scripts/segment-migration/map_segments.py                 # plan, all snapshots
    python -X utf8 4-SYSTEM/scripts/segment-migration/map_segments.py --only 06
    python -X utf8 4-SYSTEM/scripts/segment-migration/map_segments.py --resolve --only 06
"""
import argparse
import difflib
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[2]
OUT = VAULT / "0-INBOX/segment-migration"
PARSE_OUT = VAULT / "4-SYSTEM/scripts/parser-root-text/output"
SYL = re.compile(r"[^\s་།༌༄༅༎༏༔]+")


def syllables(content, segs):
    """[(syllable, segment index)] in text order, for the parts of the content inside a segment."""
    out = []
    for i, s in enumerate(segs):
        for l in s["lines"]:
            out += [(m.group(), i) for m in SYL.finditer(content, l["start"], l["end"])]
    return out


def overlap(old_content, old_segs, new_content, new_segs):
    """Syllables shared by every (old, new) segment pair, from a syllable alignment of the two texts.

    Returns (shared, size_old, size_new, text ratio): shared[o][n] counts the syllables of old
    segment o that line up with new segment n (a spelling variant counts half).
    """
    a, b = syllables(old_content, old_segs), syllables(new_content, new_segs)
    sm = difflib.SequenceMatcher(None, [x for x, _ in a], [x for x, _ in b], autojunk=False)
    shared = [dict() for _ in old_segs]        # old index -> {new index: shared syllables}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("equal", "replace") and j2 > j1:
            for k in range(i1, i2):
                # proportional placement inside a replace block (spelling variants count half)
                j = j1 + (k - i1) * (j2 - j1) // (i2 - i1) if op == "replace" else j1 + (k - i1)
                o, n = a[k][1], b[min(j, j2 - 1)][1]
                shared[o][n] = shared[o].get(n, 0) + (1 if op == "equal" else 0.5)
    size_old = [0] * len(old_segs)
    for _, o in a:
        size_old[o] += 1
    size_new = [0] * len(new_segs)
    for _, n in b:
        size_new[n] += 1
    return shared, size_old, size_new, sm.ratio()


def seg_map(old_content, old_segs, new_content, new_segs, min_sim):
    """One-to-one, order-preserving map from old segments to new ones, by content.

    The two texts are aligned syllable by syllable; for every (old, new) pair the shared
    syllables give a Dice similarity 2·shared / (old size + new size). A dynamic programme
    then picks the order-preserving one-to-one pairing with the greatest total similarity,
    using only pairs at or above `min_sim`. Every old segment left unpaired maps to None.
    """
    shared, size_old, size_new, ratio = overlap(old_content, old_segs, new_content, new_segs)

    def sim(o, n):
        c = shared[o].get(n, 0)
        return 2 * c / (size_old[o] + size_new[n]) if c else 0.0

    O, N = len(old_segs), len(new_segs)
    best = [[0.0] * (N + 1) for _ in range(O + 1)]
    step = [[None] * (N + 1) for _ in range(O + 1)]
    for o in range(1, O + 1):
        for n in range(1, N + 1):
            cands = [(best[o - 1][n], "skip_old"), (best[o][n - 1], "skip_new")]
            s = sim(o - 1, n - 1)
            if s >= min_sim:
                cands.append((best[o - 1][n - 1] + s, "pair"))
            best[o][n], step[o][n] = max(cands, key=lambda x: x[0])
    pair = {}
    o, n = O, N
    while o > 0 and n > 0:
        if step[o][n] == "pair":
            pair[o - 1] = n - 1
            o, n = o - 1, n - 1
        elif step[o][n] == "skip_old":
            o -= 1
        else:
            n -= 1
    rows = []
    for o, seg in enumerate(old_segs):
        n = pair.get(o)
        rows.append({"old_segment_id": seg["id"], "old_reference": seg.get("reference"),
                     "new_reference": new_segs[n]["reference"] if n is not None else None,
                     "similarity": round(sim(o, n), 2) if n is not None else 0.0,
                     "best_other": None if n is not None else
                     (max(((new_segs[k]["reference"], round(sim(o, k), 2)) for k in shared[o]), key=lambda x: x[1], default=None))})
    used = set(pair.values())
    new_only = [s["reference"] for i, s in enumerate(new_segs) if i not in used]
    return rows, new_only, round(ratio, 3)


def root_payload_dir(num):
    """The parser output folder of the root file (a translation's folder starts with the same number)."""
    stem = next((VAULT / "1-SOURCES/Text").glob(f"{num}.*.md")).stem
    return PARSE_OUT / stem


def plan(num, min_sim):
    snap = json.loads((OUT / num / "library-snapshot.json").read_text(encoding="utf-8"))
    out_dir = root_payload_dir(num)
    ed = json.loads((out_dir / f"{out_dir.name}.edition.json").read_text(encoding="utf-8"))
    new_segs = ed["segmentation"]["segments"]
    rows, new_only, sim = seg_map(snap["content"], snap["segments"], ed["content"], new_segs, min_sim)
    plan_doc = {
        "file_number": num,
        "text_id": snap["text"]["id"],
        "edition_id": snap["critical_edition_id"],
        "old_segmentation_id": (snap["segmentation"] or {}).get("id"),
        "old_segments": len(snap["segments"]),
        "new_segments": len(new_segs),
        "syllable_similarity": sim,
        "min_similarity": min_sim,
        "source_payload": str((out_dir / f"{out_dir.name}.edition.json").relative_to(VAULT).as_posix()),
        "segment": rows,
        "new_without_old": new_only,
    }
    (OUT / num / "segment-map.planned.json").write_text(json.dumps(plan_doc, ensure_ascii=False, indent=1), encoding="utf-8")
    mapped = [r for r in rows if r["new_reference"]]
    nulls = [r["old_reference"] for r in rows if not r["new_reference"]]
    weakest = min((r["similarity"] for r in mapped), default=None)
    print(f"  {num}: old {len(snap['segments'])} -> new {len(new_segs)} | mapped {len(mapped)} | null {len(nulls)} {nulls[:12]} | "
          f"weakest pair {weakest} | new with no old {len(new_only)} | text similarity {sim}")


def resolve(num):
    import importlib.util as iu
    spec = iu.spec_from_file_location("lk", VAULT / "4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py")
    lk = iu.module_from_spec(spec)
    spec.loader.exec_module(lk)
    planned = json.loads((OUT / num / "segment-map.planned.json").read_text(encoding="utf-8"))
    live = {s.get("reference"): s["id"] for s in lk.get_all(f"/v2/editions/{planned['edition_id']}/segmentation/segments")}
    old_ids = {r["old_segment_id"] for r in planned["segment"]}
    if old_ids & set(live.values()):
        raise SystemExit(f"{num}: the old segmentation is still live — resolve only after the new one replaced it")
    missing = [r["new_reference"] for r in planned["segment"] if r["new_reference"] and r["new_reference"] not in live]
    if missing:
        raise SystemExit(f"{num}: references not on the live edition: {missing[:10]}")
    final = {"segment": [{"old_segment_id": r["old_segment_id"],
                          "new_segment_id": live[r["new_reference"]] if r["new_reference"] else None}
                         for r in planned["segment"]]}
    final_map_path(num).write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  {num}: {final_map_path(num).name} — {len(final['segment'])} pairs")


def final_map_path(num):
    """The final old-id -> new-id map for one text, named with its file number."""
    return OUT / num / f"segment_map_{num}.json"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated file numbers")
    ap.add_argument("--resolve", action="store_true", help="write the final id-to-id map from the live new segmentation")
    ap.add_argument("--min-sim", type=float, default=0.5,
                    help="lowest content similarity (Dice over shared syllables) for a pair to be kept (default 0.5)")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    nums = sorted(p.name for p in OUT.iterdir() if (p / "library-snapshot.json").exists())
    if args.only:
        want = {n.strip().zfill(2) for n in args.only.split(",")}
        nums = [n for n in nums if n in want]
    for n in nums:
        resolve(n) if args.resolve else plan(n, args.min_sim)


if __name__ == "__main__":
    main()
