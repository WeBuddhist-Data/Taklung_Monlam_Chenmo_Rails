# Segment migration — the 9 held-back root texts

Snapshot taken 2026-10-30 from `library-prod.webuddhist.com`, read-only. Nothing on the library has changed yet.

Other tools may bookmark an `edition_id` or a `segment_id`. Re-cutting a library critical edition into our segmentation replaces every segment id, so each old id is recorded here and mapped to its successor.

## Files per text (`<NN>/`)

| File | What it holds |
|---|---|
| `library-snapshot.json` | The text record, every edition, the critical edition's content, segmentation id, every segment (id, reference, type, line spans, text), TOC, yigchungs, durchens, every alignment context with all its segment pairs, and the translations |
| `segment-map.planned.json` | One row per old segment: old segment id → our block ID (`new_reference`) or `null`, with the content similarity of the pair. One to one, order-preserving; built before anything changes |
| `segment_map_<NN>.json` | *Written by the re-cut* (e.g. `02/segment_map_02.json`). The final `{"segment": [{"old_segment_id", "new_segment_id"}]}` — `new_segment_id` is `null` where the old segment has no 1:1 successor |
| `recut-log.json` | *Written by the re-cut.* Every completed step with its time and result, so an interrupted run resumes |

Scripts in `4-SYSTEM/scripts/segment-migration/`: `snapshot_editions.py`, `map_segments.py`, `recut_edition.py` (dry run by default; `--only NN --execute`, `--verify`, `--restore`), and for a full re-alignment of the aligned editions (#35) `download_dependents.py` and `realign_dependents.py`.

**English translations** (`recut_translation.py`). After its root, the library's English edition of each text is re-cut the same way with our English translation: same text, same edition id, aligned block for block to the re-cut root. Its files sit beside the root's: `en-library-snapshot.json`, `en-recut-log.json`, `segment_map_<NN>_en.json`. Two translations share no wording, so old English segments are mapped through the root: old English segment → the old root segment it was aligned to → that segment's 1:1 successor → our English block with the same ID. Null where the chain breaks.

**Mapping rule.** By content, one to one: both texts are aligned syllable by syllable, each (old, new) pair gets a Dice similarity from the syllables they share, and the order-preserving 1:1 pairing with the highest total is kept, using only pairs ≥ 0.5. An old segment with no partner — the old edition has more segments, or the segment was split, merged or dropped in ours — maps to `null`.

## The 9 critical editions

| # | Text | Critical edition | Segmentation | Old segments | Our segments | Planned pairs | Old with no successor | Ours with no old | English translation (aligned to the critical edition) | Other aligned translations |
|---|---|---|---|---|---|---|---|---|---|---|
| 02 | `Tqh7WbzjdF9mxrIx9qGGT` | `BEviNp2GVbhwTAYVDoB1z` | `6pJqm9Q0ty3OVNhqvuxBF` | 12 | 13 | 12 (one-to-one, shifted by 1) | — | `1-1` (homage line) | `5VfPK3FKqBkjNDridZE9x` *The Seven Branches*, 12 pairs | hi, mn, ne, vi, zh |
| 04 | `N4loXiCK144VPVHVSJaUG` | `xdOKmSRBcOgrEBDPaVBRk` | `yJ9ALpPG9olOQK71vKZIE` | 4 | 73 | 68 (each paragraph → many lines) | — | 5 | `q0q6diHoLP6Dmr44TS5LA` *The Noble Sūtra of Recalling the Three Jewels*, 4 pairs | hi, mn, ne, vi, zh |
| 06 | `nhXxS7zxf9rzbmIKyK1L2` | `RU2DH2HFFdyWufgnplS1e` | `j8WNVxdiscEsPA2FOHm9W` | 19 | 18 | 19 (1–18 same number) | `19` (attribution line) | — | `wh96h7P5f11nMQnj3ziap` *Praise of the Buddha*, 19 pairs | hi, mn, ne, vi, zh |
| 24 | `xwxtVIpGmMP8EySCorQLp` | `exSrreS5O6MSHU0694Ykv` | `0NgDb0t1h7WtfOnapqT2b` | 9 | 90 | 87 | `1` | 4 | `gkuok3APEwp3CQoLamC5S` *The Bodhisattva's Confession of Downfalls*, 9 pairs | hi, mn, ne, vi, zh |
| 25 | `HfTEGGmFOf7N5AMd05vq4` | `MRWJADM7XHzkWre7muf0q` | `bEhmZFN2M5os3cIjGn2hV` | 66 | 66 | 68 | — | — | `UAc5Z4FkE00SETCgY3EXF` *The King of Aspiration Prayers*, 66 pairs | hi, mn, ne, vi, zh |
| 26 | `SClA1JiIroXSx5MnwSsuz` | `nI0G0IFn7Dtot3x3JQIkT` | `iRvmvO5TqX4vrqrxwyrgK` | 27 | 28 | 27 | `1`, `2` (title lines) | 3 | `x6FoB8DWtkReXETX2DNXo` *The Noble Maitreya's King of Aspirations*, 27 pairs | hi, mn, ne, vi, zh |
| 28 | `17Ui1qnL3NJCnEowPZ2ZQ` | `f7qs8kKZMFZ30ynqq7cif` | `S9EcFJ7nhnsj8oIVZeKZ2` | 56 | 56 | 62 (41–50 regrouped) | `56` | — | `1JV8GzsC9Q938KzIMd5ul` *Aspiration Prayer from the Bodhicharyāvatāra*, 56 pairs | hi, mn, ne, vi, zh |
| 35 | `bt0xXVpb3CcXI6cYqTr8n` | `V7DB0V8522WjIyoxpkjuP` | `0FMLKNeUew5RajpolI2az` | 32 | 73 | 64 | `1-3`, `3-1` | 12 | `nAeaBpPotJGaMqCyZxV0j` *The Heart of the Blessed Mother…*, 32 pairs; `JDKwwWvxUyLyZYHZfxT7k` *The Sūtra of the Heart of Transcendent Wisdom*, 31 pairs | zh (30 pairs); also a diplomatic edition `kCC9HbEhy1RLWYaNNBEr9` |
| 49 | `JzdTksx02HFu7AJcrZoca` | `D1SKehgiivid8Q9LJmqmU` | `Ie8f4filkjtnjrzUqUoiV` | 19 | 19 | 19 | `17` (Tsongkhapa stanza) | `1-19` | `afgXrSYjYkDRdi0yyC7Am` *Prayer for the Future of the Dharma*, 19 pairs | hi, mn, ne, vi, zh |

None of the 9 editions has yigchungs, durchens or segment tags. Only #35 has a table of contents (1).

## What a re-cut touches

- **Alignments.** Every text has 6 translations (#35: 3) aligned segment for segment to the critical edition — 55 alignment contexts in all. Deleting a segmentation deletes every alignment that hangs off it. The translations' own segments are not changed; their alignments to the root must be put back, root side re-keyed through the map.
- **Content.** Our segmentation's spans are positions in *our* text. Where the library's wording differs (spelling, missing or extra stanzas — #49 ends with Gelug dedications, ours with Taklung ones), uploading our segmentation means either replacing the edition's content with ours, or cutting the library's own text at our block boundaries.
- **The edition id stays.** Only the segmentation id and the segment ids change.
- **Not only English.** Every text but #35 also has Chinese, Hindi, Mongolian, Nepali and Vietnamese translations (#35: two English, one Chinese). All were made from the library's earlier wording; after a re-cut their alignment is restored through the 1:1 map but needs proper fixing. The status report's Notes section says so for each re-cut text, with the pairs each translation kept.
- **#35 is used by other texts.** Besides its 2 English and 1 Chinese translations, three commentaries (Tāranātha `JmjgpOmWu27Z8Qu0zldVO`, Vimalamitra `OZUuFf2TG8JOgD95uwSBA`, Praśāstrasena `QZGVWIFEDxv5DJy2byPDj`) and a Sanskrit edition (`j0aFMqWUNkfR99ekbFf4T`) are aligned *to* its critical edition. A re-cut keeps 36 of 79, 34 of 61, 25 of 73 and 20 of 28 of their pairs.

## #35 — re-cut with every aligned edition re-aligned (2026-10-31)

#35's critical edition `V7DB0V8522WjIyoxpkjuP` was re-cut in place like the others: same text and edition id, our 73 blocks, verified 14/14. Its old → new segment ids are in `35/segment_map_35.json`, built 1:1 by content, with 10 nulls: 4 old segments are absent from our file, and 6 were split across several of our blocks. Our blocks are finer than the library's (73 against 32), so the 1:1 map would have kept only 22 of 32 pairs for each aligned edition. Instead, all 7 aligned editions were re-aligned to our blocks by content before the upload, and those pairs were put directly (`realign-override.json`, read by `recut_edition.py`).

1. **Downloaded** (`download_dependents.py`): each aligned edition with its text and live pairs, in `35/dependents/<edition_id>.json` and `.md`.
2. **Where each old root segment's text is now** (`realign_dependents.py`, from a syllable alignment): one old segment → one or more of our blocks. A block that joins two old segments belongs to both (2-10 + 2-11 → ^1-42).
   - **Absent from our file:** `0-1` title, `1-3` བམ་པོ་གཅིག་གོ, `2-21` closing title, `3-1` translators' colophon. Pairs to these are dropped.
   - **Ours only:** ^1-1 (homage verse), ^1-36, ^1-62–^1-73 (closing liturgy). These get no pair.
3. **Translations and the Sanskrit edition:** each old pair goes to every block of the old segment. A translation segment renders the whole passage.
4. **Commentaries — transclusion:** one isolated Opus agent per commentary chose, for each segment, the block(s) it actually comments on, from the blocks of its old passage (`35/dependents/<id>.transclusion-task.md` → `.transclusion.json`). The script accepts a choice only from the candidates, or a block the segment quotes almost whole. One such correction was made: Praśāstrasena 1-63 quotes the mantra, so it went to ^1-50 rather than the preceding passage the old alignment gave. Review view: `35/dependents/<id>.transcluded.md`.

| Aligned edition | Lang | Method | Pairs before → after |
|---|---|---|---|
| `xUsnIpw1eZlQbPUu4MpWt` Tāranātha, ཤེར་ཕྱིན་སྙིང་པོའི་མདོའི་ཚིག་འགྲེལ | bo | transclusion | 79 → 137 (38 of 78 segments narrowed) |
| `IdK1G7Vdnbzw4V6YzFTpV` Vimalamitra, …སྙིང་པོའི་རྒྱ་ཆེར་བཤད་པ | bo | transclusion | 61 → 93 (30 of 61 narrowed) |
| `vMhOG3Aj0aST8UPfUqOLT` Praśāstrasena, Extensive Commentary | bo | transclusion | 73 → 95 (49 of 69 narrowed) |
| `HyBq1Dyy9QlXTPYE563Fi` *The Sūtra of the Heart of Transcendent Wisdom* | en | content | 31 → 59 |
| `WJddwrJM62SyOolKahzlE` *The Heart of the Blessed Mother…* | en | content | 32 → 60 |
| `76bDGiJK4N1awzfSX4sbS` 般若波羅密多心經 | zh | content | 30 → 60 |
| `2C5NmJoo3zcMJHSOqFRtI` प्रज्ञापारमिताहृदय | sa | content | 28 → 58 |

**Carried over from the old alignment, for a reviewer:**
- The agents chose only from each segment's old passage, so a wrong old alignment stays wrong. They flagged several cases:
  - Tāranātha's headings 11-1, 13-1, 14-1 and 17-1 point at a passage other than their topic.
  - Praśāstrasena's 1-67 fits ^1-61 but points at ^1-52–1-54.
  - Vimalamitra's dedication and colophons (8-5 to 8-7) are aligned to the sūtra's closing passage.
- The diplomatic edition `kCC9HbEhy1RLWYaNNBEr9` was not touched.
- Our own English #35 translation was uploaded on 2026-10-31 as a third English translation, beside the library's two, because it is a separate translation (decision in `0-INBOX/translation-upload-decisions.json` (removed from the inbox on 2026-12-22; still in git at commit `f0c743d`)): text `wSCqcyS8XKBHdFb6JYVR7`, edition `iuVuGwiELwu8QynZnVZvg`, TOC `vsZRWP1c1FDywcjd6R21k`, 73 identity pairs, 1 yigchung. To free its title, the root's own English title "The Heart of Wisdom" was moved into the root's `alt_titles` first (backup in `0-INBOX/backups/17-before-35-root-title/` (removed from the inbox on 2026-12-22; still in git at commit `f0c743d`)). On 2026-11-01, after the library deployed a fix for that clash, the root's `title.en` was restored from the backup; the root and its English translation now both carry "The Heart of Wisdom".

## Pairs kept after a re-cut (dry run, 2026-10-30)

| # | Old segments mapped 1:1 | Null | Each translation keeps |
|---|---|---|---|
| 02 | 12 / 12 | — | 12 of 12 |
| 04 | 1 / 4 | 2, 3, 4 | 1 of 4 |
| 06 | 18 / 19 | 19 | 18 of 19 |
| 24 | 3 / 9 | 1, 3, 4, 5, 7, 8 | 3 of 9 |
| 25 | 64 / 66 | 42, 66 | 64 of 66 |
| 26 | 24 / 27 | 1, 2, 27 | 24 of 27 |
| 28 | 54 / 56 | 42, 56 | 54 of 56 |
| 35 | 22 / 32 | 0-1, 1-3, 2-2, 2-6, 2-7, 2-9, 2-11, 2-13, 2-21, 3-1 | 22 of 30–32; commentaries 25–36 of 61–79 |
| 49 | 17 / 19 | 17, 19 | 17 of 19 |
