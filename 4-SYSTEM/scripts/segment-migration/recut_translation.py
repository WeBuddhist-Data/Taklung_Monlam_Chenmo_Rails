#!/usr/bin/env python3
"""Re-cut a library translation edition in place with our translation, after its root was re-cut.

Same text, same edition_id. For each re-cut root (0-INBOX/segment-migration/<NN>/,
recut-log.json finished), the library's existing translation in --lang that was
aligned to the root's critical edition is emptied and refilled from our file in
1-SOURCES/Translations/:

    1. lint + parse our translation          (vault linter and parser, via translation-upload)
    2. snapshot the library translation edition (once)      <NN>/<lang>-library-snapshot.json
    3. DELETE  editions/{root}/alignments/{edition}          every alignment context of the edition
    4. DELETE  table-of-contents / yigchungs / durchens of the edition
    5. DELETE  editions/{edition}/segmentation
    6. PATCH   editions/{edition}/content     replace the whole text with ours
    7. POST    editions/{edition}/segmentation  our segments (references = our block IDs)
    8. POST    table-of-contents, yigchungs, durchens   ours
    9. PUT     editions/{root}/alignments/{edition}     identity pairs: our root block N -> our block N
   10. write   <NN>/segment_map_<NN>_<lang>.json   {"segment": [{"old_segment_id", "new_segment_id"}]}
   11. patch   our translation's frontmatter: text_id, edition_id, aligned_to_edition_id, toc_id

How old translation segments are mapped: two translations of one text share no
wording, so the map goes through the root. Each old translation segment was aligned
to an old root segment (root snapshot); that root segment's 1:1 successor
(segment-map.planned.json) is one of our root blocks; our translation segment with
the same block ID is the successor. One to one; null where the chain breaks.

Dry run by default; --execute only with the human's explicit go-ahead.

    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_translation.py                 # dry run, all re-cut roots
    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_translation.py --only 02 --execute
    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_translation.py --only 02 --verify
"""
import argparse
import datetime
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
VAULT = HERE.parents[2]
OUT = VAULT / "0-INBOX/segment-migration"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ut = load("ut", VAULT / "4-SYSTEM/Skills/translation-upload/scripts/upload_translation.py")
call, get_all = ut.call, ut.get_all


class Stop(RuntimeError):
    pass


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def paths(num, lang):
    d = OUT / num
    return {"snap": d / f"{lang}-library-snapshot.json", "log": d / f"{lang}-recut-log.json",
            "map": d / f"segment_map_{num}_{lang}.json", "root_snap": d / "library-snapshot.json",
            "root_plan": d / "segment-map.planned.json", "root_log": d / "recut-log.json"}


def snapshot(eid):
    content = call("GET", f"/v2/editions/{eid}/content") or ""
    seg = call("GET", f"/v2/editions/{eid}/segmentation")
    segs = [{"id": s["id"], "reference": s.get("reference"), "type": s.get("type"), "lines": s["lines"],
             "text": "\n".join(content[l["start"]:l["end"]] for l in s["lines"])}
            for s in (get_all(f"/v2/editions/{eid}/segmentation/segments") if seg else [])]
    contexts = []
    for c in call("GET", f"/v2/editions/{eid}/alignments") or []:
        pairs = [{"source_segment_id": p["source_segment"]["id"], "source_reference": p["source_segment"].get("reference"),
                  "target_segment_id": p["target_segment"]["id"], "target_reference": p["target_segment"].get("reference")}
                 for p in get_all(f"/v2/editions/{c['aligned_edition_id']}/alignments/{c['target_edition_id']}")]
        contexts.append({**c, "pairs": pairs})
    return {"snapshot_taken": now(), "host": ut.BASE, "edition": call("GET", f"/v2/editions/{eid}"),
            "content": content, "segmentation": seg, "segments": segs,
            "table_of_contents": call("GET", f"/v2/editions/{eid}/table-of-contents") or [],
            "yigchungs": call("GET", f"/v2/editions/{eid}/yigchungs") or [],
            "durchens": call("GET", f"/v2/editions/{eid}/durchens") or [],
            "alignment_contexts": contexts}


