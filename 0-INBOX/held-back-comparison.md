---
title: Held-back texts — our files vs the library
generated: 2026-10-30
generator: 4-SYSTEM/Skills/library-text-lookup/scripts/compare_held_back.py
---

# Held-back texts — our files vs the library

Generated 2026-10-30. For every root text held back in [library-upload-status](library-upload-status.md), our file is set against the library text it matched: first the metadata (our frontmatter vs the library's text and edition records), then the segmentation (how the text is cut into segments, and how many lines each segment holds). Read-only: nothing was changed in the library or in the files.

**How to read the segmentation columns**

- **Line spans** — a segment is stored as a list of line spans. Ours follow the file: one block = one segment, one line of the block = one span.
- **Verse lines** — the metrical lines actually in the text, counted at each double *shad* (`། །`). A stanza can sit on four spans (one per verse line) or squeezed onto one span; this count is the same either way.
- **Cut** — the usual shape of a segment: *4-line stanza* (a quatrain over four spans), *stanza on one line* (a quatrain on a single span), *one verse line*, or *prose paragraph / line*. A count in brackets means not every segment has that shape.
- **Lines found** — how many of our line spans occur in the library edition, *exact* (letter for letter, spaces, *tsheg* and *shad* ignored) and *close* (≥ 80 % similar, so spelling variants still count). Low *close* means the line breaks fall in different places.
- **Segments found** — the same test on whole segments: does the library segment start and end where ours does?

## Summary

| # | Library edition | Segments ours / library | Verse lines ours / library | Our cut | Library cut | Lines found exact · close | Segments found exact · close |
|---|---|---|---|---|---|---|---|
| 02 | `BEviNp2GVbhwTAYVDoB1z` (critical) | 13 / 12 | 47 / 47 | 4-line stanza per segment | 4-line stanza per segment | 34/49 (69%) · 47/49 (96%) | 3/13 (23%) · 12/13 (92%) |
| 04 | `xdOKmSRBcOgrEBDPaVBRk` (critical) | 73 / 4 | 78 / 4 | prose paragraph / line per segment (65 of 73) | prose paragraph / line per segment (3 of 4) | 0/77 (0%) · 0/77 (0%) | 0/73 (0%) · 0/73 (0%) |
| 06 | `RU2DH2HFFdyWufgnplS1e` (critical) | 18 / 19 | 72 / 73 | 4-line stanza per segment | 4-line stanza per segment | 38/72 (53%) · 68/72 (94%) | 0/18 (0%) · 18/18 (100%) |
| 24 | `exSrreS5O6MSHU0694Ykv` (critical) | 90 / 9 | 102 / 58 | one verse line per segment (51 of 90) | prose paragraph / line per segment (4 of 9) | 3/102 (3%) · 4/102 (4%) | 0/90 (0%) · 0/90 (0%) |
| 25 | `MRWJADM7XHzkWre7muf0q` (critical) | 66 / 66 | 244 / 242 | 4-line stanza per segment | 4-line stanza per segment | 197/256 (77%) · 255/256 (100%) | 26/66 (39%) · 62/66 (94%) |
| 26 | `nI0G0IFn7Dtot3x3JQIkT` (critical) | 28 / 27 | 104 / 98 | 4-line stanza per segment | 4-line stanza per segment | 69/109 (63%) · 96/109 (88%) | 5/28 (18%) · 24/28 (86%) |
| 28 | `f7qs8kKZMFZ30ynqq7cif` (critical) | 56 / 56 | 195 / 192 | 4-line stanza per segment | 4-line stanza per segment | 136/230 (59%) · 224/230 (97%) | 6/56 (11%) · 48/56 (86%) |
| 35 | `kCC9HbEhy1RLWYaNNBEr9` (diplomatic) | 73 / 20 | 91 / 28 | prose paragraph / line per segment (44 of 73) | one verse line per segment (13 of 20) | 2/85 (2%) · 5/85 (6%) | 2/73 (3%) · 5/73 (7%) |
|  | `V7DB0V8522WjIyoxpkjuP` (critical) | 73 / 32 | 91 / 39 | ″ | one verse line per segment (14 of 32) | 3/85 (4%) · 15/85 (18%) | 3/73 (4%) · 15/73 (21%) |
| 49 | `D1SKehgiivid8Q9LJmqmU` (critical) | 19 / 19 | 69 / 74 | 4-line stanza per segment (16 of 19) | 4-line stanza per segment | 63/71 (89%) · 64/71 (90%) | 14/19 (74%) · 17/19 (89%) |

## Metadata — what differs

Fields where our frontmatter and the library record differ (⚑), or differ only by the closing *shad* (≈). The full side-by-side is under each text below. *translations* is left out here: ours exist only as files.

- **02** — title ≈, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **04** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **06** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **24** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **25** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **26** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **28** — title ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **35** — title ⚑, alt_titles ⚑, tags ⚑, bdrc ⚑, authors / contributions ⚑
- **49** — title ≈, tags ⚑, bdrc ⚑, authors / contributions ⚑

## 02 — ཡན་ལག་བདུན་པ

Our file: [[1-SOURCES/Text/02. ཡན་ལག་བདུན་པ]] · library: `Tqh7WbzjdF9mxrIx9qGGT` ཡན་ལག་བདུན་པ། · match: SAME TEXT — Already in the library as `Tqh7WbzjdF9mxrIx9qGGT` ཡན་ལག་བདུན་པ། — near-identical (sim 0.96).

| Field | Our frontmatter | Library |
|---|---|---|
| title ≈ | ཡན་ལག་བདུན་པ | ཡན་ལག་བདུན་པ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0RT0751 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཤཱཀྱ་ཐུབ་པ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `BEviNp2GVbhwTAYVDoB1z` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `BEviNp2GVbhwTAYVDoB1z` (critical) |
|---|---|---|
| segments | 13 | 12 |
| cut | 4-line stanza per segment | 4-line stanza per segment |
| line spans per segment | 12 × 4 lines, 1 × 1 line | 12 × 4 lines |
| line spans in all | 49 | 48 |
| verse lines (at `། །`) | 47 | 47 |
| segment types | 13 verse | 12 verse |
| references | `1-1` … `1-13` | `1` … `12` |
| our lines found — exact | — | 34/49 (69%) |
| our lines found — close | — | 47/49 (96%) |
| our segments found — exact | — | 3/13 (23%) |
| our segments found — close | — | 12/13 (92%) |
| first segment of 2+ spans | ཇི་སྙེད་སུ་དག་ཕྱོགས་བཅུའི་འཇིག་རྟེན་ན། །<br>དུས་གསུམ་གཤེགས་པ་མི་ཡི་སེང་གེ་ཀུན། །<br>བདག་གི་མ་ལུས་དེ་དག་ཐམས་ཅད་ལ། །<br>ལུས་དང་ངག་ཡིད་དྭངས་བས་ཕྱག་བགྱིའོ། ། | ཇི་སྙེད་སུ་དག་ཕྱོགས་བཅུའི་འཇིག་རྟེན་ན། །<br>དུས་གསུམ་གཤེགས་པ་མི་ཡི་སེངྒེ་ཀུན། །<br>བདག་གིས་མ་ལུས་དེ་དག་ཐམས་ཅད་ལ། །<br>ལུས་དང་ངག་ཡིད་དང་བས་ཕྱག་བགྱིའོ། ། |

## 04 — དཀོན་མཆོག་གསུམ་རྗེས་སུ་དྲན་པའི་མདོ

Our file: [[1-SOURCES/Text/04. དཀོན་མཆོག་གསུམ་རྗེས་སུ་དྲན་པའི་མདོ]] · library: `N4loXiCK144VPVHVSJaUG` འཕགས་པ་དཀོན་མཆོག་གསུམ་རྗེས་སུ་དྲན་པའི་གྱི་མདོ། · match: OTHER EDITION — Library has it (N4loXiCK144VPVHVSJaUG) but no verse-level segmentation.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | དཀོན་མཆོག་གསུམ་རྗེས་སུ་དྲན་པའི་མདོ | འཕགས་པ་དཀོན་མཆོག་གསུམ་རྗེས་སུ་དྲན་པའི་གྱི་མདོ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA18280 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཤཱཀྱ་ཐུབ་པ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `xdOKmSRBcOgrEBDPaVBRk` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `xdOKmSRBcOgrEBDPaVBRk` (critical) |
|---|---|---|
| segments | 73 | 4 |
| cut | prose paragraph / line per segment (65 of 73) | prose paragraph / line per segment (3 of 4) |
| line spans per segment | 71 × 1 line, 1 × 4 lines, 1 × 2 lines | 3 × 1 line, 1 × 2 lines |
| line spans in all | 77 | 5 |
| verse lines (at `། །`) | 78 | 4 |
| segment types | 73 verse | 3 paragraph, 1 back_matter |
| references | `1-1` … `1-73` | `1` … `4` |
| our lines found — exact | — | 0/77 (0%) |
| our lines found — close | — | 0/77 (0%) |
| our segments found — exact | — | 0/73 (0%) |
| our segments found — close | — | 0/73 (0%) |
| first segment of 2+ spans | སངས་རྒྱས་ཡོན་ཏན་བསམ་མི་ཁྱབ། །<br>ཆོས་ཀྱི་ཡོན་ཏན་བསམ་མི་ཁྱབ། །<br>འཕགས་པའི་དགེ་འདུན་བསམ་མི་ཁྱབ། །<br>བསམ་མི་ཁྱབ་ལ་དད་བྱས་པས། ། | ཐེག་པ་ཆེན་པོའི་དགེ་འདུན་ནི། ལེགས་པར་ཞུགས་པ། རིགས་པར་ཞུགས་པ། དྲང་པོར་ཞུ…<br>ཐལ་མོ་སྦྱར་བའི་འོས་སུ་གྱུར་པ། ཕྱག་བྱ་བའི་འོས་སུ་གྱུར་པ། བསོད་ནམས་ཀྱི་ད… |

## 06 — བཅོམ་ལྡན་འདས་ཐུབ་པའི་དབང་པོའི་མཛད་པ་བཅུ་གཉིས་ལ་མངོན་པར་བསྟོད་པ་བཞུགས་སོ

Our file: [[1-SOURCES/Text/06. བཅོམ་ལྡན་འདས་ཐུབ་པའི་དབང་པོའི་མཛད་པ་བཅུ་གཉིས་ལ་མངོན་པར་བསྟོད་པ་བཞུགས་སོ]] · library: `nhXxS7zxf9rzbmIKyK1L2` ཐབས་མཁས་ཐུགས་རྗེ་མ་བཞུགས་སོ། · match: OTHER EDITION — Our file has three extra verses at the end.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | བཅོམ་ལྡན་འདས་ཐུབ་པའི་དབང་པོའི་མཛད་པ་བཅུ་གཉིས་ལ་མངོན་པར་བསྟོད་པ་བཞུགས་སོ | ཐབས་མཁས་ཐུགས་རྗེ་མ་བཞུགས་སོ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0XL03E7156CE101 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | སྐྱོབ་པ་འཇིག་རྟེན་གསུམ་མགོན། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `RU2DH2HFFdyWufgnplS1e` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `RU2DH2HFFdyWufgnplS1e` (critical) |
|---|---|---|
| segments | 18 | 19 |
| cut | 4-line stanza per segment | 4-line stanza per segment |
| line spans per segment | 18 × 4 lines | 18 × 4 lines, 1 × 1 line |
| line spans in all | 72 | 73 |
| verse lines (at `། །`) | 72 | 73 |
| segment types | 18 verse | 18 verse, 1 back_matter |
| references | `1-1` … `1-18` | `1` … `19` |
| our lines found — exact | — | 38/72 (53%) |
| our lines found — close | — | 68/72 (94%) |
| our segments found — exact | — | 0/18 (0%) |
| our segments found — close | — | 18/18 (100%) |
| first segment of 2+ spans | ཐབས་མཁས་ཐུགས་རྗེའི་ཤཱཀྱའི་རིགས་སུ་འཁྲུངས། །<br>གཞན་གྱིས་མི་ཐུབ་བདུད་ཀྱི་དཔུང་འཇོམས་པ། །<br>གསེར་གྱི་ལྷུན་པོ་ལྟ་བུར་བརྗིད་པའི་སྐུ། །<br>ཤཱཀྱའི་རྒྱལ་པོ་ཁྱེད་ལ་ཕྱག་འཚལ་ལོ། ། | ཐབས་མཁས་ཐུགས་རྗེས་ཤཱཀྱའི་རིགས་འཁྲུངས་ཤིང་། །<br>གཞན་གྱིས་མི་ཐུབ་བདུད་ཀྱི་དཔུང་བཅོམ་པ། །<br>གསེར་གྱི་ལྷུན་པོ་ལྟ་བུར་བརྗིད་པའི་སྐུ། །<br>ཤཱཀྱའི་རྒྱལ་པོ་དེ་ལ་ཕྱག་འཚལ་ལོ། ། |

## 24 — བྱང་ཆུབ་སེམས་དཔའི་ལྟུང་བ་བཤགས་པ་བཞུགས་སོ

Our file: [[1-SOURCES/Text/24. བྱང་ཆུབ་སེམས་དཔའི་ལྟུང་བ་བཤགས་པ་བཞུགས་སོ]] · library: `xwxtVIpGmMP8EySCorQLp` བྱང་ཆུབ་སེམས་དཔའི་ལྟུང་བ་བཤགས་པ། · match: PARTIAL — Library has it (xwxtVIpGmMP8EySCorQLp) but no verse-level segmentation.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | བྱང་ཆུབ་སེམས་དཔའི་ལྟུང་བ་བཤགས་པ་བཞུགས་སོ | བྱང་ཆུབ་སེམས་དཔའི་ལྟུང་བ་བཤགས་པ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0XLC8C375A294ED |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཤཱཀྱ་ཐུབ་པ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `exSrreS5O6MSHU0694Ykv` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `exSrreS5O6MSHU0694Ykv` (critical) |
|---|---|---|
| segments | 90 | 9 |
| cut | one verse line per segment (51 of 90) | prose paragraph / line per segment (4 of 9) |
| line spans per segment | 86 × 1 line, 4 × 4 lines | 8 × 1 line, 1 × 4 lines |
| line spans in all | 102 | 12 |
| verse lines (at `། །`) | 102 | 58 |
| segment types | 90 verse | 7 paragraph, 1 verse, 1 back_matter |
| references | `1-1` … `1-90` | `1` … `9` |
| our lines found — exact | — | 3/102 (3%) |
| our lines found — close | — | 4/102 (4%) |
| our segments found — exact | — | 0/90 (0%) |
| our segments found — close | — | 0/90 (0%) |
| first segment of 2+ spans | ལུས་ཀྱི་ལས་ནི་རྣམ་པ་གསུམ། །<br>ངག་གི་རྣམ་པ་བཞི་དག་སྟེ། །<br>གང་ཡང་ཡིད་ཀྱི་རྣམ་གསུམ་པོ། །<br>མི་དགེ་བཅུ་པོ་སོ་སོར་བཤགས། ། | མི་མཆོག་རྒྱལ་བ་གང་དག་ད་ལྟར་བཞུགས་པ་དང་། །<br>གང་དག་འདས་པ་དག་དང་དེ་བཞིན་གང་མ་བྱོན། །<br>ཡོན་ཏན་བསྔགས་པ་མཐའ་ཡས་རྒྱ་མཚོ་འདྲ་ཀུན་ལ། །<br>ཐལ་མོ་སྦྱར་བར་བགྱིས་ཏེ་སྐྱབས་སུ་ཉེ་བར་མཆིའོ། ། |

## 25 — འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ་བཞུགས་སོ

Our file: [[1-SOURCES/Text/25. འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ་བཞུགས་སོ]] · library: `HfTEGGmFOf7N5AMd05vq4` འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ། · match: SAME TEXT — Library has it (HfTEGGmFOf7N5AMd05vq4); only a few spelling differences.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ་བཞུགས་སོ | འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0RT3711 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཤཱཀྱ་ཐུབ་པ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `MRWJADM7XHzkWre7muf0q` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `MRWJADM7XHzkWre7muf0q` (critical) |
|---|---|---|
| segments | 66 | 66 |
| cut | 4-line stanza per segment | 4-line stanza per segment |
| line spans per segment | 60 × 4 lines, 4 × 1 line, 2 × 6 lines | 63 × 4 lines, 2 × 1 line, 1 × 2 lines |
| line spans in all | 256 | 256 |
| verse lines (at `། །`) | 244 | 242 |
| segment types | 66 verse | 64 verse, 2 paragraph |
| references | `1-1` … `1-66` | `1` … `66` |
| our lines found — exact | — | 197/256 (77%) |
| our lines found — close | — | 255/256 (100%) |
| our segments found — exact | — | 26/66 (39%) |
| our segments found — close | — | 62/66 (94%) |
| first segment of 2+ spans | ཇི་སྙེད་སུ་དག་ཕྱོགས་བཅུའི་འཇིག་རྟེན་ན། །<br>དུས་གསུམ་གཤེགས་པ་མི་ཡི་སེང་གེ་ཀུན། །<br>བདག་གིས་མ་ལུས་དེ་དག་ཐམས་ཅད་ལ། །<br>ལུས་དང་ངག་ཡིད་དང་བས་ཕྱག་བགྱིའོ། ། | རྒྱ་གར་སྐད་དུ། ཨཱརྱ་བྷདྲ་ཙཱརྱ་པྲ་ཎི་དྷཱ་ན་རཱ་ཛ། བོད་སྐད་དུ།<br>འཕགས་པ་བཟང་པོ་སྤྱོད་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ། |

## 26 — དཀོན་མཆོག་བརྩེགས་པ་ལེའུ་ཞེ་གཅིག་པ་བྱམས་པས་ཞུས་པ་ལས་བྱུང་བའི་བྱམས་པའི་སྨོན་ལམ་ནི

Our file: [[1-SOURCES/Text/26. དཀོན་མཆོག་བརྩེགས་པ་ལེའུ་ཞེ་གཅིག་པ་བྱམས་པས་ཞུས་པ་ལས་བྱུང་བའི་བྱམས་པའི་སྨོན་ལམ་ནི]] · library: `SClA1JiIroXSx5MnwSsuz` བྱམས་པའི་སྨོན་ལམ། · match: PARTIAL — Library file has an extra paragraph; our file has three extra verses at the end.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | དཀོན་མཆོག་བརྩེགས་པ་ལེའུ་ཞེ་གཅིག་པ་བྱམས་པས་ཞུས་པ་ལས་བྱུང་བའི་བྱམས་པའི་སྨོན་ལམ་ནི | བྱམས་པའི་སྨོན་ལམ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA4CZ32863 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | — |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `nI0G0IFn7Dtot3x3JQIkT` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `nI0G0IFn7Dtot3x3JQIkT` (critical) |
|---|---|---|
| segments | 28 | 27 |
| cut | 4-line stanza per segment | 4-line stanza per segment |
| line spans per segment | 27 × 4 lines, 1 × 1 line | 25 × 4 lines, 2 × 2 lines |
| line spans in all | 109 | 104 |
| verse lines (at `། །`) | 104 | 98 |
| segment types | 28 verse | 26 verse, 1 paragraph |
| references | `1-1` … `1-28` | `1` … `27` |
| our lines found — exact | — | 69/109 (63%) |
| our lines found — close | — | 96/109 (88%) |
| our segments found — exact | — | 5/28 (18%) |
| our segments found — close | — | 24/28 (86%) |
| first segment of 2+ spans | སངས་རྒྱས་ཀུན་ལ་ཕྱག་འཚལ་ལོ། །<br>དྲང་སྲོང་ལྷ་མིག་ལྡན་པ་ཡི། །<br>བྱང་ཆུབ་སེམས་དཔའ་རྣམས་དང་ཡང་། །<br>ཉན་ཐོས་རྣམས་ལ་ཕྱག་འཚལ་ལོ། ། | རྒྱ་གར་སྐད་དུ། ཨཱརྻ་མཻ་ཏྲཱི་པྲ་ཎི་དྷཱ་ན་རཱ་ཛ།<br>བོད་སྐད་དུ། འཕགས་པ་བྱམས་པའི་སྨོན་ལམ་གྱི་རྒྱལ་པོ། |

## 28 — བྱང་ཆུབ་སེམས་དཔའི་སྤྱོད་པ་ལ་འཇུག་པ་ལས་བྱུང་བའི་བསྔོ་བའི་ལེའུ་བཞུགས་སོ

Our file: [[1-SOURCES/Text/28. བྱང་ཆུབ་སེམས་དཔའི་སྤྱོད་པ་ལ་འཇུག་པ་ལས་བྱུང་བའི་བསྔོ་བའི་ལེའུ་བཞུགས་སོ]] · library: `17Ui1qnL3NJCnEowPZ2ZQ` སྤྱོད་འཇུག་སྨོན་ལམ་བཞུགས་སོ། · match: OTHER EDITION — Library has it (17Ui1qnL3NJCnEowPZ2ZQ); only a few spelling differences.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | བྱང་ཆུབ་སེམས་དཔའི་སྤྱོད་པ་ལ་འཇུག་པ་ལས་བྱུང་བའི་བསྔོ་བའི་ལེའུ་བཞུགས་སོ | སྤྱོད་འཇུག་སྨོན་ལམ་བཞུགས་སོ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0RT3216 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཞི་བ་ལྷ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `f7qs8kKZMFZ30ynqq7cif` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `f7qs8kKZMFZ30ynqq7cif` (critical) |
|---|---|---|
| segments | 56 | 56 |
| cut | 4-line stanza per segment | 4-line stanza per segment |
| line spans per segment | 53 × 4 lines, 3 × 6 lines | 51 × 4 lines, 2 × 6 lines, 1 × 5 lines, 1 × 8 lines, 1 × 1 line |
| line spans in all | 230 | 230 |
| verse lines (at `། །`) | 195 | 192 |
| segment types | 56 verse | 53 verse, 3 paragraph |
| references | `1-1` … `1-56` | `1` … `56` |
| our lines found — exact | — | 136/230 (59%) |
| our lines found — close | — | 224/230 (97%) |
| our segments found — exact | — | 6/56 (11%) |
| our segments found — close | — | 48/56 (86%) |
| first segment of 2+ spans | བདག་གི་བྱང་ཆུབ་སྤྱོད་པ་ལ། །<br>འཇུག་པ་རྣམ་པར་བརྩམས་པ་ཡི། །<br>དགེ་བ་གང་དེས་འགྲོ་བ་ཀུན། །<br>བྱང་ཆུབ་སྤྱོད་ལ་འཇུག་པར་ཤོག ། | བདག་གིས་བྱང་ཆུབ་སྤྱོད་པ་ལ། །<br>འཇུག་པ་རྣམ་པར་བརྩམས་པ་ཡི། །<br>དགེ་བ་གང་དེས་འགྲོ་བ་ཀུན། །<br>བྱང་ཆུབ་སྤྱོད་ལ་འཇུག་པར་ཤོག ། |

## 35 — ཤེས་རབ་སྙིང་པོ

Our file: [[1-SOURCES/Text/35. ཤེས་རབ་སྙིང་པོ]] · library: `bt0xXVpb3CcXI6cYqTr8n` བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ། · match: PARTIAL — Our file has extra paragraphs and verses at the end.

| Field | Our frontmatter | Library |
|---|---|---|
| title ⚑ | ཤེས་རབ་སྙིང་པོ | བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ། |
| alt_titles ⚑ | — | ཤེར་སྙིང་།; འཕགས་པ་བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ།; ཤེར་རབ་སྙིང་པོ། |
| category | Prajñāpāramitā (`uGpinx0GZlvU1uw44RyYS`) | Prajñāpāramitā (`uGpinx0GZlvU1uw44RyYS`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0RK0529 |
| authors / contributions ⚑ | compiler: Khenpo Lophel | སྒྲོ་ལོ་ཙཱ་བ་རིན་ཆེན་སྡེ། (translator) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, en, zh |
| edition `kCC9HbEhy1RLWYaNNBEr9` | type critical, source https://webuddhist.com/ | type diplomatic, source https://84000.co/translation/toh21 |
| edition `V7DB0V8522WjIyoxpkjuP` | type critical, source https://webuddhist.com/ | type critical, source https://library.bdrc.io/show/bdr:WA0RK0529?s=q%3D%2522%25E0%… |

| Segmentation | Ours | Library `kCC9HbEhy1RLWYaNNBEr9` (diplomatic) | Library `V7DB0V8522WjIyoxpkjuP` (critical) |
|---|---|---|---|
| segments | 73 | 20 | 32 |
| cut | prose paragraph / line per segment (44 of 73) | one verse line per segment (13 of 20) | one verse line per segment (14 of 32) |
| line spans per segment | 69 × 1 line, 4 × 4 lines | 20 × 1 line | 32 × 1 line |
| line spans in all | 85 | 20 | 32 |
| verse lines (at `། །`) | 91 | 28 | 39 |
| segment types | 73 verse | 20 verse | 32 verse |
| references | `1-1` … `1-73` | `1-0` … `1-19` | `0-1` … `3-1` |
| our lines found — exact | — | 2/85 (2%) | 3/85 (4%) |
| our lines found — close | — | 5/85 (6%) | 15/85 (18%) |
| our segments found — exact | — | 2/73 (3%) | 3/73 (4%) |
| our segments found — close | — | 5/73 (7%) | 15/73 (21%) |
| first segment of 2+ spans | སྨྲ་བསམ་བརྗོད་མེད་ཤེས་རབ་ཕ་རོལ་ཕྱིན། །<br>མ་སྐྱེས་མི་འགགས་ནམ་མཁའི་ངོ་བོ་ཉིད། །<br>སོ་སོ་རང་རིག་ཡེ་ཤེས་སྤྱོད་ཡུལ་བ། །<br>དུས་གསུམ་རྒྱལ་བའི་ཡུམ་ལ་ཕྱག་འཚལ་ལོ། ། | ༄༅༅། །རྒྱ་གར་སྐད་དུ། བྷ་ག་བ་ཏཱི་པྲཛྙཱ་པཱ་ར་མི་ཏཱ་ཧྲྀ་ད་ཡ། བོད་སྐད་དུ། … | བཅོམ་ལྡན་འདས་མ་ཤེས་རབ་ཀྱི་ཕ་རོལ་ཏུ་ཕྱིན་པའི་སྙིང་པོ། ། |

## 49 — བསྟན་འབར་མ་བཞུགས་སོ

Our file: [[1-SOURCES/Text/49. བསྟན་འབར་མ་བཞུགས་སོ]] · library: `JzdTksx02HFu7AJcrZoca` བསྟན་འབར་མ་བཞུགས་སོ། · match: OTHER EDITION — Another edition is already in the library: `JzdTksx02HFu7AJcrZoca` བསྟན་འབར་མ་བཞུགས་སོ། (sim 0.91).

| Field | Our frontmatter | Library |
|---|---|---|
| title ≈ | བསྟན་འབར་མ་བཞུགས་སོ | བསྟན་འབར་མ་བཞུགས་སོ། |
| alt_titles | — | — |
| category | Liturgy (`LCorCb2K98p3TICt3UCDm`) | Liturgy (`LCorCb2K98p3TICt3UCDm`) |
| tags ⚑ | Chants (`FZ5STsdU0eLvo7Nb2CpvH`) | Vajrayāna (`ZPcgMZgVJxAMQ7rpfW72a`)<br>Chants (`FZ5STsdU0eLvo7Nb2CpvH`) |
| license | public | public |
| bdrc ⚑ | — | WA0XLE720CF10E3CD |
| authors / contributions ⚑ | compiler: Khenpo Lophel | ཤཱཀྱ་ཐུབ་པ། (author) |
| translations ⚑ | en (in `1-SOURCES/Translations/`, not uploaded) | en, hi, mn, ne, vi, zh |
| edition `D1SKehgiivid8Q9LJmqmU` | type critical, source https://webuddhist.com/ | type critical, source https://webuddhist.com |

| Segmentation | Ours | Library `D1SKehgiivid8Q9LJmqmU` (critical) |
|---|---|---|
| segments | 19 | 19 |
| cut | 4-line stanza per segment (16 of 19) | 4-line stanza per segment |
| line spans per segment | 16 × 4 lines, 2 × 1 line, 1 × 5 lines | 18 × 4 lines, 1 × 5 lines |
| line spans in all | 71 | 77 |
| verse lines (at `། །`) | 69 | 74 |
| segment types | 19 verse | 19 verse |
| references | `1-1` … `1-19` | `1` … `19` |
| our lines found — exact | — | 63/71 (89%) |
| our lines found — close | — | 64/71 (90%) |
| our segments found — exact | — | 14/19 (74%) |
| our segments found — close | — | 17/19 (89%) |
| first segment of 2+ spans | སངས་རྒྱས་རྣམ་གཟིགས་གཙུག་ཏོར་ཐམས་ཅད་སྐྱོབ། །<br>འཁོར་བ་འཇིག་དང་གསེར་ཐུབ་འོད་སྲུང་དང་། །<br>ཤཱཀྱ་ཐུབ་པ་གོའུ་ཏཾ་ལྷ་ཡི་ལྷ། །<br>སངས་རྒྱས་དཔའ་བོ་བདུན་ལ་ཕྱག་འཚལ་ལོ། ། | སངས་རྒྱས་རྣམ་གཟིགས་གཙུག་ཏོར་ཐམས་ཅད་སྐྱོབ། །<br>འཁོར་བ་འཇིག་དང་གསེར་ཐུབ་འོད་སྲུང་དང་། །<br>ཤཱཀྱ་ཐུབ་པ་གོའུ་ཏཾ་ལྷ་ཡི་ལྷ། །<br>སངས་རྒྱས་དཔའ་བོ་བདུན་ལ་ཕྱག་འཚལ་ལོ། ། |
