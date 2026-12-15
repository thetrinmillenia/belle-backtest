# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-15.

## 5 minute signals

Signals: 72 (7.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 8 / 16 |
| window = W1 | 40 | 6 / 9 / 30 |
| window = W2 | 32 | 4 / 7 / 11 |
| direction = calls | 41 | 4 / 7 / 10 |
| direction = puts | 31 | 6 / 14 / 34 |
| W1 calls | 22 | 6 / 8 / 12 |
| W1 puts | 18 | 6 / 32 / 38 |
| W2 calls | 19 | 3 / 5 / 8 |
| W2 puts | 13 | 5 / 9 / 18 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 32% | 25% | 21% | 18% |
| W1 calls | 18% | 14% | 9% | 5% |
| W1 puts | 61% | 61% | 61% | 56% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 38% | 31% | 15% | 15% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 15 | 33% |
| pool_swept = bearish order block opening | 6 | 50% |
| pool_swept = bullish FVG CE | 12 | 8% |
| pool_swept = bullish order block opening | 11 | 18% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 15 | 33% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 24 | 8% |
| with_4h_bias = True | 48 | 33% |
| confirmed_next_candle = False | 33 | 18% |
| confirmed_next_candle = True | 39 | 31% |
| failed_2 = False | 56 | 23% |
| failed_2 = True | 16 | 31% |
| smt = False | 72 | 25% |
| h1 = green | 42 | 10% |
| h1 = red | 30 | 47% |
| h4 = green | 37 | 11% |
| h4 = red | 35 | 40% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 39 (5.6 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 39 | 5 / 8 / 19 |
| window = W1 | 25 | 5 / 9 / 21 |
| window = W2 | 14 | 6 / 8 / 14 |
| direction = calls | 22 | 6 / 8 / 14 |
| direction = puts | 17 | 5 / 10 / 26 |
| W1 calls | 14 | 4 / 7 / 15 |
| W1 puts | 11 | 7 / 16 / 27 |
| W2 calls | 8 | 8 / 8 / 12 |
| W2 puts | 6 | 3 / 5 / 21 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 26% | 21% | 10% |
| W1 calls | 29% | 14% | 7% | 0% |
| W1 puts | 55% | 45% | 45% | 18% |
| W2 calls | 38% | 12% | 0% | 0% |
| W2 puts | 33% | 33% | 33% | 33% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 33% |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 4 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 7 | 14% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 26 | 38% |
| confirmed_next_candle = False | 18 | 22% |
| confirmed_next_candle = True | 21 | 29% |
| failed_2 = False | 27 | 30% |
| failed_2 = True | 12 | 17% |
| smt = False | 36 | 28% |
| smt = True | 3 | 0% |
| h1 = green | 22 | 9% |
| h1 = red | 17 | 47% |
| h4 = green | 21 | 10% |
| h4 = red | 18 | 44% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
