// Carbon Sense static page. Reads the served JSON; all text from data is inserted with textContent.
const $ = (id) => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
const NS = 'http://www.w3.org/2000/svg';
const svg = (tag, attrs) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };
const STALE_DAYS = 45;
let D, G, sortKey = 'consumption_g_per_kwh', sortDir = -1;

function tile(parent, value, label) { const t = el('div', undefined, 'tile'); t.append(el('b', value), el('span', label)); parent.append(t); }

// The range band: a figure's low to high range drawn to one shared scale, with a tick at the figure itself.
function rangeBand({ v, lo, hi }) {
  const top = Math.max(100, Math.ceil(Math.max(...D.zones.map((z) => z.high)) / 100) * 100), pc = (x) => (Math.min(x, top) / top * 100).toFixed(1) + '%';
  const s = el('span', undefined, 'range'); s.setAttribute('aria-hidden', 'true');
  s.style.setProperty('--v', pc(v)); s.style.setProperty('--lo', pc(lo)); s.style.setProperty('--hi', pc(hi));
  return s;
}

function table(node, cols, rows, onRow, selected) {
  node.replaceChildren();
  const thead = el('thead'), tr = el('tr');
  cols.forEach((c) => {
    const th = el('th', undefined, c.num ? 'n' : '');
    if (c.sort) { const b = el('button', c.label); b.addEventListener('click', () => c.sort(c.key)); th.append(b); } else th.textContent = c.label;
    tr.append(th);
  });
  thead.append(tr); node.append(thead);
  const tb = el('tbody');
  rows.forEach((r) => {
    const row = el('tr'); if (selected && selected(r)) row.className = 'sel';
    cols.forEach((c) => {
      const v = c.get ? c.get(r) : r[c.key]; const td = el('td', v === null || v === undefined ? '–' : String(v), c.num ? 'n' : ''); td.dataset.label = c.label;
      const b = c.band && c.band(r); if (b) td.append(rangeBand(b));
      row.append(td);
    });
    if (onRow) { row.style.cursor = 'pointer'; row.addEventListener('click', () => onRow(r)); }
    tb.append(row);
  });
  node.append(tb);
}

