# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-02.

## 5 minute signals

Signals: 70 (8.0 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 70 | 5 / 10 / 18 |
| window = W1 | 38 | 6 / 11 / 24 |
| window = W2 | 32 | 4 / 8 / 13 |
| direction = calls | 36 | 5 / 8 / 14 |
| direction = puts | 34 | 6 / 11 / 33 |
| W1 calls | 20 | 6 / 10 / 16 |
| W1 puts | 18 | 6 / 23 / 35 |
| W2 calls | 16 | 3 / 7 / 10 |
| W2 puts | 16 | 5 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 40% | 27% | 19% | 16% |
| W1 calls | 35% | 20% | 5% | 0% |
| W1 puts | 61% | 56% | 50% | 44% |
| W2 calls | 25% | 0% | 0% | 0% |
| W2 puts | 38% | 31% | 19% | 19% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 8 | 12% |
| pool_swept = 9:30 open | 2 | 50% |
| pool_swept = bearish FVG CE | 16 | 38% |
| pool_swept = bearish order block opening | 6 | 17% |
| pool_swept = bullish FVG CE | 8 | 12% |
| pool_swept = bullish order block opening | 11 | 9% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 13 | 38% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 27 | 15% |
| with_4h_bias = True | 43 | 35% |
| confirmed_next_candle = False | 28 | 21% |
| confirmed_next_candle = True | 42 | 31% |
| failed_2 = False | 57 | 26% |
| failed_2 = True | 13 | 31% |
| smt = False | 70 | 27% |
| h1 = green | 37 | 16% |
| h1 = red | 33 | 39% |
| h4 = green | 33 | 18% |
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
| All | 41 | 6 / 9 / 16 |
| window = W1 | 25 | 5 / 12 / 17 |
| window = W2 | 16 | 7 / 8 / 12 |
| direction = calls | 24 | 7 / 10 / 14 |
| direction = puts | 17 | 5 / 7 / 25 |
| W1 calls | 15 | 6 / 12 / 14 |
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
| pool_swept = 13:30 candle low | 11 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 4 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = rejection block | 7 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 28 | 29% |
| confirmed_next_candle = False | 16 | 19% |
| confirmed_next_candle = True | 25 | 20% |
| failed_2 = False | 30 | 20% |
| failed_2 = True | 11 | 18% |
| smt = False | 38 | 21% |
| smt = True | 3 | 0% |
| h1 = green | 23 | 9% |
| h1 = red | 18 | 33% |
| h4 = green | 23 | 9% |
| h4 = red | 18 | 33% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED | WRONG WAY: puts 15:45
