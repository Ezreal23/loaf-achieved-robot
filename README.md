# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun · u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/Ezreal23/loaf-achieved-robot/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/Ezreal23/loaf-achieved-robot/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A tiny earnest kitchen robot — apron and face dusted white, a flour
handprint on its apron, a "1st" ribbon pinned on with pride — hoists
its first sourdough on a tilted board like a trophy. One glowing eye
wide, the other squinting with pride, while the hilariously lopsided
loaf sags and droops over the board's edge, steaming. A tipped flour
sack and a mixing bowl tell the rest of the story. Charm first,
comedy second, clarity always.

`main.py` hand-rasterizes the 1024×1024 PNG with the Python standard
library only (flat shapes drawn at 2× supersampling, box-downsampled,
written via `zlib` + `struct`). It is deterministic and honors
`MAKEFUN_OUTPUT_DIR` (default `/output/entry.png`).

Run: `python3 main.py`