function drawChart() {
  const zone = $('zone').value, h = D.hourly[zone];
  const days = +$('days').value, total = D.meta.hours;
  const maxFrom = Math.max(1, Math.floor(total / 24) - days + 1);
  $('from').max = maxFrom;
  const fromDay = Math.min(Math.max(1, +$('from').value || 1), maxFrom);
  const a = days >= 30 ? 0 : (fromDay - 1) * 24, b = days >= 30 ? total : Math.min(total, a + days * 24), n = b - a;
  const boxW = Math.round($('chart').clientWidth) || 1000, narrow = boxW < 620;
  const W = Math.max(300, boxW), H = narrow ? 260 : 340, m = { l: 44, r: narrow ? 10 : 150, t: 12, b: 46 };
  const ser = [h.consumption, h.marginal_up, h.high].map((s) => s.slice(a, b));
  const ymax = Math.max(50, Math.ceil(Math.max(...ser.flat()) / 100) * 100);
  const x = (i) => m.l + (i / (n - 1)) * (W - m.l - m.r), y = (v) => H - m.b - (v / ymax) * (H - m.t - m.b);
  const s = svg('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': `Hourly carbon intensity for ${zone}, grams of CO2 per kWh. The zone table below holds the numbers.` });
  for (let v = 0; v <= ymax; v += ymax / 4) {
    s.append(svg('line', { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v), stroke: 'var(--color-border-subtle)', 'stroke-width': 1 }));
    const t = svg('text', { x: m.l - 8, y: y(v) + 4, 'text-anchor': 'end' }); t.textContent = Math.round(v); s.append(t);
  }
  const unit = svg('text', { x: m.l, y: H - 4 }); unit.textContent = 'g CO2 per kWh · time in UTC'; s.append(unit);
  const dayStep = Math.max(1, Math.ceil((n / 24) / Math.max(2, Math.floor((W - m.l - m.r) / 64)))), step = 24 * dayStep;
  for (let i = 0; i < n; i += step) {
    const d = new Date((D.first_hour_unix + (a + i) * 3600) * 1000);
    const t = svg('text', { x: x(i), y: H - m.b + 16, 'text-anchor': 'start' }); t.textContent = d.toISOString().slice(5, 10); s.append(t);
  }
  const lo = h.low.slice(a, b), hi = ser[2], c = ser[0], mu = ser[1];
  const band = hi.map((v, i) => `${x(i)},${y(v)}`).concat(lo.map((v, i) => `${x(i)},${y(v)}`).reverse()).join(' ');
  s.append(svg('polygon', { points: band, fill: 'var(--color-data-range-fill)', opacity: 0.7 }));
  const line = (arr, col) => svg('polyline', { points: arr.map((v, i) => `${x(i)},${y(v)}`).join(' '), fill: 'none', stroke: col, 'stroke-width': 2, 'stroke-linejoin': 'round' });
  s.append(line(mu, 'var(--color-data-impact)'), line(c, 'var(--color-data-range)'));
  let y1 = y(c[n - 1]), y2 = y(mu[n - 1]);
  if (Math.abs(y1 - y2) < 16) { const mid = (y1 + y2) / 2; if (y1 <= y2) { y1 = mid - 8; y2 = mid + 8; } else { y1 = mid + 8; y2 = mid - 8; } }
  if (!narrow) [['Consumed here', y1], ['One extra kWh', y2]].forEach(([txt, yy]) => { const t = svg('text', { x: W - m.r + 8, y: yy + 4, class: 'lab' }); t.textContent = txt; s.append(t); });
  const hair = svg('line', { y1: m.t, y2: H - m.b, stroke: 'var(--color-text-muted)', 'stroke-width': 1, visibility: 'hidden' });
  s.append(hair);
  const box = $('chart'); box.replaceChildren(s);
  const tip = el('div', undefined, 'tip'); tip.style.display = 'none'; box.append(tip);
  const show = (i) => {
    i = Math.max(0, Math.min(n - 1, i));
    hair.setAttribute('x1', x(i)); hair.setAttribute('x2', x(i)); hair.setAttribute('visibility', 'visible');
    const d = new Date((D.first_hour_unix + (a + i) * 3600) * 1000);
    tip.replaceChildren(el('span', d.toISOString().slice(0, 16).replace('T', ' ') + ' UTC', 't'));
    [[c[i] + ' g', `consumed here (range ${lo[i]}–${hi[i]})`, 'k1'], [mu[i] + ' g', 'one extra kWh', 'k2']].forEach(([v, name, k]) => {
      const row = el('div'); row.append(el('i', undefined, 'key ' + k), el('b', v), document.createTextNode(' ' + name)); tip.append(row);
    });
    tip.style.display = 'block';
    const r = box.getBoundingClientRect(), px = (x(i) / W) * r.width;
    tip.style.left = Math.min(px + 12, r.width - tip.offsetWidth - 4) + 'px'; tip.style.top = '8px';
    box.dataset.i = i;
  };
  const at = (ev) => { const r = s.getBoundingClientRect(); return Math.round((((ev.clientX - r.left) / r.width) * W - m.l) / (W - m.l - m.r) * (n - 1)); };
  s.addEventListener('pointermove', (ev) => show(at(ev)));
  s.addEventListener('pointerleave', () => { tip.style.display = 'none'; hair.setAttribute('visibility', 'hidden'); });
  box.onkeydown = (ev) => { if (ev.key === 'ArrowRight' || ev.key === 'ArrowLeft') { show((+box.dataset.i || 0) + (ev.key === 'ArrowRight' ? 1 : -1)); ev.preventDefault(); } };
  const z = D.zones.find((r) => r.zone === zone);
  const origin = Object.entries(z.origin).slice(0, 4).map(([k, v]) => `${k} ${Math.round(v * 100)}%`).join(', ');
  $('zonefacts').textContent = `${zone}: produced at ${z.production_g_per_kwh} g, consumed at ${z.consumption_g_per_kwh} g (range ${z.low}–${z.high}), hourly ${z.hour_min}–${z.hour_max} g. One extra kWh: ${z.marginal_up_g_per_kwh} g. Data confidence grade ${z.confidence_grade}; ${Math.round(z.unobserved_share * 100)}% of its supply is not reported. Where its power physically came from: ${origin}.`;
  drawZones();
}

