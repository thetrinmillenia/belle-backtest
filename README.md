# 🔔 Belle Bots

A small team of trading bots for **SPX and SPY 0DTE options**. Some bots find the trade, one paper trades it, one manages every open trade, one can trade live with tighter rules, and the rest keep the records so the team learns every day.

> Educational project. Not financial advice. Options can lose 100% of what you pay. Paper results are not live results.

---

## 👯 Meet the team

**Find the trade**

| | Bot | What she does | When (ET) |
|---|---|---|---|
| 🔔 | **Belle** | Reads the chart and sends the calls or puts alert. Also writes the morning, open and afternoon reads | alerts 10:00 to 15:57 |
| 🫒 | **Olive** | Watches the 30 minute opening range (ORH and ORL), logs every break, and hands the setup to ORB | 09:30 to 12:30 |
| 🟠 | **ORB** | Works with Olive. Takes the trade when the range breaks and holds, or sweeps and closes back inside. One trade a day | 10:00 to 12:30 |
| 🌿 | **Willow** | Watches for the afternoon stall break and enters on the pullback | 14:30 to 15:55 |

**The EOD team**

| | Bot | Her job | Entry (ET) |
|---|---|---|---|
| 🕝 | **Ella EOD** | The first EOD trade, at the open of the 14:30 candle | 14:30 |
| 🕒 | **Eden EOD** | The power hour trade, at the open of the 15:00 candle | 15:00 |
| 🕞 | **Esme EOD** | The 15:50 algo trade: the last entry of the day, for the closing move | 15:50 |

🏁 **The EOD race:** Ella, Eden and Esme compete every day for the most gains by the close. Same size and same price caps for all three, so the best read wins. [See who is winning](results/eod_race.md)

**Off for now:** Evie EOD (afternoon sweeps and flags).

**Buy it and manage it**

| | Bot | What she or he does | When (ET) |
|---|---|---|---|
| 🪙 | **Penny** | Paper buyer: 1 SPX and 3 SPY contracts on each alert | on each alert |
| ⭐ | **Stella** | Penny's manager. Babysits every open trade: the fill, the chart stop, the emergency stop and the exit | until 15:59 |
| 🎯 | **Max** | Works with Stella, but only on profits: sells at the key levels (higher timeframe, gamma and ADR) and lets the runners ride | until 15:59 |
| 🌱 | **Sage** | Backup seller for afternoon trades | 15:59 |
| 🦪 | **Pearl** | Live trader, 1 SPX contract, with her own tighter rules. **Off until switched on** | 10:00 to 11:30 and 13:30 to 15:55 |

**Learn from it**

| | Bot | What she does | When (ET) |
|---|---|---|---|
| 🐦‍⬛ | **Raven** | Scores the alerts Penny skipped and tracks how far every contract ran | after the close |
| 📒 | **Nora** | Record keeper: trade log, win and loss libraries, report card, bot attendance | after the close |
| 📝 | **Harper** | Writes the daily review, and a weekly review on Fridays | after the close |

