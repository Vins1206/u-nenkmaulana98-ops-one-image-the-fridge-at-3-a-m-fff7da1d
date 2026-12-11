# One Image: The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Vins1206/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/Vins1206/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One frame, one joke, no text: at exactly 3:00 (see the clock), the milk
carton on night guard catches the cake with a flashlight. The cake has a
huge scalloped bite missing, frosting crumbs all over its face, both
hands up — and it is still trying to look innocent. The pizza slice
points in shock. Party bunting, sleeping eggs, frosting footprints and a
dropped fork tell the rest of the fridge's secret night life.

## Run

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # optional explicit output path
```

Pure Python standard library, deterministic: every run produces the same
1024×1024 PNG (well under 1 MiB). The scene is drawn with a small
scanline rasterizer at 2× supersampling, then box-downsampled; the bite
is clipped out of the cake body so the missing chunk shows the real
fridge behind it.
