# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-17.

## 5 minute signals

Signals: 74 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 74 | 5 / 8 / 18 |
| window = W1 | 41 | 6 / 9 / 30 |
| window = W2 | 33 | 4 / 7 / 14 |
| direction = calls | 41 | 4 / 6 / 10 |
| direction = puts | 33 | 6 / 15 / 35 |
| W1 calls | 22 | 6 / 8 / 12 |
| W1 puts | 19 | 6 / 30 / 37 |
| W2 calls | 19 | 2 / 5 / 8 |
| W2 puts | 14 | 7 / 12 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 34% | 26% | 22% | 19% |
| W1 calls | 18% | 14% | 9% | 5% |
| W1 puts | 58% | 58% | 58% | 53% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 50% | 36% | 21% | 21% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 15 | 40% |
| pool_swept = bearish order block opening | 6 | 50% |
| pool_swept = bullish FVG CE | 13 | 8% |
| pool_swept = bullish order block opening | 10 | 20% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 16 | 25% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 24 | 4% |
| with_4h_bias = True | 50 | 36% |
| confirmed_next_candle = False | 33 | 18% |
| confirmed_next_candle = True | 41 | 32% |
| failed_2 = False | 56 | 23% |
| failed_2 = True | 18 | 33% |
| smt = False | 74 | 26% |
| h1 = green | 42 | 10% |
| h1 = red | 32 | 47% |
| h4 = green | 39 | 13% |
| h4 = red | 35 | 40% |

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
| All | 40 | 6 / 10 / 23 |
| window = W1 | 25 | 5 / 10 / 25 |
| window = W2 | 15 | 7 / 8 / 18 |
| direction = calls | 21 | 6 / 8 / 14 |
| direction = puts | 19 | 6 / 16 / 28 |
| W1 calls | 13 | 4 / 8 / 17 |
| W1 puts | 12 | 7 / 20 / 29 |
| W2 calls | 8 | 8 / 8 / 12 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 42% | 30% | 25% | 15% |
| W1 calls | 31% | 15% | 8% | 0% |
| W1 puts | 58% | 50% | 50% | 25% |
| W2 calls | 38% | 12% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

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
| pool_swept = rejection block | 8 | 12% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 27 | 44% |
| confirmed_next_candle = False | 19 | 26% |
| confirmed_next_candle = True | 21 | 33% |
| failed_2 = False | 28 | 36% |
| failed_2 = True | 12 | 17% |
| smt = False | 38 | 32% |
| smt = True | 2 | 0% |
| h1 = green | 22 | 14% |
| h1 = red | 18 | 50% |
| h4 = green | 22 | 18% |
| h4 = red | 18 | 44% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
