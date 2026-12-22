#!/usr/bin/env python3
"""Snapshot the live critical edition of each held-back root text before its segmentation is replaced.

Other tools may bookmark an edition_id or a segment_id. Before anything on the
library changes, this records — read-only — everything that hangs off each
critical edition, so old segment ids can later be mapped to their replacements:

  - the text record and every edition's metadata
  - the critical edition: content, segmentation id, every segment (id, reference,
    type, line spans, text), table of contents, yigchungs, durchens
  - every alignment context that includes the edition, with all its segment
    pairs (source/target segment ids and references)
  - the text's translations: language, title, editions, and whether (and how)
    each is aligned to the critical edition

Writes 0-INBOX/segment-migration/<NN>/library-snapshot.json per text, plus
0-INBOX/segment-migration/snapshot-summary.json. Never writes to the library.

    python -X utf8 4-SYSTEM/scripts/segment-migration/snapshot_editions.py            # the held-back roots
    python -X utf8 4-SYSTEM/scripts/segment-migration/snapshot_editions.py --only 06,49
"""
import argparse
import datetime
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[2]
STATUS = VAULT / "0-INBOX/library-upload-status.json"
OUT = VAULT / "0-INBOX/segment-migration"
SKIP = "don't upload"

spec = importlib.util.spec_from_file_location("lk", VAULT / "4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py")
lk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lk)


def pairs(src_eid, tgt_eid):
    return [{"source_segment_id": p["source_segment"]["id"], "source_reference": p["source_segment"].get("reference"),
             "target_segment_id": p["target_segment"]["id"], "target_reference": p["target_segment"].get("reference")}
            for p in lk.get_all(f"/v2/editions/{src_eid}/alignments/{tgt_eid}")]


def snapshot(num, text_id):
    t = lk.get(f"/v2/texts/{text_id}")
    editions = [lk.get(f"/v2/editions/{e}") for e in t.get("editions") or []]
    crit = [e for e in editions if e.get("type") == "critical"]
    if len(crit) != 1:
        raise SystemExit(f"{num}: expected one critical edition, found {len(crit)}")
    eid = crit[0]["id"]
    content = lk.get(f"/v2/editions/{eid}/content") or ""
    segmentation = lk.get(f"/v2/editions/{eid}/segmentation")
    segs = []
    for s in lk.get_all(f"/v2/editions/{eid}/segmentation/segments"):
        detail = lk.get(f"/v2/segments/{s['id']}") or {}
        segs.append({"id": s["id"], "reference": s.get("reference"), "type": s.get("type"), "lines": s["lines"],
                     "tags": detail.get("tags") or detail.get("tag_ids") or [],
                     "text": "\n".join(content[l["start"]:l["end"]] for l in s["lines"])})
    contexts = []
    for c in lk.get(f"/v2/editions/{eid}/alignments") or []:
        contexts.append({**c, "pairs": pairs(c["aligned_edition_id"], c["target_edition_id"])})
    by_target = {c["target_edition_id"]: c for c in contexts}
    translations = []
    for tid in t.get("translations") or []:
        tr = lk.get(f"/v2/texts/{tid}") or {}
        aligned = [by_target[e] for e in tr.get("editions") or [] if e in by_target]
        translations.append({
            "text_id": tid, "language": tr.get("language"), "title": tr.get("title"),
            "editions": tr.get("editions"),
            "aligned_to_critical": bool(aligned),
            "aligned_edition_id": aligned[0]["target_edition_id"] if aligned else None,
            "alignment_pairs": len(aligned[0]["pairs"]) if aligned else 0,
        })
    return {
        "snapshot_taken": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": lk.BASE if hasattr(lk, "BASE") else "https://library-prod.webuddhist.com",
        "file_number": num,
        "text": t,
        "editions": editions,
        "critical_edition_id": eid,
        "segmentation": segmentation,
        "content": content,
        "segments": segs,
        "table_of_contents": lk.get(f"/v2/editions/{eid}/table-of-contents") or [],
        "yigchungs": lk.get(f"/v2/editions/{eid}/yigchungs") or [],
        "durchens": lk.get(f"/v2/editions/{eid}/durchens") or [],
        "alignment_contexts": contexts,
        "translations": translations,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated file numbers, e.g. 06,49")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    side = json.loads(STATUS.read_text(encoding="utf-8-sig"))
    rows = [r for r in side["results"] if r.get("upload") == SKIP and (r.get("match") or {}).get("id")]
    if args.only:
        want = {n.strip().zfill(2) for n in args.only.split(",")}
        rows = [r for r in rows if r["num"] in want]
    summary = []
    for r in rows:
        snap = snapshot(r["num"], r["match"]["id"])
        d = OUT / r["num"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "library-snapshot.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
        en = [x for x in snap["translations"] if x["language"] == "en"]
        row = {"file_number": r["num"], "text_id": snap["text"]["id"], "title": snap["text"].get("title"),
               "critical_edition_id": snap["critical_edition_id"], "segmentation_id": (snap["segmentation"] or {}).get("id"),
               "segments": len(snap["segments"]),
               "toc": len(snap["table_of_contents"]), "yigchungs": len(snap["yigchungs"]), "durchens": len(snap["durchens"]),
               "segment_tags": sum(len(s["tags"]) for s in snap["segments"]),
               "alignment_contexts": len(snap["alignment_contexts"]),
               "translations": {x["language"]: x["alignment_pairs"] for x in snap["translations"]},
               "english": [{"text_id": x["text_id"], "title": x["title"], "edition_ids": x["editions"],
                            "aligned_to_critical": x["aligned_to_critical"], "alignment_pairs": x["alignment_pairs"]} for x in en]}
        summary.append(row)
        print(f"  {r['num']}  {row['critical_edition_id']}  segments {row['segments']}  toc {row['toc']}  "
              f"yig {row['yigchungs']}  dur {row['durchens']}  seg-tags {row['segment_tags']}  "
              f"alignments {row['alignment_contexts']}  en: {[(e['text_id'], e['aligned_to_critical'], e['alignment_pairs']) for e in row['english']]}")
    if not args.only:
        (OUT / "snapshot-summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {len(rows)} snapshot(s) under {OUT.relative_to(VAULT)}")


if __name__ == "__main__":
    main()
