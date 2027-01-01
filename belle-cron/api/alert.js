// PENNY relay: Belle alert (TradingView) -> short Discord call -> 1 SPY + 1 SPXW contract on the Alpaca PAPER account
// -> Penny trade manager on GitHub for the updates and exits.
// TradingView webhook URL: https://<this project>.vercel.app/api/alert?key=RELAY_KEY
// Vercel environment variables: RELAY_KEY, ALPACA_KEY_ID, ALPACA_SECRET_KEY, GITHUB_TOKEN, DISCORD_WEBHOOK_URL
// PAPER ONLY: the trading URL below is the Alpaca paper endpoint. Never change it.
const TRADE = 'https://paper-api.alpaca.markets';
const DATA = 'https://data.alpaca.markets';
const TZ = 'America/New_York';
const REPO = 'thetrinmillenia/belle-backtest';
const MIN_COST = 100; // Titi, Nov 20: SPX $100 to $250 all day (was $70). Her Nov 20 winners cost $110 to $240
const SPY_MAX = 60; // Titi, Oct 19: SPY not much higher than $0.60 per contract
const SPY_MIN = 30; // Dec 29 (Titi): every SPY contract $0.30 to $0.60, about $150 to $200 for three (was $0.19) // Titi, Nov 11: SPY no cheaper than $0.19 (the $0.11 761C was too far out to make money)
const TARGET_COST = 100; // Titi, Oct 16: loves premiums around $100
const MAX_COST = 280;   // Dec 31 (Titi): "rise the cost to around 250 to 280 as a max for Penny", before 13:30 ET only. After lunch stays $200 (EOD_MAX) // Dec 11 (Titi): SPX too expensive, cap $200 (was $250)
// // Titi, Oct 17: anything over $250 is too much
const EOD_MAX = 200, EOD_MIN = 70;   // Dec 29 (Titi): EOD SPX allowed down to $70 (was $100)   // Dec 11 (Titi): EOD SPX cap $200 (was $250)
//   // Dec 9 (Titi): EOD SPX back to $250 (was $170 for part of Dec 9). Morning $250 too. // Titi, Nov 20: EOD cap $250 (was $170). Nov 20 the $170 cap skipped every SPX put from 13:30 ET; her own $240 put went +1,048%
const W4_MAX = 99, GAP_MIN = 15;   // Dec 16 (Titi): no trade count limit (was 3)
// // Titi, Nov 25: 3 trades per window, 15 minutes apart (2 was too few for the EOD window)
// Strike rule (Titi, Nov 2; test of 91 alerts Oct 19 to Nov 2): distance out of the money by time of day.
// Before 12:00 ET 35 out, 12:00 to 13:30 ET 10 out, 13:30 to 15:00 ET 35 out (the 7560P), after 15:00 ET 15 out. SPY = SPX / 10.
function ruleStrike(root, cp, price, mins) {
  const off = mins < 720 ? 35 : mins < 810 ? 10 : mins < 900 ? 35 : 15;
  const dir = cp === 'C' ? 1 : -1;
  if (root === 'SPY') return Math.round(price + dir * Math.round(off / 10));
  return Math.round((price + dir * off) / 5) * 5;
}
const MAX_SPX_STRIKES = 3;   // Dec 30 (Titi)
const SPY_QTY = 3;   // SPY: 3 contracts so Penny can scale out, all 3 together within the same $ limit

function et(d = new Date()) {
  const f = new Intl.DateTimeFormat('en-US', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false, weekday: 'short' });
  const p = Object.fromEntries(f.formatToParts(d).map(x => [x.type, x.value]));
  return { y: p.year, m: p.month, d: p.day, h: Number(p.hour) % 24, min: Number(p.minute), wd: p.weekday };
}
const H = () => ({ 'APCA-API-KEY-ID': process.env.ALPACA_KEY_ID.trim(), 'APCA-API-SECRET-KEY': process.env.ALPACA_SECRET_KEY.trim(), 'Content-Type': 'application/json' });
// Jan 1 (Titi): the repo is going private, so results files are read with the GitHub token. Throws when a file can't be read.
async function repoFile(path) {
  const r = await fetch(`https://api.github.com/repos/${REPO}/contents/${path}?ref=main`, { cache: 'no-store', headers: {
    Accept: 'application/vnd.github.raw+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'penny',
    ...(process.env.GITHUB_TOKEN ? { Authorization: `Bearer ${process.env.GITHUB_TOKEN.trim()}` } : {}) } });
  if (!r.ok) { console.error('repo file not read', path, r.status); throw new Error(`repo file ${r.status}`); }
  return r.text();
}
async function discord(text) {
  if (!process.env.DISCORD_WEBHOOK_URL) return 'no DISCORD_WEBHOOK_URL';
  try { const r = await fetch(process.env.DISCORD_WEBHOOK_URL.trim(), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ content: text.slice(0, 1900) }) }); return r.status; } catch (e) { return 'discord error ' + String(e).slice(0, 80); }
}
async function discordTo(root, text) {   // Dec 14 (Titi): SPX posts to #spx-trades, SPY to #spy-trades; main channel until the webhook exists
  const u = (process.env[`${root}_WEBHOOK_URL`] || process.env.DISCORD_WEBHOOK_URL || '').trim();
  if (!u) return 'no webhook';
  try { const r = await fetch(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ content: text.slice(0, 1900) }) }); return r.status; } catch (e) { return 'discord error ' + e; }
}
const n2 = x => (x == null || isNaN(x) ? 'n/a' : Number(x).toFixed(2));
function occ(root, ymd, cp, strike) { return `${root}${ymd}${cp}${String(Math.round(strike * 1000)).padStart(8, '0')}`; }
function tick(p, root) { if (root === 'SPY') return Math.ceil(p * 100 - 1e-9) / 100; return p >= 3 ? Math.ceil(p * 10 - 1e-9) / 10 : Math.ceil(p * 20 - 1e-9) / 20; }

// read the alert: the new Belle alert sends fields; older alerts send one long text line
function readAlert(body) {
  if (body && body.side) return body;
  const t = (body && body.content) || '';
  const m = t.match(/^(CALLS|PUTS)\s+SPXW\s+(\d{4,5})([CP])\s*\|\s*SPY\s+(\d+)/);
  if (!m) return null;
  const num = re => { const x = t.match(re); return x ? Number(x[1]) : null; };
  const spx = num(/SPX ([\d.]+) at/), spxStop = num(/Stop SPX ([\d.]+)/), spxT1 = num(/Target 1: SPX ([\d.]+)/);
  const ratio = spx && Number(m[4]) ? spx / Number(m[4]) : 10.03;
  return { side: m[1], time: (t.match(/at (\d\d:\d\d) ET/) || [])[1], spx, spy: spx ? spx / ratio : null, spxStop, spyStop: spxStop ? spxStop / ratio : null, spxT1, spyT1: spxT1 ? spxT1 / ratio : null, spxStrike: Number(m[2]), spyStrike: Number(m[4]), why: (t.split('|')[4] || '').trim() };
}

