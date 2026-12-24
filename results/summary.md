# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-23.

## 5 minute signals

Signals: 76 (8.1 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 76 | 5 / 9 / 19 |
| window = W1 | 40 | 7 / 12 / 30 |
| window = W2 | 36 | 4 / 7 / 15 |
| direction = calls | 42 | 4 / 8 / 12 |
| direction = puts | 34 | 7 / 17 / 34 |
| W1 calls | 22 | 6 / 9 / 15 |
| W1 puts | 18 | 10 / 30 / 38 |
| W2 calls | 20 | 3 / 5 / 10 |
| W2 puts | 16 | 5 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 39% | 30% | 21% | 18% |
| W1 calls | 32% | 23% | 9% | 5% |
| W1 puts | 67% | 67% | 61% | 56% |
| W2 calls | 20% | 5% | 0% | 0% |
| W2 puts | 44% | 31% | 19% | 19% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 3 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 13 | 46% |
| pool_swept = bearish order block opening | 8 | 50% |
| pool_swept = bullish FVG CE | 14 | 14% |
| pool_swept = bullish order block opening | 10 | 20% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = rejection block | 18 | 28% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 25 | 8% |
| with_4h_bias = True | 51 | 41% |
| confirmed_next_candle = False | 29 | 24% |
| confirmed_next_candle = True | 47 | 34% |
| failed_2 = False | 61 | 26% |
| failed_2 = True | 15 | 47% |
| smt = False | 76 | 30% |
| h1 = green | 40 | 18% |
| h1 = red | 36 | 44% |
| h4 = green | 39 | 21% |
| h4 = red | 37 | 41% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 44 (5.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 44 | 6 / 10 / 22 |
| window = W1 | 26 | 6 / 12 / 24 |
| window = W2 | 18 | 8 / 9 / 14 |
| direction = calls | 26 | 7 / 9 / 14 |
| direction = puts | 18 | 6 / 20 / 29 |
| W1 calls | 15 | 5 / 9 / 17 |
| W1 puts | 11 | 9 / 25 / 30 |
| W2 calls | 11 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 43% | 30% | 25% | 14% |
| W1 calls | 40% | 20% | 13% | 0% |
| W1 puts | 64% | 55% | 55% | 27% |
| W2 calls | 27% | 9% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 3 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 7 | 14% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 11 | 9% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 30 | 43% |
| confirmed_next_candle = False | 22 | 27% |
| confirmed_next_candle = True | 22 | 32% |
| failed_2 = False | 31 | 32% |
| failed_2 = True | 13 | 23% |
| smt = False | 43 | 30% |
| smt = True | 1 | 0% |
| h1 = green | 23 | 13% |
| h1 = red | 21 | 48% |
| h4 = green | 24 | 17% |
| h4 = red | 20 | 45% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
