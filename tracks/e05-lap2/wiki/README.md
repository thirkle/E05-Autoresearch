# E05 noseboost laps: wiki

Reference pages for continuing the E05-Endurance TAS (lap 4 and beyond). They come from the team's Discord channel and from replaying every posted input file in ForeverTAS. The 10-page overview is [`../E05_TAS_study.md`](../E05_TAS_study.md) (PDF next to it).

**For agents on `e05-lap2`: read [lap2-redo.md](lap2-redo.md) first, then
[lap-anatomy.md](lap-anatomy.md) and [techniques.md](techniques.md).** The team's inputs and
telemetry are in `../human/` (see its README). Paths in these pages that start with `data/`,
`scripts/` or `figures/` are relative to `~\Downloads\E05 export\research\`,
which you may read. These pages are maintained by the human: report errors on the board
instead of editing them.

## Pages

| Page | What it covers |
|---|---|
| [Race format and scoring](race-format.md) | 60 laps, the repeated block, the respawn, the total-time formula, what each extra lap is worth |
| [Map and route](map.md) | Checkpoints and their trigger boxes, key blocks, surfaces, named places, lap 1 and lap 2+ routes |
| [Lap anatomy](lap-anatomy.md) | Contact-by-contact tables for laps 1-3 of the final run, sectors, speeds, lap 2 vs lap 3 |
| [Glossary](glossary.md) | The team's vocabulary (nosebug, nosepos, bugcp, biunc, 999, ...), with what the telemetry shows |
| [Techniques](techniques.md) | How the noseboost moves work in practice: set-ups, trade-offs, what makes a good contact |
| [Tools and bruteforce](tools.md) | TMInterface plugins and bruteforce scripts the team used, and their ForeverTAS equivalents |
| [Team workflow](workflow.md) | How seven people built one lap in six days: shared files, checkpoint goals, the +0.1 rule |
| [Lap 3 history](lap3-history.md) | Day-by-day account of lap 3, who contributed which piece, what survived |
| [Ideas tried](ideas.md) | Every idea in the chat by section, with the outcome |
| [Lap 2 redo](lap2-redo.md) | **The current task.** The human lap 2 as the bar, lap-3 pace as the target, how lap 1 hands over, where to freeze it, search speeds |
| [Lap 4 starting point](lap4.md) | The two lap-3 endings, the ten lap-4 attempts, targets, open questions |
| [Files and data](files.md) | What is in `research/data`, `research/scripts`, the attachments, and how to regenerate it |
| [ForeverTAS notes](forevertas.md) | Practical notes for simulating these inputs in ForeverTAS |

## Key numbers

- Final 3-lap block: **27.67 + 14.51 + 13.29 = 55.47 s** → **18:29.59** for 60 laps (old: 20:29.99).
- Lap 3 splits after the line: platform +3.23, road CP +6.52, end ring 1 +10.66, end ring 2 +12.07, multilap +13.29.
- Lap-2 redo: the human lap 2 crosses its line at 42.18 (14.51). Lap-3 pace would be 40.96; "13.xx" means 41.66 or earlier. Targets on the way: platform 30.90, road CP 34.19, end ring 1 38.33, end ring 2 39.74.
- Lap-4 base: the 55.48 ending with an arch U-turn. Its targets: platform 58.71, road CP 62.00, end ring 1 66.14, end ring 2 67.55, multilap 68.77 at lap-3 pace.
- A 4-lap block with a 13.29 s lap 4 gives about 17:11.7 (−78 s). Each 0.1 s of lap 4 is 1.5 s of race time.

## The team (2025)

| Name in chat | Also called | Main contributions |
|---|---|---|
| Mike from stranger dings | thoman | Old TAS laps 5-6 (2023); started the remake (2024); lap 1 and 2; competition contact; end-of-lap-3 and lap-4 work |
| mufasa | mufat | Old TAS (2023); remake laps 1-2; lap-3 sculpt bounce, end ring 1 → multilap, the final .47; lap-4 openings (May) |
| Skycrafter | Sky | Lap 2 end; lap-3 rings, road CP exit, grass noseboost; bruteforce plugin; also the author of the public ForeverTAS |
| igntuL | iggy, Ignazio Tulone | Sector spreadsheet and CP goals; lap-3 arch set-up and sculpt bounce; ring → road CP bugcp (the "999" replays) |
| charlie | | Joined 10 Apr with vogtek; lap-3 arch nosebug and platform; ring nosebugs |
| vogtek | vog | Joined 10 Apr; lap-3 platform nosepos ("keeps nosepos through cp"); road-CP bounce line |
| Jsap | | Scripts: bazooka bruteforce (2025), wheel-height annealing bruteforce (2023); lap-3 grass inputs |

Faasquit, Creepy and Hatsune Miku chatted in the channel but did not post inputs.