// one strike source (Titi, Oct 17): start at the strike the chart shows. If it costs more than the max,
// walk further out of the money one strike at a time until it fits. Never skip just because the chart strike is pricey.
async function pick(root, cp, price, ymd, chartK, maxCost, minCost = 0, nearCap = 0, held = null, nearMin = minCost) {
  const step = root === 'SPY' ? 1 : 5;
  const dir = cp === 'C' ? 1 : -1; // moving OTM
  const start = chartK ? Math.round(chartK / step) * step : Math.round(price / step) * step;
  const strikes = []; for (let i = 0; i <= 60; i++) strikes.push(start + dir * i * step);   // Nov 25 (Titi): up to 60 strikes out (was 10) so a contract in budget is found. Nov 25 the cheapest put under $300 was 150 points out
  const syms = strikes.map(s => occ(root, ymd, cp, s));
  // Dec 9: a failed or empty quote reply made Penny skip the 13:30 and 13:45 ET alerts ("no contract under the price cap").
  // Ask again up to 2 more times before giving up.
  let q = {};
  for (let tryN = 0; tryN < 3; tryN++) {
    try { const r = await fetch(`${DATA}/v1beta1/options/quotes/latest?symbols=${syms.join(',')}&feed=indicative`, { headers: H() }); q = await r.json(); } catch (e) { q = {}; }
    if (q.quotes && Object.keys(q.quotes).length) break;
    await new Promise(z => setTimeout(z, 700));
  }
  let first = null, near = null;
  // Nov 5 (Titi): "if it's too much it's too much, don't let that make it skip a trade". The quote closest to the
  // price band is kept and bought when nothing fits inside the band.
  const keep = (sym, strike, ask, cost, moved) => { if (root === 'SPY' && cost < minCost) return; const d = cost > maxCost ? cost - maxCost : (cost < minCost ? minCost - cost : 0); if (!near || d < near.d) near = { sym, strike, ask, cost, moved, d }; };
  for (let i = 0; i < syms.length; i++) {
    const x = q.quotes && q.quotes[syms[i]];
    if (!x || !x.ap) continue;
    if (held && held.has(syms[i])) continue;   // Nov 20: a contract Penny already holds is a wash trade at Alpaca (13:30 ET SPY 690P), so skip it
    const cost = x.ap * 100;
    if (i === 0) first = { strike: strikes[0], cost };
    keep(syms[i], strikes[i], x.ap, cost, i);
    if (cost > maxCost) continue;
    if (cost < minCost) break; // further out only gets cheaper: try closer to the money instead (Nov 5 below)
    return { sym: syms[i], strike: strikes[i], ask: x.ap, cost, moved: i, chart: first };
  }
  // Nov 5 (Titi): SPX must never be skipped. When the rule strike is under the floor (fast moves, Nov 5 10:40 ET puts),
  // walk one strike closer to the money at a time, up to 10, until the price is between the floor and the cap.
  let inBand = null;
  const inK = []; for (let i = 1; i <= 10; i++) inK.push(start - dir * i * step);
  const inSyms = inK.map(s => occ(root, ymd, cp, s));
  const q2 = await (await fetch(`${DATA}/v1beta1/options/quotes/latest?symbols=${inSyms.join(',')}&feed=indicative`, { headers: H() })).json();
  for (let i = 0; i < inSyms.length; i++) {
    const x = q2.quotes && q2.quotes[inSyms[i]];
    if (!x || !x.ap) continue;
    if (held && held.has(inSyms[i])) continue;
    const cost = x.ap * 100;
    keep(inSyms[i], inK[i], x.ap, cost, -(i + 1));
    if (cost < minCost) continue;
    if (cost > maxCost) break;
    inBand = { sym: inSyms[i], strike: inK[i], ask: x.ap, cost, moved: -(i + 1), chart: first };
    if (root !== 'SPY') return inBand;   // Dec 29 (Titi): SPY keeps walking in to the price nearest $0.60 (about $150 to $200 for three)
  }
  if (inBand) return inBand;
  // Nov 12 (Titi): Windows 3 and 4 must never skip. Nothing inside the band -> the closest quote, capped (SPX $250, SPY $100 a contract)
  if (nearCap && near && near.cost <= nearCap && near.cost >= nearMin) return { sym: near.sym, strike: near.strike, ask: near.ask, cost: near.cost, moved: near.moved, chart: first, outside: true };
  return null;   // Nov 6 (Titi): stay in $70 to $250. The outside-the-band fallback bought a $650 SPX put, removed
}

// range day guard (Oct 29): Window 1 (10:00 to 12:30 ET) trades in a row that lost today, counted back from the last closed one.
// Buys of the same side within 5 minutes are one trade (SPX + SPY). Same rule as penny_common.w1_loss_streak.
async function w1LossStreak(t) {
  const od = await (await fetch(`${TRADE}/v2/orders?status=closed&after=${t.y}-${t.m}-${t.d}T04:00:00Z&direction=asc&limit=500`, { headers: H() })).json();
  const fills = (Array.isArray(od) ? od : []).filter(o => o.filled_at && String(o.symbol || '').length > 15).sort((a, b) => a.filled_at < b.filled_at ? -1 : 1);
  const lots = {}, groups = [];
  for (const o of fills) {
    const s = o.symbol, p = Number(o.filled_avg_price), tm = new Date(o.filled_at);
    let q = Number(o.filled_qty);
    if (o.side === 'buy') {
      let g = [...groups].reverse().find(g => g.cp === s.slice(-9, -8) && (tm - g.t) < 300000);
      if (!g) { const e = et(tm); g = { t: tm, cp: s.slice(-9, -8), m: e.h * 60 + e.min, pl: 0, open: 0 }; groups.push(g); }
      g.open += q;
      (lots[s] = lots[s] || []).push([q, p, g]);
    } else {
      while (q > 0 && lots[s] && lots[s].length) {
        const l = lots[s][0], m = Math.min(q, l[0]);
        l[2].pl += m * (p - l[1]) * 100; l[2].open -= m; l[0] -= m; q -= m;
        if (l[0] <= 0) lots[s].shift();
      }
    }
  }
  let streak = 0;
  for (const g of groups) {
    if (g.m < 600 || g.m > 750 || g.open > 0) continue;
    streak = g.pl < 0 ? streak + 1 : 0;
  }
  return streak;
}

