# Proud Little Baker, Lopsided Loaf

[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/IqbalRebel21/musecloe-robotbread-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/IqbalRebel21/musecloe-robotbread-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

A tiny, earnest kitchen robot — flour on his face, apron, boots and
mittens, chef hat squashed flat — proudly holds a hilariously lopsided
sourdough loaf overhead on a wooden board. The loaf is bigger than he
is: squashed flat on one side, one huge drooping dome on the other,
with a proud slash, scoring cuts, a dusting of flour and steam still
rising. Around him, one clean comic scene: a spilled flour sack, a
rolling pin, a bowl of eggs, jars on a shelf, hanging utensils, an
oven mitt, a second little loaf baking in the oven, and morning light
through an arched window.

## How it works

`main.py` draws the whole scene procedurally with PIL (Pillow) at 2x
resolution and downsamples it to a 1024x1024 PNG written to
`/output/entry.png`. Everything is seeded and deterministic: two runs
produce byte-identical output. No network, no assets, no fonts.

```bash
python3 -P -s main.py
```

## License

MIT — see [LICENSE](LICENSE).
