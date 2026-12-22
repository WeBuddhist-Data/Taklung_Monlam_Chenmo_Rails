---
name: root-text-upload
description: >
  Lint, parse and upload root texts to the WeBuddhist library backend as new
  texts — each with its edition (content and verse segmentation), table of
  contents, yigchung and durchen annotations — and write the new ids back into
  the files. Dry-run by default; only texts in the upload queue; never executes
  without explicit human confirmation.

  Trigger this skill when the user wants root texts published: "upload the root
  texts", "push the queue to the library", "upload #03", "publish the Tibetan",
  "why did the upload stop", "resume the upload", "verify what's live".
profile: rails-vault
---

# root-text-upload

The root-text counterpart of `translation-upload`. One script, `4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py`, runs the vault's linter and parser and sends their payloads to the library API:

```
1. POST  texts                                    <- <stem>.text.json       -> text_id
2. POST  texts/{text_id}/editions                 <- <stem>.edition.json    -> edition_id   (content + segmentation)
3. POST  editions/{edition_id}/table-of-contents  <- <stem>.toc.json        -> toc_id
4. POST  editions/{edition_id}/yigchungs          <- the list in <stem>.yigchungs.json
5. POST  editions/{edition_id}/durchens           <- the list in <stem>.durchens.json
```

**Why the guards exist.** The library already holds many of the classics this vault's sources contain, sometimes in another edition. Uploading a text that is already there makes a duplicate the library cannot tell apart from the original; posting yigchungs twice doubles every mark, because the API does not check for duplicates. So only texts that `library-text-lookup` found nowhere in the library — the **upload queue** — are uploaded, the title is re-checked live just before creating, and annotations are only sent to an edition that has none.

**Why ids go back into the file.** Translations are aligned to the root edition, and every later step (re-upload, verify, translation upload) needs to know which live text a file is. Writing `text_id`, `edition_id` and `toc_id` into the frontmatter after each call also makes an interrupted run resumable: a step whose id is already recorded is skipped.

---

## Inputs

| Input | Description | Required |
|---|---|---|
| **Root texts** | Files in `1-SOURCES/Text/` (`file_type: root-text`) with `title`, `language`/`lang_tag`, `category_id`, `license`, `source`; optional `tag_ids`. Pass paths, or `--queue` for the whole upload queue (`--only 03,05` to narrow it) | yes |
| **Upload queue** | `0-INBOX/library-upload-status.json`, written by `library-text-lookup`'s `library_status.py`. A file without `text_id` is uploaded only if its row there has `upload: queue` | yes |
| **Linter and parser** | `4-SYSTEM/scripts/linter-root-text/` and `4-SYSTEM/scripts/parser-root-text/` (override with the `LINTER` / `PARSER` environment variables) | yes |
| **Credentials** | `api_key=…` in the git-ignored vault-root `.env`. `X-Application` defaults to `webuddhist` (`WEBUDDHIST_APP`), the host to `https://library-prod.webuddhist.com` (`WEBUDDHIST_API_BASE`). Never print, pass on the command line, or commit the key | yes |

## Output

- On `--execute`: the live text, edition, TOC and annotations; `text_id`, `edition_id`, `toc_id` patched into each file's frontmatter (after `source:`); one receipt per call in `4-SYSTEM/Skills/root-text-upload/scripts/upload_ledger.json`; and a refreshed `0-INBOX/library-upload-status.md`.
- In a dry run: nothing written to any file — the lint/parse output folders only.

---

## Output file format

Frontmatter after a successful upload:

```yaml
file_type: root-text
category_id: LCorCb2K98p3TICt3UCDm
tag_ids: [FZ5STsdU0eLvo7Nb2CpvH]
license: public
source: https://webuddhist.com/
text_id: <id from POST /v2/texts>
edition_id: <id from POST /v2/texts/{text_id}/editions>
toc_id: <id from POST /v2/editions/{edition_id}/table-of-contents>
```

Ledger entry (`upload_ledger.json`), keyed by file name:

