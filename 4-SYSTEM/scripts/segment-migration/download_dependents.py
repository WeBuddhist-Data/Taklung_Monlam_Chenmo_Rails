#!/usr/bin/env python3
"""Download every edition aligned to a held-back root's critical edition — read-only.

Before a re-cut whose dependents are re-aligned by content (not only through the
1:1 map), each edition on the other side of an alignment context — translations,
commentaries, editions in another language — is saved with its text, so its
segments can be matched to our new blocks offline:

  <NN>/dependents/<edition_id>.json   text record, edition, content, every segment
                                      (id, reference, type, lines, text), and the
                                      live pairs with the root (old root reference)
  <NN>/dependents/<edition_id>.md     the same, readable: one block per segment,
                                      `text ^reference`, the old root segments it
                                      was aligned to in a comment above it

Uses the contexts recorded in <NN>/library-snapshot.json. Never writes to the library.

    python -X utf8 4-SYSTEM/scripts/segment-migration/download_dependents.py --only 35
"""
import argparse
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[2]
OUT = VAULT / "0-INBOX/segment-migration"

spec = importlib.util.spec_from_file_location("sn", HERE / "snapshot_editions.py")
sn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sn)
lk = sn.lk


def download(num):
    d = OUT / num
    snap = json.loads((d / "library-snapshot.json").read_text(encoding="utf-8"))
    eid = snap["critical_edition_id"]
    dep_dir = d / "dependents"
    dep_dir.mkdir(exist_ok=True)
    rows = []
    for c in snap["alignment_contexts"]:
        root_is_source = c["aligned_edition_id"] == eid
        other, other_text = ((c["target_edition_id"], c["target_text_id"]) if root_is_source
                             else (c["aligned_edition_id"], c["aligned_text_id"]))
        text = lk.get(f"/v2/texts/{other_text}") or {}
        edition = lk.get(f"/v2/editions/{other}") or {}
        content = lk.get(f"/v2/editions/{other}/content") or ""
        segs = [{"id": s["id"], "reference": s.get("reference"), "type": s.get("type"), "lines": s["lines"],
                 "text": "\n".join(content[l["start"]:l["end"]] for l in s["lines"])}
                for s in lk.get_all(f"/v2/editions/{other}/segmentation/segments")]
        live = sn.pairs(c["aligned_edition_id"], c["target_edition_id"])
        # orient every pair as (dependent segment, old root segment)
        pairs = [{"segment_id": p["target_segment_id"] if root_is_source else p["source_segment_id"],
                  "reference": p["target_reference"] if root_is_source else p["source_reference"],
                  "root_segment_id": p["source_segment_id"] if root_is_source else p["target_segment_id"],
                  "root_reference": p["source_reference"] if root_is_source else p["target_reference"]}
                 for p in live]
        role = ("translation" if (text.get("type") or "").lower() == "translation" or root_is_source
                else (text.get("type") or "dependent").lower())
        rec = {"edition_id": other, "text_id": other_text, "language": text.get("language"),
               "type": text.get("type"), "role": role, "root_is_source": root_is_source,
               "title": text.get("title"), "edition": edition, "content": content, "segments": segs,
               "pairs": pairs, "snapshot_pairs": len(c["pairs"])}
        (dep_dir / f"{other}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        roots_of = {}
        for p in pairs:
            roots_of.setdefault(p["reference"], []).append(p["root_reference"])
        title = next(iter((text.get("title") or {}).values()), "")
        md = [f"<!-- {other} · text {other_text} · {text.get('language')} · {text.get('type')} · {title} -->", ""]
        for s in segs:
            md.append(f"<!-- old root: {', '.join(roots_of.get(s['reference'], [])) or '—'} -->")
            md.append(f"{s['text']} ^{s['reference']}")
            md.append("")
        (dep_dir / f"{other}.md").write_text("\n".join(md), encoding="utf-8")
        rows.append((other, text.get("language"), text.get("type"), len(segs), len(pairs), len(c["pairs"]), title))
    print(f"== {num}  {len(rows)} dependent editions -> {dep_dir.relative_to(VAULT)}")
    for r in rows:
        print(f"  {r[0]}  {r[1]:<3} {str(r[2]):<12} segments {r[3]:>3}  pairs live {r[4]:>3} (snapshot {r[5]:>3})  {r[6][:60]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", required=True, help="comma-separated file numbers, e.g. 35")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    for n in args.only.split(","):
        download(n.strip().zfill(2))


if __name__ == "__main__":
    main()
