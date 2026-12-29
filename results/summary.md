# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-28.

## 5 minute signals

Signals: 72 (8.0 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 10 / 18 |
| window = W1 | 38 | 7 / 12 / 29 |
| window = W2 | 34 | 4 / 7 / 15 |
| direction = calls | 40 | 4 / 8 / 12 |
| direction = puts | 32 | 7 / 17 / 35 |
| W1 calls | 21 | 6 / 10 / 13 |
| W1 puts | 17 | 9 / 31 / 39 |
| W2 calls | 19 | 3 / 6 / 10 |
| W2 puts | 15 | 5 / 10 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 39% | 29% | 19% | 18% |
| W1 calls | 29% | 19% | 5% | 0% |
| W1 puts | 65% | 65% | 59% | 59% |
| W2 calls | 21% | 5% | 0% | 0% |
| W2 puts | 47% | 33% | 20% | 20% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 3 | 0% |
| pool_swept = bearish FVG CE | 11 | 45% |
| pool_swept = bearish order block opening | 8 | 50% |
| pool_swept = bullish FVG CE | 13 | 15% |
| pool_swept = bullish order block opening | 9 | 11% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 18 | 28% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 25 | 8% |
| with_4h_bias = True | 47 | 40% |
| confirmed_next_candle = False | 28 | 21% |
| confirmed_next_candle = True | 44 | 34% |
| failed_2 = False | 58 | 26% |
| failed_2 = True | 14 | 43% |
| smt = False | 72 | 29% |
| h1 = green | 38 | 18% |
| h1 = red | 34 | 41% |
| h4 = green | 38 | 21% |
| h4 = red | 34 | 38% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 42 (6.0 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 42 | 6 / 10 / 20 |
| window = W1 | 24 | 5 / 11 / 21 |
| window = W2 | 18 | 8 / 9 / 14 |
| direction = calls | 25 | 6 / 9 / 13 |
| direction = puts | 17 | 6 / 16 / 29 |
| W1 calls | 14 | 4 / 10 / 16 |
| W1 puts | 10 | 8 / 21 / 31 |
| W2 calls | 11 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 40% | 26% | 21% | 14% |
| W1 calls | 36% | 14% | 7% | 0% |
| W1 puts | 60% | 50% | 50% | 30% |
| W2 calls | 27% | 9% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 5 | 40% |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 2 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 7 | 14% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 10 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 28 | 39% |
| confirmed_next_candle = False | 23 | 26% |
| confirmed_next_candle = True | 19 | 26% |
| failed_2 = False | 29 | 28% |
| failed_2 = True | 13 | 23% |
| smt = False | 41 | 27% |
| smt = True | 1 | 0% |
| h1 = green | 23 | 13% |
| h1 = red | 19 | 42% |
| h4 = green | 24 | 17% |
| h4 = red | 18 | 39% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
