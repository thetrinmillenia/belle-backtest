# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-16.

## 5 minute signals

Signals: 72 (7.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 8 / 19 |
| window = W1 | 40 | 6 / 9 / 30 |
| window = W2 | 32 | 4 / 7 / 12 |
| direction = calls | 40 | 4 / 7 / 10 |
| direction = puts | 32 | 6 / 19 / 35 |
| W1 calls | 21 | 6 / 8 / 12 |
| W1 puts | 19 | 6 / 31 / 37 |
| W2 calls | 19 | 3 / 5 / 8 |
| W2 puts | 13 | 6 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 35% | 28% | 24% | 21% |
| W1 calls | 19% | 14% | 10% | 5% |
| W1 puts | 63% | 63% | 63% | 58% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 46% | 38% | 23% | 23% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 16 | 38% |
| pool_swept = bearish order block opening | 5 | 60% |
| pool_swept = bullish FVG CE | 12 | 8% |
| pool_swept = bullish order block opening | 11 | 18% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 15 | 33% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 23 | 9% |
| with_4h_bias = True | 49 | 37% |
| confirmed_next_candle = False | 33 | 21% |
| confirmed_next_candle = True | 39 | 33% |
| failed_2 = False | 55 | 25% |
| failed_2 = True | 17 | 35% |
| smt = False | 72 | 28% |
| h1 = green | 41 | 10% |
| h1 = red | 31 | 52% |
| h4 = green | 37 | 14% |
| h4 = red | 35 | 43% |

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
| All | 39 | 6 / 9 / 24 |
| window = W1 | 25 | 5 / 10 / 25 |
| window = W2 | 14 | 7 / 8 / 21 |
| direction = calls | 21 | 6 / 8 / 14 |
| direction = puts | 18 | 6 / 20 / 29 |
| W1 calls | 13 | 4 / 8 / 17 |
| W1 puts | 12 | 7 / 20 / 29 |
| W2 calls | 8 | 8 / 8 / 12 |
| W2 puts | 6 | 5 / 16 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 44% | 31% | 26% | 15% |
| W1 calls | 31% | 15% | 8% | 0% |
| W1 puts | 58% | 50% | 50% | 25% |
| W2 calls | 38% | 12% | 0% | 0% |
| W2 puts | 50% | 50% | 50% | 50% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 4 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 7 | 14% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 12 | 0% |
| with_4h_bias = True | 27 | 44% |
| confirmed_next_candle = False | 18 | 28% |
| confirmed_next_candle = True | 21 | 33% |
| failed_2 = False | 27 | 37% |
| failed_2 = True | 12 | 17% |
| smt = False | 37 | 32% |
| smt = True | 2 | 0% |
| h1 = green | 22 | 14% |
| h1 = red | 17 | 53% |
| h4 = green | 22 | 18% |
| h4 = red | 17 | 47% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
