# The combined flight's twin dry runs on the final code (`9c1bffc`'s autonomy), 07 D175

`python fly_twin_combined.py --tag <tag> [args]`; fleet 20, `R_COMM` 50, seed 1; schedule `inject_combined.jsonl`
(drop moved or changed by the args). Read from `twin_combined<tag>.json` and the run's `events.jsonl` (logs not committed:
they hold local paths). Hard = collisions / separation violations / fence exits / flat / overtime.

| tag | args | hard | tolerated overtime | closest pair m | late turns | not home | not on its spot | closest two land-outs m | recall (entry, clear, dropped, spot) | spare = GCS |
|---|---|---|---|---|---|---|---|---|---|---|
| `_r9c` | (the flight's schedule: 15 min at 1250 s) | 0/0/0/0/0 | 5 | 25.0 | 0 | 4 | 0 | 25.0 | 14, clear, kept, apron | yes |
| `_r9c900` | `--tmax-t 900` | 0/0/0/0/0 | 0 | 25.0 | 0 | 4 | 0 | 25.0 | 14, clear, kept, **open ground (-299, -150)** | yes |
| `_r9c1150` | `--tmax-t 1150` | 0/0/0/0/0 | 5 | 25.0 | 0 | 4 | 0 | 25.0 | 14, clear, kept, apron | yes |
| `_r9c1200` | `--tmax-t 1200` | 0/0/0/0/0 | 5 | 23.38 | 0 | 4 | 0 | 25.0 | 14, clear, kept, apron | yes |
| `_r9c17` | `--tmax-min 17` | 0/0/0/0/0 | 3 | 25.0 | 0 | 3 | 0 | 25.0 | 14, clear, kept, apron | yes |
| `_r9c17_1150` | `--tmax-min 17 --tmax-t 1150` | 0/0/0/0/0 | 0 | 25.0 | 0 | 2 | 0 | 25.0 | 14, clear, kept, apron | yes |

Gate (option A): PASS in all six. 23.38 m at 1200 s is a different pair, the same before the fix (hand-off).
| `_r9cdrop` | `--only-drop` (the drop alone) | 0/0/0/0/0 | — | 25.0 | — | 4 | 0 | — | none (no bridge) | — |

The drop alone lands out the same four drones (`uav_13`–`uav_16`) as the full schedule: the land-outs are the drop's own.
