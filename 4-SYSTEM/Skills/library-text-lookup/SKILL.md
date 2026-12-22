---
name: library-text-lookup
description: >
  Read-only check of which local source texts already exist in the WeBuddhist
  library backend (Tibetan texts only by default) — by frontmatter text_id, by
  title, and by searching their content — confirmed by comparing each
  candidate's live edition with the file. Also writes and refreshes the
  root-text upload-status report (text, edition, segmentation, TOC, durchen,
  yigchung, translations), which is regenerated after every upload.

  Trigger this skill when the user asks: "which texts are already uploaded",
  "is this text on the library", "find the text_id for …", "check before we
  upload", "search the backend for these titles", "update the upload report",
  "what's the upload status", or right after any upload has run.
profile: rails-vault
---

# library-text-lookup

Three scripts against the live library at `library-prod.webuddhist.com`:

- **`lookup_texts.py`** matches local markdown texts (normally `1-SOURCES/Text/`) against the library and says, per file, whether the same text is already there and under which `text_id`.
- **`library_status.py`** writes the upload-status report for every root text: whether it is uploaded, its text, edition(s), segmentation, table of contents, durchen and yigchung counts, and translations. A second section lists every file in `1-SOURCES/Translations/`: a translation is **queued** once its root text is uploaded, held back with the root's reason while the root is not, and **uploaded** once it carries its own `text_id`. It is re-run after every upload so the report stays current.
- **`compare_held_back.py`** sets every held-back root (`don't upload` with a library match) beside the library text it matched: our frontmatter against the library's text and edition records, and our segmentation against each library edition's — segment count, how a segment is cut (four-line stanza, stanza on one line, one verse line, prose), verse lines, and how many of our lines and segments the library has exactly or closely. Writes `0-INBOX/held-back-comparison.md`.

A title match alone is not proof. Classical titles repeat (there are several *Lamrim aspiration prayers*), the same verse opens many unrelated texts, and a library copy of a well-known prayer may be another tradition's edition (one copy of the བསྟན་འབར་མ ends with a Tsongkhapa dedication where ours ends with Taklung lines). So every candidate is confirmed by fetching its edition and comparing it syllable by syllable with the file. The failures this prevents are a duplicate upload, and reusing the `text_id` of a different text or a different edition.

---

## Inputs

| Input | Description | Required |
|---|---|---|
| **Files** | `lookup_texts.py`: one markdown file or a folder. `library_status.py`: the root-text folder (default `1-SOURCES/Text`). Each file should carry `title:` in its frontmatter; a file whose upload is done carries `text_id:` (and `edition_id:`) | yes |
| **API key** | `api_key=…` in a git-ignored `.env` at the vault root (or `4-SYSTEM/scripts/.env`). Also accepted: `API_KEY`, `WEBUDDHIST_API_KEY`. Never print it, pass it on the command line, or commit it | yes |
| **Application** | `WEBUDDHIST_APP` in the same `.env`, sent as `X-Application`. Defaults to `webuddhist` — the key is refused (401 "API key not authorized for this application") without it | no |
| **Host** | `WEBUDDHIST_API_BASE`, default `https://library-prod.webuddhist.com` | no |
| **Language** | Library texts are filtered to one language, default `bo` (Tibetan): the title search, the catalogue scan and the content-search hits all drop other languages | no |
| **Reasons** | `0-INBOX/library-upload-reasons.json` — human reasons not to upload, keyed by file number: `{"04": {"reason": "…", "verified": "…"}}`. A text listed here is marked `don't upload` and its reason replaces the automatic one; `verified` is printed under the table as evidence | no |

## Output

- `lookup_texts.py`: a per-file report on stdout; with `--json <path>` the full result set. Writes nothing else.
- `library_status.py`: `0-INBOX/library-upload-status.md` (the report) and `0-INBOX/library-upload-status.json` (sidecar: full details plus the cached matches). `--out` changes the path. Writes nothing else.
- `compare_held_back.py`: `0-INBOX/held-back-comparison.md` (`--out` changes it, `--only 25,28` narrows it). It runs the vault's linter and parser on the held-back roots through `root-text-upload`, so their payloads appear in the linter's and parser's `output/` folders; nothing is sent.

