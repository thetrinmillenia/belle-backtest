# Edge tests, Dec 28 2026 (no trading rule changed)

Data: Penny's paper entries Oct 20 to Dec 28 (43 days, 555 entries with 1m option bars), SPY 5m Jul 2024 to Dec 28 2026.
Score for every entry: +100% touched before -50%, else the price at the forced exit. No spread or fees. This is a yardstick, not Max's real exits.
Ranges in brackets are 95% ranges resampled by day. Data pull script: branch edge-tests, bots/exit_rules_bt.py.

## 1. Entry delay
| Entry | Avg per alert | Reached +100% | Filled |
|---|---|---|---|
| At the alert | +4.5% | 36% | 100% |
| 1 min later | +6.7% | 38% | 100% |
| 3 min later | +4.5% | 36% | 100% |
| 5 min later | +4.6% | 36% | 100% |
| 10 min later | +0.2% | 33% | 100% |
| Limit 10% cheaper, 15 min | -0.3% | 33% | 87% |
| Limit 20% cheaper, 15 min | +1.2% | 34% | 75% |
| Limit 30% cheaper, 15 min | -3.1% | 30% | 61% |

A 20% cheaper limit missed 55% of the winners. After 15:00 ET it did better: +5.9% vs -9.0% (94 entries, one slice of many).

## 2. Gamma (first SPY reading of the day in gex_log.csv, 12 trading days only)
| Net GEX | Trade vs the open | Entries | Avg | +100% |
|---|---|---|---|---|
| Negative (7 days) | With the move | 76 | +19% | 46% |
| Negative | Against | 26 | -10% | 27% |
| Positive (5 days) | With the move | 48 | -6% | 29% |
| Positive | Against | 23 | +2% | 35% |

Avg SPX-equivalent day range: 133 pts negative, 64 pts positive. All four ranges include zero.

## 3. Re-entries (every penny-re order since Dec 16)
14 buys, 10 separate signals, 6 buys green. Net about +$1,378; +$1,420 of it is Dec 23 (two buys of one signal). Everything else: about -$42.
Dec 28: 7425C -$100, 7420C +$85, 7425C -$35, 7425C -$90 = -$140.
Duplicate buys on one signal: Dec 18 (3), Dec 23 (2), Dec 28 14:15 (2).

## 4. Gap fills
Same-day gap of 0.1% or more: 506 days, 49% filled that day (17% by 10:00, 28% by 10:30, 39% by 12:00 ET).
By size: 0.1-0.25% 72%, 0.25-0.5% 51%, 0.5-1% 32%, over 1% 21%.
After the fill, price bounced 0.2% back toward the gap before going 0.2% through it 43% of the time (+/-6).
Older open gaps filled later: 54% bounced first (133 cases, +/-8). Open gaps were touched no more often than a mirror level the same distance away (55% vs 59%).

## 5. Belle's morning trades (before 12:00 ET) with or against the overnight gap, gap 0.1%+
| | Entries | Avg | +100% |
|---|---|---|---|
| With the gap | 149 | +33% | 55% |
| Against the gap | 132 | -9% | 27% |

39 days. Difference +18% to +65%. Same direction in both halves of the period, on gap up and gap down days, SPX and SPY.
Found while looking at other splits, and SPY itself showed no drift in the gap direction over 506 days, so it needs new days to confirm.

## 6. Last hour: the highs (or lows) held (added Dec 29)
402 days, May 2025 to Dec 28 2026, real SPXW 1m option bars. Signal = Max's own highs_held check, first time each day from 15:05 to 15:45 ET.
Contract: nearest the money costing $0.60 to $2.00. Score: sell at +100%, else the 15:58 price. No spread or fees.
| | Trades | Reached +100% | Avg |
|---|---|---|---|
| Buy the same side again (highs held, buy calls) | 133 | 29% | -36% [-50%, -21%] |
| Flip (highs held, buy puts) | 134 | 48% | 0% [-16%, +16%] |
| No signal, any day, either side | 3,196 | 41% | -13% [-16%, -10%] |

Dec 28: the check fired live at 15:30 ET. SPXW 7410P was $0.65 at that minute's open and $3.40 at 15:50. Max sold calls at 15:30 and another run bought calls again at 15:35.
