// Belle timer (Titi, Oct 26): GitHub's own clock started jobs hours late, so Vercel's clock starts them instead.
// Vercel calls /api/kick?job=NAME on the schedules in vercel.json and sends Authorization: Bearer CRON_SECRET.
// Each job checks its own time window, so an extra start just exits. No Discord posts here.
const JOBS = {
  orb: { wf: 'belle-orb.yml', inputs: {} },
  eodbots: { wf: 'eod-bots.yml', inputs: {} },   // Dec 10 (Titi): Ella 14:30, Eden 15:00, Esme 15:50 (GitHub's own timer never fired)
  gex: { wf: 'gex-dash.yml', inputs: {} },   // Dec 15: GitHub's own clock is unreliable, the gamma read must be in before 09:30 ET
  gex10: { wf: 'gex-dash.yml', inputs: { live: '1' } },   // Dec 17 (Titi): new GEX levels and post 30 minutes after the open (10:00 ET)
  targets: { wf: 'tp-watch.yml', inputs: {} },   // Dec 31 (Titi): the locked TP1 to TP5 at 10:00 and 14:00 ET, to Pearl's chat
  stall: { wf: 'belle-stall.yml', inputs: {} },
  eod: { wf: 'belle-eod.yml', inputs: { force: '0' } },
  nora: { wf: 'nora.yml', inputs: { force: '0' } },
  harper: { wf: 'harper.yml', inputs: { force: '0' } },
  sage_am: { wf: 'sage.yml', inputs: { part: 'am' } },   // Nov 10: GitHub's own clock skipped most Sage runs
  sage_pm: { wf: 'sage.yml', inputs: { part: 'pm' } }
};

export default async function handler(req, res) {
  if (!process.env.CRON_SECRET || req.headers.authorization !== `Bearer ${process.env.CRON_SECRET}`) {
    return res.status(401).json({ ok: false, error: 'not authorized' });
  }
  if (!process.env.GITHUB_TOKEN) {
    return res.status(500).json({ ok: false, error: 'GITHUB_TOKEN is not set in Vercel' });
  }
  const job = JOBS[String(req.query.job || '')];
  if (!job) return res.status(400).json({ ok: false, error: 'unknown job' });
  const r = await fetch(`https://api.github.com/repos/thetrinmillenia/belle-backtest/actions/workflows/${job.wf}/dispatches`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${process.env.GITHUB_TOKEN.trim()}`,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'belle-cron'
    },
    body: JSON.stringify({ ref: 'main', inputs: job.inputs })
  });
  const body = await r.text();
  return res.status(r.status === 204 ? 200 : 502).json({ ok: r.status === 204, job: req.query.job, github: r.status, body });
}
