# Cat Crime Scene: Wordless Comedy

[![make.fun competition](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![make.fun rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/m1651/makefun-cat-crime-scene-dec23/rank.svg)](https://make.fun/leaderboard)
[![make.fun reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/m1651/makefun-cat-crime-scene-dec23/reward.svg)](https://make.fun/leaderboard)

A wordless comic illustration drawn entirely by code: a smug orange cat
sits with its chin in the air and its eyes serenely shut between an
overturned, cracked flowerpot and a spilled coffee mug — soil on its
paws, a leaf stuck on its head, paw prints leading straight to it, and
plain yellow evidence markers around the mess. No captions, no lettering,
no speech bubbles: the cat did nothing, obviously.

## How to run

```sh
python3 main.py
```

Writes a 1024×1024 PNG to `/output/entry.png` (override with the
`OUTPUT_PATH` environment variable). Pure Python standard library — the
shapes are scanline-rasterised at 2× and averaged down for
anti-aliasing, then encoded as PNG with `zlib`. No external assets,
fonts, or network access.
