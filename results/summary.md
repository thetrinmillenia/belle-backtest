# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-01.

## 5 minute signals

Signals: 69 (7.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 69 | 5 / 10 / 18 |
| window = W1 | 37 | 6 / 12 / 25 |
| window = W2 | 32 | 4 / 9 / 13 |
| direction = calls | 34 | 4 / 9 / 15 |
| direction = puts | 35 | 6 / 11 / 33 |
| W1 calls | 19 | 6 / 10 / 16 |
| W1 puts | 18 | 6 / 23 / 35 |
| W2 calls | 15 | 3 / 7 / 11 |
| W2 puts | 17 | 5 / 10 / 18 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 41% | 28% | 19% | 16% |
| W1 calls | 37% | 21% | 5% | 0% |
| W1 puts | 61% | 56% | 50% | 44% |
| W2 calls | 27% | 0% | 0% | 0% |
| W2 puts | 35% | 29% | 18% | 18% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 8 | 12% |
| pool_swept = 9:30 open | 2 | 50% |
| pool_swept = bearish FVG CE | 16 | 38% |
| pool_swept = bearish order block opening | 6 | 17% |
| pool_swept = bullish FVG CE | 8 | 12% |
| pool_swept = bullish order block opening | 9 | 11% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 14 | 36% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 27 | 15% |
| with_4h_bias = True | 42 | 36% |
| confirmed_next_candle = False | 27 | 22% |
| confirmed_next_candle = True | 42 | 31% |
| failed_2 = False | 56 | 27% |
| failed_2 = True | 13 | 31% |
| smt = False | 69 | 28% |
| h1 = green | 35 | 17% |
| h1 = red | 34 | 38% |
| h4 = green | 31 | 19% |
| h4 = red | 38 | 34% |

**Answer key check**

- 2026-09-30 SPX 7670p: W1 entry 14:20 at bearish FVG CE, moved 46.35 pts, W2 entry 15:35 at 9:30 open, moved 37.81 pts
- 2026-10-01 SPX 7675p: W2 entry 15:35 at 9:30 open, moved 10.17 pts | WRONG WAY: calls 14:25
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: W1 entry 14:05 at equal lows, moved 16.18 pts

## 15 minute signals

Signals: 42 (5.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 42 | 6 / 10 / 17 |
| window = W1 | 26 | 6 / 12 / 17 |
| window = W2 | 16 | 7 / 8 / 12 |
| direction = calls | 24 | 7 / 10 / 14 |
| direction = puts | 18 | 5 / 9 / 24 |
| W1 calls | 15 | 6 / 12 / 14 |
| W1 puts | 11 | 6 / 16 / 23 |
| W2 calls | 9 | 8 / 9 / 12 |
| W2 puts | 7 | 4 / 6 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 19% | 12% | 5% |
| W1 calls | 33% | 7% | 0% | 0% |
| W1 puts | 55% | 36% | 27% | 0% |
| W2 calls | 33% | 11% | 0% | 0% |
| W2 puts | 29% | 29% | 29% | 29% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 7 | 29% |
| pool_swept = 13:30 candle low | 11 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 3 | 33% |
| pool_swept = bullish FVG CE | 4 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = rejection block | 7 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 29 | 28% |
| confirmed_next_candle = False | 16 | 19% |
| confirmed_next_candle = True | 26 | 19% |
| failed_2 = False | 31 | 19% |
| failed_2 = True | 11 | 18% |
| smt = False | 39 | 21% |
| smt = True | 3 | 0% |
| h1 = green | 23 | 9% |
| h1 = red | 19 | 32% |
| h4 = green | 23 | 9% |
| h4 = red | 19 | 32% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED | WRONG WAY: puts 15:45
