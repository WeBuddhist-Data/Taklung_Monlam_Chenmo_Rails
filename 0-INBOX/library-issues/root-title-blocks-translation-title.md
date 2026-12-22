# A root text's English title blocks its English translation from using the same title

> **Status (2026-11-01):** fixed on the library. The workaround is undone: the root `bt0xXVpb3CcXI6cYqTr8n` has its `title.en` back, alongside its English translation `wSCqcyS8XKBHdFb6JYVR7` with the same title.

**Labels:** `bug` · `api` · `data-model`

## Summary

`POST /v2/texts` won't accept two texts with the same title in the same language, and that check counts every text's `title[lang]`, whatever language the text itself is in. A Tibetan root usually carries an English display title in `title.en`. Its English translation naturally has the same title. So the translation is refused with HTTP 422, even though it *is* that text in English.

## Steps to reproduce

1. Take a root text in `bo` whose `title` includes an English entry. For example `bt0xXVpb3CcXI6cYqTr8n`, as it was before the workaround:
   ```json
   "title": { "bo": "བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ།", "en": "The Heart of Wisdom" }
   ```
2. Create its English translation:
   ```http
   POST /v2/texts
   { "title": { "en": "The Heart of Wisdom" }, "language": "en",
     "translation_of": "bt0xXVpb3CcXI6cYqTr8n", ... }
   ```

## Expected

The translation is created, because its title matches only the root it translates (`translation_of`).

## Actual

```
HTTP 422 — Text with title 'The Heart of Wisdom' in language 'en' already exists
```

## Impact

- An English translation can never use the root's English title. Every translation has to make up a variant ("The Sūtra of the Heart of…", "…Sūtra"), even when the plain title is the right one.
- The same thing happens in every language for which a root carries a display title.
- The 422 is easy to misread. The translations already on the library have different titles, so nothing on the screen looks like a duplicate. The clash is with the root, which is in another language.

## Workaround used (2026-10-31)

We moved the root's English title into `alt_titles`:
```http
PATCH /v2/texts/bt0xXVpb3CcXI6cYqTr8n
{ "title": { "bo": "བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ།" },
  "alt_titles": [ ..., { "en": "The Heart of Wisdom" } ] }
```
After that, the translation `wSCqcyS8XKBHdFb6JYVR7` ("The Heart of Wisdom", `en`) was created without error. So the uniqueness check does **not** look at `alt_titles`.

The trade-off: the root no longer has an English *display* title, so wherever the site shows `title.en` for this root, it now falls back to `bo` or to whatever the client does when no English title exists.

## Proposed fix (any one of these)

1. **Exempt the translation link.** When checking `title[lang]`, skip a clash where the new text's `translation_of` is the text that already holds the title (or where both are translations of the same root, if that is wanted).
2. **Only check texts in that language.** Enforce `title[lang]` uniqueness only among texts whose `language == lang`. A root's display title in another language is a label, not a competing text.
3. **Model display titles separately.** Keep `title` to the text's own language and put cross-language display names somewhere that the uniqueness rule doesn't cover (e.g. `alt_titles` or a `display_title` map). Then derive a root's English label from its English translation where there is one.

Option 1 or 2 is the smallest change. Option 3 also stops the root's English label and its translation's title from drifting apart.

## Questions for the library team

- Is the root's `title.en` meant to be a display label or a real title? The answer decides whether option 2 or 3 is right.
- Should we restore `title.en` on `bt0xXVpb3CcXI6cYqTr8n` once this is fixed? The original record is backed up.
