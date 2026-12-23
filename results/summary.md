# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-22.

## 5 minute signals

Signals: 75 (8.0 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 75 | 5 / 8 / 18 |
| window = W1 | 41 | 6 / 10 / 30 |
| window = W2 | 34 | 4 / 7 / 14 |
| direction = calls | 42 | 4 / 7 / 12 |
| direction = puts | 33 | 6 / 15 / 35 |
| W1 calls | 23 | 6 / 9 / 13 |
| W1 puts | 18 | 8 / 30 / 38 |
| W2 calls | 19 | 3 / 5 / 8 |
| W2 puts | 15 | 6 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 36% | 27% | 21% | 19% |
| W1 calls | 26% | 17% | 9% | 4% |
| W1 puts | 61% | 61% | 61% | 56% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 47% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 14 | 43% |
| pool_swept = bearish order block opening | 6 | 50% |
| pool_swept = bullish FVG CE | 13 | 8% |
| pool_swept = bullish order block opening | 9 | 22% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = rejection block | 17 | 24% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 25 | 4% |
| with_4h_bias = True | 50 | 38% |
| confirmed_next_candle = False | 32 | 19% |
| confirmed_next_candle = True | 43 | 33% |
| failed_2 = False | 59 | 24% |
| failed_2 = True | 16 | 38% |
| smt = False | 75 | 27% |
| h1 = green | 40 | 10% |
| h1 = red | 35 | 46% |
| h4 = green | 38 | 13% |
| h4 = red | 37 | 41% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 42 (5.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 42 | 6 / 10 / 22 |
| window = W1 | 25 | 5 / 12 / 25 |
| window = W2 | 17 | 7 / 8 / 14 |
| direction = calls | 24 | 6 / 8 / 13 |
| direction = puts | 18 | 6 / 20 / 29 |
| W1 calls | 14 | 4 / 9 / 16 |
| W1 puts | 11 | 9 / 25 / 30 |
| W2 calls | 10 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 43% | 29% | 24% | 14% |
| W1 calls | 36% | 14% | 7% | 0% |
| W1 puts | 64% | 55% | 55% | 27% |
| W2 calls | 30% | 10% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 3 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 6 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 10 | 10% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 28 | 43% |
| confirmed_next_candle = False | 21 | 24% |
| confirmed_next_candle = True | 21 | 33% |
| failed_2 = False | 29 | 34% |
| failed_2 = True | 13 | 15% |
| smt = False | 40 | 30% |
| smt = True | 2 | 0% |
| h1 = green | 22 | 14% |
| h1 = red | 20 | 45% |
| h4 = green | 23 | 17% |
| h4 = red | 19 | 42% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