```json
{
  "03. ….md": {
    "text_id": "…", "edition_id": "…", "toc_id": "…", "yigchungs": 14,
    "log": [{"step": "text", "ts": "2026-10-30T15:02:11", "base": "https://library-prod.webuddhist.com", "text_id": "…"}, …]
  }
}
```

Dry-run report, per file:

```
== 03. སྟག་ལུང་པའི་ཆོས་སྤྱོད་བཅོ་ལྔ་བཞུགས་སོ.md
  payloads: 23616 chars, 170 segments, 14 yigchungs, 0 durchens — checks passed
  live: no bo text with this title ✓
  text       POST /v2/texts                                    -> create
  edition    POST /v2/texts/{text_id}/editions                 -> create
  toc        POST /v2/editions/{edition_id}/table-of-contents  -> create
  yigchungs  POST /v2/editions/{edition_id}/yigchungs          -> send 14
  durchens   POST /v2/editions/{edition_id}/durchens           -> none to send
```

---

## Rules

1. **Dry run is the default, and is always run first.** It lints, parses, checks the payloads and the live library (GET only), and prints the plan. A file that fails a check is skipped with its reason.
2. **Never pass `--execute` without explicit human confirmation in the conversation.** A dry-run summary is not consent. State the host, the files (or `--only` numbers), and the counts of texts, segments and annotations that will be created; wait for a clear yes. Confirmation covers that batch only.
3. **Only the upload queue.** A file without `text_id` that is not `upload: queue` in the status report is refused. Do not edit the status report or the reasons file to get a text past this guard — that is a human decision.
4. **Never create a text that exists.** A live text in the same language with the same title (ignoring tsheg, shad and the formulaic ending) blocks creation. A file that carries `text_id` reuses it.
5. **Never post annotations twice.** Yigchungs and durchens are sent only to an edition that has none of that kind.
6. **The run stops on the first API error.** The ids assigned so far are already in the files and the ledger; re-running the same command resumes.
7. **Start small.** The first execute of a session uploads one text (`--only`), then `--verify` it, before the rest of the queue.
8. **Refresh the report.** `--execute` re-runs `library_status.py` at the end (unless `--no-report`); the uploaded rows turn `uploaded`.

---

## Procedure

1. Check the key is configured: `.env` at the vault root has an `api_key=` line. Do not print it.
2. Dry run:
   ```bash
   python -X utf8 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py --queue
   ```
   (`--skip-lint` reuses fresh lint/parse output; `--only 03,05` narrows the queue.) Read every `SKIPPED` line and the final `ready / skipped` counts.
3. Report to the human: host, number of texts ready, their segment / yigchung / durchen totals, and every skipped file with its reason. Ask for confirmation of a specific batch.
4. On a clear yes, execute that batch — the first time, one text:
   ```bash
   python -X utf8 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py --queue --only 03 --skip-lint --execute
   ```
5. Verify it:
   ```bash
   python -X utf8 4-SYSTEM/Skills/root-text-upload/scripts/upload_root_text.py "1-SOURCES/Text/03. ….md" --verify
   ```
   Segment count and references must equal the source's block IDs; one TOC; the yigchung count must equal the payload's.
6. If the check passes and the human confirms, execute the rest of the confirmed batch the same way, then verify it.
7. Report per text: text id, edition id, TOC id, segments, yigchungs. Commit the patched source files, the ledger and the refreshed status report.

---

## Completion check

- [ ] Dry run read back: every file either `ready` or skipped with a stated reason
- [ ] Human confirmed `--execute` for a named batch on a named host
- [ ] The first text of the session uploaded alone and verified before the rest
- [ ] `--execute` ran to completion; `text_id`, `edition_id`, `toc_id` patched into each uploaded file; receipts in the ledger
- [ ] `--verify` matches the source for every uploaded text (segments, references, TOC, yigchungs)
- [ ] `0-INBOX/library-upload-status.md` refreshed and shows the texts as uploaded
- [ ] No text outside the upload queue was created; no annotation posted twice
- [ ] Nothing in `1-SOURCES/` changed except the three id fields
