# Upstream

| | |
|---|---|
| Source repository | sibling vault `Nalanda-texts-rails` (`D:\Work\OpenPecha\Nalanda-texts-rails`) |
| Paths | `4-SYSTEM/Skills/seg-toc-lib/` and the seven root-text step skills `4-SYSTEM/Skills/root-text-{pipeline,classify,segment,toc-extract,toc-ingest,group,block-ids}/`, plus their `.claude/commands/` stubs |
| Pinned commit | `d81df47e57105df22e2fdf40007df8e66cefcf80` (Nalanda `main`) |
| Copied | 2026-10-31 |

Copied byte-identical (checked by file hash), without `__pycache__/`. Any later change here is a Taklung delta: record it below.

**Why ported:** to run TOC extraction and ingest, and the rest of the root-text workflow, on texts whose headings are wrong. The first such text is #35 (`1-SOURCES/Text/35.*`): it has a single `## ཤེས་རབ་སྙིང་པོ། ^1-0`, while the library edition is headed མདོའི་གླེང་གཞི། / མདོ་དོན་དངོས། / མཇུག་བྱང་།.

**Not ported:** the commentary half of the workflow (`commentary-pipeline`, `commentary-preclean`, `commentary-segment`, `commentary-toc-extract`, `commentary-toc-ingest`, `commentary-resegment`, `commentary-block-ids`). The files mention these skills, but they are not installed here. `toc_tree_extractor/` (the Gemini runner) serves only `commentary-toc-extract`. It is kept so that the library stays identical to upstream.

**Known gaps in this vault (not yet changed):**

- **Input form.** `root_text_build.py segment` reads a run-on source: a `#` title line, then the printed edition's paragraphs. Our `1-SOURCES/Text/` files are already formatted, with `##` headings and `^N-n` block IDs. Before a run, copy the file to `0-INBOX/root/<id>.md` with the headings (other than the title) and the trailing block IDs removed. The strict gate `verify_text.py` then compares against that copy.
- **Block-ID scheme.** The pipeline stamps `^0` on the title, `^I-n` on the front matter, `^N-n` on the body and `^a-n` on the colophons. Our files use `^0` and `^N-n` only. The root-text linter's reference pattern accepts `^I-n` and `^a-n`. However, the uploader aligns a translation to its root by block ID, so the translation's IDs have to be re-keyed to match a re-stamped root. Check this against `Guidelines/vault-annex.md` too, before a result replaces a `1-SOURCES/` file.
- **Models.** Steps 3 and 5 run as Claude subagents (no Gemini runner exists for root texts).

## Local changes

None yet.