function drawZones() {
  const rows = [...D.zones].sort((p, q) => (p[sortKey] > q[sortKey] ? 1 : p[sortKey] < q[sortKey] ? -1 : 0) * sortDir);
  const sort = (k) => { sortDir = sortKey === k ? -sortDir : -1; sortKey = k; drawZones(); };
  const num = (key, label) => ({ key, label, num: true, sort });
  table($('zones'), [
    { key: 'zone', label: 'Zone', sort },
    { ...num('consumption_g_per_kwh', 'Consumed (range)'), get: (r) => `${r.consumption_g_per_kwh} (${r.low}–${r.high})`, band: (r) => ({ v: r.consumption_g_per_kwh, lo: r.low, hi: r.high }) },
    num('production_g_per_kwh', 'Produced'), num('lifecycle_g_per_kwh', 'Lifecycle'),
    num('marginal_up_g_per_kwh', 'One extra kWh'), num('storage_discharge_g_per_kwh', 'Storage discharge'),
    { key: 'import_share', label: 'Imported', num: true, sort, get: (r) => Math.round(r.import_share * 100) + '%' },
    { key: 'unobserved_share', label: 'Not reported', num: true, sort, get: (r) => (r.unobserved_share * 100).toFixed(1) + '%' },
    { key: 'confidence_grade', label: 'Grade', sort },
  ], rows, (r) => { $('zone').value = r.zone; drawChart(); window.scrollTo({ top: $('chart').offsetTop - 120, behavior: 'smooth' }); }, (r) => r.zone === $('zone').value);
}

function drawGaps() {
  const s = G.summary, t = $('gapsummary');
  tile(t, `${s.zones_modelled}`, 'zones modelled');
  tile(t, `${s.zones_not_modelled}`, 'zones with too little data to model');
  tile(t, (s.unobserved_generation_share * 100).toFixed(1) + '%', 'of all supply is not reported by the source');
  tile(t, Object.entries(s.grades).filter(([, v]) => v).map(([g, v]) => `${v}×${g}`).join(' ') || '–', 'confidence grades (A best)');
  table($('gapzones'), [
    { key: 'zone', label: 'Zone' }, { key: 'confidence_grade', label: 'Grade' },
    { label: 'Consumed (range)', num: true, get: (r) => (r.status === 'modelled' ? `${r.intensity_g_per_kwh} (${r.low}–${r.high})` : '–'), band: (r) => (r.status === 'modelled' ? { v: r.intensity_g_per_kwh, lo: r.low, hi: r.high } : null) },
    { label: 'Not reported', num: true, get: (r) => (r.unobserved_share === undefined ? '–' : (r.unobserved_share * 100).toFixed(1) + '%') },
    { label: 'From outside the model', num: true, get: (r) => (r.boundary_import_share === undefined ? '–' : (r.boundary_import_share * 100).toFixed(1) + '%') },
    { label: 'Why', get: (r) => r.reason || (r.status === 'modelled' ? 'default emission factors; see known gaps' : '') },
  ], G.zones);
  table($('knowngaps'), [{ key: 'gap', label: 'Gap' }, { key: 'effect', label: 'What it affects' }, { key: 'closes_with', label: 'What would close it' }], G.known_gaps);
  table($('assumptions'), [{ key: 'name', label: 'Assumed value' }, { key: 'value', label: 'Value', num: true }, { key: 'unit', label: 'Unit' }, { key: 'basis', label: 'Basis' }], G.assumptions);
  Object.entries(G.conventions).forEach(([k, v]) => $('conventions').append(el('li', `${k}: ${v}`)));
}