**Helpers:** news calendar (red and orange USD news), GEX read (posts once, at 10:00, with levels from today's price), range tracker, and a futures paper tracker.

---

## 🗺️ How it fits together

```mermaid
flowchart LR
    TV["📈 TradingView<br/>Belle's alerts"] --> R["⚡ Relay<br/>(Vercel)"]
    VC["⏰ Vercel clock"] --> O["🫒 Olive + 🟠 ORB<br/>🕝 Ella, 🕒 Eden, 🕞 Esme<br/>🌿 Willow"]
    R --> D["💬 Discord"]
    R --> P["🪙 Penny<br/>paper buy"]
    R --> PL["🦪 Pearl<br/>live buy (when on)"]
    R --> SH["🐦‍⬛ Raven<br/>skipped alerts"]
    O --> P
    P --> M["⭐ Stella + 🎯 Max<br/>manage the trade"]
    M --> D
    M --> A["🏦 Alpaca<br/>paper orders"]
    SG["🌱 Sage<br/>15:59 backup"] --> A
    A --> N["📒 Nora + 📝 Harper<br/>after the close"]
```

---

## 📐 The rules in one place

Updated Dec 15, 2026. Times are ET (CT is one hour earlier).

### Entries

| Who | Rule |
|---|---|
| **Belle, morning** (to 12:30) | Every alert is taken. Nothing blocks a morning trade |
| **Belle, afternoon** (after 12:30) | No trade limit, at least 15 minutes apart. From 13:30 the 5m 14 EMA must be past the 50 in the trade's direction, with no entries at :20 to :29 or :50 to :59 |
| **Olive + ORB** | Two 15m closes outside the 09:30 to 10:00 range = trade with the break. A 15m sweep that closes back inside = trade the reversal |
| **Ella and Eden** | On an EMA trend day (ES 5m 14 and 50 EMA respected since 10:00 and fanned out) they go with the trend. On any other day they match Belle's last trade. With neither: calls in discount, puts in premium |
| **Esme** | Matches Belle's last trade. With no Belle trade she goes against the last liquidity sweep |
| **Willow** | 60 minute range of 15 points or less at the day's high or low, a 5m break, then the 0.62 to 0.79 pullback. Skips if Penny already holds a trade |

### Contracts

| | SPX (1 contract) | SPY (3 contracts) |
|---|---|---|
| **Belle** | Her strike, moved further out until it costs $200 or less | Her strike, $0.60 or less each |
| **ORB** | $70 to $250 | $0.19 to $0.60 |
| **Ella, Eden and Esme** | $100 to $200 | $0.19 to $0.60 |
| **Willow** | $150 to $250 | $0.60 or less |

Every trade buys both SPX and SPY. From 14:30 every bot trades SPX only.

### Exits (Stella and Max)

| Trade | Exit |
|---|---|
| **Morning SPX, with the trend** | No loss stop: the risk is the price of the contract. At the ADR level Max keeps holding with a tight 50% pullback: sold when the gain is 50% under its best (once up +50%). Before that level: the 100% pullback (below). If not, 15:59 |
| **Morning SPY, with the trend** | Sell 1 at +50% and 1 at +100%, after a 15 minute hold. The last one rides to the chart stop or 15:59 |
| **Morning, against the trend** | All out at +50%. If it does not get there: once it is up +25% the stop sits at +20%. No breakeven stop at +10%. SPY is also out on a 5m close past the chart stop or back through the last swing. SPX has no loss stop |
| **SPX 100% pullback** (all day) | Once up +150%: Max sells when the gain falls 100% from its best. Up 150% sells at +50%, up 300% at +200%. Once up +500% it gets more room to reach +1,000%: sold when the gain falls 300% from its best (up 500% sells at +200%, up 800% at +500%). Not the 13:30 entries, they sell at +100% |
| **Last hour turn** (SPX bought 14:00 to 15:44, never the last entry of the day) | Calls: if the high of the day was tapped 2+ times and not broken, and a 5m candle closes about 5 SPX points under it, Max sells. Puts: the same at the lows. From 15:05, after a 5 minute hold |
| **Last 10 minutes** (from 15:50) | Same 100% pullback, SPX and SPY, once up +100% |
| **Esme, the last trade of the day** | The lotto: no stop and no early sale. Only +1,000% or more, or 15:59. Be OK losing all of it |
| **1,000%+** | Same 100% pullback, SPX and SPY. Also sold the moment it slips back under +1,000%, or at +3,000% |
| **Every morning trade** | Held at least 5 minutes: nothing sells before that except the -70% emergency stop (SPY only) |
| **EOD SPY** (from 13:30) | No stop. Sell 1 at +50% and 1 at +100%. The runner sells at the next gamma wall or the flip, or on a 5m reversal candle against the trade (engulfing, star or pin bar). If not, 15:59 |
| **EOD SPX, entered 13:30 to 13:59** | No stop. Out at +100%. If it never gets there, 15:59 |
| **EOD SPX, entered from 14:00** | The lotto: no stop, rides to 15:59. Out on the 100% pullback (below). Small size only |
| **Re-entry** | All day. Trades sold for profit or at breakeven: buy again when a 5m candle tags the 13 or 50 EMA and closes back with the trade. 2 at most, none after 15:45 (SPY none from 14:30), none once the chart stop breaks |

Morning means entered before 13:30.

### Pearl (live, off)

1 SPX contract, $70 to $150. One morning trade a day. Only on the right side of the 5m 200 EMA. Done for the day after 1 loss. Morning trades: -40% stop, +100% sale on choppy days, a trail on trend days. Trades from 13:30 have no stop: the 13:30 ones sell at +100%, later ones hold to 15:59.

---

## 🔑 The keys every bot knows

1. **SPX is the EOD play**, or the play on a trending day that holds. From 14:30 it is SPX only, no SPY.
2. **The 15:50 trade goes the same way as the 13:30 alert.** Harper scores this every day.
3. **In the morning, trust Target 1.**
4. **Direction first.** An EOD lotto only pays when the bias is right.
5. **At 1,000%+, take profit.** Let it climb, then sell when the gain falls 100% from its best, slips under +1,000%, or reaches +3,000%. The goal is 500% or more on average from the big runners.
6. **Reversal candles end a winner:** engulfing, morning and evening star, and pin bars, with the Strat as confirmation.

---

## 📋 Every bot's SOP

The 10 things each bot always remembers. Press a name to open it. Times are ET.

<details>
<summary><b>🔔 Belle</b>: Reads the chart and calls the trade.</summary>

1. Read the higher timeframes first (4H and 1H), then enter on the 5m
2. Send calls or puts with a strike, a stop and targets
3. Put the stop on the chart, past the high or low that should hold
4. Use the shared targets: PDH, PDL, PDC, PD 50% and the weekly open, plus the next gamma levels
5. Morning: alerts go out until 12:30
6. Morning trades are never blocked, not after losses and not for price
7. Afternoon: no trade limit, 15 minutes apart
8. From 13:30, only trade with the 5m 14 EMA past the 50
9. From 13:30, no entries at :20 to :29 or :50 to :59
10. Post the morning, open and afternoon reads so the bias is known early

</details>

<details>
<summary><b>🫒 Olive</b>: Watches the opening range for ORB.</summary>

1. Mark the high and low of 09:30 to 10:00 (ORH and ORL)
2. Do nothing until the 10:00 range is complete
3. Read 15 minute candles, not the 1 minute
4. Two 15m closes outside the range = a real break
5. A poke out and a 15m close back inside = a sweep
6. Stuck inside the range = no setup
7. Log every break with its candle size and volume
8. Compare each break to the hour before it
9. Hand the setup to ORB right away
10. Done for the day at 12:30

</details>

<details>
<summary><b>🟠 ORB</b>: Takes the opening range trade Olive finds.</summary>

1. One trade a day, never two
2. Range break that holds: trade with the break
3. Sweep that closes back inside: trade the reversal
4. Break stop: just back inside the range
5. Sweep stop: just past the sweep wick
6. SPX contract: $70 to $250
7. SPY contracts: 3, at $0.19 to $0.60 each
8. Targets come from the size of the range
9. Never stand down after losses
10. No setup by 12:30 = no trade

</details>

<details>
<summary><b>🌿 Willow</b>: Trades the afternoon stall break.</summary>

1. Look for a 60 minute range of 15 SPX points or less
2. The stall must sit at the day's high or low
3. The edge must be tapped at least twice
4. Post the stall check at 15:00
5. Wait for a 5m close through the stall, 14:30 to 15:30
6. Never chase the break: wait for the 0.62 to 0.79 pullback
7. Enter only when the pullback candle rejects
8. A 5m close back past the stall cancels the setup
9. No new trade if Penny already holds one
10. Last entry on the 15:55 close, one trade a day

</details>

<details>
<summary><b>🕝 Ella EOD</b>: The 14:30 lotto.</summary>

1. One job: the 14:30 entry
2. Enter at the open of the 14:30 candle, no more than 10 minutes late
3. Clear EMA trend day (14 and 50 respected since 10:00 and fanned out): go with the trend
4. No clear trend: match Belle's last trade
5. No trend and no Belle trade: calls in discount, puts in premium
6. Red news often hits at 14:00: let that move show itself, then enter at 14:30
7. SPX contract: $100 to $200
8. SPY contracts: 3, at $0.19 to $0.60 each
9. Small size only, and never a bigger size to win the race
10. One trade a day: race Eden and Esme for the most gains by the close

</details>

<details>
<summary><b>🕒 Eden EOD</b>: The power hour lotto.</summary>

1. One job: the 15:00 entry
2. Enter at the open of the 15:00 candle, no more than 10 minutes late
3. Clear EMA trend day (14 and 50 respected since 10:00 and fanned out): go with the trend
4. No clear trend: match Belle's last trade
5. No trend and no Belle trade: calls in discount, puts in premium
6. Direction has to be right, so check the bias before the entry
7. SPX contract: $100 to $200
8. SPX only, no SPY from 14:30
9. Small size only, and never a bigger size to win the race
10. One trade a day: race Ella and Esme for the most gains by the close

</details>

<details>
<summary><b>🕞 Esme EOD</b>: The 15:50 algo lotto.</summary>

1. One job: the 15:50 entry
2. Enter as the 15:45 candle closes
3. Match Belle's last trade of the day
4. No Belle trade: go against the last liquidity sweep
5. No sweep either: calls in discount, puts in premium
6. Do not use the EMA trend here, it tested weaker at 15:50
7. SPX is the main contract: $100 to $200
8. No SPY this late
9. No stop, out at 15:59
10. One trade a day, small size: race Ella and Eden for the most gains by the close. No stop, sold only at +1,000% or more, or at 15:59

</details>

<details>
<summary><b>🪙 Penny</b>: Buys the alert on the paper account.</summary>

1. Paper money only, never live
2. Buy 1 SPX and 3 SPY on each alert
3. Start at Belle's strike
4. Too expensive? Go further out until it fits
5. Belle's SPX trades: $200 or less. SPY: $0.60 or less each
6. Limit orders only, never chase the price
7. Cancel if it is not filled in 10 minutes
8. Cancel if Belle's stop is hit before the fill
9. From 14:30, SPX only, no SPY
10. Hand every fill to Stella and Max

</details>

<details>
<summary><b>⭐ Stella</b>: Protects the trade.</summary>

1. Watch every trade from the fill to the exit
2. Morning SPY: exit on a 5m close past the chart stop. SPX has no loss stop, the risk is the price of the contract
3. A wick past the stop is not an exit
4. Morning SPY emergency stop: -70%
5. Against the trend: sell at +50%, or at +20% if it was up +25% and falls back
6. Against the trend, SPY only: exit if a 5m closes back through the last swing. SPX does not use this
7. From 13:30: no stop, the risk is the price of the contract
8. Everything is out by 15:59
9. Half days: out 1 minute before the early close
10. Post the exit with the % and the reason

</details>

<details>
<summary><b>🎯 Max</b>: Only thinks about profit. Gets the MAX gains.</summary>

1. **The goal is +1,000% on every trade.** He starts each one with the morning read, Belle's targets and walls, the trades we missed, and the ones stopped or sold that ran after
2. Levels: PDH, PDL, PDC, PD 50%, prior week high, low and 50%, and the weekly open
3. Gamma levels: the call walls, the put walls and the flip
4. ADR: how far the day normally runs
5. EOD SPY: sell 1 at +50% and 1 at +100%
6. EOD SPY runner: sell at the next gamma wall or the flip, or on a 5m reversal candle (engulfing, star or pin bar)
7. EOD SPX: a 13:30 entry sells at +100%, a later one rides. After +150%, sell when the gain falls 100% from its best
8. Morning SPY with the trend: sell 1 at +50% and 1 at +100%, let 1 run
9. Morning SPX with the trend: sell when the gain falls 100% from its best (once up +150%). From the ADR level on: 50% from its best (once up +50%)
10. There is always another trade: re-entry all day on a 13 or 50 EMA tag, 2 at most
11. At 1,000%+, take profit: let it climb, sell when it turns. +3,000% is the top
12. Last 10 minutes: take the 100%+ gains, same 100% pullback rule
13. Last hour: when the highs hold and price turns, sell the calls (puts: when the lows hold)

</details>

<details>
<summary><b>🌱 Sage</b>: The backup seller.</summary>

1. Paper account only
2. Never touch a morning trade
3. Never sell an EOD trade early
4. No stops and no trims of her own
5. Sell anything from the afternoon still open at 15:59
6. Half days: 1 minute before the early close
7. Cancel the open orders on a contract before selling it
8. Check that the position is still there first
9. Treat a contract bought again as a new trade
10. Post the sale with the % and the reason

</details>

<details>
<summary><b>🦪 Pearl (live, off)</b>: The sniper. Real money, so her rules are tighter.</summary>

1. Stay off until she is switched on by hand
2. 1 SPX contract, one trade at a time
3. Contract price: $70 to $150 while the account is under $2,000
4. One morning trade a day, 10:00 to 11:30
5. EOD entries: 13:30 to 15:50
6. Only trade on the right side of the 5m 200 EMA
7. Ignore any signal older than 3 minutes, and never chase a fill
8. Morning: -40% stop, +100% sale on choppy days, a trail on trend days
9. 13:30 trades sell at +100%. Later ones have no stop and hold to 15:59
10. 1 loss = done for the day

</details>

<details>
<summary><b>🐦‍⬛ Raven</b>: Scores what was missed.</summary>

1. Log every alert Penny skipped, with the reason
2. Score skipped alerts after the close
3. Track every contract from the entry to 15:59
4. Record the highest price and the time it hit
5. Record the dip that came before the high
6. Record what was left on the table
7. Use real 1 minute option prices
8. Ignore bad price prints
9. Draw the daily chart of every contract
10. Never place an order

</details>

<details>
<summary><b>📒 Nora</b>: Keeps the records.</summary>

1. Pull the day's fills after the close
2. Match every buy with its sell
3. Save the profit or loss of every trade
4. Keep the win library
5. Keep the loss library
6. Tag trades by setup and window
7. Update the win rate of each pattern
8. Save the daily report card for Penny and Pearl to Notion
9. Check that the timed bots started on time
10. Never place or change a trade

</details>

<details>
<summary><b>📝 Harper</b>: Reviews the team.</summary>

1. Write one review every trading day
2. Start with the market: open, high, low, close and PDC
3. Grade each Belle alert: right = the contract reached +100%
4. Check what every contract did after it was sold
5. Name the runners that were sold too early
6. Track the trades by level and by time of day
7. Write the weekly review on Fridays
8. Look for patterns with 8 or more trades
9. Suggest one change at a time
10. Never change code, orders or alerts

</details>

---

## 📊 Results

Every bot writes plain CSV files you can open in any spreadsheet:

| File | What is in it |
|---|---|
| `results/nora_trades.csv` | every Penny trade: entry, exit and profit or loss |
| `results/peaks.csv` | Raven: how far every contract ran after the entry |
| `results/entry_stats.md` | Nora: how many of Penny's entries reached +50% and +100%, and the real win rate and net, by week and month |
| `results/or_breaks.csv` | Olive: size and volume of every opening range break |
| `results/shadow_scores.csv` | Raven: what the skipped alerts would have done |
| `results/pearl_trades.csv` | Pearl's live trades |
| `results/max_report.md` | Max: every +500% runner and how much of it was taken |
| `results/esme_1330_log.csv` | Harper: does the 15:50 trade pay when it matches the 13:30 alert? |
| `results/morning_targets.csv` | Harper: every morning Target 1, Target 2 and Symmetrical Price hit, the wick past it and the bounce |
| `results/alert_targets.csv` | Harper: Target 1 and Target 2 of every morning trade, calls and puts, when they hit, and if the trade was sold first |
| `results/new_low_log.csv` | Harper: every new low of the day that closed back above the old low (puts: new highs), SPY and SPX, with PDC / PDL, the HVL, the walls and the best move |
| `results/eod_race.md` | the EOD race: Ella vs Eden vs Esme |
| `results/bot_health.csv` | Nora's check that every bot started on time |
| `results/*_library.csv` | the win and loss libraries the team learns from |

---

## ▶️ How to run it

1. **Copy the repo** and connect the `belle-cron` folder to a free Vercel project.
2. **Add your own keys as secrets.** Keys never go in the code:
   - GitHub, under Settings, then Secrets and variables, then Actions: `ALPACA_KEY_ID`, `ALPACA_SECRET_KEY`, `DISCORD_WEBHOOK_URL`
   - Vercel: the same Alpaca keys and webhook, plus `GITHUB_TOKEN`, `RELAY_KEY` and `CRON_SECRET`
   - Pearl only: `PEARL_KEY_ID`, `PEARL_SECRET_KEY`, `PEARL_WEBHOOK_URL`, and the variable `PEARL_ON` set to `true` when you are ready
3. **Point your TradingView alerts** at the relay link.
4. **Test first.** Every trading bot has a replay: open the Actions tab, pick the bot, press **Run workflow** and type a past date. Replays print to the log only: no orders, no Discord.

A code check runs on every change, so a broken file shows a red X before the market ever sees it.

---

<sub>Made with care for SPX 0DTE traders. Built on Alpaca, TradingView, Vercel, GitHub Actions and Discord.</sub>

### 1H first, 4H confirms (Titi, Dec 18)
The 1H structure shift shows the turn first and the 4H confirms it. Treat a 1H shift as "get ready," not "enter."
ES, 2.4 years: 176 of 177 4H shifts had the 1H shift first (median 8 hours earlier). Only 61% of 1H shifts became a 4H shift.
Max's notes show it on every order (Penny, Belle, the EOD bots). Log only.

**2-1-2 reversal (Strat):** a 2, then a 1 (inside bar = indecision), then the break the other way. Read on SPY 15m and 5m. Over 129 days the 15m red reversal won 35 of 49 and the 15m green 22 of 55. Max's notes show it on every trade. Log only.
