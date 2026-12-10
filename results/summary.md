# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-10.

## 5 minute signals

Signals: 72 (7.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 7 / 16 |
| window = W1 | 40 | 6 / 9 / 25 |
| window = W2 | 32 | 4 / 7 / 11 |
| direction = calls | 42 | 4 / 7 / 10 |
| direction = puts | 30 | 5 / 10 / 33 |
| W1 calls | 23 | 6 / 8 / 12 |
| W1 puts | 17 | 6 / 25 / 36 |
| W2 calls | 19 | 3 / 5 / 8 |
| W2 puts | 13 | 5 / 9 / 18 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 31% | 22% | 18% | 15% |
| W1 calls | 22% | 13% | 9% | 4% |
| W1 puts | 53% | 53% | 53% | 47% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 38% | 31% | 15% | 15% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 15 | 33% |
| pool_swept = bearish order block opening | 5 | 20% |
| pool_swept = bullish FVG CE | 14 | 7% |
| pool_swept = bullish order block opening | 11 | 18% |
| pool_swept = equal lows | 2 | 0% |
| pool_swept = rejection block | 15 | 33% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 25 | 8% |
| with_4h_bias = True | 47 | 30% |
| confirmed_next_candle = False | 33 | 18% |
| confirmed_next_candle = True | 39 | 26% |
| failed_2 = False | 56 | 20% |
| failed_2 = True | 16 | 31% |
| smt = False | 72 | 22% |
| h1 = green | 43 | 9% |
| h1 = red | 29 | 41% |
| h4 = green | 38 | 11% |
| h4 = red | 34 | 35% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 40 (5.6 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 40 | 5 / 8 / 16 |
| window = W1 | 25 | 5 / 8 / 17 |
| window = W2 | 15 | 6 / 8 / 13 |
| direction = calls | 23 | 6 / 8 / 14 |
| direction = puts | 17 | 5 / 7 / 25 |
| W1 calls | 15 | 5 / 8 / 15 |
| W1 puts | 10 | 6 / 9 / 22 |
| W2 calls | 8 | 8 / 8 / 12 |
| W2 puts | 7 | 3 / 6 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 32% | 20% | 15% | 5% |
| W1 calls | 27% | 13% | 7% | 0% |
| W1 puts | 40% | 30% | 30% | 0% |
| W2 calls | 38% | 12% | 0% | 0% |
| W2 puts | 29% | 29% | 29% | 29% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 17% |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 8 | 12% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 27 | 30% |
| confirmed_next_candle = False | 17 | 18% |
| confirmed_next_candle = True | 23 | 22% |
| failed_2 = False | 28 | 21% |
| failed_2 = True | 12 | 17% |
| smt = False | 37 | 22% |
| smt = True | 3 | 0% |
| h1 = green | 23 | 9% |
| h1 = red | 17 | 35% |
| h4 = green | 22 | 9% |
| h4 = red | 18 | 33% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
