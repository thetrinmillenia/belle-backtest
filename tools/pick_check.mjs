// Read-only check of the relay's strike picker (Dec 9). Places no orders.
import fs from 'fs';
const src = fs.readFileSync('belle-cron/api/alert.js', 'utf8').split('\nexport default async function handler')[0];
fs.writeFileSync('/tmp/pickmod.mjs', src + '\nexport { pick, occ, ruleStrike };\n');
const { pick } = await import('/tmp/pickmod.mjs');
const now = new Date(); const et = new Date(now.toLocaleString('en-US', { timeZone: 'America/New_York' }));
const ymd = `${String(et.getFullYear()).slice(2)}${String(et.getMonth() + 1).padStart(2, '0')}${String(et.getDate()).padStart(2, '0')}`;
const spy = Number(process.env.SPY), spx = Number(process.env.SPX);
const cases = [
  ['SPXW', 'P', spx, 7210, 170, 0, 170], ['SPY', 'P', spy, 719, 60, 0, 100],
  ['SPXW', 'C', spx, 7275, 170, 0, 170], ['SPY', 'C', spy, 727, 60, 0, 100],
];
for (const [root, cp, price, k, mx, mn, nc] of cases) {
  try { const c = await pick(root, cp, price, ymd, k, mx, mn, nc, new Set()); console.log(root, cp, k, '->', JSON.stringify(c)); }
  catch (e) { console.log(root, cp, k, 'ERROR', String(e).slice(0, 300)); }
}
