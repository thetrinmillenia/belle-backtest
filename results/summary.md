# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-08.

## 5 minute signals

Signals: 73 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 73 | 5 / 8 / 18 |
| window = W1 | 40 | 6 / 9 / 22 |
| window = W2 | 33 | 4 / 7 / 12 |
| direction = calls | 41 | 4 / 7 / 12 |
| direction = puts | 32 | 6 / 11 / 33 |
| W1 calls | 23 | 6 / 9 / 16 |
| W1 puts | 17 | 6 / 25 / 36 |
| W2 calls | 18 | 3 / 6 / 9 |
| W2 puts | 15 | 5 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 36% | 25% | 18% | 15% |
| W1 calls | 30% | 17% | 4% | 0% |
| W1 puts | 59% | 53% | 53% | 47% |
| W2 calls | 17% | 0% | 0% | 0% |
| W2 puts | 40% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle low | 7 | 14% |
| pool_swept = 9:30 open | 2 | 50% |
| pool_swept = bearish FVG CE | 15 | 40% |
| pool_swept = bearish order block opening | 6 | 17% |
| pool_swept = bullish FVG CE | 14 | 7% |
| pool_swept = bullish order block opening | 11 | 9% |
| pool_swept = equal lows | 2 | 0% |
| pool_swept = rejection block | 14 | 36% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 31 | 13% |
| with_4h_bias = True | 42 | 33% |
| confirmed_next_candle = False | 29 | 21% |
| confirmed_next_candle = True | 44 | 27% |
| failed_2 = False | 60 | 23% |
| failed_2 = True | 13 | 31% |
| smt = False | 73 | 25% |
| h1 = green | 40 | 15% |
| h1 = red | 33 | 36% |
| h4 = green | 38 | 16% |
| h4 = red | 35 | 34% |

**Answer key check**

- 2026-09-30 SPX 7670p: W1 entry 14:20 at bearish FVG CE, moved 46.35 pts, W2 entry 15:35 at 9:30 open, moved 37.81 pts
- 2026-10-01 SPX 7675p: W2 entry 15:35 at 9:30 open, moved 10.17 pts | WRONG WAY: calls 14:25
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 41 (5.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 41 | 5 / 8 / 15 |
| window = W1 | 25 | 5 / 8 / 16 |
| window = W2 | 16 | 7 / 8 / 12 |
| direction = calls | 26 | 6 / 8 / 14 |
| direction = puts | 15 | 5 / 7 / 25 |
| W1 calls | 16 | 5 / 7 / 14 |
| W1 puts | 9 | 5 / 10 / 25 |
| W2 calls | 10 | 8 / 9 / 12 |
| W2 puts | 6 | 5 / 6 / 21 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 34% | 17% | 12% | 5% |
| W1 calls | 31% | 6% | 0% | 0% |
| W1 puts | 44% | 33% | 33% | 0% |
| W2 calls | 30% | 10% | 0% | 0% |
| W2 puts | 33% | 33% | 33% | 33% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 17% |
| pool_swept = 13:30 candle low | 9 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 6 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = rejection block | 8 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 16 | 0% |
| with_4h_bias = True | 25 | 28% |
| confirmed_next_candle = False | 18 | 17% |
| confirmed_next_candle = True | 23 | 17% |
| failed_2 = False | 29 | 17% |
| failed_2 = True | 12 | 17% |
| smt = False | 38 | 18% |
| smt = True | 3 | 0% |
| h1 = green | 26 | 8% |
| h1 = red | 15 | 33% |
| h4 = green | 25 | 8% |
| h4 = red | 16 | 31% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
