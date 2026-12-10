# EOD setup scanner backtest

51 days, at most 2 setups a day, 13:30 to 15:55 ET.

- FLAG: 20 setups, T1 before stop 6 (30%), avg best move 0.51 SPY
- SWEEP: 20 setups, T1 before stop 10 (50%), avg best move 1.07 SPY

| day | ET | setup | side | T1 | result | best SPY move |
|---|---|---|---|---|---|---|
| 2026-09-29 | 15:00 | FLAG | calls | PDC | stop | +0.04 |
| 2026-10-01 | 14:55 | FLAG | calls | 4H high (10:00) | T1 | +0.82 |
| 2026-10-07 | 13:50 | SWEEP | puts | 1H CE | stop | +0.25 |
| 2026-10-08 | 15:00 | FLAG | puts | 1H CE | T1 | +0.35 |
| 2026-10-09 | 14:30 | SWEEP | puts | PDH | stop | +0.13 |
| 2026-10-09 | 14:55 | SWEEP | puts | 1H CE | T1 | +0.62 |
| 2026-10-12 | 13:30 | FLAG | puts | PDL | stop | +0.43 |
| 2026-10-12 | 14:25 | SWEEP | calls | PDC | stop | +0.22 |
| 2026-10-13 | 14:45 | FLAG | puts | 4H low (10:00) | stop | +0.00 |
| 2026-10-14 | 14:05 | SWEEP | calls | 1H CE | T1 | +2.02 |
| 2026-10-20 | 15:10 | FLAG | puts | PD 50% | T1 | +0.69 |
| 2026-10-20 | 15:15 | FLAG | puts | PD 50% | T1 | +0.67 |
| 2026-10-21 | 15:45 | FLAG | calls | 4H high (10:00) | open at 16:00 | +0.26 |
| 2026-10-22 | 15:05 | SWEEP | calls | 1H CE | T1 | +0.76 |
| 2026-10-23 | 14:35 | FLAG | puts | 4H low (10:00) | open at 16:00 | +0.67 |
| 2026-10-27 | 15:40 | SWEEP | puts | 1H CE | T1 | +1.11 |
| 2026-10-27 | 15:50 | SWEEP | puts | 1H CE | T1 | +0.48 |
| 2026-10-28 | 14:40 | SWEEP | puts | PDH | T1 | +1.26 |
| 2026-10-30 | 13:40 | SWEEP | calls | 1H CE | stop | +0.01 |
| 2026-10-30 | 14:55 | SWEEP | calls | 1H CE | T1 | +1.51 |
| 2026-11-02 | 15:45 | SWEEP | calls | 1H CE | stop | +0.17 |
| 2026-11-03 | 13:30 | FLAG | calls | PD 50% | stop | +0.02 |
| 2026-11-05 | 14:00 | FLAG | puts | 4H low (10:00) | T1 | +0.66 |
| 2026-11-05 | 15:50 | SWEEP | calls | 1H CE | stop | +0.09 |
| 2026-11-06 | 13:55 | FLAG | calls | PD 50% | stop | +0.17 |
| 2026-11-09 | 14:45 | SWEEP | puts | 1H CE | stop | +0.62 |
| 2026-11-09 | 15:30 | SWEEP | puts | 1H CE | T1 | +1.40 |
| 2026-11-10 | 14:45 | FLAG | calls | 4H high (10:00) | stop | +0.22 |
| 2026-11-10 | 15:45 | FLAG | calls | 4H high (10:00) | open at 16:00 | +1.15 |
| 2026-11-11 | 13:35 | SWEEP | puts | 1H CE | stop | +0.02 |
| 2026-11-12 | 15:00 | FLAG | puts | 4H low (10:00) | open at 16:00 | +1.09 |
| 2026-11-16 | 13:40 | SWEEP | calls | 1H CE | stop | +2.13 |
| 2026-11-18 | 14:30 | FLAG | puts | PDL | stop | +0.89 |
| 2026-11-18 | 14:35 | FLAG | puts | PDL | stop | +0.30 |
| 2026-11-20 | 15:15 | SWEEP | calls | 4H low (10:00) | stop | +1.20 |
| 2026-12-02 | 13:55 | FLAG | puts | PDC | stop | +0.02 |
| 2026-12-03 | 13:40 | FLAG | puts | PDL | stop | +0.81 |
| 2026-12-07 | 14:20 | FLAG | puts | 4H low (10:00) | T1 | +0.97 |
| 2026-12-09 | 14:30 | SWEEP | calls | PDL | T1 | +3.05 |
| 2026-12-09 | 15:25 | SWEEP | calls | 1H CE | T1 | +4.44 |