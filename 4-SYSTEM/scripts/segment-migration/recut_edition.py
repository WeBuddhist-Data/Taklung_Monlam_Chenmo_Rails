#!/usr/bin/env python3
"""Re-cut a library critical edition in place: same text, same edition_id, our content and segmentation.

For each held-back root text (snapshot in 0-INBOX/segment-migration/<NN>/), the
critical edition the library already has is emptied and refilled from our file:

    1. lint + parse our file                (vault linter and parser, via root-text-upload)
    2. drift check                          live edition == snapshot (content, segment ids, TOC, alignments)
    3. DELETE  editions/{root}/alignments/{target}   every alignment context of the edition
    4. DELETE  table-of-contents/{id}, yigchungs/{id}, durchens/{id}
    5. DELETE  editions/{eid}/segmentation
    6. PATCH   editions/{eid}/content        replace the whole text with ours
    7. POST    editions/{eid}/segmentation   our segments (references = our block IDs)
    8. POST    table-of-contents, yigchungs, durchens   ours
    9. PUT     editions/{eid}/alignments/{target}       each translation re-aligned: every old pair
                                                       whose root segment has a 1:1 successor
                                                       (segment-map.planned.json) is kept, the rest dropped
                                                       — or, where <NN>/realign-override.json exists
                                                       (realign_dependents.py), its pairs: every
                                                       aligned edition re-aligned to our blocks by content
   10. write   <NN>/segment_map_<NN>.json    {"segment": [{"old_segment_id", "new_segment_id"}]}

The text record and the edition record (type, source) are not touched. Every
completed step is written to <NN>/recut-log.json, so a re-run resumes instead of
repeating a step. --restore puts the snapshot back (content, segmentation, TOC,
alignments by reference) — segment ids cannot be restored, they will be new.

Dry run by default. --execute writes to the library; never run it without the
human's explicit go-ahead for that text.

    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_edition.py                   # dry run, all
    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_edition.py --only 02 --execute
    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_edition.py --only 02 --verify
    python -X utf8 4-SYSTEM/scripts/segment-migration/recut_edition.py --only 02 --restore --execute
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


ur = load("ur", VAULT / "4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py")
ms = load("ms", HERE / "map_segments.py")
call, get_all = ur.call, ur.get_all


class Stop(RuntimeError):
    pass


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def strip_ids(sections):
    """A live TOC's sections, as POST input (no ids)."""
    return [{"title": s["title"], "span": s["span"], "subsections": strip_ids(s.get("subsections") or [])} for s in sections]


def live_state(eid):
    seg = call("GET", f"/v2/editions/{eid}/segmentation")
    return {
        "content": call("GET", f"/v2/editions/{eid}/content") or "",
        "segmentation_id": (seg or {}).get("id"),
        "segment_ids": [s["id"] for s in get_all(f"/v2/editions/{eid}/segmentation/segments")] if seg else [],
        "toc_ids": [t["id"] for t in call("GET", f"/v2/editions/{eid}/table-of-contents") or []],
        "yigchung_ids": [y["id"] for y in call("GET", f"/v2/editions/{eid}/yigchungs") or []],
        "durchen_ids": [d["id"] for d in call("GET", f"/v2/editions/{eid}/durchens") or []],
        "contexts": sorted((c["aligned_edition_id"], c["target_edition_id"]) for c in call("GET", f"/v2/editions/{eid}/alignments") or []),
    }


