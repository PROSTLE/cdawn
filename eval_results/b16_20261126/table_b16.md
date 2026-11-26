## Spine (`aba1042`) and spine + early shift (`b566d3d`), twin, seeds 1-5
| mode | R_COMM | profile | fleet | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean | closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events | runs not all home |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| spine | 50 | baseline | 24 | 5 | 5.00 (3–6) | 5.00 | 0.813 | 30.00 | 1049.8 | 64.04 | 0 | 5 |
| spine | 50 | fail1 | 24 | 5 | 5.00 (3–6) | 5.00 | 0.813 | 30.00 | 1049.8 | 64.04 | 0 | 5 |
| spine | 100 | baseline | 24 | 5 | 10.00 (10–10) | 10.00 | 0.944 | 30.00 | 1131.6 | 27.34 | 0 | 5 |
| spine | 100 | fail1 | 24 | 5 | 10.00 (10–10) | 10.00 | 0.944 | 30.00 | 1131.6 | 27.34 | 0 | 5 |

| spine + early | 50 | baseline | 24 | 5 | 6.80 (6–7) | 5.00 | 0.682 | 30.00 | 1050.2 | 27.75 | 0 | 5 |
| spine + early | 50 | fail1 | 24 | 5 | 6.80 (6–7) | 5.00 | 0.679 | 30.00 | 1076.8 | 27.75 | 0 | 5 |

## Conveyor on the same seeds (`a27dab6`)
| mode | R_COMM | profile | fleet | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean | closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events | runs not all home |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| conveyor | 50 | baseline | 24 | 5 | 5.00 (3–6) | 3.00 | 0.829 | 25.01 | 1174.4 | 27.76 | 0 | 5 |
| conveyor | 50 | fail1 | 24 | 5 | 4.80 (3–6) | 2.40 | 0.781 | 25.01 | 1174.4 | 27.76 | 0 | 5 |
| conveyor | 100 | baseline | 24 | 5 | 5.60 (4–7) | 2.80 | 0.908 | 23.77 | 1174.6 | 27.76 | 0 | 5 |
| conveyor | 100 | fail1 | 24 | 5 | 4.40 (2–6) | 2.80 | 0.906 | 23.77 | 1174.6 | 27.76 | 0 | 5 |

## Further figures
| mode | R_COMM | profile | flights | sites found | inside 10 s | appearance → detection mean (s) | detection → GCS p95 (s) | priority-weighted score | route to the mast |
|---|---|---|---|---|---|---|---|---|---|
| conveyor | 50 | baseline | 5 | 5.00 | 3.00 | 321.9 | 387.46 | 0.243 | 0.829 |
| conveyor | 50 | fail1 | 5 | 4.80 | 2.40 | 293.5 | 382.38 | 0.206 | 0.781 |
| conveyor | 100 | baseline | 5 | 5.60 | 2.80 | 381.1 | 412.22 | 0.257 | 0.908 |
| conveyor | 100 | fail1 | 5 | 4.40 | 2.80 | 304.7 | 372.64 | 0.244 | 0.906 |
| spine | 50 | baseline | 5 | 5.00 | 5.00 | 858.7 | 1.28 | 0.161 | 0.813 |
| spine | 50 | fail1 | 5 | 5.00 | 5.00 | 858.7 | 1.28 | 0.161 | 0.813 |
| spine | 100 | baseline | 5 | 10.00 | 10.00 | 1076.3 | 1.11 | 0.262 | 0.944 |
| spine | 100 | fail1 | 5 | 10.00 | 10.00 | 1076.3 | 1.11 | 0.262 | 0.944 |
| spine + early | 50 | baseline | 5 | 6.80 | 5.00 | 772.7 | 221.25 | 0.184 | 0.682 |
| spine + early | 50 | fail1 | 5 | 6.80 | 5.00 | 772.6 | 221.25 | 0.184 | 0.679 |
