---
name: translation-upload
description: >
  Lint, parse and upload finished translations to the library backend
  (library-prod.webuddhist.com) as editions of their own texts — aligned
  segment-for-segment to the published root edition, with their own table of
  contents, yigchungs and durchens. Dry-run by default; only translations in the
  upload queue whose root is published; reuses an existing text id rather than
  creating a duplicate; never executes without explicit human confirmation.

  Trigger this skill when the user wants a translation published: "upload the
  translation", "push this to the library", "publish the English", "send it to the
  backend", "why did the upload fail", "re-upload after the re-cut".
---

# translation-upload

The translation-side counterpart of `root-text-upload`. One script, `4-SYSTEM/Skills/translation-upload/scripts/upload_translation.py`, runs the vault's linter and parser (`4-SYSTEM/scripts/linter-root-text/`, `4-SYSTEM/scripts/parser-root-text/`) and talks to the library API at **`https://library-prod.webuddhist.com`**:

```
1. POST   texts                                   <- <stem>.text.json       only when the file has no text_id
2. POST   texts/{text_id}/editions                <- <stem>.edition.json    -> edition_id
3. PUT    editions/{root_edition}/alignments/{edition_id}
                                                  <- <stem>.alignment.json  (the root is the SOURCE side)
4. POST   editions/{edition_id}/table-of-contents <- <stem>.toc.json        -> toc_id
5. POST   editions/{edition_id}/yigchungs         <- the list in <stem>.yigchungs.json
6. POST   editions/{edition_id}/durchens          <- the list in <stem>.durchens.json
```

**Why the shape matters.** A translation is its own *text* on the backend, marked as a translation of the root's text id — a link that can only be set when the text is created, never patched afterwards. It has its own *edition* (the content, plus a segmentation whose references are the block IDs), an *alignment* from the root edition's segments to its own (identity pairs, because block `^N` here renders block `^N` of the root), a *table of contents* whose spans mirror the root's, and its own *yigchungs* — the `<small>` colophons and instructions, which would otherwise be published as ordinary text.

**Why deletion is dangerous.** Deleting a segmentation on the backend deletes every alignment hanging off it. A corpus has been lost this way and had to be re-cut and re-uploaded under its surviving text ids. That is the reason for Rule 3 below: reuse, never re-create.

---

## Inputs