def plan_map(num, lang, snap, root_snap, root_plan, new_refs):
    """Old translation segment -> our block ID, through the root's old alignment and 1:1 map."""
    eid = snap["edition"]["id"]
    ctx = next(c for c in root_snap["alignment_contexts"] if c["target_edition_id"] == eid)
    old_root_of = {p["target_segment_id"]: p["source_segment_id"] for p in ctx["pairs"]}
    root_new = {r["old_segment_id"]: r["new_reference"] for r in root_plan["segment"]}
    available = set(new_refs)
    rows, used = [], set()
    for s in snap["segments"]:
        ref = root_new.get(old_root_of.get(s["id"]))
        ok = ref in available and ref not in used
        rows.append({"old_segment_id": s["id"], "old_reference": s["reference"],
                     "via_old_root_segment": old_root_of.get(s["id"]), "new_reference": ref if ok else None})
        if ok:
            used.add(ref)
    return rows


def prepare(num, lang):
    p = paths(num, lang)
    root_log = json.loads(p["root_log"].read_text(encoding="utf-8")) if p["root_log"].exists() else {}
    if not root_log.get("finished"):
        raise Stop("its root has not been re-cut")
    root_snap = json.loads(p["root_snap"].read_text(encoding="utf-8"))
    root_plan = json.loads(p["root_plan"].read_text(encoding="utf-8"))
    tr = [t for t in root_snap["translations"] if t["language"] == lang and t["aligned_to_critical"]]
    if len(tr) != 1:
        raise Stop(f"expected one {lang} translation aligned to the root, found {len(tr)}")
    lib = tr[0]
    if len(lib["editions"]) != 1:
        raise Stop(f"library {lang} text {lib['text_id']} has {len(lib['editions'])} editions")
    eid = lib["editions"][0]
    if not p["snap"].exists():
        p["snap"].write_text(json.dumps({"text": call("GET", f"/v2/texts/{lib['text_id']}"), **snapshot(eid)},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
    snap = json.loads(p["snap"].read_text(encoding="utf-8"))

    src = next((VAULT / "1-SOURCES/Translations").glob(f"{num}.*.md"))
    root_tid, root_eid = root_snap["text"]["id"], root_snap["critical_edition_id"]
    payloads = ut.lint_and_parse(src, skip_lint=False)
    problems, refs = ut.check_payloads(payloads, root_tid)
    if problems:
        raise Stop("payload checks failed: " + "; ".join(problems[:5]))
    root_live_refs = [s["reference"] for s in get_all(f"/v2/editions/{root_eid}/segmentation/segments")]
    if refs != root_live_refs:
        raise Stop(f"our {len(refs)} block IDs differ from the live root's {len(root_live_refs)} references")
    rows = plan_map(num, lang, snap, root_snap, root_plan, refs)
    return p, src, lib, eid, root_eid, snap, payloads, rows


def run(num, lang, args):
    p, src, lib, eid, root_eid, snap, payloads, rows = prepare(num, lang)
    log = json.loads(p["log"].read_text(encoding="utf-8")) if p["log"].exists() else {"steps": {}}
    done = log["steps"]

    def step(name, fn):
        if name in done:
            print(f"    {name:<44} done earlier")
            return done[name].get("result")
        if not args.execute:
            print(f"    {name:<44} would run")
            return None
        result = fn()
        done[name] = {"at": now(), "result": result}
        p["log"].write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"    {name:<44} ok {json.dumps(result, ensure_ascii=False)[:70] if result else ''}")
        return result

    ed = payloads["edition"]
    nulls = [r["old_reference"] for r in rows if not r["new_reference"]]
    print(f"\n== {num} {lang}  library text {lib['text_id']} {lib['title']}  edition {eid}")
    print(f"  ours:  {src.name}")
    print(f"  now:   {len(snap['segments'])} segments, {len(snap['content'])} chars, TOC {len(snap['table_of_contents'])}, "
          f"yigchungs {len(snap['yigchungs'])}, alignment contexts {len(snap['alignment_contexts'])}")
    print(f"  after: {len(ed['segmentation']['segments'])} segments, {len(ed['content'])} chars, TOC 1, "
          f"yigchungs {len(payloads['yigchungs'])}, durchens {len(payloads['durchens'])}; "
          f"alignment {root_eid} -> {eid}: {len(payloads['alignment']['alignments'])} identity pairs")
    print(f"  map:   {len(rows) - len(nulls)} of {len(rows)} old segments mapped 1:1 through the root, null {nulls}")

    if not done:
        live = {"content": call("GET", f"/v2/editions/{eid}/content") or "",
                "segment_ids": [s["id"] for s in get_all(f"/v2/editions/{eid}/segmentation/segments")]}
        if live["content"] != snap["content"] or live["segment_ids"] != [s["id"] for s in snap["segments"]]:
            raise Stop("live edition differs from its snapshot — delete the snapshot to re-take it")
        print("  live:  matches the snapshot ✓")

    for c in snap["alignment_contexts"]:
        a, t = c["aligned_edition_id"], c["target_edition_id"]
        step(f"delete alignment {a}->{t}", lambda a=a, t=t: call("DELETE", f"/v2/editions/{a}/alignments/{t}"))
    for x in snap["table_of_contents"]:
        step(f"delete toc {x['id']}", lambda x=x: call("DELETE", f"/v2/table-of-contents/{x['id']}"))
    for x in snap["yigchungs"]:
        step(f"delete yigchung {x['id']}", lambda x=x: call("DELETE", f"/v2/yigchungs/{x['id']}"))
    for x in snap["durchens"]:
        step(f"delete durchen {x['id']}", lambda x=x: call("DELETE", f"/v2/durchens/{x['id']}"))
    if snap["segmentation"]:
        step("delete segmentation", lambda: call("DELETE", f"/v2/editions/{eid}/segmentation"))

    def replace_content():
        cur = call("GET", f"/v2/editions/{eid}/content") or ""
        if cur != ed["content"]:
            call("PATCH", f"/v2/editions/{eid}/content", {"type": "replace", "start": 0, "end": len(cur), "text": ed["content"]})
        if call("GET", f"/v2/editions/{eid}/content") != ed["content"]:
            raise Stop("content after PATCH differs from the payload")
        return {"chars": len(ed["content"])}
    step("replace content", replace_content)
    step("post segmentation", lambda: call("POST", f"/v2/editions/{eid}/segmentation", {"segments": ed["segmentation"]["segments"]}))
    step("post toc", lambda: call("POST", f"/v2/editions/{eid}/table-of-contents", payloads["toc"]))
    if payloads["yigchungs"]:
        step("post yigchungs", lambda: {"created": len(call("POST", f"/v2/editions/{eid}/yigchungs", payloads["yigchungs"]) or payloads["yigchungs"])})
    if payloads["durchens"]:
        step("post durchens", lambda: {"created": len(call("POST", f"/v2/editions/{eid}/durchens", payloads["durchens"]) or payloads["durchens"])})
    step(f"put alignment {root_eid}->{eid}", lambda: call("PUT", f"/v2/editions/{root_eid}/alignments/{eid}", payloads["alignment"]))

    if not args.execute:
        return
    live = {s.get("reference"): s["id"] for s in get_all(f"/v2/editions/{eid}/segmentation/segments")}
    final = {"segment": [{"old_segment_id": r["old_segment_id"],
                          "new_segment_id": live[r["new_reference"]] if r["new_reference"] else None} for r in rows]}
    p["map"].write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  {p['map'].name} — {len(final['segment'])} pairs")
    toc_id = done["post toc"]["result"]["id"]
    for k, v in (("text_id", lib["text_id"]), ("edition_id", eid), ("aligned_to_edition_id", root_eid), ("toc_id", toc_id)):
        ut.patch_fm(src, k, v)
    log["finished"] = now()
    p["log"].write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


def verify(num, lang):
    p = paths(num, lang)
    snap = json.loads(p["snap"].read_text(encoding="utf-8"))
    root_snap = json.loads(p["root_snap"].read_text(encoding="utf-8"))
    eid, root_eid = snap["edition"]["id"], root_snap["critical_edition_id"]
    src = next((VAULT / "1-SOURCES/Translations").glob(f"{num}.*.md"))
    out_dir = ut.PARSE_OUT / src.stem
    ed = json.loads((out_dir / f"{src.stem}.edition.json").read_text(encoding="utf-8"))
    text = call("GET", f"/v2/texts/{snap['text']['id']}")
    segs = get_all(f"/v2/editions/{eid}/segmentation/segments")
    pairs = [(x["source_segment"]["reference"], x["target_segment"]["reference"]) for x in get_all(f"/v2/editions/{root_eid}/alignments/{eid}")]
    root_refs = [s["reference"] for s in get_all(f"/v2/editions/{root_eid}/segmentation/segments")]
    keys = ("title", "language", "translation_of", "category_id", "tag_ids", "license", "editions")
    fm = ut.read_fm(src)
    checks = {
        "text record unchanged": {k: text.get(k) for k in keys} == {k: snap["text"].get(k) for k in keys},
        "content = our payload": call("GET", f"/v2/editions/{eid}/content") == ed["content"],
        "segments = our payload": [(s["reference"], s["lines"]) for s in segs] == [(s["reference"], s["lines"]) for s in ed["segmentation"]["segments"]],
        "no old segment id left": not ({s["id"] for s in segs} & {s["id"] for s in snap["segments"]}),
        f"alignment identity over the root's {len(root_refs)} segments": pairs == [(r, r) for r in root_refs],
        "one TOC = frontmatter": [t["id"] for t in call("GET", f"/v2/editions/{eid}/table-of-contents") or []] == [fm.get("toc_id")],
        "frontmatter ids": (fm.get("text_id"), fm.get("edition_id"), fm.get("aligned_to_edition_id"), fm.get("translation_of"))
                           == (snap["text"]["id"], eid, root_eid, root_snap["text"]["id"]),
    }
    if p["map"].exists():
        m = json.loads(p["map"].read_text(encoding="utf-8"))["segment"]
        new_ids = [x["new_segment_id"] for x in m if x["new_segment_id"]]
        checks["map: every old id once"] = sorted(x["old_segment_id"] for x in m) == sorted(s["id"] for s in snap["segments"])
        checks["map: new ids live and unique"] = set(new_ids) <= {s["id"] for s in segs} and len(new_ids) == len(set(new_ids))
    print(f"\n== {num} {lang} verify  edition {eid}")
    for k, v in checks.items():
        print(f"  {'✓' if v else '✗'} {k}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated file numbers")
    ap.add_argument("--lang", default="en", help="translation language to re-cut (default en)")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    nums = sorted(d.name for d in OUT.iterdir() if (d / "recut-log.json").exists())
    if args.only:
        want = {n.strip().zfill(2) for n in args.only.split(",")}
        nums = [n for n in nums if n in want]
    print(f"library: {ut.BASE}   mode: {'VERIFY' if args.verify else ('EXECUTE' if args.execute else 'DRY RUN')}   "
          f"lang: {args.lang}   texts: {', '.join(nums)}")
    for n in nums:
        try:
            verify(n, args.lang) if args.verify else run(n, args.lang, args)
        except (Stop, ut.Skip) as e:
            print(f"  STOPPED {n}: {e}")
            if args.execute:
                break
        except ut.ApiError as e:
            print(f"  API ERROR {n}: {e}\n  The log keeps every finished step; re-run to resume.")
            break
    if not args.execute and not args.verify:
        print("\ndry run: nothing sent to the library. Re-run with --only <NN> --execute after confirmation.")


if __name__ == "__main__":
    main()
