seeds [1, 2, 3, 4, 5]; twin only, fleet 24, uavsim_forest_1000

| R_COMM | profile | line | flights | sites found mean (min–max) | inside 10 s mean | route to the mast mean | closest pair min (m) | longest sortie max (s) | fence margin min (m) | hard-constraint events |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | band (B13, d470922) | 5 | 5.00 (3–6) | 3.00 | 0.829 | 25.01 | 1174.4 | 27.76 | 0 |
| 50 | baseline | pivot (B14, 8bd6c6e) | 5 | 6.80 (6–8) | 4.60 | 0.869 | 25.00 | 1174.6 | 27.36 | 0 |
| 50 | fail1 | band (B13, d470922) | 5 | 4.80 (3–6) | 2.40 | 0.781 | 25.01 | 1174.4 | 27.76 | 0 |
| 50 | fail1 | pivot (B14, 8bd6c6e) | 5 | 6.80 (6–8) | 3.40 | 0.775 | 25.00 | 1174.6 | 27.36 | 0 |
| 100 | baseline | band (B13, d470922) | 5 | 5.60 (4–7) | 2.80 | 0.908 | 23.77 | 1174.6 | 27.76 | 0 |
| 100 | baseline | pivot (B14, 8bd6c6e) | 5 | 7.80 (5–10) | 7.60 | 0.939 | 24.35 | 1174.6 | 27.31 | 0 |
| 100 | fail1 | band (B13, d470922) | 5 | 4.40 (2–6) | 2.80 | 0.906 | 23.77 | 1174.6 | 27.76 | 0 |
| 100 | fail1 | pivot (B14, 8bd6c6e) | 5 | 7.80 (5–10) | 6.80 | 0.911 | 24.29 | 1174.6 | 27.31 | 0 |

per seed (sites found / inside 10 s):
  R_COMM 50 baseline band (B13, d470922)    s1: 3/2  s2: 5/3  s3: 6/4  s4: 6/4  s5: 5/2
  R_COMM 50 baseline pivot (B14, 8bd6c6e)   s1: 7/5  s2: 7/4  s3: 6/5  s4: 8/6  s5: 6/3
  R_COMM 50 fail1    band (B13, d470922)    s1: 3/2  s2: 5/3  s3: 6/2  s4: 6/4  s5: 4/1
  R_COMM 50 fail1    pivot (B14, 8bd6c6e)   s1: 7/4  s2: 7/4  s3: 6/3  s4: 8/5  s5: 6/1
  R_COMM 100 baseline band (B13, d470922)    s1: 4/1  s2: 5/3  s3: 7/4  s4: 6/4  s5: 6/2
  R_COMM 100 baseline pivot (B14, 8bd6c6e)   s1: 5/5  s2: 10/10  s3: 7/7  s4: 9/9  s5: 8/7
  R_COMM 100 fail1    band (B13, d470922)    s1: 2/1  s2: 5/3  s3: 5/4  s4: 6/4  s5: 4/2
  R_COMM 100 fail1    pivot (B14, 8bd6c6e)   s1: 5/5  s2: 10/9  s3: 7/6  s4: 9/8  s5: 8/6