def build(num, restore):
    """Everything the run needs: snapshot, the payloads to send, the 1:1 map, the alignment pairs."""
    d = OUT / num
    snap = json.loads((d / "library-snapshot.json").read_text(encoding="utf-8"))
    eid = snap["critical_edition_id"]
    if restore:
        payload = {
            "content": snap["content"],
            "segments": [{"lines": s["lines"], "type": s["type"], "reference": s["reference"]} for s in snap["segments"]],
            "toc": [{"sections": strip_ids(t["sections"])} for t in snap["table_of_contents"]],
            "yigchungs": [{"span": y["span"]} for y in snap["yigchungs"]],
            "durchens": [{k: v for k, v in x.items() if k not in ("id", "edition_id", "text_id")} for x in snap["durchens"]],
        }
        ref_of = {s["id"]: s["reference"] for s in snap["segments"]}
        mapping = None
        new_ref = lambda old_id: ref_of.get(old_id)
    else:
        src = next((VAULT / "1-SOURCES/Text").glob(f"{num}.*.md"))
        p = ur.lint_and_parse(src, skip_lint=False)
        problems = ur.check_payloads(src, p)
        if problems:
            raise Stop("payload checks failed: " + "; ".join(problems[:5]))
        payload = {
            "content": p["edition"]["content"],
            "segments": p["edition"]["segmentation"]["segments"],
            "toc": [p["toc"]] if p.get("toc") else [],
            "yigchungs": p["yigchungs"],
            "durchens": p["durchens"],
        }
        ms.plan(num, ARGS.min_sim)            # refresh the 1:1 plan from these payloads
        mapping = json.loads((d / "segment-map.planned.json").read_text(encoding="utf-8"))
        by_old = {r["old_segment_id"]: r["new_reference"] for r in mapping["segment"]}
        new_ref = lambda old_id: by_old.get(old_id)
    realign = []
    for c in snap["alignment_contexts"]:
        root_is_source = c["aligned_edition_id"] == eid    # else another edition (a commentary, …) aligns to this one
        pairs = [{"source_segment_reference": new_ref(x["source_segment_id"]) if root_is_source else x["source_reference"],
                  "target_segment_reference": x["target_reference"] if root_is_source else new_ref(x["target_segment_id"])}
                 for x in c["pairs"]]
        kept = [x for x in pairs if x["source_segment_reference"] and x["target_segment_reference"]]
        other = c["target_edition_id"] if root_is_source else c["aligned_edition_id"]
        lang = next((t["language"] for t in snap["translations"] if other in (t["editions"] or [])), None)
        realign.append({"source": c["aligned_edition_id"], "target": c["target_edition_id"],
                        "label": f"{lang} translation" if lang else f"text {c['aligned_text_id'] if not root_is_source else c['target_text_id']} → this edition",
                        "old_pairs": len(c["pairs"]), "pairs": kept, "method": "1:1 map"})
    override = override_pairs(num) if not restore else {}
    for r in realign:
        o = override.get((r["source"], r["target"]))
        if o:
            r["pairs"], r["method"] = o["pairs"], o.get("method", "override")
    return snap, eid, payload, mapping, realign


def override_pairs(num):
    """{(source, target): context} from <NN>/realign-override.json (realign_dependents.py), if it exists."""
    p = OUT / num / "realign-override.json"
    if not p.exists():
        return {}
    return {(c["source"], c["target"]): c for c in json.loads(p.read_text(encoding="utf-8"))["contexts"]}


