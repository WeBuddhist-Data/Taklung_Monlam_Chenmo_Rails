# Upstream

| | |
|---|---|
| Source | sibling vault `Nalanda-texts-rails`, `4-SYSTEM/scripts/clean-whitespace/clean_whitespace.py` |
| Copied | 2026-10-30, byte-identical |

**Why:** to clean the odd spaces the root-text linter warns about (`durchen.odd_characters()`). It imports `durchen.py` from `../parser-root-text/`, so it needs that folder beside it.

**Use:** dry run by default; `--write` saves. Run it with `python -X utf8 …` on Windows so the Tibetan file names print.

## Local runs

- 2026-10-30: `1-SOURCES/Text/*.md --write` — 75 no-break spaces (U+00A0) made plain in #18 (12 lines), #19 (25), #20 (5), #21 (5), #22 (28). Backups: `0-INBOX/backups/5-before-format-fixes/` (removed from the inbox on 2026-12-22; still in git at commit `f0c743d`).
