# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-18.

## 5 minute signals

Signals: 74 (8.0 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 74 | 5 / 9 / 18 |
| window = W1 | 40 | 6 / 10 / 30 |
| window = W2 | 34 | 4 / 7 / 14 |
| direction = calls | 41 | 4 / 7 / 12 |
| direction = puts | 33 | 6 / 15 / 35 |
| W1 calls | 22 | 6 / 9 / 13 |
| W1 puts | 18 | 8 / 30 / 38 |
| W2 calls | 19 | 3 / 5 / 9 |
| W2 puts | 15 | 6 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 36% | 27% | 22% | 19% |
| W1 calls | 27% | 18% | 9% | 5% |
| W1 puts | 61% | 61% | 61% | 56% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 47% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 15 | 40% |
| pool_swept = bearish order block opening | 7 | 43% |
| pool_swept = bullish FVG CE | 12 | 8% |
| pool_swept = bullish order block opening | 10 | 20% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 17 | 29% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 25 | 8% |
| with_4h_bias = True | 49 | 37% |
| confirmed_next_candle = False | 31 | 19% |
| confirmed_next_candle = True | 43 | 33% |
| failed_2 = False | 58 | 24% |
| failed_2 = True | 16 | 38% |
| smt = False | 74 | 27% |
| h1 = green | 39 | 13% |
| h1 = red | 35 | 43% |
| h4 = green | 38 | 16% |
| h4 = red | 36 | 39% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 44 (5.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 44 | 6 / 10 / 21 |
| window = W1 | 26 | 6 / 11 / 24 |
| window = W2 | 18 | 7 / 9 / 14 |
| direction = calls | 25 | 6 / 8 / 13 |
| direction = puts | 19 | 6 / 16 / 28 |
| W1 calls | 14 | 4 / 9 / 16 |
| W1 puts | 12 | 7 / 20 / 29 |
| W2 calls | 11 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 41% | 27% | 23% | 14% |
| W1 calls | 36% | 14% | 7% | 0% |
| W1 puts | 58% | 50% | 50% | 25% |
| W2 calls | 27% | 9% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 10 | 10% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 30 | 40% |
| confirmed_next_candle = False | 20 | 25% |
| confirmed_next_candle = True | 24 | 29% |
| failed_2 = False | 31 | 32% |
| failed_2 = True | 13 | 15% |
| smt = False | 42 | 29% |
| smt = True | 2 | 0% |
| h1 = green | 24 | 12% |
| h1 = red | 20 | 45% |
| h4 = green | 25 | 16% |
| h4 = red | 19 | 42% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
