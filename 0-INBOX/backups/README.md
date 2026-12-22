# Backups of 1-SOURCES frontmatter edits — 2026-10-30

Copies of every root text (`Text/`) and translation (`Translations/`) taken just before each frontmatter change, under the files' original names. To undo a change, copy a file from the matching set back over its `1-SOURCES/` original. Each change only added or replaced frontmatter lines; no text body was touched.

| Set | Taken before | Change made |
|---|---|---|
| `1-before-category_id/` | any edit — **the untouched originals** | added `category_id: LCorCb2K98p3TICt3UCDm` (Liturgy) after `file_type` |
| `2-before-tag_ids/` | the tag change | added `tag_ids: [FZ5STsdU0eLvo7Nb2CpvH]` (Chants) after `category_id` |
| `3-before-license-source/` | the license/source change | added `license: public` and `source: https://webuddhist.com/` after `tag_ids`; set #35 (root and translation) to `category_id: uGpinx0GZlvU1uw44RyYS` (Prajñāpāramitā) — see `../category-decisions.md` |

| `4-before-lint/` | the first linter run on the 39 queued root texts | nothing — the linter wrote no frontmatter back |
| `5-before-format-fixes/` | the format fixes (7 root texts) | #18–22: no-break spaces made plain (`clean-whitespace`); #24: space added before `^1-82` and `^1-83`; #34: double space before `^1-1` made single |

| `6-before-relint/` | the second linter run on the 39 queued root texts | nothing — the linter wrote no frontmatter back |
| `7-before-heading-transclusions/Translations/` | removing heading transclusions (all 49 translations) | removed the 109 `![[<root>#^0]]` / `#^1-0` / `#^1-N-0` lines above the translations' headings, with the blank line after each |
| `8-before-translation-cleanup/Translations/` | the #18 translation's whitespace cleanup | 7 no-break spaces made plain (`clean-whitespace`) |
| `9-before-translation-lint/Translations/` | the first linter run on the 39 queued translations | the linter added `translation_of: <root text_id>` to each |
| `10-before-32-retitle/` | retitling #32 (root and translation) | root `title` → སྟག་ལུང་པའི་ལམ་རིམ་སྨོན་ལམ, translation `title` → The Taklung Lamrim Aspiration Prayer; the old titles moved to `alt_titles`. Body headings and file names unchanged |
| `11-before-32-translation-lint/Translations/` | the linter run on the #32 translation | the linter adds `translation_of: <root text_id>` |
| `13-before-02-ids/Text/` | writing #02's library ids after its in-place re-cut | added `text_id: Tqh7WbzjdF9mxrIx9qGGT`, `edition_id: BEviNp2GVbhwTAYVDoB1z`, `toc_id: 8IyGpeCwWtXS21dUzuBh4` after `source:` |
| `14-before-recut-ids/Text/` | writing the library ids of #04, #06, #24, #25, #26, #28, #49 after their in-place re-cut | added `text_id`, `edition_id`, `toc_id` after `source:` (3 lines each, nothing removed) |
| `15-before-en-recut/Translations/` | the in-place re-cut of the library English editions of #02, #04, #06, #24, #25, #26, #28, #49 | the linter added `translation_of`; the re-cut wrote `text_id`, `edition_id`, `aligned_to_edition_id`, `toc_id` |
| `16-before-35-ids/Text/` | writing #35's library ids after its in-place re-cut (2026-10-31) | added `text_id: bt0xXVpb3CcXI6cYqTr8n`, `edition_id: V7DB0V8522WjIyoxpkjuP`, `toc_id: s9JdQQOsSt6wVvLEcXZcE` after `source:` (3 lines, nothing removed, body unchanged) |
| `17-before-35-root-title/` | moving the library root bt0xXVpb3CcXI6cYqTr8n's English title into `alt_titles` (2026-10-31, the user's instruction), so our English #35 could take "The Heart of Wisdom" | **a library record, not a vault file**: the live `GET /v2/texts/bt0x…` before the `PATCH`. `title.en` removed, `{"en": "The Heart of Wisdom"}` appended to `alt_titles`; no other field changed. To undo, `PATCH` its `title` and `alt_titles` back from this file. **Undone on 2026-11-01**, after the library deployed a fix for the title clash: `title` and `alt_titles` restored from this file, read back equal |
| `12-before-held-back-lint/Text/` | the linter and parser run on the 9 held-back roots (for `compare_held_back.py`) | nothing — checked byte for byte afterwards |

Scratch material: not cited from anywhere. Delete once the changes are committed.
