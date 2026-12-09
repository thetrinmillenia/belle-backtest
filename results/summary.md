# Belle backtest results

Data: Yahoo Finance, last 60d. Run 2026-12-09.

## 5 minute signals

Signals: 71 (7.7 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 71 | 5 / 8 / 16 |
| window = W1 | 39 | 6 / 9 / 18 |
| window = W2 | 32 | 4 / 7 / 11 |
| direction = calls | 42 | 4 / 7 / 11 |
| direction = puts | 29 | 6 / 10 / 32 |
| W1 calls | 23 | 6 / 9 / 14 |
| W1 puts | 16 | 6 / 18 / 35 |
| W2 calls | 19 | 3 / 5 / 8 |
| W2 puts | 13 | 5 / 10 / 18 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 32% | 21% | 15% | 13% |
| W1 calls | 26% | 13% | 4% | 0% |
| W1 puts | 56% | 50% | 50% | 44% |
| W2 calls | 16% | 0% | 0% | 0% |
| W2 puts | 38% | 31% | 15% | 15% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle low | 6 | 0% |
| pool_swept = 9:30 open | 3 | 0% |
| pool_swept = bearish FVG CE | 13 | 38% |
| pool_swept = bearish order block opening | 5 | 20% |
| pool_swept = bullish FVG CE | 14 | 7% |
| pool_swept = bullish order block opening | 10 | 10% |
| pool_swept = equal lows | 2 | 0% |
| pool_swept = rejection block | 16 | 31% |
| pool_swept = swing high | 2 | 100% |
| with_4h_bias = False | 28 | 11% |
| with_4h_bias = True | 43 | 28% |
| confirmed_next_candle = False | 32 | 16% |
| confirmed_next_candle = True | 39 | 26% |
| failed_2 = False | 58 | 21% |
| failed_2 = True | 13 | 23% |
| smt = False | 71 | 21% |
| h1 = green | 43 | 12% |
| h1 = red | 28 | 36% |
| h4 = green | 40 | 12% |
| h4 = red | 31 | 32% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: W2 entry 15:35 at 9:30 open, moved 10.17 pts | WRONG WAY: calls 14:25
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED

## 15 minute signals

Signals: 40 (5.7 per week). Entry = the sweep candle's close.

**How far SPX moved after the signal (best point before 15:59), in SPX points: 25th / median / 75th percentile**

| Group | Signals | Move |
| --- | --- | --- |
| All | 40 | 5 / 8 / 15 |
| window = W1 | 26 | 5 / 9 / 15 |
| window = W2 | 14 | 7 / 8 / 14 |
| direction = calls | 24 | 6 / 8 / 14 |
| direction = puts | 16 | 5 / 7 / 25 |
| W1 calls | 16 | 5 / 9 / 14 |
| W1 puts | 10 | 6 / 9 / 22 |
| W2 calls | 8 | 8 / 8 / 12 |
| W2 puts | 6 | 5 / 6 / 21 |

**Strike went in the money by 15:59, by distance out of the money**

| Group | 10 pts | 15 pts | 20 pts | 25 pts |
| --- | --- | --- | --- | --- |
| All | 35% | 18% | 12% | 5% |
| W1 calls | 31% | 6% | 0% | 0% |
| W1 puts | 40% | 30% | 30% | 0% |
| W2 calls | 38% | 12% | 0% | 0% |
| W2 puts | 33% | 33% | 33% | 33% |

**Score notes (never block a trade): share reaching ITM at 15 pts**

| Note | Signals | ITM at 15 pts |
| --- | --- | --- |
| pool_swept = 13:30 candle high | 6 | 17% |
| pool_swept = 13:30 candle low | 8 | 0% |
| pool_swept = 9:30 open | 1 | 0% |
| pool_swept = bearish FVG CE | 4 | 75% |
| pool_swept = bearish order block opening | 2 | 50% |
| pool_swept = bullish FVG CE | 5 | 0% |
| pool_swept = bullish order block opening | 2 | 100% |
| pool_swept = midnight open | 1 | 0% |
| pool_swept = rejection block | 7 | 0% |
| pool_swept = swing high | 2 | 0% |
| pool_swept = swing low | 2 | 0% |
| with_4h_bias = False | 14 | 0% |
| with_4h_bias = True | 26 | 27% |
| confirmed_next_candle = False | 18 | 17% |
| confirmed_next_candle = True | 22 | 18% |
| failed_2 = False | 28 | 18% |
| failed_2 = True | 12 | 17% |
| smt = False | 37 | 19% |
| smt = True | 3 | 0% |
| h1 = green | 25 | 8% |
| h1 = red | 15 | 33% |
| h4 = green | 24 | 8% |
| h4 = red | 16 | 31% |

**Answer key check**

- 2026-09-30 SPX 7670p: NOT FLAGGED
- 2026-10-01 SPX 7675p: NOT FLAGGED | WRONG WAY: calls 14:30
- 2026-09-26 SPX puts: NOT FLAGGED
- 2026-09-18 SPX calls: NOT FLAGGED
- 2026-09-29 SPX calls: NOT FLAGGED
