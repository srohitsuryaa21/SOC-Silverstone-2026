import {$, get, num, scatter, line, group, esc} from './kit.js';
import {corr, fit} from './model.js';

const D = await get('data.json');
const SES = {all:'All', SQ:'Sprint qualifying', S:'Sprint', R:'Race'}, FULL = {...SES, Q:'Qualifying'};
const TYRE = {SOFT:'var(--s1)', MEDIUM:'var(--s2)', HARD:'var(--s3)'};
let ses = 'all', drv = '', pick = D.stints.find(s => s[0] === 'R' && s[2] === 'HAM') ?? D.stints[0];
$('#drv').innerHTML = '<option value="">Everyone</option>' + [...new Set(D.stints.map(s => s[2]))].sort().map(d => `<option>${d}</option>`).join('');
$('#key').innerHTML = [...new Set(D.stints.map(s => s[4]))].map(t => `<span><i class="sw" style="background:${TYRE[t] ?? 'var(--s5)'}"></i>${t.toLowerCase()} tyres</span>`).join('');

function draw() {
  group($('#ses'), Object.entries(SES), ses, v => { ses = v; draw(); });
  const calm = $('#calm').checked, ok = s => (ses === 'all' || s[0] === ses) && (!drv || s[2] === drv) && (!calm || Math.abs(s[6]) <= 1);
  const on = D.stints.filter(ok), r = corr(on.map(s => s[8]), on.map(s => s[6]));
  $('#r').textContent = on.length > 2 ? num(r, 2).replace('-', '−') : '–';
  $('#rsay').textContent = on.length > 2 ? `${on.length} stints. ${Math.abs(r) < .2 ? 'Practically no link.' : `A ${Math.abs(r) < .4 ? 'weak' : 'moderate'} link: faster on the straights went with ${r > 0 ? 'more' : 'less'} time lost per lap.`}` : 'Too few stints to compare.';
  const xs = D.stints.map(s => s[8]), ys = calm ? [-1.1, 1.1] : [Math.min(...D.stints.map(s => s[6])) - .5, Math.max(...D.stints.map(s => s[6])) + .5], x = [Math.min(...xs) - 2, Math.max(...xs) + 2];
  const l = on.length > 2 ? fit(on.map(s => s[8]), on.map(s => s[6])) : null, at = v => l.a + l.b * v, ex = on.map(s => s[8]);
  scatter($('#dots'), {x, y:ys, xFmt:v => num(v) + ' km/h', yFmt:v => (v > 0 ? '+' : '') + num(v, calm ? 1 : 0) + ' s', label:'Speed against tyre wear', cols:['Stint','Tyres','Laps','Speed km/h','Seconds per lap'],
    line:l && [[Math.min(...ex), at(Math.min(...ex))], [Math.max(...ex), at(Math.max(...ex))]],
    pts:D.stints.map(s => ({x:s[8], y:Math.max(ys[0], Math.min(ys[1], s[6])), r:4 + Math.sqrt(s[5]) * .8, color:TYRE[s[4]] ?? 'var(--s5)', on:ok(s), pick:s === pick, s, tip:`<b>${esc(s[2])}, ${esc(s[1])}</b>${FULL[s[0]]}, stint ${s[3]}<br>${num(s[8], 1)} km/h · ${s[6] > 0 ? '+' : ''}${num(s[6], 3)} s per lap`, row:[`${s[2]} ${s[0]} ${s[3]}`, s[4].toLowerCase(), s[5], num(s[8], 1), num(s[6], 3)]})),
    onPick:p => { pick = p.s; draw(); }});
  const [S, team, d, st, tyre] = pick, laps = D.laps.filter(q => q[0] === S && q[2] === d && q[4] === st);
  const clean = laps.filter(q => !q[8]), t = laps.map(q => q[7]), lo = Math.min(...t), hi = Math.min(Math.max(...t), lo + 25);
  $('#st').textContent = `${d}, ${team} · ${FULL[S]}, stint ${st}`;
  $('#sts').textContent = `${pick[5]} laps counted on ${tyre.toLowerCase()} tyres · ${pick[6] > 0 ? 'losing' : 'gaining'} ${num(Math.abs(pick[6]), 3)} s per lap`;
  const time = v => `${Math.floor(v / 60)}:${num(v % 60, 1).padStart(4, '0')}`, tl = laps.map(q => q[6]);
  line($('#laps'), {left:58, x:[Math.min(...tl) - .3, Math.max(...tl) + .3], y:[Math.max(0, lo - 1), hi + 1], xTicks:[...new Set(tl)].filter((_, i, a) => i % Math.ceil(a.length / 20) === 0).map(v => [v, v]), xTitle:'Laps on this set of tyres', yFmt:time, tipY:v => time(v), tipX:v => `Tyre age ${v} laps`, label:'Lap times in this stint',
    series:[{name:'Lap time', color:TYRE[tyre] ?? 'var(--s5)', dots:true, pts:laps.map(q => [q[6], Math.min(hi + .8, q[7]), q[8] ? '#5b5850' : undefined])},
      ...(clean.length > 1 ? [{name:'Trend', color:'var(--s4)', dash:true, pts:clean.map(q => [q[6], pick[7] + pick[6] * q[6]])}] : [])]});
}
$('#drv').onchange = e => { drv = e.target.value; const s = D.stints.find(s => s[2] === drv && (ses === 'all' || s[0] === ses)); if (s) pick = s; draw(); };
$('#calm').onchange = draw; draw();