// ---- Try your own data: everything below runs in the browser; the file never leaves it ----
function parseMeter(text) {
  const n = D.meta.hours, sums = new Array(n).fill(0), seen = new Array(n).fill(false);
  let rows = 0, inside = 0;
  text.split(/\r?\n/).slice(1).forEach((line, i) => {
    if (!line.trim()) return;
    const [ts, val] = line.split(/[,;\t]/);
    let iso = (ts || '').trim().replace(' ', 'T');
    if (!/(Z|[+-]\d\d:?\d\d)$/.test(iso)) iso += 'Z';
    const t = Date.parse(iso), v = Number(val);
    if (Number.isNaN(t) || !Number.isFinite(v) || (val || '').trim() === '') throw new Error(`Line ${i + 2} cannot be read: "${line.slice(0, 40)}"`);
    if (v < 0) throw new Error(`Line ${i + 2} is negative. Report use and export in separate files.`);
    rows += 1;
    const h = Math.floor((t / 1000 - D.first_hour_unix) / 3600);
    if (h >= 0 && h < n) { sums[h] += v; seen[h] = true; inside += 1; }
  });
  if (!rows) throw new Error('The file has no data rows. Expected a header line, then time,kWh.');
  if (!inside) throw new Error(`No reading falls inside the period shown (${D.meta.window_start.slice(0, 10)} onwards).`);
  return { sums, seen };
}

function ownResult(zone, mode, sums, seen) {
  const h = D.hourly[zone];
  let kwh = 0, hours = 0, loc = 0, lo = 0, hi = 0, avgSum = 0, marg = 0;
  for (let i = 0; i < sums.length; i++) {
    if (!seen[i]) continue;
    hours += 1; kwh += sums[i]; avgSum += h.consumption[i];
    loc += sums[i] * h.consumption[i]; lo += sums[i] * h.low[i]; hi += sums[i] * h.high[i]; marg += sums[i] * h.marginal_up[i];
  }
  const avg = avgSum / hours;
  return { mode, zone, kwh, hours, kg: loc / 1000, lowKg: lo / 1000, highKg: hi / 1000, avgFactor: avg, avgKg: kwh * avg / 1000, margKg: marg / 1000 };
}

function showOwn(r) {
  const t = $('owntiles'); t.replaceChildren(); $('ownerror').hidden = true;
  const kg = (x) => (Math.abs(x) >= 10000 ? (x / 1000).toLocaleString('en', { maximumFractionDigits: 1 }) + ' t' : Math.round(x).toLocaleString('en') + ' kg');
  tile(t, Math.round(r.kwh).toLocaleString('en') + ' kWh', `${r.mode === 'use' ? 'used' : 'generated'} in ${r.hours} hours with readings`);
  if (r.mode === 'use') {
    tile(t, kg(r.kg), `CO2 footprint, hour by hour (range ${kg(r.lowKg)} to ${kg(r.highKg)})`);
    tile(t, Math.round(r.kg * 1000 / r.kwh) + ' g', 'per kWh you used');
    tile(t, kg(r.avgKg), `what one average factor (${Math.round(r.avgFactor)} g) would have said`);
    const d = r.kg - r.avgKg;
    $('ownnote').textContent = `${r.zone}. Your timing ${d >= 0 ? 'adds' : 'saves'} ${kg(Math.abs(d))} compared with using one average factor: you used ${d >= 0 ? 'more' : 'less'} of your power in the hours when the grid was dirtier. Preliminary estimate; footprint only.`;
  } else {
    tile(t, kg(r.margKg), 'CO2 avoided on the grid (impact, marginal rate)');
    tile(t, Math.round(r.margKg * 1000 / r.kwh) + ' g', 'avoided per kWh generated');
    tile(t, kg(r.kg), 'what the average-factor method would claim');
    $('ownnote').textContent = `${r.zone}. An impact statement, not a tradable credit, and never subtracted from a footprint. Valid for plants below 1% of the zone's demand. Own emissions of the plant are taken as zero. Preliminary estimate.`;
  }
  t.dataset.ready = '1';
}

function runOwn(text) {
  try { const { sums, seen } = parseMeter(text); showOwn(ownResult($('zone').value, $('mode').value, sums, seen)); }
  catch (e) { $('owntiles').replaceChildren(); $('ownnote').textContent = ''; $('ownerror').textContent = e.message; $('ownerror').hidden = false; }
}

