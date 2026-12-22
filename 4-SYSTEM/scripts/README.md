# 4-SYSTEM/scripts

Standalone scripts that are not bundled inside a single skill — either because several skills use them, or because they are vault-maintenance tools rather than steps in a workflow.

A script that belongs to exactly one skill lives in that skill's own `scripts/` folder instead, so the skill stays self-contained and can be installed anywhere.

| Script | What it does |
| ------ | ------------ |
| `linter-root-text/` | Lints a root text (or its translation or transliteration) for the library API: required metadata, block IDs, TOC headings, durchens, odd characters. Writes `<stem>.lint.json` into its own `output/`. **Patches resolved metadata into the linted file's frontmatter.** Vendored from rails-template — see its `UPSTREAM.md`. |
| `parser-root-text/` | Turns a linted file into the API payloads: `<stem>.text.json`, `.edition.json` (content + segmentation), `.toc.json`, `.durchens.json`, `.yigchungs.json`, `.footnotes.json`. What the `library-upload` skill runs. Vendored from rails-template — see its `UPSTREAM.md`. |
| `clean-whitespace/` | Makes odd space-like characters plain, removes invisible ones, keeps line endings. Dry run by default, `--write` saves. Vendored from Nalanda-texts-rails — see its `UPSTREAM.md`. |
| `segment-migration/` | Re-cuts a library critical edition in place — same text, same `edition_id` — and maps every old segment id to its one-to-one successor. `snapshot_editions.py` records the live edition (content, segments, TOC, alignments, translations); `map_segments.py` builds the content-based 1:1 map (`segment-map.planned.json`, then `segment_map_<NN>.json` once live); `recut_edition.py` deletes the alignments, TOC and segmentation, replaces the content, posts our segmentation, TOC and yigchungs, and re-puts every alignment through the map. Dry run by default, resumable from its log, `--restore` puts the snapshot back. `recut_translation.py` then does the same for the library's translation edition (default English) of a re-cut root, filling it with our translation, aligning it block for block to the root, and mapping old translation segments through the root (`segment_map_<NN>_<lang>.json`). Two more scripts handle a root whose blocks are finer than the library's. `download_dependents.py` saves every edition aligned to the root (translations, commentaries, other-language editions). `realign_dependents.py` then re-aligns them to our blocks by content: translations through their old pairs, commentaries by transclusion, which agents choose and the script checks. It writes `realign-override.json`, whose pairs `recut_edition.py` puts in place of the 1:1-map ones. Output in `0-INBOX/segment-migration/`. |
| `install-skills.py` | Installs skills from the shared skill library into `4-SYSTEM/Skills/`, resolving the library's logical location names to this vault's paths and writing the `.claude/commands/` stubs. See [`../How-to guides/Sync with rails-template.md`](../How-to%20guides/Sync%20with%20rails-template.md). |

## Conventions

**Vendored code records its upstream.** If you copy a tool in from another repository rather than writing it here, put an `UPSTREAM.md` beside it recording the source repository, the path, the commit it was pinned at, and the date. Make the first commit byte-identical to upstream so that every later commit reads as your delta — then a re-sync is a diff rather than an archaeology exercise. Say in the same file *why* it was forked, and whether the changes should be offered back upstream.

**Nothing here writes to `1-SOURCES/` in place.** Scripts may create whole files from reviewed inbox material; they may not rewrite a source file's content.

**Credentials never live in the repository.** A script that needs one reads it from the environment or from a `.env` file that is git-ignored, and ships a `.env.example` containing **placeholders only** — never a real address, password or token, even an expired one.

**A linter's or parser's output goes in its own `output/` folder**: other tools read it from there (`library-upload`, `segment-migration`). It is committed once the texts are on prod. Any other generated output goes to `0-INBOX/`, not into this folder.
