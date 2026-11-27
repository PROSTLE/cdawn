Brief B14 re-fly on the merged tree (pivot + `main`'s D225 lane fix), against `main`'s band with D225 (B13's
`lanes_c8047fa`) and the first pivot batch; seeds 1–5, fleet 24, twin only. Built by hand from the records (B14 session).

| R_COMM | profile | line | sites found mean | inside 10 s | route to the mast | closest pair (m) | longest sortie (s) | fence margin (m) | hard-constraint events | per seed (found/inside 10 s) |
|---|---|---|---|---|---|---|---|---|---|---|
| 50 | baseline | band + D225 (`main` c8047fa) | 5.40 | 3.00 | 0.816 | 25.01 | 1174.4 | 27.76 | 0 | s1 3/2 s2 6/3 s3 7/4 s4 6/4 s5 5/2 |
| 50 | baseline | pivot (8bd6c6e) | 6.80 | 4.60 | 0.869 | 25.00 | 1174.6 | 27.36 | 0 | s1 7/5 s2 7/4 s3 6/5 s4 8/6 s5 6/3 |
| 50 | baseline | **pivot + D225 (210396a)** | 7.20 | 4.40 | 0.843 | 25.00 | 1174.6 | 27.36 | 0 | s1 7/5 s2 7/3 s3 7/5 s4 8/6 s5 7/3 |
| 50 | fail1 | band + D225 (`main` c8047fa) | 5.40 | 2.40 | 0.754 | 25.01 | 1174.4 | 27.76 | 0 | s1 3/2 s2 6/3 s3 7/2 s4 6/4 s5 5/1 |
| 50 | fail1 | pivot (8bd6c6e) | 6.80 | 3.40 | 0.775 | 25.00 | 1174.6 | 27.36 | 0 | s1 7/4 s2 7/4 s3 6/3 s4 8/5 s5 6/1 |
| 50 | fail1 | **pivot + D225 (210396a)** | 7.20 | 3.20 | 0.750 | 25.00 | 1174.6 | 27.36 | 0 | s1 7/4 s2 7/3 s3 7/3 s4 8/5 s5 7/1 |
| 100 | baseline | band + D225 (`main` c8047fa) | 5.80 | 2.80 | 0.885 | 23.77 | 1174.6 | 27.75 | 0 | s1 4/1 s2 6/3 s3 7/4 s4 6/4 s5 6/2 |
| 100 | baseline | pivot (8bd6c6e) | 7.80 | 7.60 | 0.939 | 24.35 | 1174.6 | 27.31 | 0 | s1 5/5 s2 10/10 s3 7/7 s4 9/9 s5 8/7 |
| 100 | baseline | **pivot + D225 (210396a)** | 7.80 | 7.60 | 0.939 | 24.35 | 1174.6 | 27.31 | 0 | s1 5/5 s2 10/10 s3 7/7 s4 9/9 s5 8/7 |
| 100 | fail1 | band + D225 (`main` c8047fa) | 5.80 | 2.40 | 0.816 | 23.77 | 1174.6 | 27.75 | 0 | s1 4/1 s2 6/3 s3 7/3 s4 6/4 s5 6/1 |
| 100 | fail1 | pivot (8bd6c6e) | 7.80 | 6.80 | 0.911 | 24.29 | 1174.6 | 27.31 | 0 | s1 5/5 s2 10/9 s3 7/6 s4 9/8 s5 8/6 |
| 100 | fail1 | **pivot + D225 (210396a)** | 7.80 | 6.80 | 0.911 | 24.29 | 1174.6 | 27.31 | 0 | s1 5/5 s2 10/9 s3 7/6 s4 9/8 s5 8/6 |
