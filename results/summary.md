# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-04.

## 5 minute signals

Signals: 73 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 73 | 5 / 9 / 18 |
| window = W1 | 40 | 6 / 11 / 23 |
| window = W2 | 33 | 4 / 8 / 12 |
| direction = calls | 39 | 4 / 8 / 14 |
| direction = puts | 34 | 6 / 11 / 33 |
| W1 calls | 22 | 6 / 9 / 16 |
| W1 puts | 18 | 6 / 23 / 35 |
| W2 calls | 17 | 3 / 7 / 9 |
| W2 puts | 16 | 5 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 26% | 18% | 15% |
| W1 calls | 36% | 18% | 5% | 0% |
| W1 puts | 61% | 56% | 50% | 44% |
| W2 calls | 18% | 0% | 0% | 0% |
| W2 puts | 38% | 31% | 19% | 19% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 7 | 14% |
| pool_swept = 9:30 open | 2 | 50% |
| pool_swept = bearish FVG CE | 16 | 38% |
| pool_swept = bearish order block opening | 6 | 17% |
| pool_swept = bullish FVG CE | 11 | 9% |
| pool_swept = bullish order block opening | 11 | 9% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 14 | 36% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 29 | 14% |
| with_4h_bias = True | 44 | 34% |
| confirmed_next_candle = False | 28 | 21% |
| confirmed_next_candle = True | 45 | 29% |
| failed_2 = False | 60 | 25% |
| failed_2 = True | 13 | 31% |
| smt = False | 73 | 26% |
| h1 = green | 38 | 16% |
| h1 = red | 35 | 37% |
| h4 = green | 36 | 17% |
| h4 = red | 37 | 35% |

**Answer key check**

- 2026-09-30 SPX 7670p: W1 entry 14:20 at bearish FVG CE, moved 46.35 pts, W2 entry 15:35 at 9:30 open, moved 37.81 pts
- 2026-10-01 SPX 7675p: W2 entry 15:35 at 9:30 open, moved 10.17 pts | WRONG WAY: calls 14:25
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: W1 entry 14:05 at equal lows, moved 16.18 pts

## 15 minute signals

Signals: 41 (5.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 41 | 5 / 8 / 16 |
| window = W1 | 25 | 5 / 10 / 17 |
| window = W2 | 16 | 7 / 8 / 12 |
| direction = calls | 24 | 6 / 9 / 14 |
| direction = puts | 17 | 5 / 7 / 25 |
| W1 calls | 15 | 5 / 8 / 14 |
| W1 puts | 10 | 6 / 13 / 24 |
| W2 calls | 9 | 8 / 9 / 12 |
| W2 puts | 7 | 4 / 6 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 37% | 20% | 12% | 5% |
| W1 calls | 33% | 7% | 0% | 0% |
| W1 puts | 50% | 40% | 30% | 0% |
| W2 calls | 33% | 11% | 0% | 0% |
| W2 puts | 29% | 29% | 29% | 29% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 7 | 29% |
| pool_swept = 13:30 candle low | 9 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = rejection block | 8 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 27 | 30% |
| confirmed_next_candle = False | 17 | 18% |
| confirmed_next_candle = True | 24 | 21% |
| failed_2 = False | 29 | 21% |
| failed_2 = True | 12 | 17% |
| smt = False | 38 | 21% |
| smt = True | 3 | 0% |
| h1 = green | 24 | 8% |
| h1 = red | 17 | 35% |
| h4 = green | 24 | 8% |
| h4 = red | 17 | 35% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED | WRONG WAY: puts 15:45
