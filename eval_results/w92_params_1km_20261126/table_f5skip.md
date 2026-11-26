# W9.2 F5 follow-up (07 D242), twin: summarise_f5.py on the branch code (dfaac9a, the code at the branch head) and on bc0747c

## dfaac9a (the branch's code)
| flight | seed | sites found | inside 10 s | route to the mast | line take-offs | outer launches (after 300 s) | longest sortie (s) vs T_MAX in force | smallest margin (s) | hard-constraint events | T_MAX reactions |
|---|---|---|---|---|---|---|---|---|---|---|
| live_tm10to20 (T_MAX 10 min start) | 1 | 6/10 | 4 | 0.824 | 31 | 9 (2) | 1174.0 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| live_tm10to20 (T_MAX 10 min start) | 2 | 5/10 | 4 | 0.824 | 31 | 9 (2) | 1174.2 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| live_tm10to20 (T_MAX 10 min start) | 3 | 4/10 | 3 | 0.824 | 31 | 9 (2) | 1174.0 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| f5base (T_MAX 20 min start) | 1 | 8/10 | 5 | 0.827 | 37 | 7 (3) | 1174.2 vs 1200 | 25.8 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 1 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 1 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.0 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |
| f5base (T_MAX 20 min start) | 2 | 10/10 | 3 | 0.827 | 37 | 7 (3) | 1174.2 vs 1200 | 25.8 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 2 | 4/10 | 1 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 2 | 4/10 | 1 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.2 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |
| f5base (T_MAX 20 min start) | 3 | 7/10 | 5 | 0.827 | 37 | 7 (3) | 1174.6 vs 1200 | 25.4 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 3 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 3 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.4 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |

## bc0747c (measured alternative, reverted)
| flight | seed | sites found | inside 10 s | route to the mast | line take-offs | outer launches (after 300 s) | longest sortie (s) vs T_MAX in force | smallest margin (s) | hard-constraint events | T_MAX reactions |
|---|---|---|---|---|---|---|---|---|---|---|
| live_tm10to20 (T_MAX 10 min start) | 1 | 6/10 | 3 | 0.790 | 30 | 10 (3) | 1151.8 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| live_tm10to20 (T_MAX 10 min start) | 2 | 5/10 | 2 | 0.755 | 29 | 11 (4) | 1151.8 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| live_tm10to20 (T_MAX 10 min start) | 3 | 5/10 | 2 | 0.755 | 29 | 11 (4) | 1151.8 vs 1200 | 25.6 | 0 | 300.2 s t_max_rise |
| f5base (T_MAX 20 min start) | 1 | 8/10 | 5 | 0.827 | 37 | 7 (3) | 1174.2 vs 1200 | 25.8 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 1 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 1 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.0 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |
| f5base (T_MAX 20 min start) | 2 | 10/10 | 3 | 0.827 | 37 | 7 (3) | 1174.2 vs 1200 | 25.8 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 2 | 4/10 | 1 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 2 | 4/10 | 1 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.2 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |
| f5base (T_MAX 20 min start) | 3 | 7/10 | 5 | 0.827 | 37 | 7 (3) | 1174.6 vs 1200 | 25.4 | 0 | none |
| live_tm20to10 (T_MAX 20 min start) | 3 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 600 | 25.6 | 0 | 300.2 s t_max_unwind |
| live_tm20to10to20 (T_MAX 20 min start) | 3 | 3/10 | 0 | 0.637 | 35 | 11 (7) | 574.4 vs 1200 | 34.4 | 0 | 300.2 s t_max_unwind, 900.2 s conveyor_tmax_kept |
