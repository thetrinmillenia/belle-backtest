# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-12.

## 5 minute signals

Signals: 73 (7.9 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 73 | 5 / 8 / 18 |
| window = W1 | 40 | 6 / 9 / 27 |
| window = W2 | 33 | 4 / 7 / 10 |
| direction = calls | 43 | 4 / 7 / 11 |
| direction = puts | 30 | 5 / 12 / 33 |
| W1 calls | 24 | 6 / 9 / 13 |
| W1 puts | 16 | 6 / 32 / 36 |
| W2 calls | 19 | 3 / 6 / 9 |
| W2 puts | 14 | 5 / 8 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 33% | 25% | 19% | 16% |
| W1 calls | 25% | 17% | 8% | 4% |
| W1 puts | 62% | 62% | 62% | 56% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 36% | 29% | 14% | 14% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle low | 5 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 15 | 33% |
| pool_swept = bearish order block opening | 6 | 33% |
| pool_swept = bullish FVG CE | 14 | 7% |
| pool_swept = bullish order block opening | 12 | 17% |
| pool_swept = equal lows | 3 | 0% |
| pool_swept = rejection block | 15 | 40% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 26 | 12% |
| with_4h_bias = True | 47 | 32% |
| confirmed_next_candle = False | 30 | 20% |
| confirmed_next_candle = True | 43 | 28% |
| failed_2 = False | 57 | 23% |
| failed_2 = True | 16 | 31% |
| smt = False | 73 | 25% |
| h1 = green | 42 | 12% |
| h1 = red | 31 | 42% |
| h4 = green | 38 | 13% |
| h4 = red | 35 | 37% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 42 (5.7 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 42 | 6 / 8 / 17 |
| window = W1 | 25 | 5 / 9 / 17 |
| window = W2 | 17 | 7 / 8 / 12 |
| direction = calls | 25 | 6 / 8 / 14 |
| direction = puts | 17 | 5 / 7 / 26 |
| W1 calls | 15 | 5 / 8 / 15 |
| W1 puts | 10 | 7 / 13 / 25 |
| W2 calls | 10 | 8 / 9 / 12 |
| W2 puts | 7 | 3 / 6 / 17 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 33% | 21% | 17% | 7% |
| W1 calls | 27% | 13% | 7% | 0% |
| W1 puts | 50% | 40% | 40% | 10% |
| W2 calls | 30% | 10% | 0% | 0% |
| W2 puts | 29% | 29% | 29% | 29% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 7 | 29% |
| pool_swept = 13:30 candle low | 7 | 0% |
| pool_swept = 9:30 open | 2 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 8 | 12% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 28 | 32% |
| confirmed_next_candle = False | 17 | 18% |
| confirmed_next_candle = True | 25 | 24% |
| failed_2 = False | 30 | 23% |
| failed_2 = True | 12 | 17% |
| smt = False | 39 | 23% |
| smt = True | 3 | 0% |
| h1 = green | 25 | 8% |
| h1 = red | 17 | 41% |
| h4 = green | 24 | 8% |
| h4 = red | 18 | 39% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