def run(num, args):
    d = OUT / num
    log_path = d / ("restore-log.json" if args.restore else "recut-log.json")
    log = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else {"steps": {}}
    done = log["steps"]
    snap, eid, payload, mapping, realign = build(num, args.restore)

    def step(name, fn):
        if name in done:
            print(f"    {name:<34} done earlier ({done[name].get('at')})")
            return done[name].get("result")
        if not args.execute:
            print(f"    {name:<34} would run")
            return None
        result = fn()
        done[name] = {"at": now(), "result": result}
        log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"    {name:<34} ok {json.dumps(result, ensure_ascii=False)[:80] if result else ''}")
        return result

    old_len = len(snap["content"])
    print(f"\n== {num}  text {snap['text']['id']}  edition {eid}  ({'RESTORE' if args.restore else 're-cut'})")
    print(f"  now:   {len(snap['segments'])} segments, {old_len} chars, TOC {len(snap['table_of_contents'])}, "
          f"yigchungs {len(snap['yigchungs'])}, durchens {len(snap['durchens'])}, alignment contexts {len(snap['alignment_contexts'])}")
    print(f"  after: {len(payload['segments'])} segments, {len(payload['content'])} chars, TOC {len(payload['toc'])}, "
          f"yigchungs {len(payload['yigchungs'])}, durchens {len(payload['durchens'])}")
    if mapping:
        nulls = [r["old_reference"] for r in mapping["segment"] if not r["new_reference"]]
        print(f"  map:   {len(mapping['segment']) - len(nulls)} of {len(mapping['segment'])} old segments mapped 1:1, "
              f"null {nulls}, weakest {min((r['similarity'] for r in mapping['segment'] if r['new_reference']), default='—')}")
    for r in realign:
        print(f"  align: {r['source']} -> {r['target']}  {r['label']}: {r['old_pairs']} pairs -> {len(r['pairs'])} ({r['method']})")

    if not done:                                    # nothing touched yet: the live edition must equal the snapshot
        live = live_state(eid)
        want = {"content": snap["content"], "segmentation_id": (snap["segmentation"] or {}).get("id"),
                "segment_ids": [s["id"] for s in snap["segments"]],
                "toc_ids": [t["id"] for t in snap["table_of_contents"]],
                "yigchung_ids": [y["id"] for y in snap["yigchungs"]], "durchen_ids": [x["id"] for x in snap["durchens"]],
                "contexts": sorted((c["aligned_edition_id"], c["target_edition_id"]) for c in snap["alignment_contexts"])}
        if args.restore:
            want = None                               # restoring: the edition is expected to differ
        drift = [k for k in (want or {}) if live[k] != want[k]]
        if drift:
            raise Stop(f"live edition differs from the snapshot in {drift} — re-snapshot before re-cutting")
        print("  live:  matches the snapshot ✓" if want else "  live:  (restore — no drift check)")

    live_now = live_state(eid) if args.execute and not done else None
    for a, t in (live_now or {}).get("contexts", []) if live_now else [(c["aligned_edition_id"], c["target_edition_id"]) for c in snap["alignment_contexts"]]:
        step(f"delete alignment {a}->{t}", lambda a=a, t=t: call("DELETE", f"/v2/editions/{a}/alignments/{t}"))
    for tid in (live_now or {}).get("toc_ids", []) if live_now else [t["id"] for t in snap["table_of_contents"]]:
        step(f"delete toc {tid}", lambda tid=tid: call("DELETE", f"/v2/table-of-contents/{tid}"))
    for yid in (live_now or {}).get("yigchung_ids", []) if live_now else [y["id"] for y in snap["yigchungs"]]:
        step(f"delete yigchung {yid}", lambda yid=yid: call("DELETE", f"/v2/yigchungs/{yid}"))
    for did in (live_now or {}).get("durchen_ids", []) if live_now else [x["id"] for x in snap["durchens"]]:
        step(f"delete durchen {did}", lambda did=did: call("DELETE", f"/v2/durchens/{did}"))
    if not live_now or live_now["segmentation_id"]:
        step("delete segmentation", lambda: call("DELETE", f"/v2/editions/{eid}/segmentation"))

    def replace_content():
        cur = call("GET", f"/v2/editions/{eid}/content") or ""
        if cur == payload["content"]:
            return {"unchanged": True}
        call("PATCH", f"/v2/editions/{eid}/content", {"type": "replace", "start": 0, "end": len(cur), "text": payload["content"]})
        if call("GET", f"/v2/editions/{eid}/content") != payload["content"]:
            raise Stop("content after PATCH differs from the payload")
        return {"chars": len(payload["content"])}
    step("replace content", replace_content)
    step("post segmentation", lambda: call("POST", f"/v2/editions/{eid}/segmentation", {"segments": payload["segments"]}))
    for i, toc in enumerate(payload["toc"]):
        step(f"post toc {i + 1}", lambda toc=toc: call("POST", f"/v2/editions/{eid}/table-of-contents", toc))
    if payload["yigchungs"]:
        step("post yigchungs", lambda: {"created": len(call("POST", f"/v2/editions/{eid}/yigchungs", payload["yigchungs"]) or payload["yigchungs"])})
    if payload["durchens"]:
        step("post durchens", lambda: {"created": len(call("POST", f"/v2/editions/{eid}/durchens", payload["durchens"]) or payload["durchens"])})
    for r in realign:
        if r["pairs"]:
            step(f"put alignment {r['source']}->{r['target']}",
                 lambda r=r: call("PUT", f"/v2/editions/{r['source']}/alignments/{r['target']}", {"alignments": r["pairs"]}))
        else:
            print(f"    put alignment {r['source']}->{r['target']}  skipped — no pair survives the 1:1 map")
    if args.execute and not args.restore:
        ms.resolve(num)
    log["finished"] = now() if args.execute else None
    if args.execute:
        log_path.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