No script patches `text_id` into any file.

---

## Output file format

`lookup_texts.py` stdout:

```
library: https://library-prod.webuddhist.com   language: bo   catalogue: 722 texts   files: 49

[UPLOADED] 25. འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ་བཞུགས་སོ.md
    HfTEGGmFOf7N5AMd05vq4  sim=0.97 cov=0.91 rev=0.93  UPLOADED  via=title:exact,content:3/3  འཕགས་པ་བཟང་པོ་…
[SAME TITLE ONLY] 32. ལམ་རིམ་སྨོན་ལམ.md
[not found] 03. སྟག་ལུང་པའི་ཆོས་སྤྱོད་བཅོ་ལྔ་བཞུགས་སོ.md

summary: UPLOADED: 1, SAME TITLE ONLY: 1, not found: 1
```

`library-upload-status.md`:

```markdown
---
title: Library upload status — root texts
generated: 2026-10-30 11:57
library: https://library-prod.webuddhist.com
language: bo
generator: 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py
---

# Library upload status — root texts

**Upload queue: n** · don't upload: n · uploaded: n

| # | Root text | Upload | Reason | Library match | text_id | Edition | Segmentation | TOC | Durchen | Yigchung | Translations | Match score |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 02 | [[1-SOURCES/Text/02. …\|…]] | don't upload | Already in the library as `Tqh7…` — near-identical (sim 0.96). | SAME TEXT | `Tqh7…` | `BEvi…` (critical) | 12 (verse) | no | 0 | 0 | 6 (en, hi, …) | sim 0.96 · cov 0.88 |
| 03 | [[1-SOURCES/Text/03. …\|…]] | **queue** | — | — | — | — | — | — | — | — | — | — |

## Evidence for the recorded reasons
- **04** — 2026-10-30: segmentation exists but is 4 paragraph-sized segments …
```

**Upload column** — the only rule for the queue:

| Upload | When |
|---|---|
| **queue** | clean: the lookup found nothing of this text in the library, and the reasons file has no entry for it |
| don't upload | everything else — any library match (SAME TEXT, OTHER EDITION, PARTIAL, INSIDE ANOTHER, SAME TITLE ONLY), an `ERROR`, or an entry in the reasons file. The Reason column says why: the human reason if recorded, else the lookup's finding |
| uploaded | the file's frontmatter carries a live `text_id` |

**Signals** (`via`): `frontmatter`, `title:exact` / `title:contains` / `title:fuzzy` (tsheg, shad, spaces and the formulaic ending — བཞུགས་སོ, ཞེས་བྱ་བ — ignored), `content:k/n` (k of n probe lines found by exact content search; at least 2 needed), `deep` (found by `--deep`).

**Scores** on Tibetan syllables: `sim` = sequence similarity (tolerant of spelling variants); `cov` = share of the file's 4-grams in the edition; `rev` = share of the edition's 4-grams in the file.

| Lookup verdict | Report "Library match" | Meaning |
|---|---|---|
| — | `UPLOADED` | the file's frontmatter carries this live `text_id` |
| `UPLOADED` | `SAME TEXT` | sim ≥ 0.95 — near-verbatim; confirm, then record the id in the file |
| `OTHER EDITION` | `OTHER EDITION` | 0.85 ≤ sim < 0.95 — the same work in another edition; not this file's upload |
| `INSIDE ANOTHER` | `INSIDE ANOTHER` | cov ≥ 0.85, rev < 0.5 — inside a larger compilation or commentary |
| `PARTIAL MATCH` | `PARTIAL` | sim ≥ 0.6 or cov ≥ 0.5 — a human decides |
| `SAME TITLE ONLY` | `SAME TITLE ONLY` | same title, different content |
| `not found` | `not uploaded` | no candidate |

---

## Rules

