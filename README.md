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
| 🌿 | **Willow** | Watches for the afternoon stall break and enters on the pullback | 14:00 to 15:55 |

**The EOD team**

| | Bot | Her job | Entry (ET) |
|---|---|---|---|
| 🕑 | **Ella EOD** | The 2 PM trade: the first EOD entry, at the open of the 14:00 candle | 14:00 |
| 🕒 | **Eden EOD** | The power hour trade, at the open of the 15:00 candle | 15:00 |
| 🕞 | **Esme EOD** | The 15:50 algo trade: the last entry of the day, for the closing move | 15:50 |
| 🌙 | **Evie EOD** | Hunts sweeps and flags all afternoon. **Off for now** | 13:30 to 15:55 |

**Buy it and manage it**

| | Bot | What she or he does | When (ET) |
|---|---|---|---|
| 🪙 | **Penny** | Paper buyer: 1 SPX and 3 SPY contracts on each alert | on each alert |
| ⭐ | **Stella** | Penny's manager. Babysits every open trade: the fill, the chart stop, the emergency stop and the exit | until 15:59 |
| 🎯 | **Max** | Works with Stella, but only on profits: the trims, the runner and the sale at the ADR level, to get the MAX gains | until 15:59 |
| 🌱 | **Sage** | Backup seller for afternoon trades | 15:59 |
| 🦪 | **Pearl** | Live trader, 1 SPX contract, with her own tighter rules. **Off until switched on** | 10:00 to 11:30 and 13:30 to 15:55 |

**Learn from it**

| | Bot | What she does | When (ET) |
|---|---|---|---|
| 🐦‍⬛ | **Raven** | Scores the alerts Penny skipped and tracks how far every contract ran | after the close |
| 📒 | **Nora** | Record keeper: trade log, win and loss libraries, report card, bot attendance | after the close |
| 📝 | **Harper** | Writes the daily review, and a weekly review on Fridays | after the close |

**Helpers:** news calendar (red and orange USD news), GEX read (09:30), range tracker, and a futures paper tracker.

---

## 🗺️ How it fits together

```mermaid
flowchart LR
    TV["📈 TradingView<br/>Belle's alerts"] --> R["⚡ Relay<br/>(Vercel)"]
    VC["⏰ Vercel clock"] --> O["🫒 Olive + 🟠 ORB<br/>🕑 Ella, Eden, Esme<br/>🌿 Willow"]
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
| **Belle, morning** (to 12:30) | Every alert is taken. After 2 Belle trades in a row close red, she stops until 12:30 |
| **Belle, afternoon** (after 12:30) | 2 trades at most, at least 30 minutes apart. From 13:30 the 5m 14 EMA must be past the 50 in the trade's direction, with no entries at :20 to :29 or :50 to :59 |
| **Olive + ORB** | Two 15m closes outside the 09:30 to 10:00 range = trade with the break. A 15m sweep that closes back inside = trade the reversal |
| **Ella, Eden and Esme** | Each one decides. On an EMA trend day (ES 5m 14 and 50 EMA respected since 10:00 and fanned out) she goes with the trend. On any other day she matches Belle's last trade |
| **No trend and no Belle trade** | Ella and Eden: calls in discount, puts in premium. Esme goes against the last liquidity sweep |
| **Willow** | 60 minute range of 15 points or less at the day's high or low, a 5m break, then the 0.62 to 0.79 pullback. Skips if Penny already holds a trade |

### Contracts

| | SPX (1 contract) | SPY (3 contracts) |
|---|---|---|
| **Belle** | Her strike, moved further out until it costs $200 or less | Her strike, $0.60 or less each |
| **ORB** | $70 to $250 | $0.19 to $0.60 |
| **Ella, Eden, Esme** | $100 to $200 | $0.19 to $0.60 |
| **Willow** | $150 to $250 | $0.60 or less |

No new SPY from Belle after 15:30.

### Exits (Stella and Max)

| Trade | Exit |
|---|---|
| **Morning SPX, with the trend** | Out on a 5m SPY close past the chart stop, at the ADR level, or when +100% makes no new high for 10 minutes (under +200%). If not, 15:59 |
| **Morning SPY, with the trend** | Sell 1 at +50% and 1 at +100%, after a 15 minute hold. The last one rides to the chart stop or 15:59 |
| **Morning, against the trend** | Stop to breakeven at +10%, then it steps up every +10%. All out at +50%. Also out on a 5m close back through the last swing, or past the chart stop |
| **Every morning trade** | Emergency stop at -70% |
| **From 13:30 (EOD lotto)** | No stop, no trims. Held to 15:59. Small size only |
| **Re-entry** | Morning trades sold for profit or at breakeven: buy again when a 5m candle tags the 13 or 50 EMA and closes back with the trade. 2 at most, none after 15:45, none once the chart stop breaks |

Morning means entered before 13:30.

### Pearl (live, off)

1 SPX contract, $70 to $150. One morning trade a day. Only on the right side of the 5m 200 EMA. Done for the day after 1 loss. Morning trades: -40% stop, +100% sale on choppy days, a trail on trend days. Trades from 13:30 have no stop and are held to 15:59.

---

## 📊 Results

Every bot writes plain CSV files you can open in any spreadsheet:

| File | What is in it |
|---|---|
| `results/nora_trades.csv` | every Penny trade: entry, exit and profit or loss |
| `results/peaks.csv` | Raven: how far every contract ran after the entry |
| `results/or_breaks.csv` | Olive: size and volume of every opening range break |
| `results/shadow_scores.csv` | Raven: what the skipped alerts would have done |
| `results/pearl_trades.csv` | Pearl's live trades |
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