def verify(num):
    d = OUT / num
    snap = json.loads((d / "library-snapshot.json").read_text(encoding="utf-8"))
    eid = snap["critical_edition_id"]
    out_dir = ms.root_payload_dir(num)
    ed = json.loads((out_dir / f"{out_dir.name}.edition.json").read_text(encoding="utf-8"))
    text = call("GET", f"/v2/texts/{snap['text']['id']}")
    segs = get_all(f"/v2/editions/{eid}/segmentation/segments")
    checks = {
        "text record unchanged": {k: text.get(k) for k in ("title", "category_id", "tag_ids", "license", "editions", "translations")}
                                 == {k: snap["text"].get(k) for k in ("title", "category_id", "tag_ids", "license", "editions", "translations")},
        "edition id unchanged": call("GET", f"/v2/editions/{eid}") is not None,
        "content = our payload": call("GET", f"/v2/editions/{eid}/content") == ed["content"],
        "segments = our payload": [(s["reference"], s["lines"]) for s in segs] == [(s["reference"], s["lines"]) for s in ed["segmentation"]["segments"]],
        "no old segment id left": not ({s["id"] for s in segs} & {s["id"] for s in snap["segments"]}),
    }
    fm = ms.final_map_path(num)
    if fm.exists():
        m = json.loads(fm.read_text(encoding="utf-8"))["segment"]
        live_ids = {s["id"] for s in segs}
        new_ids = [x["new_segment_id"] for x in m if x["new_segment_id"]]
        checks["map: every old id once"] = sorted(x["old_segment_id"] for x in m) == sorted(s["id"] for s in snap["segments"])
        checks["map: new ids live and unique"] = set(new_ids) <= live_ids and len(new_ids) == len(set(new_ids))
    override = override_pairs(num)
    for c in snap["alignment_contexts"]:
        live_pairs = get_all(f"/v2/editions/{c['aligned_edition_id']}/alignments/{c['target_edition_id']}")
        o = override.get((c["aligned_edition_id"], c["target_edition_id"]))
        if o:
            want = sorted((x["source_segment_reference"], x["target_segment_reference"]) for x in o["pairs"])
            got = sorted((x["source_segment"].get("reference"), x["target_segment"].get("reference")) for x in live_pairs)
            checks[f"alignment {c['aligned_edition_id']}->{c['target_edition_id']} = override ({len(want)} pairs)"] = want == got
        else:
            checks[f"alignment {c['target_edition_id']}"] = f"{len(live_pairs)} pairs live (was {len(c['pairs'])})"
    print(f"\n== {num} verify  edition {eid}")
    for k, v in checks.items():
        print(f"  {'✓' if v is True else ('✗' if v is False else '·')} {k}" + ("" if isinstance(v, bool) else f": {v}"))


def main():
    global ARGS
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated file numbers, e.g. 02")
    ap.add_argument("--execute", action="store_true", help="write to the library (default: dry run)")
    ap.add_argument("--verify", action="store_true", help="read back a finished re-cut")
    ap.add_argument("--restore", action="store_true", help="put the snapshot back instead of our text")
    ap.add_argument("--min-sim", type=float, default=0.5, help="lowest content similarity for a 1:1 pair (default 0.5)")
    ARGS = args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    nums = sorted(p.name for p in OUT.iterdir() if (p / "library-snapshot.json").exists())
    if args.only:
        want = {n.strip().zfill(2) for n in args.only.split(",")}
        nums = [n for n in nums if n in want]
    print(f"library: {ur.BASE}   mode: {'VERIFY' if args.verify else ('EXECUTE' if args.execute else 'DRY RUN')}"
          f"{' RESTORE' if args.restore else ''}   texts: {', '.join(nums)}")
    for n in nums:
        try:
            verify(n) if args.verify else run(n, args)
        except (Stop, ur.Skip) as e:
            print(f"  STOPPED {n}: {e}")
            if args.execute:
                break
        except ur.ApiError as e:
            print(f"  API ERROR {n}: {e}\n  The log keeps every finished step; re-run to resume, or --restore.")
            break
    if not args.execute and not args.verify:
        print("\ndry run: nothing sent. Re-run with --only <NN> --execute after confirmation.")


ARGS = None

if __name__ == "__main__":
    main()
