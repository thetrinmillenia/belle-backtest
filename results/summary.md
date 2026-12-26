# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-25.

## 5 minute signals

Signals: 73 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 73 | 5 / 9 / 18 |
| window = W1 | 39 | 6 / 12 / 28 |
| window = W2 | 34 | 4 / 8 / 15 |
| direction = calls | 40 | 4 / 7 / 12 |
| direction = puts | 33 | 7 / 18 / 35 |
| W1 calls | 21 | 6 / 9 / 12 |
| W1 puts | 18 | 9 / 30 / 38 |
| W2 calls | 19 | 3 / 6 / 9 |
| W2 puts | 15 | 6 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 29% | 21% | 18% |
| W1 calls | 24% | 14% | 5% | 0% |
| W1 puts | 67% | 67% | 61% | 56% |
| W2 calls | 21% | 5% | 0% | 0% |
| W2 puts | 47% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 3 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 13 | 46% |
| pool_swept = bearish order block opening | 7 | 57% |
| pool_swept = bullish FVG CE | 13 | 15% |
| pool_swept = bullish order block opening | 8 | 12% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = rejection block | 17 | 24% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 24 | 4% |
| with_4h_bias = True | 49 | 41% |
| confirmed_next_candle = False | 29 | 17% |
| confirmed_next_candle = True | 44 | 36% |
| failed_2 = False | 59 | 27% |
| failed_2 = True | 14 | 36% |
| smt = False | 73 | 29% |
| h1 = green | 40 | 15% |
| h1 = red | 33 | 45% |
| h4 = green | 38 | 18% |
| h4 = red | 35 | 40% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 41 (5.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 41 | 6 / 10 / 22 |
| window = W1 | 25 | 5 / 12 / 22 |
| window = W2 | 16 | 7 / 8 / 16 |
| direction = calls | 23 | 6 / 8 / 14 |
| direction = puts | 18 | 6 / 20 / 29 |
| W1 calls | 14 | 4 / 9 / 16 |
| W1 puts | 11 | 9 / 25 / 30 |
| W2 calls | 9 | 8 / 8 / 12 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 44% | 29% | 24% | 15% |
| W1 calls | 36% | 14% | 7% | 0% |
| W1 puts | 64% | 55% | 55% | 27% |
| W2 calls | 33% | 11% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 3 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 7 | 14% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 9 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 13 | 0% |
| with_4h_bias = True | 28 | 43% |
| confirmed_next_candle = False | 22 | 27% |
| confirmed_next_candle = True | 19 | 32% |
| failed_2 = False | 28 | 32% |
| failed_2 = True | 13 | 23% |
| smt = False | 40 | 30% |
| smt = True | 1 | 0% |
| h1 = green | 21 | 14% |
| h1 = red | 20 | 45% |
| h4 = green | 22 | 18% |
| h4 = red | 19 | 42% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