| Input | Description | Required |
|---|---|---|
| **Translation files** | `file_type: translation` files in `1-SOURCES/Translations/` whose body is block-ID aligned to the root and whose `root_text:` resolves to it. Pass paths, or `--queue` for the whole translation upload queue (`--only 03,05` to narrow it) | yes |
| **Upload queue** | The *Translations* section of `0-INBOX/library-upload-status.json` (written by `library-text-lookup`'s `library_status.py`). A file without `text_id` is uploaded only if its row has `upload: queue` — i.e. its root is uploaded | yes |
| **Root ids** | The root file's frontmatter must carry `text_id` and `edition_id` — the root is published first (`root-text-upload`) | yes |
| **Credentials** | `api_key=…` in the git-ignored vault-root `.env` (or `4-SYSTEM/scripts/.env`). `X-Application` defaults to `webuddhist` (`WEBUDDHIST_APP`); the key is refused without it. The host defaults to `https://library-prod.webuddhist.com` (`WEBUDDHIST_API_BASE`). Never print, pass on the command line, or commit the key | yes |

## What the file must look like

- **Frontmatter**: `title` in the target language, `language`, `lang_tag`, `file_type: translation`, `root_text`, `category_id`, `license`, `source`; optionally `tag_ids`, `translator`, `alt_titles`. Do **not** set `translation_of` by hand — the linter resolves it from the root's `text_id` and writes it into the file.
- `tag_ids` in a translation's frontmatter are **not sent**: a translation inherits its tags from its root, and `POST /v2/texts` with `tag_ids` on a translation fails with 404 (`Work … or Tag … not found`).
- `text_id` present only when the translation text already exists on the backend, so it is reused; `edition_id`, `aligned_to_edition_id` and `toc_id` stay empty until this skill fills them.
- **Body**: the title line with its ID, then the root's headings with their `^<path>-0` IDs (headings are not transcluded), then for each block a transclusion of the root block, a blank line, and the translation ending in its own matching ` ^<id>`. Every block carries an ID — the linter rejects a block without one.

## Output

- The lint report and the parser payloads, under the linter's and parser's `output/` folders.
- On `--execute`: `text_id`, `edition_id`, `aligned_to_edition_id` and `toc_id` patched into the file's frontmatter after each successful call; one receipt per call in `4-SYSTEM/Skills/translation-upload/scripts/upload_ledger.json` — so an interrupted run resumes and a step whose id is already recorded is skipped; and a refreshed `0-INBOX/library-upload-status.md`.

---

## Output file format

Frontmatter after a successful upload:

```yaml
file_type: translation
category_id: LCorCb2K98p3TICt3UCDm
tag_ids: [FZ5STsdU0eLvo7Nb2CpvH]
license: public
source: https://webuddhist.com/
translation_of: <root text_id — written by the linter>
text_id: <id from POST /v2/texts>
edition_id: <id from POST /v2/texts/{text_id}/editions>
aligned_to_edition_id: <the root's edition_id>
toc_id: <id from POST /v2/editions/{edition_id}/table-of-contents>
```

Dry-run report, per file:

```
== 09. The Tea Offering Deathless Amrita.md
  payloads: 2410 chars, 8 segments, 8 alignment pairs, 1 yigchungs, 0 durchens — checks passed
  live root AMC8U39WVwRCJPiuPXSyH: 8 segments, references identical ✓
  live: root has no en translation, no en text with this title ✓
  text       POST /v2/texts                                     -> create (translation_of 2Hz1mmfJ0ujzU8lBLgGOd)
  edition    POST /v2/texts/{text_id}/editions                  -> create
  alignment  PUT  /v2/editions/AMC8U39WVwRCJPiuPXSyH/alignments/{edition_id} -> put 8 pairs
  toc        POST /v2/editions/{edition_id}/table-of-contents   -> create
  yigchungs  POST /v2/editions/{edition_id}/yigchungs           -> send 1
  durchens   POST /v2/editions/{edition_id}/durchens            -> none to send
```

---

## Rules

1. **Dry run is the default, and is always run first.** It lints, parses, and checks — read-only — that the edition's references equal the live root's segment references one for one, that the alignment is identity, that `translation_of` is the root's `text_id`, and that nothing in this language already exists for the root. A file that fails a check is skipped with its reason.
2. **Never pass `--execute` without explicit human confirmation in the conversation.** A dry-run summary is not consent. State what will be sent — host, files, segment and pair counts, yigchungs — and wait for a clear yes. Confirmation covers that batch only.
3. **Never re-create a text that exists.** A file carrying `text_id` reuses it. A root that already has a live translation in this language, or a live text in this language with the same title, blocks creation: stop and report — the human decides. Re-creating loses every alignment that referenced the old segmentation. When the human decides that ours is a separate translation to go up beside the library's own, record it in `0-INBOX/translation-upload-decisions.json`: file number, `allow_language`, `decided` with the date and the human's words, `why` with the evidence. That entry lifts the language check only; the same-title check still blocks.
4. **Only the upload queue.** A file without `text_id` that is not `upload: queue` in the status report is refused. Do not edit the status report or the reasons file to get past this guard.
5. **The root's live segmentation is the truth.** If the file's block IDs differ from the live root's references, fix the file or re-upload the root — never the payload.
6. **Never post annotations twice.** Yigchungs and durchens are sent only to an edition that has none of that kind; the API does not check for duplicates.
7. **Ids go back into the file.** After `--execute` the file carries its ids and the ledger holds the receipts. The run stops on the first API error; re-running the same command resumes.
8. **Start small.** The first execute of a session uploads one translation (`--only`), then `--verify` it, before the rest.

---

## Procedure

### Step 0 — Structural check

Run `translation-alignment-check` first. It must pass before anything below runs.

### Step 1 — Dry run

```bash
python -X utf8 4-SYSTEM/Skills/translation-upload/scripts/upload_translation.py --queue
```

Read the linter warnings (a translator with no authority id is skipped, not an error), the per-file counts, the live checks and the plan, then every `SKIPPED` line and the final `ready / skipped` counts. The linter writes `translation_of` into each file; that is expected.

### Step 2 — Confirm with the human

State: the host, the files (or `--only` numbers), segments, alignment pairs, yigchungs, and that the files' frontmatter will be patched. Wait for a clear yes.

### Step 3 — Execute

```bash
python -X utf8 4-SYSTEM/Skills/translation-upload/scripts/upload_translation.py --queue --only 09 --skip-lint --execute
```

It stops on the first error. The ids assigned so far are already in the files and the ledger, so re-running the same command resumes rather than duplicating.

### Step 4 — Verify

```bash
python -X utf8 4-SYSTEM/Skills/translation-upload/scripts/upload_translation.py "<translation file>" --verify
```

Fetches the text, the edition's segments, the alignment, the table of contents and the yigchungs. Compare against the file: same segment count, alignment identity over every segment, one TOC, the payload's yigchung count.

### Step 5 — Report and record

Report per translation: text id, edition id, TOC id, segments, pairs, yigchungs. The status report is refreshed by `--execute`. Commit the patched files and the ledger.

---

## Completion check

- [ ] Dry run read back: lint clean, parse counts right, live checks passed, plan as expected
- [ ] `translation-alignment-check` passed
- [ ] Human confirmed `--execute` in this conversation, with the host named
- [ ] First translation of the session uploaded alone and verified before the rest
- [ ] `--execute` ran to completion; ids patched into the files; receipts in the ledger
- [ ] `--verify` read back and matches the files
- [ ] `0-INBOX/library-upload-status.md` refreshed and shows the translations as uploaded
- [ ] Nothing under `1-SOURCES/` changed except `translation_of` and the id fields
