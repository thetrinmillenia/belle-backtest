# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2027-01-01.

## 5 minute signals

Signals: 73 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 73 | 5 / 10 / 18 |
| window = W1 | 39 | 7 / 12 / 29 |
| window = W2 | 34 | 4 / 7 / 15 |
| direction = calls | 41 | 5 / 8 / 12 |
| direction = puts | 32 | 6 / 17 / 35 |
| W1 calls | 21 | 6 / 10 / 16 |
| W1 puts | 18 | 8 / 30 / 38 |
| W2 calls | 20 | 3 / 6 / 9 |
| W2 puts | 14 | 6 / 12 / 19 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 40% | 30% | 21% | 18% |
| W1 calls | 33% | 24% | 10% | 0% |
| W1 puts | 61% | 61% | 56% | 56% |
| W2 calls | 20% | 5% | 0% | 0% |
| W2 puts | 50% | 36% | 21% | 21% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 1 | 100% |
| pool_swept = 13:30 candle low | 3 | 33% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 11 | 45% |
| pool_swept = bearish order block opening | 8 | 50% |
| pool_swept = bullish FVG CE | 14 | 14% |
| pool_swept = bullish order block opening | 9 | 22% |
| pool_swept = equal highs | 1 | 0% |
| pool_swept = equal lows | 4 | 25% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 16 | 25% |
| pool_swept = swing high | 2 | 100% |
| pool_swept = swing low | 1 | 0% |
| with_4h_bias = False | 27 | 11% |
| with_4h_bias = True | 46 | 41% |
| confirmed_next_candle = False | 31 | 23% |
| confirmed_next_candle = True | 42 | 36% |
| failed_2 = False | 60 | 28% |
| failed_2 = True | 13 | 38% |
| smt = False | 73 | 30% |
| h1 = green | 40 | 20% |
| h1 = red | 33 | 42% |
| h4 = green | 39 | 23% |
| h4 = red | 34 | 38% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 40 (6.1 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 40 | 6 / 10 / 21 |
| window = W1 | 23 | 6 / 12 / 21 |
| window = W2 | 17 | 6 / 8 / 14 |
| direction = calls | 22 | 7 / 9 / 14 |
| direction = puts | 18 | 5 / 14 / 29 |
| W1 calls | 12 | 6 / 11 / 17 |
| W1 puts | 11 | 5 / 16 / 30 |
| W2 calls | 10 | 8 / 8 / 11 |
| W2 puts | 7 | 5 / 12 / 28 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 42% | 28% | 22% | 15% |
| W1 calls | 42% | 17% | 8% | 0% |
| W1 puts | 55% | 45% | 45% | 27% |
| W2 calls | 30% | 10% | 0% | 0% |
| W2 puts | 43% | 43% | 43% | 43% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 33% |
| pool_swept = 13:30 candle low | 4 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 2 | 100% |
| pool_swept = bearish order block opening | 4 | 75% |
| pool_swept = bullish FVG CE | 7 | 14% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 2 | 50% |
| pool_swept = rejection block | 9 | 0% |
| pool_swept = swing high | 1 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 26 | 42% |
| confirmed_next_candle = False | 23 | 26% |
| confirmed_next_candle = True | 17 | 29% |
| failed_2 = False | 27 | 30% |
| failed_2 = True | 13 | 23% |
| smt = False | 39 | 28% |
| smt = True | 1 | 0% |
| h1 = green | 20 | 15% |
| h1 = red | 20 | 40% |
| h4 = green | 21 | 19% |
| h4 = red | 19 | 37% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
