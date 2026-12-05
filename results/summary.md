# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-04.

## 5 minute signals

Signals: 72 (7.7 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 8 / 17 |
| window = W1 | 40 | 6 / 11 / 23 |
| window = W2 | 32 | 4 / 7 / 12 |
| direction = calls | 40 | 5 / 7 / 13 |
| direction = puts | 32 | 6 / 13 / 33 |
| W1 calls | 23 | 6 / 9 / 16 |
| W1 puts | 17 | 6 / 25 / 36 |
| W2 calls | 17 | 3 / 6 / 8 |
| W2 puts | 15 | 6 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 39% | 25% | 18% | 15% |
| W1 calls | 35% | 13% | 4% | 0% |
| W1 puts | 65% | 59% | 53% | 47% |
| W2 calls | 18% | 0% | 0% | 0% |
| W2 puts | 40% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 4 | 25% |
| pool_swept = bearish FVG CE | 15 | 40% |
| pool_swept = bearish order block opening | 5 | 20% |
| pool_swept = bullish FVG CE | 12 | 8% |
| pool_swept = bullish order block opening | 10 | 10% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 14 | 36% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 28 | 11% |
| with_4h_bias = True | 44 | 34% |
| confirmed_next_candle = False | 30 | 17% |
| confirmed_next_candle = True | 42 | 31% |
| failed_2 = False | 59 | 25% |
| failed_2 = True | 13 | 23% |
| smt = False | 72 | 25% |
| h1 = green | 40 | 12% |
| h1 = red | 32 | 41% |
| h4 = green | 37 | 14% |
| h4 = red | 35 | 37% |

**Answer key check**

- 2026-09-30 SPX 7670p: W1 entry 14:20 at bearish FVG CE, moved 46.35 pts, W2 entry 15:35 at 9:30 open, moved 37.81 pts
- 2026-10-01 SPX 7675p: W2 entry 15:35 at 9:30 open, moved 10.17 pts | WRONG WAY: calls 14:25
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: W1 entry 14:05 at equal lows, moved 16.18 pts

## 15 minute signals

Signals: 40 (5.7 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 40 | 5 / 8 / 16 |
| window = W1 | 26 | 5 / 9 / 17 |
| window = W2 | 14 | 6 / 8 / 14 |
| direction = calls | 23 | 6 / 8 / 14 |
| direction = puts | 17 | 5 / 7 / 25 |
| W1 calls | 16 | 5 / 7 / 14 |
| W1 puts | 10 | 6 / 13 / 24 |
| W2 calls | 7 | 8 / 8 / 13 |
| W2 puts | 7 | 4 / 6 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 20% | 12% | 5% |
| W1 calls | 31% | 6% | 0% | 0% |
| W1 puts | 50% | 40% | 30% | 0% |
| W2 calls | 43% | 14% | 0% | 0% |
| W2 puts | 29% | 29% | 29% | 29% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 7 | 29% |
| pool_swept = 13:30 candle low | 8 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = rejection block | 8 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 26 | 31% |
| confirmed_next_candle = False | 18 | 17% |
| confirmed_next_candle = True | 22 | 23% |
| failed_2 = False | 28 | 21% |
| failed_2 = True | 12 | 17% |
| smt = False | 37 | 22% |
| smt = True | 3 | 0% |
| h1 = green | 23 | 9% |
| h1 = red | 17 | 35% |
| h4 = green | 23 | 9% |
| h4 = red | 17 | 35% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED | WRONG WAY: puts 15:45