export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  if (req.method !== 'POST') return res.status(405).json({ ok: false, error: 'POST only' });
  // the key may hold & or + so read everything after key= from the raw URL
  const want = (process.env.RELAY_KEY || '').trim();
  const raw = String(req.url || '').split('key=').slice(1).join('key=');
  let dec = raw; try { dec = decodeURIComponent(raw); } catch (e) { }
  if (!want || ![raw, dec, req.query.key].includes(want)) return res.status(401).json({ ok: false, error: 'not authorized', keyLen: want.length, gotLen: raw.length });
  try {
    let body = req.body;
    if (typeof body === 'string') { try { body = JSON.parse(body); } catch { body = { content: body }; } }
    const a = readAlert(body);
    if (!a) {
      // Dec 31 (Titi, approved): the EOD bots post the EOD READ at 14:35 ET with the locked targets, so Belle's own 15:00 read is not
      // posted again. It is still saved below for Esme and the 15:05 check. If the bots' read did not go out today, Belle's is posted.
      // The 2 PM trap and break messages always post.
      const txt = String((body && body.content) || '').replace(/\*/g, '').trim();
      let replaced = false;
      if (/^EOD READ/.test(txt) && !/TRAP|BREAK/i.test(txt)) {
        try {
          const t0 = et();
          const wl0 = await (await fetch(`${TRADE}/v2/watchlists`, { headers: H() })).json();
          replaced = (Array.isArray(wl0) ? wl0 : []).some(w => w.name === `eodpost-${t0.y}-${t0.m}-${t0.d}`);
        } catch (e) { replaced = false; }
      }
      if (body && body.content && !replaced) await discord(body.content);
      // Nov 11 (Titi): the EOD READ proves Belle's alert is running today; mark it so the 15:05 ET Belle check stays quiet
      if (body && /^EOD READ/.test(String(body.content || '').replace(/\*/g, '').trim())) {   // Dec 30: Belle's message starts with bold stars, so strip them first (the mark was missed and the 15:05 check warned falsely)
        try { const t0 = et(); await fetch(`${TRADE}/v2/watchlists`, { method: 'POST', headers: H(), body: JSON.stringify({ name: `belle-seen-${t0.y}-${t0.m}-${t0.d}`, symbols: [] }) }); } catch (e) { }
      }
      // Dec 29 (Titi): "just for Max to keep in mind". Save the side of each EOD READ / 2 PM TRAP / BREAK for the day as an
      // empty Alpaca watchlist eodread-YYYY-MM-DD-HHMM-SIDE-KIND (SIDE C, P or N for no edge; KIND R read, T trap, B break).
      // Max's notes show it on EOD trades. Log only: no trade is changed. Earlier days' marks are removed.
      if (body && /EOD READ/.test(String(body.content || ''))) {
        try {
          const c = String(body.content).replace(/\*/g, '');
          const t0 = et();
          const tm = (c.match(/EOD READ (\d{1,2}):(\d{2})/) || [null, '15', '00']);
          const kind = /TRAP/i.test(c) ? 'T' : (/BREAK/i.test(c) ? 'B' : 'R');
          let side = 'N';
          const tail = kind === 'R' ? (c.split(/What is likely/i)[1] || '') : c;
          const m = tail.match(/NO CLEAR EDGE|PUTS|CALLS/i);
          if (m) side = /PUT/i.test(m[0]) ? 'P' : (/CALL/i.test(m[0]) ? 'C' : 'N');
          const day = `${t0.y}-${t0.m}-${t0.d}`;
          const wl = await (await fetch(`${TRADE}/v2/watchlists`, { headers: H() })).json();
          for (const w of (Array.isArray(wl) ? wl : [])) {
            if (/^eodread-\d{4}-\d{2}-\d{2}-/.test(w.name) && !w.name.startsWith(`eodread-${day}-`)) {
              try { await fetch(`${TRADE}/v2/watchlists/${w.id}`, { method: 'DELETE', headers: H() }); } catch (e) { }
            }
          }
          await fetch(`${TRADE}/v2/watchlists`, { method: 'POST', headers: H(), body: JSON.stringify({ name: `eodread-${day}-${tm[1].padStart(2, '0')}${tm[2]}-${side}-${kind}`, symbols: [] }) });
        } catch (e) { }
      }
      return res.status(200).json({ ok: true, traded: false, why: 'not an entry alert' });
    }

    const cp = a.side === 'CALLS' ? 'C' : 'P';
    const t = et();
    const mins = t.h * 60 + t.min;
    const ymd = `${t.y.slice(2)}${t.m}${t.d}`;
    // same windows as Belle v42 (by candle close): W1 10:00 to 12:30, W2 13:45 to 15:00, W3 15:00 to 15:50 ET
    const inWin = t.wd !== 'Sat' && t.wd !== 'Sun' && ((mins >= 600 && mins <= 750) || (mins >= 810 && mins <= 957)); // Nov 30 (Titi): entries until 15:57 ET, everything out by 15:59. Nov 2 (Titi): EOD window starts 13:30 ET (12:30 CT) so the 13:30 to 14:00 entry is never missed. EOD runs to 15:55 so the 15:50 candle counts (Titi, Oct 27)

    // Nov 3 (Titi): no trades are blocked for Penny. She takes every alert from 09:30 to 15:55 ET so she keeps learning.
    // The holding rule, the range guard and the lunch chop box no longer block her (Pearl keeps her own rules).
    const PENNY_BLOCKS = false;
    const pennyWin = t.wd !== 'Sat' && t.wd !== 'Sun' && mins >= 570 && mins <= 957;
    // Nov 25 (Titi): half days (13:00 ET close). No alerts and no trades in the last 30 minutes or after the close.
    let closeMin = 960;
    try { const cj = await (await fetch(`${TRADE}/v2/calendar?start=${t.y}-${t.m}-${t.d}&end=${t.y}-${t.m}-${t.d}`, { headers: H() })).json(); if (Array.isArray(cj) && cj[0] && cj[0].close) { const [ch, cm] = cj[0].close.split(':').map(Number); closeMin = ch * 60 + cm; } } catch (e) { }
    if (closeMin < 960 && mins > closeMin - 30) return res.status(200).json({ ok: true, traded: false, why: 'half day: no alerts in the last 30 minutes or after the close' });
    // morning: SPY first; afternoon: SPX first. Penny buys both when the cash allows.
    const order = mins < 760 ? ['SPY', 'SPXW'] : (mins >= 810 ? ['SPXW'] : ['SPXW', 'SPY']);   // Dec 30 (Titi): all EOD (from 13:30 ET) is SPX only, no SPY (was from 14:30 ET)
    //   // Nov 25 (Titi): SPX is the main focus, always first in the afternoon. From 15:30 ET SPX only: Alpaca rejects new same-day SPY ("expires soon", 15:35 SPY 712P)
    const picked = {}, notes = [];
    if (mins >= 870) notes.push('No SPY from 14:30 ET');
    // Nov 25 (Titi): daily trend from SPY daily candles. 2+ closes in a row the same color = the trend. An alert against it is a SCALP:
    // take profit +30%, stop -30% (114 SPX alerts Oct 19 to Nov 19: against-trend trades -$915 normal, -$219 as +30/-30 scalps)
    let dTrend = 0, dCount = 0;
    try {
      const dj = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=1Day&feed=sip&start=${new Date(Date.now() - 20 * 864e5).toISOString().slice(0, 10)}&end=${t.y}-${t.m}-${t.d}T04:00:00Z`, { headers: H() })).json();
      const db = (dj.bars || []).filter(b => b.t.slice(0, 10) < `${t.y}-${t.m}-${t.d}`);
      for (let i = db.length - 1; i >= 0; i--) { const c = db[i].c > db[i].o ? 1 : -1; if (!dTrend) dTrend = c; if (c !== dTrend) break; dCount++; }
      if (dCount < 2) dTrend = 0;
    } catch (e) { dTrend = 0; }
    // Dec 10 (Titi): today counts. If today's SPY candle (open to now) already moves the alert's way, it is NOT a scalp:
    // the morning puts on Dec 10 were tagged CT after green days while the day was falling, and the -30% stop sold them early.
    let dToday = 0;
    try {
      const tj = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=1Day&feed=iex&start=${t.y}-${t.m}-${t.d}`, { headers: H() })).json();
      const tb = (tj.bars || []).find(b => b.t.slice(0, 10) === `${t.y}-${t.m}-${t.d}`);
      if (tb) dToday = tb.c < tb.o ? -1 : tb.c > tb.o ? 1 : 0;
    } catch (e) { dToday = 0; }
    const ctr = mins < 900 && dTrend !== 0 && dTrend !== (cp === 'C' ? 1 : -1) && dToday !== (cp === 'C' ? 1 : -1);   // against the daily trend AND against today
    // Penny rule (Titi, Oct 16): holding one side and Belle fires the other side -> no new trade.
    // Discord still gets the alert; Penny tightens the open trade's stop (signal = empty watchlist penny-flip-C/P-time).
    let holding = null;
    if (false && PENNY_BLOCKS && inWin && mins < 810) {   // Dec 9 (Titi): no trade is ever blocked for holding (the account is big enough). Was: Oct 30 holding block before 13:30
      try {
        const pos = await (await fetch(`${TRADE}/v2/positions`, { headers: H() })).json();
        holding = (Array.isArray(pos) ? pos : []).find(p => /^(SPY|SPXW)\d{6}[CP]\d{8}$/.test(p.symbol) && p.symbol.slice(-9, -8) !== cp && Number(p.qty) > 0) || null;
      } catch (e) { holding = null; }
      if (holding) {
        notes.push(`holding ${holding.symbol.startsWith('SPXW') ? 'SPX' : 'SPY'} ${holding.symbol.slice(-9, -8) === 'C' ? 'calls' : 'puts'}, no new trade against her open trade, her stop stays the same`);
      }
    }
    // Window 3 = the EOD trade (Titi, Oct 19): the most important trade of the day, never blocked.
    // No 5 minute scalp timer: tight trail, Target 1, out by 15:58. A $100 contract can turn into $1,000.
    const scalp = mins >= 900;   // Nov 12 (Titi): only Window 4 (15:00 ET on) is the EOD trade. 13:30 to 15:00 uses the normal exits (the old EOD trail sold SPY 757P at +13%)
    // Window 3 calls (Oct 29 rule, from every Window 3 alert Oct 16 to 28): calls only when SPY is above PDC AND above
    // the 2 PM (14:00 ET) candle high. Calls inside the 2 PM candle or below PDC are skipped with no Discord note;
    // Raven scores them. Puts are not touched. If the data cannot be read, the trade is taken.
    let eodNoCalls = false, eodWhy = '';
    if (scalp && cp === 'C' && a.spy) {
      try {
        const db = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=1Day&feed=sip&start=${new Date(Date.now() - 10 * 864e5).toISOString().slice(0, 10)}&end=${t.y}-${t.m}-${t.d}T04:00:00Z`, { headers: H() })).json();
        const bars = db.bars || [];
        const pdc = bars.length ? bars[bars.length - 1].c : null;
        const ib = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=5Min&feed=iex&start=${t.y}-${t.m}-${t.d}T12:00:00Z&end=${new Date().toISOString()}&limit=1000`, { headers: H() })).json();
        const two = (ib.bars || []).filter(b => et(new Date(b.t)).h === 14);
        const h2 = two.length ? Math.max(...two.map(b => b.h)) : null;
        if (pdc && a.spy <= pdc) eodWhy = 'EOD calls below PDC';
        else if (h2 && a.spy <= h2) eodWhy = 'EOD calls inside the 2 PM candle';
        eodNoCalls = false;   // Oct 29: removed. Window 3 is never blocked (the block skipped the +524% calls). eodWhy is kept for the record only
      } catch (e) { eodNoCalls = false; eodWhy = ''; }
    }
    // range day guard (Oct 29): 2 Window 1 trades in a row lost today -> no more Window 1 entries, Penny waits for Window 3.
    // Backtest Oct 16 to 29: only Oct 29 triggered, saved $426, blocked no winner. No Discord note; Raven scores the skipped alert.
    let rangeSkip = false;
    if (PENNY_BLOCKS && inWin && !holding && mins >= 600 && mins <= 750) {
      try { rangeSkip = (await w1LossStreak(t)) >= 2; } catch (e) { rangeSkip = false; }
    }
    // lunch chop box (Titi, Oct 30): lunch entries (11:30 to 13:45 ET) go through unless SPY sat in a real chop box for the last 60 minutes:
    // 12 closed 5m bars, range 40 SPX points or less, the high and the low each tapped 2+ times (within 20% of the range),
    // and the net move under half the range. No Discord note; Raven scores the skipped alert. Window 3 is never blocked.
  let chopSkip = false;
  if (PENNY_BLOCKS && inWin && !holding && !scalp && mins >= 690 && mins < 825) {
    try {
      const cb = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=5Min&feed=iex&start=${t.y}-${t.m}-${t.d}T12:00:00Z&end=${new Date().toISOString()}&limit=1000`, { headers: H() })).json();
      const done = (cb.bars || []).filter(b => new Date(b.t).getTime() + 300000 <= Date.now() + 30000).slice(-12);
      if (done.length === 12) {
        const hi = Math.max(...done.map(b => b.h)), lo = Math.min(...done.map(b => b.l)), rg = hi - lo;
        const topTaps = done.filter(b => b.h >= hi - 0.2 * rg).length, lowTaps = done.filter(b => b.l <= lo + 0.2 * rg).length;
        const net = Math.abs(done[11].c - done[0].o);
        chopSkip = rg > 0 && rg * 10.03 <= 40 && topTaps >= 2 && lowTaps >= 2 && net / rg < 0.5;
      }
    } catch (e) { chopSkip = false; }
  }
    // Dec 9 (Titi): EOD shows only 1 to 3 Belle alerts a day. From 13:30 ET an alert is dropped (no Discord, no Penny, no Pearl;
    // Raven still logs it) unless it passes all three:
    //  1. it falls in an entry window: 13:30 candle, 14:00 candle (news), 14:40 to 14:59, 15:00 candle, 15:30 candle
    //  2. it goes with the day (calls above the 9:30 open, puts below), unless it is a sweep reversal: price made a new low
    //     of day (calls) or high of day (puts) in the last 20 minutes and is back past the old one (Dec 9 15:20 low sweep, 15:25 calls)
    //  3. two entries per window, 3 EOD entries a day at most
    const EOD_WIN = [[810, 839, '13:30'], [840, 869, '14:00'], [880, 899, '14:40'], [900, 929, '15:00'], [930, 957, '15:30']];
    // Dec 9 (Titi): on news days no EOD alert may be skipped. Fed rate decision days (14:00 ET), from the Fed's
    // Nov 12 2026 schedule. Oct 27 2027 has no decision; Dec 2027 was moved to Nov 17. Add other news days here.
    // CPI days (8:30 ET, from the BLS schedule) count as news days too (Titi, Dec 9).
    const NEWS_DAYS = ['2027-01-27', '2027-03-17', '2027-04-28', '2027-06-09', '2027-07-28', '2027-09-15', '2027-11-17',
      '2026-12-10', '2027-01-13', '2027-02-11', '2027-03-10', '2027-04-13', '2027-05-12', '2027-06-10', '2027-07-14',
      '2027-08-11', '2027-09-14', '2027-10-14', '2027-11-10', '2027-12-10'];
    let newsDay = NEWS_DAYS.includes(`${t.y}-${t.m}-${t.d}`);
    // Dec 9 (Titi): any red (high impact) USD news on Forex Factory makes it a news day (bots/news_calendar.py, every weekday morning)
    try {
      const nc = JSON.parse(await repoFile('results/news_calendar.json'));
      if ((nc.events || []).some(e => e.date === `${t.y}-${t.m}-${t.d}` && e.impact === 'red')) newsDay = true;
    } catch (e) { }
    let eodDrop = '', eodSweep = false;
    // Dec 9 evening (Titi): "stop skipping trades". The EOD drop filter is OFF; Belle's own settings (8 a day, 15 min apart) set the count.
    const EOD_FILTER_ON = false;
    if (EOD_FILTER_ON && !newsDay && mins >= 810 && mins <= 957) {
      const win = EOD_WIN.find(([lo, hi]) => mins >= lo && mins <= hi);
      if (!win) eodDrop = `EOD: ${String(t.h).padStart(2, '0')}:${String(t.min).padStart(2, '0')} ET is between entry windows`;
      if (!eodDrop) {
        try {
          const sb = await (await fetch(`${DATA}/v2/stocks/SPY/bars?timeframe=5Min&feed=iex&start=${t.y}-${t.m}-${t.d}T12:00:00Z&end=${new Date().toISOString()}&limit=1000`, { headers: H() })).json();
          const bars = (sb.bars || []).map(b => { const e = et(new Date(b.t)); return { ...b, m: e.h * 60 + e.min }; }).filter(b => b.m >= 570 && b.m + 5 <= mins);
          const open = bars.length && bars[0].m === 570 ? bars[0].o : null;
          if (open && bars.length >= 6) {
            const last = bars[bars.length - 1].c, recent = bars.slice(-4), before = bars.slice(0, -4);
            // Dec 9: "the day" = which half of the day's range price is in (her equilibrium). The 9:30 open kept the
            // losing 13:30 calls and dropped the winning 13:45 puts (SPY sat just above the open, far under the high).
            const hod = Math.max(...bars.map(b => b.h)), lod = Math.min(...bars.map(b => b.l));
            const up = last > (hod + lod) / 2;
            const withDay = (cp === 'C') === up;
            let sweep = false;
            if (!withDay && before.length) {
              // Dec 9 (Titi): a sweep leaves a large wick, way bigger than the body. The sweep candle must take the old low (high),
              // have a lower (upper) wick at least 2x its body, and price must be back past the old level.
              // Dec 9 15:20 ET candle: wick 2.25 vs body 0.53 (4x), low 714.57 under the 716.71 low, closed back above.
              const body = b => Math.max(Math.abs(b.c - b.o), 0.01);
              if (cp === 'C') { const oldLow = Math.min(...before.map(b => b.l)); sweep = recent.some(b => b.l < oldLow && (Math.min(b.o, b.c) - b.l) >= 2 * body(b)) && last > oldLow; }
              else { const oldHigh = Math.max(...before.map(b => b.h)); sweep = recent.some(b => b.h > oldHigh && (b.h - Math.max(b.o, b.c)) >= 2 * body(b)) && last < oldHigh; }
            }
            if (!withDay && !sweep) eodDrop = `EOD: ${cp === 'C' ? 'calls under' : 'puts over'} the middle of the day's range, no sweep`;
            eodSweep = sweep;
          }
        } catch (e) { }
      }
      if (!eodDrop) {
        try {
          const od = await (await fetch(`${TRADE}/v2/orders?status=all&after=${t.y}-${t.m}-${t.d}T12:00:00Z&direction=asc&limit=500`, { headers: H() })).json();
          const ms = (Array.isArray(od) ? od : []).filter(o => o.side === 'buy' && /^penny-\d/.test(String(o.client_order_id || '')) && Number(o.filled_qty) > 0)
            .map(o => { const e = et(new Date(o.created_at)); return e.h * 60 + e.min; }).filter(m => m >= 810);
          const entries = []; for (const m of ms.sort((x, y) => x - y)) if (!entries.length || m - entries[entries.length - 1] >= 5) entries.push(m);
          if (entries.length >= 3) eodDrop = 'EOD: 3 entries already today';
          else if (!eodSweep && entries.filter(m => m >= win[0] && m <= win[1]).length >= 2) eodDrop = `EOD: already two entries in the ${win[2]} window`;   // Dec 9 (Titi): 2 per window, 3 a day (past 26 EOD days: 6 of 7 +500% runners kept)
        } catch (e) { }
      }
    }
    // Dec 10 (Titi): Belle owns only the 15:30 slot in the EOD. 14:00, 15:00 and 15:50 belong to the EOD bots
    // (Ella, Eden, Esme EOD, bots/eod_bots.py), so Penny buys Belle's EOD alerts from 15:15 to 15:45 ET only.
    // Dec 10, 09:35 ET (Titi): Belle stops at lunch. The afternoon belongs to the three EOD bots (Ella 14:00, Eden 15:00, Esme 15:50).
    const BELLE_MORNING_ONLY = false;   // Dec 10, 15:35 ET (Titi): Belle trades the afternoon again (her trade worked), fewer of them (cap below)
    if (BELLE_MORNING_ONLY && !eodDrop && mins > 750) eodDrop = 'EOD hold: Belle trades the morning only, the EOD bots own the afternoon';
    // Dec 16, 13:50 ET (Titi): "penny needs to be active at all times". The 13:30 to 14:29 hold from this morning is off: it
    // skipped the 13:35 calls (SPX 6970C 1.75 to 7.20 by 13:46). Ella and Willow still start at 14:30.
    // Pearl (LIVE, Titi Oct 25): Window 1 (10:00 to 11:30 ET) and EOD (15:00 to 15:50 ET), calls and puts.
  // Pearl checks PEARL_ON and all her own rules (2 contracts, $2.00 ask cap, 1 loss and done). Penny's rules do not apply to her.
  if (inWin && !eodDrop && ((mins >= 600 && mins <= 690) || (mins >= 810 && !eodNoCalls)) && process.env.GITHUB_TOKEN) {   // Pearl follows the Window 3 call rule too
    // Dec 30 (Titi): Pearl gets Belle's targets (SPY/SPX), her strike and Penny's against-the-trend check
    const pr = a.spx && a.spy ? a.spx / a.spy : 0;
    const pearlTps = [[a.spyT1, a.spxT1], [a.spyT2, a.spxT2]].map(([y, x]) => Number(y) > 0 && (Number(x) > 0 || pr) ? `${n2(y)}/${n2(Number(x) > 0 ? x : y * pr)}` : '').join(',');
    try {
      await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/pearl.yml/dispatches`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${process.env.GITHUB_TOKEN.trim()}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'pearl' },
        body: JSON.stringify({ ref: 'main', inputs: { side: a.side, source: mins >= 810 ? 'EOD' : 'W1', spy_stop: n2(a.spyStop), targets: pearlTps, strike: Number(a.spxStrike) > 0 ? String(a.spxStrike) : '', ct: ctr ? '1' : '', why: String(a.why || '').slice(0, 200), sent: String(Math.floor(Date.now() / 1000)) } })
      });
    } catch (e) { notes.push('Pearl not reached'); }
  }
    // Shadow (Titi, Oct 26): every alert Penny skips, fully or for one of SPX / SPY, is scored after the close
    // (entry, highest, heat, rule E). One start per alert. No order, no Discord.
    const shadowItems = [];
    const shadowAdd = (root, why) => { const px = root === 'SPY' ? a.spy : a.spx; const k = px ? ruleStrike(root === 'SPY' ? 'SPY' : 'SPX', cp, px, mins) : 0; if (inWin && k) shadowItems.push(`${occ(root, ymd, cp, k)}|${why}`); };
    if (holding || chopSkip || eodNoCalls || rangeSkip) {
      const why = holding ? 'holding a trade' : (chopSkip ? 'lunch chop (60 min box)' : (rangeSkip ? '2 losses in a row (range day)' : eodWhy));
      shadowAdd('SPXW', why);
      shadowAdd('SPY', why);
    }
    // Nov 3 (Titi): /lockout from Discord stops Penny until tomorrow (an empty watchlist penny-lock-YYYY-MM-DD); /in lifts it.
    let locked = false;
    try {
      const wl = await (await fetch(`${TRADE}/v2/watchlists`, { headers: H() })).json();
      locked = (Array.isArray(wl) ? wl : []).some(w => w.name === `penny-lock-${t.y}-${t.m}-${t.d}`);
    } catch (e) { locked = false; }
    if (locked) notes.push('locked out today (/lockout)');
  if (pennyWin && !locked && !holding && !chopSkip && !eodNoCalls && !rangeSkip) {
      const acct = await (await fetch(`${TRADE}/v2/account`, { headers: H() })).json();
      let bp = Number(acct.options_buying_power || acct.buying_power || 0);
      // Nov 6 (Titi): low VIX day = VIX1D closed under 14 the day before. Contracts are cheap, so the SPX floor drops to $40
      // and the cheap rule strike is kept (Nov 5: VIX1D 12.08, the 7515P at $0.90 went +6,022%).
      let lowVix = false, vix1d = null;
      try {
        const vj = await (await fetch('https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX1D?interval=5m&range=1d', { headers: { 'User-Agent': 'Mozilla/5.0' }, signal: AbortSignal.timeout(3000) })).json();   // Dec 31 (Titi): 3 s limit. Yahoo hung at 10:05 ET and Penny never bought; no answer -> no low VIX check, Penny buys
        const m = vj.chart.result[0].meta; vix1d = Number(m.previousClose || m.chartPreviousClose);   // yesterday's close, fixed for the whole day
        lowVix = vix1d > 0 && vix1d < 14;
      } catch (e) { lowVix = false; }
      // Nov 20 (Titi): contracts Penny already holds are skipped when picking (wash trade guard)
      let held = new Set();
      try { const pos = await (await fetch(`${TRADE}/v2/positions`, { headers: H() })).json(); held = new Set((Array.isArray(pos) ? pos : []).map(p => p.symbol)); } catch (e) { }
      // Nov 20 (Titi): Window 4 limit. 2 entries at most from 15:00 ET, 15 minutes apart. SPX + SPY bought together count as one entry.
      let w4Stop = eodDrop;
      // Dec 10 (Titi): "LESS trades". Belle's afternoon (after 12:30 ET): at most 2 trades, at least 30 minutes apart.
      // The EOD bots (Ella, Eden, Esme) and the ORB are not counted. No exceptions.
      const PM_MAX = 99, PM_GAP = 15;   // Dec 16 (Titi): "remove": no 2 trade limit any more, 15 minutes between entries (was 2 trades, 30 minutes)
      if (!w4Stop && mins > 750) {
        try {
          const od = await (await fetch(`${TRADE}/v2/orders?status=all&after=${t.y}-${t.m}-${t.d}T12:00:00Z&direction=asc&limit=500`, { headers: H() })).json();
          const pm = (Array.isArray(od) ? od : []).filter(o => o.side === 'buy' && /^penny-/.test(String(o.client_order_id || '')) && !/^penny-(ella|eden|esme|evie\d?|orb)-/.test(String(o.client_order_id || '')) && Number(o.filled_qty) > 0).map(o => { const e = et(new Date(o.created_at)); return e.h * 60 + e.min; }).filter(m => m > 750);
          const ent = []; for (const m of pm) if (!ent.length || m - ent[ent.length - 1] >= 5) ent.push(m);
          if (ent.length >= PM_MAX) w4Stop = `EOD hold: Belle's afternoon limit, ${PM_MAX} trades already`;
          else if (ent.length && mins - ent[ent.length - 1] < PM_GAP) w4Stop = `EOD hold: Belle's last afternoon trade was ${mins - ent[ent.length - 1]} minutes ago, ${PM_GAP} minute gap`;
        } catch (e) { /* keep trading if the count fails */ }
      }
      if (!w4Stop && mins >= 900 && !/(HOD|LOD) sweep/.test(String(a.why || ''))) {   // Nov 30 (Titi): the high / low of day sweep is not part of the Window 4 limit
        try {
          const od = await (await fetch(`${TRADE}/v2/orders?status=all&after=${t.y}-${t.m}-${t.d}T12:00:00Z&direction=asc&limit=500`, { headers: H() })).json();
          const buys = (Array.isArray(od) ? od : []).filter(o => o.side === 'buy' && /^penny-/.test(String(o.client_order_id || '')) && !/^penny-(ella|eden|esme|evie\d?|orb)-/.test(String(o.client_order_id || '')) && Number(o.filled_qty) > 0).map(o => { const e = et(new Date(o.created_at)); return e.h * 60 + e.min; }).filter(m => m >= 900);
          const entries = []; for (const m of buys) if (!entries.length || m - entries[entries.length - 1] >= 5) entries.push(m);
          if (entries.length >= W4_MAX) w4Stop = `Window 4 limit: ${W4_MAX} trades already, no new trade`;
          else if (entries.length && mins - entries[entries.length - 1] < GAP_MIN) w4Stop = `Window 4: last trade ${mins - entries[entries.length - 1]} minutes ago, ${GAP_MIN} minute gap`;
        } catch (e) { w4Stop = ''; }
      }
      // Dec 9 (Titi): EOD entry windows, New York time. One entry per window, every other EOD alert is a hold (logged by Raven).
      // 13:30 candle (13:30 to 13:59), 14:30 to 14:40, 15:00 candle (15:00 to 15:29), 15:55 algo (15:55 to 15:57).
      // Dec 7 and Dec 8 the late algo came at 15:55, not 15:50. Morning is not touched.
      const EOD_WINDOWS = [[810, 839, '13:30'], [870, 880, '14:30 to 14:40'], [900, 929, '15:00'], [955, 957, '15:55']];
      // Dec 9 evening (Titi): "no blocks". The EOD windows rule is off; Penny takes every Belle EOD alert again.
      const EOD_WINDOWS_ON = false;
      if (EOD_WINDOWS_ON && !w4Stop && mins >= 810) {
        const win = EOD_WINDOWS.find(([lo, hi]) => mins >= lo && mins <= hi);
        if (!win) w4Stop = `EOD hold: ${String(t.h).padStart(2, '0')}:${String(t.min).padStart(2, '0')} ET is outside the EOD entry windows`;
        else {
          try {
            const od = await (await fetch(`${TRADE}/v2/orders?status=all&after=${t.y}-${t.m}-${t.d}T12:00:00Z&direction=asc&limit=500`, { headers: H() })).json();
            const used = (Array.isArray(od) ? od : []).some(o => { if (o.side !== 'buy' || !/^penny-/.test(String(o.client_order_id || '')) || !(Number(o.filled_qty) > 0)) return false; const e = et(new Date(o.created_at)); const m = e.h * 60 + e.min; return m >= win[0] && m <= win[1]; });
            if (used) w4Stop = `EOD hold: already one entry in the ${win[2]} ET window`;
          } catch (e) { }
        }
      }
      // Dec 16 (Titi): morning trades are never blocked. The "2 trades in a row red" stop is removed: it skipped the 11:40 ET calls (SPX 6940C 6.50 to 55.60).
      if (w4Stop) { notes.push(w4Stop); shadowAdd('SPXW', w4Stop.split(',')[0]); shadowAdd('SPY', w4Stop.split(',')[0]); }
      for (const root of (w4Stop ? [] : order)) {
        const price = root === 'SPY' ? a.spy : a.spx;
        const label = root === 'SPY' ? 'SPY' : 'SPX';
        if (!price) { notes.push(`${label} skipped, no price`); continue; }
        // Dec 30 (Titi): never more than 3 SPX strikes open at once. The 4th is skipped, nothing is swapped or added
        const openK = [...held].filter(x => x.startsWith(`SPXW${ymd}`));
        if (root === 'SPXW' && openK.length >= MAX_SPX_STRIKES) { notes.push(`SPX skipped, ${openK.length} SPX strikes already open`); shadowAdd(root, `${MAX_SPX_STRIKES} SPX strikes already open`); continue; }
        const qty = root === 'SPY' ? SPY_QTY : 1;
        const maxCost = root === 'SPY' ? SPY_MAX : (mins >= 810 ? EOD_MAX : MAX_COST), minCost = root === 'SPY' ? SPY_MIN : (mins >= 930 ? 60 : (mins >= 810 ? EOD_MIN : MIN_COST));   // Nov 25 (Titi): never under $100 before 15:30 ET, low VIX days included (the $40 low VIX floor is removed)   // Nov 25 (Titi): from 15:30 ET the SPX floor is $60 (cheap late contracts like the $65 7200C ran +500%; under $60 is too far out) // Nov 2: EOD $50 to $170 // per contract: SPX $100 to $250, SPY up to $0.60 (Titi, Oct 19)
        // Dec 9 (Titi): start at the strike Belle says. Over the cap -> a few strikes further out until it fits.
        // The time-of-day rule is only the backup when the alert has no strike (or a strike far from price).
        const belleK = Number(root === 'SPY' ? a.spyStrike : a.spxStrike);
        const startK = belleK > 0 && Math.abs(belleK - price) <= (root === 'SPY' ? 10 : 100) ? belleK : ruleStrike(root, cp, price, mins);
        // Dec 9 (Titi): just buy Belle's strike to see if it works. A cheap Belle strike is bought as is (no move closer to the money).
        let c = await pick(root, cp, price, ymd, startK, maxCost, startK === belleK && root !== 'SPY' ? 0 : minCost, mins >= 810 ? (root === 'SPY' ? 100 : EOD_MAX) : (mins <= 750 ? (root === 'SPY' ? 100 : MAX_COST) : 0), held, mins <= 750 ? (root === 'SPY' ? SPY_MIN : 70) : minCost);   // Dec 16 (Titi): a morning trade is not skipped for price either: nothing inside the band -> the closest contract, SPX $70 to $250, SPY $0.19 to $1.00
        if (!c) { shadowAdd(root, 'no contract under the price cap'); notes.push(root === 'SPY' ? 'SPY skipped, nothing between $0.30 and $0.60 within 60 strikes' : `SPX skipped, nothing between ${minCost} and ${maxCost} within 60 strikes`); continue; }
        if (c.outside) notes.push(`${label}: nothing between $${minCost} and $${maxCost}, so Penny took the closest at $${Math.round(c.cost * qty)}`);
        else if (c.moved < 0) notes.push(`${label}: Belle's ${c.chart ? c.chart.strike : ''}${cp} was under $${minCost}, so Penny went ${-c.moved} strike${c.moved < -1 ? 's' : ''} closer to the money`);
        else if (c.moved > 0) notes.push(`${label}: Belle's ${c.chart ? c.chart.strike : ''}${cp} was $${c.chart ? Math.round(c.chart.cost * qty) : '?'}${qty > 1 ? ` for ${qty}` : ''}, over $${maxCost}, so Penny went ${c.moved} strike${c.moved > 1 ? 's' : ''} further out`);
        let lim = tick(c.ask, root);
        if (lim * 100 * qty > bp) { notes.push(`${label} skipped, not enough buying power`); shadowAdd(root, 'not enough buying power'); continue; }
        const buy = (cc, lm) => fetch(`${TRADE}/v2/orders`, { method: 'POST', headers: H(), body: JSON.stringify({ symbol: cc.sym, qty: String(qty), side: 'buy', type: 'limit', limit_price: lm.toFixed(2), time_in_force: 'day', client_order_id: `penny-${t.y}-${t.m}-${t.d}-${label}-${Date.now()}` }) }).then(r => r.json());
        let o = await buy(c, lim);
        // Oct 31: Penny already holds this contract with a stop working, so Alpaca rejects the buy as a wash trade
        // (Oct 30 11:35 ET: the SPX 7560P that ran +1,493% was skipped this way). Buy the next strike out, or in, instead.
        if (!o.id && /wash/i.test(String(o.message || ''))) {
          const st = root === 'SPY' ? 1 : 5, dir = cp === 'C' ? 1 : -1;
          for (let i = 1; i <= 5; i++) {   // Nov 2 (Titi): one strike cheaper (further out) at a time, skipping strikes Penny already holds
            const k = c.strike + dir * st * i;
            const c2 = await pick(root, cp, price, ymd, k, maxCost, minCost, 0, held);
            if (!c2 || c2.sym === c.sym || tick(c2.ask, root) * 100 * qty > bp) continue;
            const o2 = await buy(c2, tick(c2.ask, root));
            if (o2.id) { o = o2; c = c2; lim = tick(c2.ask, root); break; }
          }
        }
        if (!o.id) { const why = String(o.message || o.code || 'no reason given').replace(/[;|]/g, ',').slice(0, 140); notes.push(`${label} order rejected for ${why}`); shadowAdd(root, `order rejected (${c.sym}): ${why}`); continue; } // Alpaca's reason is kept (Oct 28: wash trade rejections were invisible)
        bp -= lim * 100 * qty;
        picked[label] = { ...c, lim, id: o.id, qty };
        if (process.env.GITHUB_TOKEN) {
          await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/belle-manage.yml/dispatches`, {
            method: 'POST',
            headers: { Authorization: `Bearer ${process.env.GITHUB_TOKEN.trim()}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'penny' },
            body: JSON.stringify({ ref: 'main', inputs: { order_id: o.id, symbol: c.sym, label: `${label} ${c.strike}${cp}${scalp ? ' EOD' : ''}${ctr ? ' CT' : ''}`, side: a.side, spy_stop: n2(a.spyStop), spy_t1: n2(a.spyT1), spy_t2: a.spyT2 ? n2(a.spyT2) : '', why: String(a.why || '').slice(0, 200), belle_strike: belleK > 0 ? String(belleK) : '' } })
          });
        }
      }
    } else if (!pennyWin && !locked) notes.push('no trade, outside the windows');

        if (shadowItems.length && process.env.GITHUB_TOKEN) {
      try {
        await fetch(`https://api.github.com/repos/${REPO}/actions/workflows/shadow.yml/dispatches`, {
          method: 'POST',
          headers: { Authorization: `Bearer ${process.env.GITHUB_TOKEN.trim()}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'shadow' },
          body: JSON.stringify({ ref: 'main', inputs: { mode: 'record', sym: shadowItems.join(';'), side: a.side, sent: String(Math.floor(Date.now() / 1000)) } })
        });
      } catch (e) { }
    }
    const spyK = picked.SPY ? picked.SPY.strike : a.spyStrike;
    const spxK = picked.SPX ? picked.SPX.strike : a.spxStrike;
    const bought = Object.entries(picked).map(([k, v]) => `bought ${v.qty} ${k} ${v.strike}${cp} at ${v.lim.toFixed(2)} ($${Math.round(v.lim * 100 * v.qty)} total)`).join('\n');
    // spaced out for easy reading (Titi, Oct 17): one idea per line, a blank line between each
    const hm = a.time || `${String(t.h).padStart(2, '0')}:${String(t.min).padStart(2, '0')}`;
    const ct = (() => { const [h, m] = hm.split(':').map(Number); return `${String((h + 23) % 24).padStart(2, '0')}:${String(m).padStart(2, '0')}`; })();
    // Dec 14 (Titi, approved): 5 lines, one idea each, a blank line between. No daily trend, window rule, why-this-strike,
    // strike choices or Why lines. Penny's details stay in the logs; Discord shows bought or skipped.
    const sx = (k, v) => v ? `${k} ${v.strike}${cp} $${v.lim.toFixed(2).replace(/^0\./, '.')}${v.qty > 1 ? ` x${v.qty}` : ''}` : `${k} ${k === 'SPX' ? (a.spx ? ruleStrike('SPX', cp, a.spx, mins) : 'n/a') : (a.spy ? ruleStrike('SPY', cp, a.spy, mins) : 'n/a')}${cp}`;
    const r10 = v => (Math.round(Number(v) * 100) / 100).toString();
    const spxT2 = a.spxT2 || (a.spyT2 && a.spx && a.spy ? Number(a.spyT2) * a.spx / a.spy : null);
    // Dec 14 (Titi): one post per channel, SPX only in #spx-trades and SPY only in #spy-trades
    // Dec 15 night (Titi): the next gamma levels ahead (GEX Dash, logged every morning) as a target line. Text only, no trading change
    let gam = [];
    try {
      const gt = await repoFile('results/gex_log.csv');
      const gl = gt.trim().split('\n').map(x => x.trim().split(',')), gh = gl[0];
      const gr = gl.reverse().find(x => x[0] === `${t.y}-${t.m}-${t.d}` && x[1] === 'SPY');
      if (gr && a.spy) {
        const up = cp === 'C' ? 1 : -1;
        gam = [...new Set(['C1', 'C2', 'C3', 'P1', 'P2', 'P3', 'hvl'].map(k => Number(gr[gh.indexOf(k)])).filter(v => v > 0 && (v - Number(a.spy)) * up >= 0.3))]
          .sort((x, y) => Math.abs(x - a.spy) - Math.abs(y - a.spy)).slice(0, 2);
      }
    } catch (e) { gam = []; }
    const gamLine = root => gam.length ? `• Gamma targets: ${root} ${gam.map(v => root === 'SPX' ? (v * a.spx / a.spy).toFixed(0) : v.toFixed(2)).join(' then ')}` : null;
    const head = `**${ctr ? 'SCALP · ' : ''}${scalp ? 'EOD ' : ''}${a.side}  ${hm} ET (${ct} CT)**`;
    const why = root => { const n = notes.find(x => x.startsWith(root)) || notes.find(x => !/^(SPX|SPY)/.test(x)); return n ? ` (${n.replace(/^(SPX|SPY):?\s*/, '').replace(/^skipped,?\s*/, '')})` : ''; };
    // Dec 15 night (Titi): #spx-trades / #spy-trades get the #belle-drafts format (replaces the 5-line alert), % updates follow from Penny
    const lines = root => {
      const p = picked[root], side = cp === 'C' ? 'CALLS' : 'PUTS';
      const px = root === 'SPX' ? a.spx : a.spy;
      const k = p ? Math.round(p.strike) : (px ? ruleStrike(root, cp, px, mins) : 'n/a');
      const m = v => '$' + Number(v).toFixed(2).replace(/^0\./, '.');
      const stopV = root === 'SPX' ? (a.spxStop || (a.spyStop && a.spx && a.spy ? Number(a.spyStop) * a.spx / a.spy : null)) : a.spyStop;
      const t1V = root === 'SPX' ? a.spxT1 : a.spyT1;
      const t2V = root === 'SPX' ? spxT2 : a.spyT2;
      const over = cp === 'C' ? 'under' : 'over';
      const eod = mins >= 810;
      const plan = eod ? "EOD LOTTO: small size, only money you're OK losing. No stop."
        : ctr ? 'Against the trend: quick profit. Out at +50%, or at +20% if it pulls back.'
        : root === 'SPY' ? 'With the trend: sell 1 at +50% and 1 at +100%. The runner holds to the close or the chart stop.' : 'With the trend: hold to the close, or out at the ADR level.';
      // Dec 28 (Titi): spaced like #belle-drafts: the contract block, the bullets, then the plan (was a blank line between every line)
      const top = [`$${root}`, `$${k} ${side}`, `EXPIRATION ${t.m}/${t.d}/${t.y}`, p ? m(p.lim) + ' Entry' : `No fill${why(root)}`, '@everyone'];
      const bullets = [a.why ? `• ${a.why}` : null, eod ? null : root === 'SPX' ? "• Small size, only money you're OK losing. No stop." : `• Stop: ${root} ${over} ${n2(stopV)}`, t1V ? `• Target 1: ${root} ${n2(t1V)}` : null, t2V ? `• Target 2: ${root} ${n2(t2V)}` : null, a.spx && a.spy ? gamLine(root) : null].filter(Boolean);
      return [top.join('\n'), bullets.join('\n'), plan].filter(Boolean);
    };
    // Dec 9 (Titi): an EOD hold posts nothing to Discord (too many messages). Raven still logs it.
    // Dec 9 (Titi): from 13:30 ET an alert that buys nothing (EOD hold, already holding, chop, ...) posts nothing to Discord. Raven still logs it.
    const eodHold = notes.some(n => /^(EOD|Belle) hold/.test(n)) || (mins >= 810 && !Object.keys(picked).length);
    console.log('PENNY:', [bought, ...notes].filter(Boolean).join(' | ') || 'no trade');   // Dec 14: full detail kept in the Vercel log
    const posted = eodHold ? 'not posted (EOD hold)' : [a.spx ? 'SPX ' + await discordTo('SPX', lines('SPX').join('\n\n')) : '', a.spy && mins < 870 ? 'SPY ' + await discordTo('SPY', lines('SPY').join('\n\n')) : ''].filter(Boolean).join(', ');
    // BELLE DRAFTS (Titi, Oct 21): Window 1 SPY entries in Titi's voice, to her private #belle-drafts channel.
    // She copies them into the community. @everyone is in the text but does not ping in the private channel.
    if (process.env.STUDENT_WEBHOOK_URL && picked.SPY && mins >= 600 && mins <= 750) {
      try {
        const p = picked.SPY, k = Math.round(p.strike), step = cp === 'C' ? 1 : -1;
        const ks = [k - step, k, k + step], syms = ks.map(x => occ('SPY', ymd, cp, x));
        const q = await (await fetch(`${DATA}/v1beta1/options/quotes/latest?symbols=${syms.join(',')}&feed=indicative`, { headers: H() })).json();
        const m = v => '$' + Number(v).toFixed(2).replace(/^0\./, '.');
        const ask = i => { const x = q.quotes && q.quotes[syms[i]]; return x && x.ap ? m(x.ap) : 'n/a'; };
        const side = cp === 'C' ? 'CALLS' : 'PUTS';
        const msg = [
          `$SPY\n$${k} ${side}\nEXPIRATION ${t.m}/${t.d}/${t.y}\n${m(p.lim)} Entry\n@everyone`,
          [a.why ? `• ${a.why}` : null, `• Stop: SPY ${cp === 'C' ? 'under' : 'over'} ${n2(a.spyStop)}`, `• Target 1: SPY ${n2(a.spyT1)}`, a.spx && a.spy ? gamLine('SPY') : null].filter(Boolean).join('\n'),
          `Strike lesson:\n• ${ks[0]}${cp} ${ask(0)}: closer, costs more, moves faster\n• ${ks[1]}${cp} ${ask(1)}: my pick\n• ${ks[2]}${cp} ${ask(2)}: cheaper, needs a bigger move`,
          ctr ? 'Plan: against the trend, quick profit. Out at +50%, or at +20% if it pulls back.' : 'Plan: sell 1 at +50% and 1 at +100%. The runner holds to the close or the chart stop.'
        ].join('\n\n');
        await fetch(process.env.STUDENT_WEBHOOK_URL.trim(), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ content: msg.slice(0, 1900), allowed_mentions: { parse: [] } }) });
      } catch (e) { }
    }
    // BELLE DRAFTS, Windows 3 and 4 (Titi, Nov 12): the SPX strike for every alert from 13:30 ET, same private channel and format.
    if (process.env.STUDENT_WEBHOOK_URL && a.spx && mins >= 810 && mins <= 957 && !notes.some(n => /^Window 4/.test(n)) && !eodHold) {
      try {
        // Nov 20 (Titi): never "check the ask". Penny's pick, or a fresh $100 to $250 search, always with the real price
        let p = picked.SPX;
        if (!p) { try { const bk = Number(a.spxStrike); const c = await pick('SPXW', cp, a.spx, ymd, bk > 0 && Math.abs(bk - a.spx) <= 100 ? bk : ruleStrike('SPX', cp, a.spx, mins), EOD_MAX, EOD_MIN, EOD_MAX); if (c) p = { ...c, lim: tick(c.ask, 'SPXW') }; } catch (e) { } }
        const k = p ? p.strike : ruleStrike('SPX', cp, a.spx, mins);
        const m = v => '$' + Number(v).toFixed(2).replace(/^0\./, '.');
        const side = cp === 'C' ? 'CALLS' : 'PUTS';
        const msg = [
          `$SPX\n$${k} ${side}\nEXPIRATION ${t.m}/${t.d}/${t.y}\n${p ? m(p.lim) + ' Entry' : 'Entry: no quote yet'}${p && p.outside ? `\nOutside my $${EOD_MIN} to $${EOD_MAX} range, size carefully` : ''}\n@everyone`,
          // Dec 15 (Titi, approved): EOD is a lotto. No stop, held to the close
          `EOD LOTTO: small size, only money you're OK losing. No stop.\n\n• Target: SPX ${n2(a.spxT1)}${a.spx && a.spy && gam.length ? '\n\n' + gamLine('SPX') : ''}`
        ].join('\n\n');
        await fetch(process.env.STUDENT_WEBHOOK_URL.trim(), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ content: msg.slice(0, 1900), allowed_mentions: { parse: [] } }) });
      } catch (e) { }
    }
    return res.status(200).json({ ok: true, picked, notes, discord: posted });
  } catch (e) {
    await discord('PENNY error: ' + String(e).slice(0, 300));
    return res.status(500).json({ ok: false, error: String(e) });
  }
}