1. **Read-only against the library.** Both scripts issue GET requests only. Never add a write call to them.
2. **The key stays in `.env`.** Never echo it, put it in a command, a URL, a log, or a committed file. `.env` must stay listed in `.gitignore`.
3. **Tibetan only by default.** Do not widen `--language` unless the human asks; a translation in another language is never a match for a root text.
4. **A title match is not an identification.** Report a `text_id` as this file's upload only when it is in the file's frontmatter, or on a `SAME TEXT` status the human has confirmed. `OTHER EDITION`, `INSIDE ANOTHER` and `SAME TITLE ONLY` are explicitly *not* this file's upload.
5. **Only clean texts are queued for upload.** Any library match — even `SAME TITLE ONLY` — or an `ERROR` marks the text `don't upload`, with its reason. A human who wants one uploaded anyway says so explicitly; it is never inferred.
6. **Regenerate the report after every upload.** Any skill or script that creates a text, edition, segmentation, TOC, durchen or yigchung on the library finishes by running `library_status.py`. The report is generated — never edit it by hand.
7. **Never patch `1-SOURCES/` from this skill's output on your own.** Adding a confirmed `text_id` / `edition_id` to a source file's frontmatter is a permitted metadata addition, but only after the human confirms the match, one file at a time.

---

## Procedure

### A. Check before uploading (lookup)

1. Check the key is configured: `.env` exists at the vault root (or `4-SYSTEM/scripts/.env`) with an `api_key=` line. Do not print the file. If it is missing, stop and ask the human to add it.
2. Run from the vault root:
   ```bash
   python 4-SYSTEM/Skills/library-text-lookup/scripts/lookup_texts.py 1-SOURCES/Text --deep
   ```
   For one file, pass its path. `--deep` also compares against every Tibetan text in the Liturgy category (pass a category id to scan another). `--all` lists every candidate. `--json <path>` saves the results.
3. Read the summary line, then each non-`not found` block, and report per Rules 4–5.

### B. Refresh the upload-status report

1. Run from the vault root:
   ```bash
   python 4-SYSTEM/Skills/library-text-lookup/scripts/library_status.py
   ```
   Files with a `text_id` are read straight from the library. Files without one are matched once and the match is cached in the sidecar by file content; add `--refresh` to re-match everything (with `--deep` for the full scan), or `--no-lookup` to use frontmatter ids only.
2. Open `0-INBOX/library-upload-status.md`, read the summary line and the Notes section, and report any `ERROR` row (a frontmatter `text_id` or `edition_id` that the library does not have).
3. If the human confirms a `SAME TEXT` match, add `text_id:` (and `edition_id:`) to that file's frontmatter, then re-run step 1 — the row turns `UPLOADED`.
4. When the human gives a reason for not uploading a text (or a better reason than the lookup's), record it in `0-INBOX/library-upload-reasons.json` with what was verified, then re-run step 1.

### C. Compare the held-back texts with the library

1. After step B, run:
   ```bash
   python -X utf8 4-SYSTEM/Skills/library-text-lookup/scripts/compare_held_back.py
   ```
2. Open `0-INBOX/held-back-comparison.md`. Report from the summary which held-back texts the library cuts the same way as ours (high *close* line and segment scores) and which it cuts differently, and the metadata fields marked ⚑. The status report's evidence section links to it.

---

## Completion check

- [ ] Script(s) ran over every requested file with no unresolved `ERROR`
- [ ] Only Tibetan library texts were considered (or the language the human asked for)
- [ ] Every `SAME TEXT` / `UPLOADED` row reported with text id, edition id and scores
- [ ] Only clean texts are in the upload queue; every other row is `don't upload` with a reason
- [ ] No `OTHER EDITION`, `SAME TITLE ONLY` or `INSIDE ANOTHER` candidate reported as an upload of the file
- [ ] After an upload: `library_status.py` re-run and the report's `generated:` date is current
- [ ] The API key appears nowhere in output, commits, or files outside `.env`
- [ ] No file under `1-SOURCES/` changed without the human's confirmation
