# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-29.

## 5 minute signals

Signals: 72 (7.8 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 72 | 5 / 9 / 18 |
| window = W1 | 39 | 6 / 10 / 28 |
| window = W2 | 33 | 4 / 8 / 15 |
| direction = calls | 40 | 4 / 7 / 12 |
| direction = puts | 32 | 6 / 17 / 35 |
| W1 calls | 21 | 6 / 9 / 12 |
| W1 puts | 18 | 8 / 30 / 38 |
| W2 calls | 19 | 3 / 6 / 9 |
| W2 puts | 14 | 6 / 12 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 38% | 28% | 19% | 18% |
| W1 calls | 24% | 14% | 5% | 0% |
| W1 puts | 61% | 61% | 56% | 56% |
| W2 calls | 21% | 5% | 0% | 0% |
| W2 puts | 50% | 36% | 21% | 21% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 3 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 11 | 45% |
| pool_swept = bearish order block opening | 8 | 50% |
| pool_swept = bullish FVG CE | 13 | 15% |
| pool_swept = bullish order block opening | 8 | 12% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 17 | 24% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 24 | 4% |
| with_4h_bias = True | 48 | 40% |
| confirmed_next_candle = False | 29 | 17% |
| confirmed_next_candle = True | 43 | 35% |
| failed_2 = False | 58 | 26% |
| failed_2 = True | 14 | 36% |
| smt = False | 72 | 28% |
| h1 = green | 39 | 15% |
| h1 = red | 33 | 42% |
| h4 = green | 38 | 18% |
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
| All | 42 | 5 / 10 / 20 |
| window = W1 | 25 | 4 / 10 / 21 |
| window = W2 | 17 | 6 / 8 / 14 |
| direction = calls | 24 | 5 / 8 / 13 |
| direction = puts | 18 | 5 / 14 / 29 |
| W1 calls | 14 | 4 / 10 / 16 |
| W1 puts | 11 | 5 / 16 / 30 |
| W2 calls | 10 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 40% | 26% | 21% | 14% |
| W1 calls | 36% | 14% | 7% | 0% |
| W1 puts | 55% | 45% | 45% | 27% |
| W2 calls | 30% | 10% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 33% |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 2 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 8 | 12% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 9 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 28 | 39% |
| confirmed_next_candle = False | 24 | 25% |
| confirmed_next_candle = True | 18 | 28% |
| failed_2 = False | 28 | 29% |
| failed_2 = True | 14 | 21% |
| smt = False | 41 | 27% |
| smt = True | 1 | 0% |
| h1 = green | 22 | 14% |
| h1 = red | 20 | 40% |
| h4 = green | 23 | 17% |
| h4 = red | 19 | 37% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