function exampleFactory() {            // a made-up two-shift factory: 120 kWh an hour from 05:00 to 21:00 UTC, 45 kWh otherwise
  const rows = ['time_utc,kwh'];
  for (let i = 0; i < D.meta.hours; i++) {
    const d = new Date((D.first_hour_unix + i * 3600) * 1000), hr = d.getUTCHours();
    rows.push(`${d.toISOString().slice(0, 16)}Z,${hr >= 5 && hr < 21 ? 120 : 45}`);
  }
  return rows.join('\n');
}

function wireOwn() {
  let last = null;
  $('file').addEventListener('change', async (e) => { const f = e.target.files[0]; if (f) { last = await f.text(); runOwn(last); } });
  $('sample').addEventListener('click', () => { $('mode').value = 'use'; last = exampleFactory(); runOwn(last); });
  ['mode', 'zone'].forEach((id) => $(id).addEventListener('change', () => { if (last) runOwn(last); }));
}

async function main() {
  const [d, g, log] = await Promise.all([fetch('data/carbon.json').then((r) => r.json()), fetch('data/gaps.json').then((r) => r.json()), fetch('data/evidence_log.jsonl').then((r) => r.text())]);
  D = d; G = g;
  const end = new Date((D.first_hour_unix + D.meta.hours * 3600) * 1000), age = Math.round((Date.now() - end) / 864e5);
  $('stale').textContent = `Showing ${D.meta.window_start.slice(0, 10)} to ${end.toISOString().slice(0, 10)} (${D.meta.state}; built ${D.meta.generated_at.slice(0, 10)}).` + (age > STALE_DAYS ? ` This data is ${age} days old.` : '');
  $('stale').classList.toggle('stale', age > STALE_DAYS);
  const s = D.system, t = $('tiles');
  tile(t, `${s.average_g_per_kwh} g`, 'average CO2 per kWh generated');
  tile(t, `${s.marginal_up_g_per_kwh} g`, 'CO2 from one extra kWh used (marginal)');
  tile(t, `${s.zones}`, 'zones traced together, every hour');
  tile(t, `${s.emissions_kt.toLocaleString('en')} kt`, 'CO2 emitted and assigned, gram for gram');
  D.zones.map((z) => z.zone).sort().forEach((z) => $('zone').append(el('option', z)));
  $('zone').value = D.zones.some((z) => z.zone === 'Germany') ? 'Germany' : D.zones[0].zone;
  ['zone', 'days', 'from'].forEach((id) => $(id).addEventListener('change', drawChart));
  let lastW = 0, timer; window.addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => { const w = $('chart').clientWidth; if (w !== lastW) { lastW = w; drawChart(); } }, 150); });
  drawChart(); drawGaps(); wireOwn();
  const last = log.trim().split('\n').filter(Boolean).map((l) => JSON.parse(l)).pop();
  const a = D.audit.find((r) => r.horizon_hours === 24);
  $('verify').textContent = `Conservation: carbon in ${s.carbon_in_kt} kt, assigned ${s.carbon_assigned_kt} kt, storage change ${s.storage_stock_change_kt} kt; worst hourly error ${s.conservation_residual.toExponential(1)}. Independent check of the marginal rate: ${a ? a.avoided_g_per_kwh_vre.toFixed(0) + ' ± ' + a.avoided_g_per_kwh_vre_se.toFixed(0) : 'n/a'} g per kWh measured day to day, against ${s.marginal_up_g_per_kwh} g from the reference calculation. Result fingerprint ${D.meta.payload_sha256.slice(0, 16)}…, evidence log entry ${last.seq}, root ${last.hash.slice(0, 16)}…. Method ${D.meta.method_version}.`;
  $('source').textContent = `Source: ${D.meta.source}. Unit: ${D.meta.unit}. Numbers are preliminary estimates, not official figures.`;
}
main().catch((e) => { $('stale').textContent = 'Could not load data: ' + e.message; });
