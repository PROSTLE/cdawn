| run | R_COMM | inject | sites_found | in_deadline | inside_10s_by_2400 | connectivity | min_sep_m | longest_sortie_s | hard_constraint_events | line_takeoffs | outer_launches | conveyor_recovery_s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q1_all | 50 | 600 gcs_outage True; 690 gcs_outage False; 900 set_param ber=0.001; 1100 set_param ber=0.0; 1300 emergency (-300, -300) | 7 | 6 | 6 | 0.7935 | 25.0 | 1174.6 | 0 | 37 | 7 | [] |
| q1_ber | 50 | 900 set_param ber=0.001; 1100 set_param ber=0.0 | 8 | 6 | 6 | 0.8264 | 25.0 | 1174.6 | 0 | 37 | 7 | [] |
| q1_emerg | 50 | 1300 emergency (-300, -300) | 8 | 6 | 6 | 0.8264 | 25.0 | 1174.6 | 0 | 37 | 7 | [] |
| q1_none | 50 | none | 8 | 6 | 6 | 0.8264 | 25.0 | 1174.6 | 0 | 37 | 7 | [] |
| q1_outage | 50 | 600 gcs_outage True; 690 gcs_outage False | 7 | 6 | 6 | 0.7935 | 25.0 | 1174.6 | 0 | 37 | 7 | [] |
| q2_tmax | 50 | 300 set_param t_max_battery_min=10; 900 set_param t_max_battery_min=20 | 4 | 0 | 0 | 0.6368 | 25.01 | 574.4 | 0 | 35 | 11 | [] |
| q3_a | 100 | 900 fail_uav e12 | 9 | 9 | 9 | 0.7658 | 21.86 | 1174.4 | 0 | 32 | 10 | [454.3] |
| q3_ab | 100 | 900 fail_uav e12; 1500 fail_uav e24 | 9 | 6 | 6 | 0.649 | 21.86 | 1174.4 | 0 | 32 | 10 | [None, None] |
| q3_b | 100 | 1500 fail_uav e24 | 9 | 6 | 6 | 0.6792 | 21.86 | 1174.4 | 0 | 32 | 10 | [None] |
| q4_overlap | 100 | none | 10 | 8 | 8 | 0.8282 | 20.05 | 1172.0 | 0 | 35 | 11 | [] |
| q5_rise | 50 | 300 set_param t_max_battery_min=20 | 4 | 3 | 3 | 0.8237 | 25.02 | 1174.6 | 0 | 31 | 9 | [] |
| q6_rsafe25 | 50 | none | 5 | 5 | 5 | 0.8987 | 30.01 | 1177.2 | 0 | 41 | 0 | [] |
| q8_rsafe24 | 100 | 300 set_param r_safe=24 | 6 | 4 | 4 | 0.5949 | 21.86 | 1174.4 | 0 | 28 | 8 | [] |
| r100_list | 100 | 900 fail_uav e-1; 1500 fail_uav e-1 | 9 | 9 | 9 | 0.7931 | 21.86 | 1174.4 | 0 | 32 | 10 | [] |

**q1_all**: reactions inside each solo's window, combined against solo (twin)

- q1_outage window 600-900 s: solo 6 reactions, combined 6, **same**
- q1_ber window 900-1300 s: solo 2 reactions, combined 2, **same**
- q1_emerg window 1300-2400 s: solo 5 reactions, combined 5, **DIFFERENT**
  - solo: [(1300.0, ('disturbance', None, 'emergency', None, None)), (1300.0, ('emergency_task', None, None, None, None)), (1300.0, ('sweep_turn', None, None, False, None)), (1309.0, ('sweep_turn', None, None, False, None)), (1323.0, ('sweep_turn', None, None, False, None))]
  - combined: [(1300.0, ('disturbance', None, 'emergency', None, None)), (1300.0, ('emergency_task', None, None, None, None)), (1300.0, ('sweep_turn', None, None, False, None)), (1308.2, ('sweep_turn', None, None, False, None)), (1322.2, ('sweep_turn', None, None, False, None))]

**q3_ab**: reactions inside each solo's window, combined against solo (twin)

- q3_a window 900-1500 s: solo 47 reactions, combined 47, **same**
- q3_b window 1500-2400 s: solo 92 reactions, combined 92, **same**
