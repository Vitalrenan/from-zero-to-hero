/* Uses the real pages with the real study server: every screen in 3 languages and 4 widths, a student who studies for 10 days, with exams and the gym,
   one who studies in focus blocks, one who trains in the gym, and what once went wrong.
   node dev/site/check.mjs gym        only one of the parts: screens, student, focus, gym, care. All of them need several minutes: better side by side, one call for each
   node dev/site/check.mjs screens dark        the same screens in the dark colours
   MASTERY_COURSES='{"en": "C:/folder of a course"}' node dev/site/check.mjs student        the same student in another course */
import { open } from '../browser.mjs';
import { servers } from './shots.mjs';

const [part, theme] = process.argv.slice(2);
const start = Date.now(), problems = new Set(), widths = [360, 700, 960, 1280], langs = ['en', 'es', 'pt-BR'];
let screens = 0, steps = 0;
/** The clock of the page can jump, and the server jumps with it: nobody waits 12 minutes for a test. It stays like this when the next page opens. */
const TIME = `{ let plus = 0; try { plus = Number(sessionStorage.getItem('plus')); } catch {}
  const D = Date, now = performance.now.bind(performance); performance.now = () => now() + plus;
  window.Date = class extends D { constructor(...a) { if (a.length) super(...a); else super(D.now() + plus); } static now() { return D.now() + plus; } };
  const ask = window.fetch; let open = 0; window.fetch = (...a) => { open++; return ask(...a).finally(() => { open--; }); };
  window.quiet = async () => { while (open) await new Promise(r => setTimeout(r, 2)); };        // half a minute passes only when the server has heard everything
  window.skip = s => { plus += s * 1000; sessionStorage.setItem('plus', plus); Clock.tick(); return quiet(); }; }`;
const DRAWN = `document.querySelector('.chart') && new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))`;      // a chart is drawn again for every new width
const bad = (where, text) => problems.add(`${where}: ${text}`);
setTimeout(() => { console.log([...problems].join('\n'), 'stopped after 200 seconds'); process.exit(1); }, 200000).unref();

/** Runs in the page: what is too wide, too small, too pale, cut, or one on top of the other? */
function look() {
  const out = [], site = document.querySelector('.site'), W = document.documentElement.clientWidth;
  const seen = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && !e.closest('.hide, [hidden]'); };
  const name = e => (e.className?.baseVal ?? e.className ?? '') + ' "' + (e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 40) + '"';
  const rgb = c => c.match(/[\d.]+/g).map((v, i) => i < 3 && c.startsWith('color(srgb') ? v * 255 : Number(v));                        // a mixed colour comes as color(srgb 0.9 0.8 0.7)
  const light = c => c.slice(0, 3).map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
  const behind = e => {                                                    // the colour behind a text
    for (; e; e = e.parentElement) {
      const s = getComputedStyle(e), c = rgb(s.backgroundColor);
      const full = c => c.length === 3 || c[3] === 1, fade = s.backgroundImage.includes('gradient') && s.backgroundImage.match(/rgba?\([^)]+\)/g).map(rgb).find(full);      // a line that fades in begins with no colour
      if (fade) return fade;
      if (full(c)) return c;
    }
    return [255, 255, 255];
  };
  if (document.documentElement.scrollWidth > W) out.push('the page is wider than the window: ' + document.documentElement.scrollWidth);
  for (const e of site.querySelectorAll('*')) {
    if (!seen(e) || e.closest('svg') && e.tagName !== 'svg') continue;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e), size = parseFloat(s.fontSize);
    if ((r.right > W + 1 || r.left < -1) && !e.closest('.hero, .mapbox, .formula > *, .gridbox > *, .scroll > *, .papers > *')) out.push('outside of the window: ' + e.tagName + ' ' + name(e));
    if (e.matches('button, a, summary, textarea, select, input') && (r.height < 40 || r.width < 40)) out.push('small button: ' + name(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height));
    if (e.matches('button') && !(e.textContent.trim() || e.getAttribute('aria-label'))) out.push('button without a name');
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    if (size < 14) out.push('small letters: ' + name(e));
    if (e.scrollWidth > e.clientWidth + 1 && s.display !== 'inline' && s.textOverflow !== 'ellipsis' && !e.closest('.numbers')) out.push('text wider than its box: ' + name(e));
    const [a, b] = [light(rgb(s.color)), light(behind(e))].sort((x, y) => y - x), contrast = (a + .05) / (b + .05);
    if (contrast < (size >= 24 || size >= 18.6 && s.fontWeight >= 700 ? 3 : 4.5) && !e.closest(':disabled')) out.push('letters too pale: ' + name(e) + ' ' + contrast.toFixed(1));
  }
  for (const t of site.querySelectorAll('.map .kt text')) if (seen(t) && t.getBBox().width > 142) out.push('name too long for the map: ' + t.textContent + ' ' + Math.round(t.getBBox().width));
  for (const m of site.querySelectorAll('svg.map')) if (seen(m) && 14.5 * m.getBoundingClientRect().width / m.viewBox.baseVal.width < 12.4) out.push('small letters in the map');
  const days = (n, most) => Array.from({ length: n }, (_, i) => ({ day: new Date(Date.UTC(2027, 0, 4) - (n - 1 - i) * 864e5).toISOString().slice(0, 10), n: Math.round(most * (i + 1) / n) }));
  const chart = (box, what) => {                                           // the letters fill about half of the height of their line
    const t = [...box.querySelectorAll('text')].map(e => [e.textContent, e.getBoundingClientRect()]), edge = box.getBoundingClientRect();
    t.forEach(([a, r], i) => {
      if (r.left < edge.left - 1 || r.right > edge.right + 1) out.push(`${what}: "${a}" stands outside`);
      for (const [b, q] of t.slice(i + 1)) if (r.left < q.right && q.left < r.right && Math.abs(r.top + r.bottom - q.top - q.bottom) < (r.height + q.height) * .56) out.push(`${what}: "${a}" and "${b}" lie on each other`);
    });
  };
  for (const box of [...site.querySelectorAll('.chart')].filter(seen)) {
    chart(box, 'chart');
    const k = Object.keys(App.d.kts)[0], c = Pages.gym.o?.curves[Pages.gym.pick] ?? Pages.gym.x?.curve, bend = (from, to, a, b) => Array.from({ length: 9 }, (_, i) => [from + (to - from) * i / 8, a + (b - a) * i / 8]);
    if (site.dataset.page === 'index' && !box.closest('.memory')) for (const [n, most] of [[1, 0], [8, 4], [36, 12], [60, 40], [120, 97], [800, 250], []]) {      // a short and a long history. The last one is the real one again
      Pages.dashboard.chart(box, n ? days(n, most) : App.d.dash.growth, most ?? Object.keys(App.d.kts).length);
      chart(box, `chart of ${n ?? 'the'} days`);
    }
    if (site.dataset.page === 'gym' && c) for (const [past, to, a, b, wait] of [[0, 7, 1, .9, 1], [-.2, 7, .02, 0, 0], [-1, 7, .5, .4, 2], [-9, 12, .99, .7, 9], [-45, 60, .3, .1, 57], [-400, 33, .75, .6, 30], []]) {
      Curve.draw(box, k, to ? { past: bend(past, 0, 1, a), next: bend(0, to, a, b), without: bend(0, to, a, b / 2), marks: bend(past, 0, 1, a).map(([t, p], i) => [t, p, i % 2, i % 3 && 1 - i % 2]), review: [wait, (a + b) / 2], part: .6 } : c);
      chart(box, `curve of ${past ?? 'the'} days`);
    }
  }
  const road = site.querySelector('.way .base');
  if (road) {
    const texts = [...site.querySelectorAll('.stop:not(.here) .about :is(h3, p, .btn, li, .dots svg)')].filter(seen);
    const half = parseFloat(getComputedStyle(road).strokeWidth) / 2, box = site.querySelector('.road').getBoundingClientRect(), all = road.getTotalLength(), points = [];
    for (let i = 0; i < all; i += 6) { const p = road.getPointAtLength(i); points.push([p.x + box.left, p.y + box.top]); }
    for (const e of texts) {
      const range = document.createRange();
      range.selectNodeContents(e);
      for (const r of e.matches('.btn, svg') ? [e.getBoundingClientRect()] : range.getClientRects()) {
        if (points.some(([x, y]) => x + half > r.left + 1 && x - half < r.right - 1 && y > r.top && y < r.bottom)) out.push('the road runs over ' + name(e));
      }
    }
    if (!all) out.push('no road');
  }
  const green = [...(site.querySelector('dialog[open]') ?? site).querySelectorAll('.btn:not(.light, :disabled)')].filter(seen);
  if (green.length > 1 && site.dataset.page !== 'journey') out.push('more than one green button: ' + green.map(b => b.innerText.trim()).join(' / '));      // on the journey every stop has its own
  const broken = /\*\*|undefined|null|NaN|\[object|\{\w+\}/.exec(site.innerText);
  if (broken) out.push('broken text: ' + site.innerText.slice(Math.max(0, broken.index - 30), broken.index + 30));
  return out;
}
const LOOK = `(${look})()`;

/** Runs in the page: much longer names than a good course has. Nothing may break. */
function stretch() {
  const more = ' e a internacionalização das telecomunicações', long = (o, ...keys) => keys.forEach(k => { if (typeof o[k] === 'string') o[k] += more; }), d = App.d;
  long(d, 'name', 'goal');
  Object.values(d.kts).forEach((k, i) => { long(k, 'name'); if (i % 5 === 0) k.name = 'Pneumoultramicroscopicossilicovulcanoconiose ' + i; });
  for (const m of d.modules) { long(m, 'title', 'line'); m.classes.forEach(x => long(x, 'title', 'line')); }
  for (const s of App.lesson?.steps ?? []) { long(s, 'title', 'idea', 'done'); if (s.world) long(s.world, 'name', 'text'); if (s.q) { long(s.q, 'q'); for (const k of ['options', 'left']) if (s.q[k]) s.q[k] = s.q[k].map(x => x + more); } }
  for (const q of Pages.exams.paper?.questions ?? []) { long(q, 'q'); if (q.options) q.options = q.options.map(o => o + more); }
  for (const a of Pages.exams.result?.answers ?? []) { long(a, 'q', 'why'); a.right = a.right.map(x => x + more); }
  for (const x of Pages.review.list ?? []) { long(x.q, 'q'); if (x.q.options) x.q.options = x.q.options.map(o => o + more); }
  const g = Pages.gym.x;
  if (g?.question) { long(g.question, 'q'); if (g.question.options) g.question.options = g.question.options.map(o => o + more); }
  if (g?.error?.q) { long(g.error, 'q', 'why'); for (const k of ['yours', 'right']) g.error[k] = g.error[k].map(x => x + more); }
  if (Pages.gym.page) long(Pages.gym.page, 'title', 'idea');
  if (Pages.block.x?.id) Object.assign(Pages.block.x, { active: 3599, longest: 3599, extra: 3599, won: Object.keys(d.kts).slice(0, 2), kts: Object.keys(d.kts) });
}

/** Runs in the page: mistakes on purpose. Every kind must be found, or this check is worth nothing. */
function plant() {
  document.querySelector('.site').innerHTML = `<p style="color:var(--line)">pale</p><p style="font-size:11px">small</p><button style="width:20px;height:20px;padding:0">x</button><button style="width:50px;height:50px"></button>
    <p style="width:60px;white-space:nowrap">much too long for this box</p><p style="position:absolute;left:3000px">far</p><p>{name} undefined</p>
    <svg class="map" viewBox="0 0 200 60" width="100"><g class="kt"><text style="font-size:40px">Much too long a name</text></g></svg>
    <div class="chart"><svg><text x="40" y="60">23 nov</text><text x="70" y="60">30 nov</text><text x="-60" y="90">far</text></svg></div>
    <div class="road"><svg class="way" width="300" height="100"><path class="base" d="M650 0L650 300"/></svg><div class="stop"><div class="about"><h3>under the road, under the road</h3></div></div></div>
    <button class="btn">one way</button><button class="btn">another way</button>`;
}
const PLANTED = ['letters too pale', 'small letters:', 'small button', 'button without a name', 'text wider', 'outside of the window', 'wider than the window', 'broken text',
  'name too long for the map', 'small letters in the map', 'lie on each other', 'stands outside', 'the road runs over', 'more than one green button'];

let s;
async function browser(name, work, calm = false) {
  const b = await open();
  try {
    const p = await b.page('about:blank', { calm });
    await work(p);
    p.errors.forEach(e => bad(`${name} code`, e));
    p.requests.filter(r => !r.startsWith('http://127.0.0.1:')).forEach(r => bad(`${name} network`, r));
  } catch (e) { bad(`${name} stopped`, e.stack); } finally { await b.close(); }
}

/** Every page of the site, every step of every class, in every width. */
const everyScreen = lang => async p => {
  const look = async where => {
    if (theme) await p.run(`paint('${theme}')`);
    for (const width of widths) {
      screens++;
      await p.size(width, width < 600 ? 760 : 860);
      await p.wait(60);
      await p.run(DRAWN);
      for (const x of await p.run(LOOK)) bad(`${lang} ${width} ${where}`, x);
    }
  };
  const missing = `[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src)`;
  for (const [kind, page, at] of [['', 'index'], ['-new', 'index'], ['', 'journey'], ['-new', 'journey'], ['', 'review'], ['-new', 'review'], ['', 'gym'], ['-new', 'gym'], ['', 'exams'], ['', 'exams.html#M01', 1], ['', 'exams.html#M01', 8], ['', 'exams.html#M01-exam1/1']]) {
    await p.go(`${s.urls[lang + kind]}${page.includes('#') ? page : page + '.html'}`);
    let there = false;
    for (let i = 0; i < 60 && !there; i++) { there = await p.run(`!!document.querySelector('.site').children.length`); if (!there) await p.wait(50); }
    if (!there) { bad(`${lang} ${page}`, 'empty'); continue; }
    if (at) { await p.run(`Pages.exams.at = ${at}; Start.show()`); }
    await look(page + kind + (at ?? ''));
    if (kind) continue;
    await p.run(`(${stretch})(); Start.show()`);
    await look(`${page} long names`);
  }
  const classes = await p.run(`allClasses().map(c => c.id)`);
  const open = async (page, kind = '') => { await p.go(`${s.urls[lang + kind]}${page.includes('#') ? page : page + '.html'}`); for (let i = 0; i < 60 && !await p.run(`!!document.querySelector('.site').children.length`); i++) await p.wait(50); };
  const over = 'Focus.time = Focus.b.planned; Focus.mark()', many = `(${stretch})(); Start.show()`;
  /* the gym with everything that can stand there: a question, the material with an error, the base of another concept, a concept that was mastered now, enough for today */
  const [k, other] = await p.run('Object.keys(App.d.kts)'), gym = (view, x) => p.run(`Object.assign(Pages.gym, { view: '${view}', helped: ${view !== 'quiz'} }); Object.assign(Pages.gym.x, ${JSON.stringify(x)}); Start.show()`);
  const result = { now: .994, before: .87, free: [true, true], practice: [], next: '2027-02-26', hope: .97, won: true, later: false };
  await open(`gym.html#${k}`); await gym('quiz', { why: 'base', for: other }); await look('gym: a question');
  await p.run(`Pages.gym.pageOf('${k}').then(page => { Pages.gym.page = page; })`);
  await gym('material', { error: { day: '2026-12-27', place: 'exam', q: 'What is 1.01^24?', yours: ['H_2O', 'two'], right: ['one', 'three'], why: 'A reason.', other, compare: true } }); await look('gym: the material');
  await p.run(many); await look('gym: the material, long names');
  for (const [name, x] of [['mastered', result], ['trained', { ...result, before: null, next: '2026-12-29', free: [false], practice: [true, false, true], won: false }], ['enough', { ...result, free: [], practice: [false, false, false, false], won: false, later: true }], ['nothing left', { ...result, before: null, free: [], won: false }]]) { await gym('end', { question: null, result: x }); await look(`gym: ${name}`); }
  await p.run(many); await look('gym: the end, long names');
  await open('gym'); await p.run(`document.querySelector('[data-how]').click()`); await look('gym: how it is measured'); await p.run(`document.querySelector('dialog').close(); document.querySelector('[data-all]')?.click()`); await look('gym: all concepts');
  await open('index'); await p.run(`conceptSheet('${k}'); 0`); for (let i = 0; i < 60 && !await p.run(`!!document.querySelector('dialog .chart svg')`); i++) await p.wait(50); await look('the window of a concept');
  /* a focus block: the question, the line at the top, the small window, the end of the time, the page after it */
  await open('index');
  await p.run(`document.querySelector('[data-pick="720"]').click()`); await look('12 minutes are chosen');
  await p.run(many); await look('12 minutes are chosen, long names');
  await p.run(`api('block', { do: 'start', seconds: 420 }).then(r => api('block', { do: 'go', id: r.open.id, active: 100, seq: 1, tab: 'x', place: { class: allClasses()[0].id, page: 2 } }))`);
  await open('index'); await look('an open block'); await p.run(many); await look('an open block, long names');
  await open('review'); await look('a review in a block');
  await p.run(`document.querySelector('[data-focus="pause"]').click()`); await look('a pause'); await p.run(`document.querySelector('dialog').close(); document.querySelector('[data-focus="clock"]').click()`); await look('a hidden clock');
  await p.run(`document.querySelector('[data-focus="clock"]').click(); ${over}`); await look('the time is over');
  await p.run('Pages.review.at = 99; Pages.review.asked = 1; Start.show()'); await look('the end of the review, the time is over');
  await p.run('Focus.time = 0; Start.show()'); await look('the end of the review in a block');
  await open('gym'); await look('the gym in a block'); await p.run(over); await look('the gym, the time is over');
  await open(`gym.html#${k}`); await look('gym: a question in a block'); await gym('end', { question: null, result }); await p.run(over); await look('gym: the end, the time is over');
  await open(classes[0]);
  for (const step of ['page', 'exercise', 'finish']) { await p.run(`Pages.class.at = App.lesson.steps.findIndex(s => s.kind === '${step}'); Focus.time = 100; Start.show()`); await look(`${step} in a block`); await p.run(over); await look(`${step}, the time is over`); }
  await p.run(`${many}; Pages.class.at = 1; Start.show()`); await look('the time is over, long names');
  await p.run(`api('block', { do: 'end', id: Focus.b.id, active: 300, seq: 99, tab: 'x' })`);
  await open('block'); await look('a part of a block'); await p.run(many); await look('a block, long names');
  await p.run(`document.querySelector('[data-break]').click()`); await look('a break'); await p.run(`document.querySelector('[data-skip]').click()`); await look('the next block');
  await open('block', '-new'); await look('no block yet');
  for (const c of classes) {
    await p.go(`${s.urls[lang]}${c}.html`);
    for (let i = 0; i < 60 && !await p.run(`!!document.querySelector('.site').children.length`); i++) await p.wait(50);
    const n = await p.run('App.lesson.steps.length');
    for (let i = 0; i < n; i++) {
      await p.run(`Pages.class.at = ${i}; Start.show()`);
      await look(`${c} step ${i + 1}`);
      await p.run('Promise.all([...document.images].map(i => i.decode().catch(() => 0)))');
      for (const x of await p.run(missing)) bad(`${lang} ${c}`, `no image: ${x}`);
    }
    if (c === classes[1]) {
      await p.run(`(${stretch})()`);
      for (let i = 0; i < n; i++) { await p.run(`Pages.class.at = ${i}; Start.show()`); await look(`${c} step ${i + 1} long names`); }
      if (lang === 'en') { await p.run(`(${plant})()`); const found = (await p.run(LOOK)).join('\n'); for (const x of PLANTED) if (!found.includes(x)) bad('this check is blind for', x); }
    }
  }
};

/** Focus blocks: the three lengths to the second, pauses, a closed window, an open question at the end, the break, and the goal of the day. */
const focus = lang => async p => {
  await p.before(TIME);
  const url = s.urls[lang + '-focus'];
  const say = what => p.run(`dispatchEvent(new Event('${what}')); quiet()`), pass = async seconds => { await p.run('quiet()'); await ask('clock', { plus: seconds }); await p.run(`skip(${seconds})`); };
  /** The student works, and somebody touches the mouse every 30 seconds. */
  const work = async seconds => { for (; seconds > 0; seconds -= 30) { await pass(Math.min(30, seconds)); await say('wheel'); } };
  const { ask, is, text, has, click, arrive, answer } = hands(p, url, lang, work);
  const near = (what, got, want, by = 3) => { steps++; if (!(Math.abs(got - want) <= by)) bad(`${lang} ${what}`, `expected about ${want}, got ${got}`); };
  const looks = async where => { for (const w of [390, 1280]) { await p.size(w, 800); await p.run(DRAWN); for (const x of await p.run(LOOK)) bad(`${lang} ${w} ${where}`, x); } };
  const day = n => ask('clock', { at: `2027-01-0${n}T10:00:00` }), left = () => p.run('Focus.left'), dash = () => ask('state').then(d => d.dash.block);
  const begin = async n => { await p.go(url); await arrive('[data-ask]'); await click(`[data-pick="${n}"]`); await is('chosen', `document.querySelector('[data-pick="${n}"]').getAttribute('aria-pressed')`, 'true'); await click('.ask .next'); await arrive('.focus'); await is('the length', 'Focus.b.planned', n); };

  await p.go(url);
  await arrive('.plan');
  // the lengths. When the time is over nothing is sent, and the question stays open
  await day(4);
  for (const n of [300, 420, 720]) {
    await begin(n);
    const { lines } = await ask('engine'), question = await p.run('Pages.review.question.id');
    await work(await left() - 4);
    await is(`${n} seconds are not over yet`, 'Focus.over', false);
    await work(5);
    await is(`${n} seconds are over`, `Focus.over && document.querySelector('.focus .left b').innerText`, await p.run(`t('block_over')`));
    await is('the question is still open', `Pages.review.question.id + ${has('.say')} + ${has('dialog')}`, `${question}falsefalse`);
    if ((await ask('engine')).lines !== lines) bad(`${lang} ${n}`, 'the page sent an answer for the student');
    if (n === 300) await looks('the time is over');
    await click('[data-focus="end"]');
    await arrive('.watch');
    const x = await p.run('Pages.block.x');
    await is('a whole block', 'Pages.block.x.how + document.querySelector(".face b").innerText', `done${n / 60}:00`);
    near('seconds', x.active, n, 0); near('extra', x.extra, 2); near('in one go', x.longest, x.active + x.extra, 1); near('pauses', x.pauses.length, 0, 0);
  }
  // 20 minutes a day: after two blocks of 7 there are 6 left, so 5 are suggested. The goal is still the same
  await day(5);
  for (let i = 0; i < 2; i++) { await begin(420); await work(await left() + 1); await click('[data-focus="end"]'); await arrive('.watch'); }
  const { goal, today, left: rest, suggest, last } = await dash();
  near('goal', goal, 20, 0); near('today', today, 14, 0); near('left', rest, 6, 0); near('suggestion', suggest, 300, 0); near('last time', last, 420, 0);
  await p.go(url);
  await arrive('.ask');
  await is('5 minutes are chosen, with the reason', `document.querySelector('.ask [aria-pressed="true"]').dataset.pick + document.querySelector('.ask').innerText.includes(t('block_suggest', { left: 6, n: 5 })) + App.d.dash.block.goal`, `300true${goal}`);
  await looks('the rest of the day');

  // a pause is no study time. A window that was closed opens at the same question, with the same time left
  await day(6);
  await begin(420);
  await work(60);
  await answer(await p.run('Pages.review.question.id'), true);
  await click('.next');
  await is('the next question', 'Pages.review.at', 1);
  const before = await left(), question = await p.run('Pages.review.question.id');
  await say('blur'); await pass(180); await say('focus');
  await is('you are back', 'document.querySelector("dialog h2")?.innerText', await p.run(`t('block_back')`));
  await looks('you are back');
  await p.run('skip(40)');                                                 // nothing counts while the window asks
  await click('dialog [data-on]');
  await is('it goes on', `${has('dialog')} + ' ' + Clock.paused`, 'false false');
  near('time left after a pause', await left(), before);
  await say('blur'); await pass(30); await say('focus');
  await is('a short look away: no question', has('dialog'), false);
  await p.go(url + 'review.html');
  await arrive('.focus');
  await is('the same question', 'Pages.review.question.id', question);
  near('the same time', await left(), before);
  await p.go(url + 'exams.html');                                          // an exam has its own time
  await is('no block in an exam', `Focus.b === null && !${has('.focus')}`);
  await pass(200);
  await p.go(url + 'review.html');
  await is('asked after a long time', has('dialog [data-on]'));
  await p.key('Escape');                                                   // to close the window means to go on
  await is('closed', `${has('dialog')} || Focus.hold`, false);
  near('the exam took nothing', await left(), before);
  await work(await left() + 1);
  await is('over', 'Focus.over');
  await work(40);
  await answer(question, true);
  await click('.next');
  await arrive('.watch');
  const x = await p.run('Pages.block.x');
  near('seconds', x.active, 420, 0); near('extra', x.extra, 62, 4); near('pauses', x.pauses.length, 3, 0); near('the first pause', x.pauses[0].seconds, 180, 4); near('the last pause', x.pauses[2]?.seconds, 200, 6);
  await is('2 questions', 'Pages.block.x.questions', 2);
  near('in one go', x.longest, 482 - x.pauses[2]?.after, 4);
  await is('what comes back, and why', `document.querySelectorAll('.known small').length > 0 && [...document.querySelectorAll('.known small')].every(e => e.innerText.includes('·'))`);
  await looks('the page after a block');

  // the break has its own time, also when the page opens again. The next block does not start by itself
  await click('[data-break]');
  await is('break', `document.querySelector('.lesson').dataset.step + document.querySelector('.face b').innerText`, 'break2:00');
  await looks('the break');
  await p.run('skip(60)');
  await p.go(url + 'block.html');
  await arrive('.face');
  near('the rest of the break', await p.run(`document.querySelector('.face b').innerText.split(':').reduce((a, b) => a * 60 + Number(b), 0)`), 59, 2);
  await is('the name of the window counts, too', `document.title.includes(t('block_resting'))`);
  await p.run('skip(60)');
  await is('the break is over', `document.querySelector('.lesson').dataset.step + (App.d.dash.block.open?.id ?? '')`, 'next');
  await is('the next block waits for the student', `!!document.querySelector('.ask .next') && document.title === t('block_next')`);
  await looks('the next block');

  // without the clock, another length, and a class: an exercise without an answer waits
  await click('[data-pick="300"]'); await click('.ask .next'); await arrive('.focus');
  await click('[data-focus="clock"]');
  await is('no number', `/\\d/.test(document.querySelector('.focus').innerText)`, false);
  await p.go(url + 'review.html'); await arrive('.focus');
  await is('still no number', `/\\d/.test(document.querySelector('.focus').innerText)`, false);
  await click('[data-focus="clock"]');
  await is('the clock is back', `/\\d:\\d\\d/.test(document.querySelector('.focus').innerText)`);
  await work(30);
  const rested = await left();                                             // the button for a pause: nothing counts until the window is closed
  await click('[data-focus="pause"]'); await pass(50); await click('dialog [data-on]');
  near('the time left after the button', await left(), rested, 1);
  // the window is closed and opened again in the same moment: one window, and the clock stands still behind it
  const windows = await p.run(`(async () => { for (const x of ['[data-focus="pause"]', 'dialog [data-on]', '[data-focus="pause"]']) document.querySelector(x).click(); const n = document.querySelectorAll('dialog').length; await new Promise(r => setTimeout(r, 100)); return n + ' ' + ${has('dialog')} + ' ' + Clock.paused; })()`);
  await is('one window, and the clock stands still', `'${windows}'`, '1 true manual');
  await click('dialog [data-on]');
  await click('[data-focus="pause"]'); await click('dialog [data-begin="720"]');
  await is('another block', `Focus.b?.planned === 720 && Focus.time < 5 && !${has('dialog')}`);
  const cls = await p.run('allClasses().find(c => c.ready).id');
  await p.go(`${url}${cls}.html`); await arrive('.focus');
  const at = await p.run(`App.lesson.steps.findIndex(s => s.kind === 'exercise')`);
  await p.run(`Pages.class.at = ${at}; Start.show()`);
  await work(await left() + 1);
  await is('the button leads out', `document.querySelector('.turn .next').innerText.trim()`, await p.run(`t('block_see')`));
  await click('.turn .next'); await arrive('.watch');
  await is('where it stopped', 'Pages.block.x.place.class', cls);
  await p.go(`${url}${cls}.html`); await arrive('.lesson');
  await is('the exercise waits', 'Pages.class.at', at);

  // the student ends it: only what was studied counts
  await begin(300); await work(100); await click('[data-focus="pause"]'); await click('dialog [data-end]'); await arrive('.watch');
  near('a part of a block', await p.run('Pages.block.x.active'), 100, 4);
  await is('and the page says so', `Pages.block.x.how + ${has('h1')}`, 'lefttrue');
  await looks('a part of a block');
  await begin(300); await click('[data-focus="pause"]'); await click('dialog [data-end]'); await arrive('.plan');        // only opened and closed: back to the dashboard
};

/** What a student does on a page: look, click, answer. A step that does not happen stops the test. think = the seconds before an answer. */
const hands = (p, url, lang, think) => {
  const ask = (name, d = {}) => p.run(`fetch('/api/${name}', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: ${JSON.stringify(JSON.stringify(d))} }).then(r => r.json())`);
  const is = async (what, code, want = true) => {
    steps++;
    let got;
    for (let i = 0; i < 200 && got !== want; i++) { if (i) await p.wait(30); got = await p.run(code).catch(e => e.message.split('\n')[0]); }
    if (got !== want) { bad(`${lang} ${what}`, `expected ${want}, got ${got}`); throw new Error(`${lang} ${what}`); }
  };
  const text = css => `document.querySelector(${JSON.stringify(css)})?.innerText ?? ''`, has = css => `!!document.querySelector(${JSON.stringify(css)})`;
  const click = async css => { await is(`button ${css}`, has(css)); await p.run(`document.querySelector(${JSON.stringify(css)}).click()`); };
  const arrive = async css => { await is(`page with ${css}`, `document.readyState === 'complete' && ${has(css)}`); };
  const box = { ask, is, text, has, click, arrive };
  /** Answers the question on the page by hand: with clicks, keys and typed text. root = where it stands, code = the question as the page has it. */
  const choose = async (id, right, root = '.site', code = `Pages[document.querySelector('.site').dataset.page].question`) => {
    const q = (box.solutions ??= (await ask('engine')).solutions)[id];
    await think(21);
    if (q.type === 'number' || q.type === 'word') await p.run(`document.querySelector('${root} .typed').value = ${JSON.stringify(right ? q.answers[0] : 'x9')}; document.querySelector('${root} .typed').dispatchEvent(new Event('input', { bubbles: true }))`);
    else if (q.type === 'pairs') await p.run(`(${(root, pairs, right) => document.querySelectorAll(root + ' [data-left]').forEach((x, i) => { x.value = pairs[right ? i : (i + 1) % pairs.length][1]; x.dispatchEvent(new Event('input', { bubbles: true })); })})('${root}', ${JSON.stringify(q.pairs)}, ${right})`);
    else if (q.type === 'order') await p.run(`(${(root, order, right) => {
      const up = i => document.querySelectorAll(root + ' .sort li')[i].querySelector('[data-move="-1"]').click();
      if (!right) { up(1); up(1); return; }
      order.forEach((text, i) => { for (let at; (at = [...document.querySelectorAll(root + ' .sort li')].findIndex(x => x.dataset.text === text)) > i;) up(at); });
    }})('${root}', ${JSON.stringify(q.order)}, ${right})`);
    else {
      const want = right ? q.right : q.type === 'two' ? [q.right[0], q.wrong[0]] : [q.wrong[0]];
      if (q.type === 'two') await p.run(`document.querySelectorAll('${root} [data-option][aria-pressed="true"]').forEach(b => b.click())`);
      for (const w of want) {
        const at = await p.run(`${code}.options.indexOf(${JSON.stringify(w)})`);
        await p.key(String(at + 1));
      }
    }
  };
  const answer = async (id, right, root = '.site', code) => {
    await choose(id, right, root, code);
    if (!['one', 'picture'].includes(box.solutions[id].type)) await click(`${root} .check`);
    await is(`answer ${id}`, has(`${root} .say${right ? ':not(.no)' : '.no'}`));
  };
  return Object.assign(box, { choose, answer });
};

/** 10 days: the review, an exam, the gym on every second day, once before the review and once after it, and one class a day. Every number of the pages must be the number of the engine. */
const student = lang => async p => {
  await p.before(TIME);
  const url = s.urls[lang + '-new'];
  const clock = n => ask('clock', { at: `2027-01-${String(4 + n).padStart(2, '0')}T${10 + n}:00:00` });      // every day one hour later: what was learned the day before is due by the hour
  const thought = [], real = [];                                              // the seconds of every day: those that the clock jumped, and those that the test itself needed
  let day = 0;
  /** Like a student who needs a moment. */
  const think = async seconds => { await ask('clock', { plus: seconds }); await p.run(`skip(${seconds})`); thought[day] = (thought[day] ?? 0) + seconds; };
  const { ask, is, text, has, click, arrive, choose, answer } = hands(p, url, lang, think);
  await p.go(url);
  await arrive('.plan');
  const { solutions } = await ask('engine');
  /** Takes the next part of an exam. The window is closed in the middle, an answer is changed, a question is marked. */
  const exam = async (key, day) => {
    await p.go(`${url}exams.html#${key}`);
    await arrive('[data-step="before"]');
    if (day === 2) for (const x of await p.run(LOOK)) bad(`${lang} before the exam`, x);
    await click('[data-step="before"] .next');
    const n = await p.run('Pages.exams.paper.questions.length'), right = new Set();
    if (n > 15) bad(`${lang} ${key}`, `${n} questions in one part`);
    for (let i = 0; i < n; i++) {
      await is('question of the exam', `Pages.exams.at + document.querySelector('.lesson').dataset.step + (document.querySelector('.offline') ? ' offline' : '')`, `${i}question`);
      const id = await p.run('Pages.exams.question.id'), good = (i * 5 + day) % 7 !== 0;
      if (i === 1) await choose(id, !good);                                // the student changes the answer
      if (i !== 2) { await choose(id, good); if (good) right.add(id); }     // one question stays empty
      if (solutions[id].type === 'order' && !good) right.delete(id);
      if (await p.run(has('.say'))) bad(`${lang} ${key}`, 'feedback during the exam');
      if (i === 3) {
        await click('.tools [data-later]');
        await p.wait(300);
        await p.go(`${url}exams.html#${key}`);
        await is('the exam goes on at the same question', 'Pages.exams.at', 3);
        await is('the mark is still there', 'Pages.exams.paper.later.length', 1);
        await is('the answers are still there', 'Object.keys(Pages.exams.paper.answers).length', 3);
        if (good && ['one', 'two'].includes(solutions[id].type)) await is('the answer is shown', `document.querySelectorAll('[data-option][aria-pressed="true"]').length > 0`);
      }
      await click('.tools .next');
    }
    await is('overview', has('[data-step="overview"]'));
    await is('one without an answer', 'Pages.exams.missing()', n > 2 ? 1 : 0);
    if (day === 2) for (const x of await p.run(LOOK)) bad(`${lang} overview`, x);
    const before = (await ask('engine')).lines;
    await click('[data-send]');
    await arrive('[data-step="result"]');
    await is('right answers', text('.score .num b'), String(right.size));
    await is('every question has its answer', 'document.querySelectorAll(".answers details").length', n);
    if ((await ask('engine')).lines !== before + n) bad(`${lang} ${key}`, 'not every answer is in the history');
    taken[key] = (taken[key] ?? 0) + 1;
    const all = await p.run(`JSON.stringify({ e: App.d.exams.modules['${key}'] ?? App.d.exams['${key}'], r: Pages.exams.result })`).then(JSON.parse);
    if (all.r.rows.some(r => r.after < 0 || r.after > 1)) bad(`${lang} ${key}`, 'strange numbers');
    if (day < 3) for (const x of await p.run(LOOK)) bad(`${lang} result`, x);
    return all.e;
  };
  const taken = {};
  await is('first day', `${has('.plan')} && !document.querySelector('.weak') && App.d.first`);
  await is('the page asks how long, and nothing is chosen for the student', `document.querySelector('.ask h2').innerText === t('block_ask') && !${has('.ask [aria-pressed="true"]')} && !${has('.ask .next')}`);
  await click('[data-pick="420"]');
  await is('now it can start', `document.querySelector('.ask .next').dataset.begin`, '420');
  let asked = 0, alone = 0, trained = 0;
  /** The page has the door to the gym as long as somebody waits there. */
  const door = async where => { if ((await ask('gym')).list.length) await is(`from the ${where} to the gym`, has(`[data-step="${where}"] [data-go="gym"]`)); };
  /** Everybody who waits in the gym: sometimes wrong without help, and always right after the material. */
  const train = async () => {
    for (let n = 0; n < 5 && (await ask('gym')).list.length; n++) {
      await p.go(url + 'gym.html');
      await arrive('.look svg');
      if (!n && day === 4) for (const x of await p.run(LOOK)) bad(`${lang} the gym`, x);
      await click('.ways [data-gym]');
      for (let i = 0; i < 12 && !(await p.run(has('[data-step="end"]'))); i++) {
        await is('a question or the material', has(':is([data-step="quiz"], [data-step="material"]) .turn .next'));
        const quiz = await p.run(has('[data-step="quiz"]'));
        if (quiz) await answer(await p.run('Pages.gym.question.id'), await p.run('Pages.gym.helped') || (++alone * 5 + day) % 4 !== 0);
        else await think(24);
        await click('.turn .next:enabled');
        await is('the next step of the gym', quiz ? `!${has('.say')}` : has('[data-step="quiz"]'));
      }
      await is('the end of the training', has('[data-step="end"] .memory'));
      trained++;
    }
    await p.go(url);
    await arrive('.plan');
  };
  for (; day < 10; day++) {
    const began = Date.now();
    await clock(day);
    await p.go(url);
    await arrive('.plan');
    if (day % 4 === 2) await train();
    if (await p.run('App.d.dash.review.questions > 0')) {
      const n = await p.run('App.d.dash.review.questions');
      await click('.plan [data-go="review"]');
      await arrive('.quiz');
      for (let round = 0; round < 6; round++) {
        for (let i = 0; !(await p.run(has('[data-step="end"]'))) && i < 60; i++) {
          const id = await p.run('Pages.review.question.id'), again = await p.run('Pages.review.list[Pages.review.at].again ?? false');
          if (!again) asked++;
          await answer(id, again || (asked * 7 + day) % 9 !== 0);
          if (i === 2 && !round) { await p.go(url + 'review.html'); await is('the review goes on after a reload', has('.quiz, [data-step="end"]')); continue; }
          await is('next is ready', `document.activeElement.matches('.next')`);
          const at = await p.run('Pages.review.at');
          await p.key('Enter');
          await is('next question', `Pages.review.at > ${at}`);
          await is('drawn', has('.quiz .typed, .quiz [data-option], .quiz select, .quiz .sort, [data-step="end"]'));
        }
        await is('review finished', has('[data-step="end"]'));
        await door('end');
        if (!await p.run(has('[data-round]'))) break;                      // more than 15, or an error of another concept: one more round
        await click('[data-round]');
        await is('one more round', has('.quiz'));
      }
      if (day === 3) for (const x of await p.run(LOOK)) bad(`${lang} end of the review`, x);
      if (await ask('review').then(r => r.questions.length)) bad(`${lang} day ${day}`, 'the list of today is not empty after the review');
      if (!n) bad(lang, 'no questions');
      await p.go(url);
      await arrive('.plan');
    }
    const due = await p.run(`JSON.stringify(Object.entries({ ...App.d.exams.modules, final: App.d.exams.final, mock: App.d.exams.mock }).filter(([, x]) => x && (x.next && x.ready || x.retake?.open)).map(x => x[0]))`).then(JSON.parse);
    for (const key of due) { let e = await exam(key, day); for (let i = 0; e.next && i < 4 && key !== 'M01'; i++) e = await exam(key, day); }   // module 1: the second part on another day
    if (day % 4 === 0) await train();
    else if (due.length) { await p.go(url); await arrive('.plan'); }
    if (await p.run('!App.d.now')) continue;
    const cls = await p.run('App.d.now');
    await click('.plan [data-class]');
    await arrive('.lesson');
    await is('class opens', 'App.lesson?.id', cls);
    for (let i = 0; !(await p.run(has('[data-step="finish"]'))) && i < 40; i++) {
      const kind = await p.run(`document.querySelector('.lesson').dataset.step`);
      if (kind === 'exercise') {
        const id = await p.run('Pages.class.question.id');
        if (i % 2) { await answer(id, false); await is('try again', '!document.querySelector(".check")?.hidden'); await p.run(`document.querySelector('.feedback').innerHTML = ''`); }
        await answer(id, true);
      } else await think(24);
      if (i === 1 && day === 0) {
        for (const tool of ['original', 'unclear']) { await click(`.tools [data-tool="${tool}"]`); await is(`${tool} opens`, has('dialog[open]')); for (const x of await p.run(LOOK)) bad(`${lang} ${tool}`, x); if (tool === 'unclear') { await click('dialog .btn'); await is('marked', '!document.querySelector("dialog textarea")'); } await p.key('Escape'); await is('closes', '!document.querySelector("dialog")'); }
        await p.go(`${url}${cls}.html`);                                   // the window was closed: the class goes on at the same page
        await is('same page', 'Pages.class.at', i);
        await think(24);
      }
      const at = await p.run('Pages.class.at');
      await click('.next');
      await is('next step', 'Pages.class.at', at + 1);
    }
    if (day === 0) { await click('[data-feel="good"]'); await is('thanks', '!document.querySelector("[data-feel]")'); }
    if (day === 1) await is('confetti', 'document.querySelectorAll(".paper").length > 20');
    await door('finish');
    await click('.next');
    await arrive('.plan');
    const e = await ask('engine'), page = await p.run('App.d.kts');
    for (const [k, x] of Object.entries(e.kts)) {                          // the engine answers a moment later: what is remembered can be 1% less then
      const [a, b, c] = [page[k], e.saved.kts[k], x].map(x => [x.status, x.days ?? x.right_days, x.next].join(' '));
      if (a !== c || Math.abs(page[k].recall - x.recall) > .015) bad(`${lang} day ${day} ${k}`, `the page says ${a} ${page[k].recall}, the engine ${c} ${x.recall}`);
      if (b !== c || Math.abs(e.saved.kts[k].recall - x.recall) > .015) bad(`${lang} day ${day} ${k}`, `mastery.json says ${b} ${e.saved.kts[k].recall}, the engine ${c} ${x.recall}`);
    }
    await is('number on the dashboard', text('.howfar .num b'), String(e.mastered));
    await is('average on the dashboard', `Math.abs(parseInt(${text('.three li b')}) - ${e.average * 100}) < 2`);
    await is('in the exam', text('.three li:nth-child(2) b'), String(Object.values(e.kts).filter(x => x.exam === 'right').length));
    await is('to refresh', text('.three li:nth-child(3) b'), String(Object.values(e.kts).filter(x => x.status === 'refresh').length));
    real[day] = (Date.now() - began) / 1000;
    const [least, more] = [thought, real].map(x => x.slice(Math.max(0, day - 6)).reduce((a, b) => a + (b ?? 0), 0) / 60);
    await is('minutes of the last 7 days', `(n => n >= ${Math.floor(least)} && n <= ${Math.ceil(least + more)} || n + ' minutes, not ${least.toFixed(1)} to ${(least + more).toFixed(1)}')(App.d.dash.weeks[0].minutes)`);
    if (e.ready != null) await is('ready for the exam', `Math.abs(parseInt(${text('.num.ready b')}) - ${e.ready * 100}) < 2`);
    steps++;
  }
  const e = await ask('engine');
  if (e.mastered < 1) bad(lang, `only ${e.mastered} mastered after 10 days`);
  for (const k of [...await p.run('App.d.modules.map(m => m.id)'), 'final', ...(lang === 'en' && !own ? ['mock'] : [])]) if (!((taken[k] ?? 0) >= 1)) bad(lang, `the exam ${k} was never possible`);
  if (!own && (taken.M01 ?? 0) < 3) bad(lang, 'no retake of module 1');
  if (!own && e.lines < 60) bad(lang, `only ${e.lines} lines in the history`);
  if (!own && (trained < 5 || alone < 3)) bad(lang, `only ${trained} trainings in the gym, ${alone} answers without help`);
  await p.run(`document.querySelector('[data-settings]').click()`);
  await click('[data-party="false"]');
  await is('celebrations are off', 'App.d.settings.celebrate', false);
  await click('[data-goal="15"]');
  await is('goal', `document.querySelector('[data-goal="15"]').getAttribute('aria-pressed')`, 'true');
};

/** The gym: who trains today, an error with its material, the curve, and what must stay true after a reload, on the next day, without the server and in a focus block. */
const gym = lang => async p => {
  await p.before(TIME);
  const url = s.urls[lang + '-gym'], page = url + 'gym.html', { ask, is, has, click, arrive, answer } = hands(p, url, lang, async () => {});
  const looks = async where => { for (const w of [360, 1280]) { await p.size(w, 800); await p.run(DRAWN); for (const x of await p.run(LOOK)) bad(`${lang} ${w} ${where}`, x); } };
  const near = (what, got, want, by = .011) => { steps++; if (!(Math.abs(got - want) <= by)) bad(`${lang} ${what}`, `expected about ${want}, got ${got}`); };
  const view = `document.querySelector('.lesson')?.dataset.step`, title = key => `(document.querySelector('h1').innerText === t('${key}'))`, way = key => `(document.querySelector('.turn .next span').innerText === t('${key}'))`;
  const id = () => p.run('Pages.gym.question.id'), on = () => click('.turn .next:enabled'), engine = () => ask('engine'), result = () => p.run('Pages.gym.x.result');
  const open = async k => { await p.go(k ? `${page}#${k}` : page); await arrive(k ? '.lesson' : '.look svg'); };
  /** An error without help, the material, and the first question of practice. */
  const practise = async k => { await open(k); await is('a question', view, 'quiz'); await answer(await id(), false); await on(); await is('the material', view, 'material'); await on(); await is('practice', view, 'quiz'); };
  /** Answers until the training ends. */
  const finish = async right => { let n = 0; for (; n < 9 && await p.run(view) === 'quiz'; n++) { const i = await p.run('Pages.gym.past.length'); await answer(await id(), right); await on(); await is('the next step', `Pages.gym.past.length + String(${has('.say')})`, `${i + 1}false`); } return n; };

  // the way in, from an exam and from the dashboard, and the numbers of the engine
  await p.go(url + 'exams.html#M01-exam1/1');
  await arrive('[data-step="result"]');
  await is('after an exam with errors the gym comes first, or the part of the exam that is still open', `(b => !b.matches('.light') && (b.dataset.go === 'gym' || ${has('.todo [data-go="gym"].light')}))(document.querySelector('.todo li:first-child .btn'))`);
  await p.go(url);
  await arrive('.plan');
  await click('.plan [data-go="gym"]');
  await arrive('.look svg');
  const o = await ask('gym'), e = await engine(), [a, b] = o.list.map(x => x.kt), names = await p.run(`Object.fromEntries(Object.entries(App.d.kts).map(([k, x]) => [k, x.name]))`);
  await is('who trains today', `[...document.querySelectorAll('.train [data-pick]')].map(b => b.dataset.pick).join()`, o.list.map(x => x.kt).join());
  for (const x of o.list) near(`the chance to know ${x.kt}`, x.now, e.kts[x.kt].recall);
  await is('it stands on the page', `document.querySelector('.train button > b').innerText === pct(${o.list[0].now})`);
  await is('nobody has trained yet', `document.querySelectorAll('.bell .on').length`, 0);
  const known = Object.values(e.kts).filter(x => x.status !== 'new').map(x => x.recall);
  near('what is there today', o.sure.n, known.reduce((x, y) => x + y, 0), .51);
  await is('with its limits', `document.querySelector('.num.ready').innerText.includes('${o.sure.n}') && ${o.sure.least <= o.sure.n && o.sure.n <= o.sure.most && o.sure.most <= known.length}`);
  await click(`[data-pick="${b}"]`);
  await is('another concept', `document.querySelector('.train [aria-pressed="true"]').dataset.pick + document.querySelector('.look h2').innerText + document.querySelector('.ways .btn').dataset.gym`, b + names[b] + b);
  await looks('who trains today');
  await click(`[data-pick="${a}"]`);

  // an error: the material shows both answers, then two questions of practice. A reload in the middle loses nothing
  await click('.ways [data-gym]');
  await is('a question without help', `${view} + (document.querySelector('.eyebrow').textContent.includes(t('gym_free')))`, 'quiztrue');
  const first = await id(), { type, wrong, right } = e.solutions[first];
  await answer(first, false);
  await is('the button leads to the material', way('gym_see'));
  await looks('an error');
  await on();
  await is('the material', `${view} + [Pages.gym.page.cls, Pages.gym.page.n]`, `material${await p.run(`App.d.kts['${a}'].page.join()`)}`);
  await is('both answers', `['.no', ':not(.no)'].map(x => document.querySelectorAll('.mistake .verdict' + x).length).join()`, '1,1');
  if (type === 'one') await is('the answers', `[${JSON.stringify(wrong[0])}, ${JSON.stringify(right[0])}].every(x => document.querySelector('.mistake').textContent.includes(x))`);
  await looks('the material');
  await on();
  await is('practice', `${view} + (document.querySelector('.eyebrow').textContent.includes(t('gym_practice')))`, 'quiztrue');
  const second = await id();
  await answer(second, true);
  await open(a);
  await is('the material again, and one question is left', `${view} + Pages.gym.x.n`, 'material1');
  await p.key('ArrowRight');
  await is('practice', view, 'quiz');
  if (new Set([first, second, await id()]).size < 3) bad(`${lang} the gym`, 'the same question two times');
  await answer(await id(), true);
  await is('now the result', way('gym_result'));
  await p.key('Enter');
  await is('the end', `${view} + ${title('gym_ready')}`, 'endtrue');
  let r = await result(), then = await engine();
  await is('an answer without help, and two of practice', `[${r.free}, ${r.practice}].join()`, 'false,true,true');
  near('the number after it', r.now, then.kts[a].recall);
  near('and the other pages know it', await p.run(`App.d.kts['${a}'].recall`), r.now);
  await is('the next review', JSON.stringify(r.next), then.kts[a].next);
  await is('the drawing says the same day', `document.querySelector('.memory .keys').innerText.includes(dayName(${JSON.stringify(r.next)}))`);
  if (then.lines !== e.lines + 3) bad(`${lang} the gym`, `${then.lines - e.lines} lines for 3 answers`);
  await looks('the end of a training');

  // the next one is still there: the curve jumps
  await click('.ways [data-gym]');
  await is('the next concept', `location.hash + ${view}`, `#${b}quiz`);
  await p.size(360, 800);
  await finish(true);
  await is('it is still there', `${view} + ${title('gym_held')}`, 'endtrue');
  await is('confetti', 'document.querySelectorAll(".paper").length > 20');
  const wide = await p.run(`(document.getAnimations().filter(a => a.effect.target.matches('.paper')).forEach(a => { a.pause(); a.currentTime = 1000; }), document.documentElement.scrollWidth)`);
  if (wide > 360) bad(`${lang} the gym`, `a phone gets ${wide} wide while the paper flies`);
  r = await result();
  then = await engine();
  near('the number after a right answer', r.now, then.kts[b].recall);
  if (!(r.now > r.before)) bad(`${lang} the gym`, `a right answer moved ${r.before} to ${r.now}`);
  await is('the line without the answer stands lower', `Pages.gym.x.curve.without.at(-1)[1] < Pages.gym.x.curve.next.at(-1)[1]`);
  await is('it is drawn, with its name', `${has('.memory .line.without')} + String(${has('.keys .without')})`, 'truetrue');
  await looks('it is still there');
  await open();
  await is('the barbell is full', `document.querySelectorAll('.bell .on').length + String(${title('gym_done')})`, `${2 * o.list.length}true`);
  await looks('all of them have trained');

  // any other concept, from its window: one quick question
  const calm = await p.run(`Object.keys(App.d.kts).find(k => App.d.kts[k].status !== 'new' && App.d.kts[k].next > App.d.today)`);
  await p.run(`conceptSheet('${calm}'); 0`);
  await is('its curve', has('dialog .chart svg'));
  await looks('the window of a concept');
  await click('dialog [data-gym]');
  await is('one question', `location.hash + ${view} + Pages.gym.x.step`, `#${calm}quizcheck`);
  if (await finish(true) !== 1) bad(`${lang} the gym`, 'more than one question for a check');
  await is('it is still there', title('gym_held'));

  // eleven days later: five of them, the others wait. After four errors it is enough for today, and practice has moved nothing
  await ask('clock', { at: '2027-01-08T22:00:00' });                       // three hours later than usual: every date under the curve must still be right
  await open();
  const late = await ask('gym'), [c, d, f] = late.list.map(x => x.kt);
  await is('the curve begins on the day of the page', `[...document.querySelectorAll('.memory svg > text')].some(x => x.textContent === shortDay('${(await engine()).first[c]}'))`);
  const { curve } = await ask('gym', { curve: b }), from = Math.min(curve.past[0][0], -1), back = curve.marks.at(-1)[0];
  await p.run(`conceptSheet('${b}'); 0`);
  await is('its curve', has('dialog .chart svg'));
  await p.run(`{ const box = document.querySelector('dialog .chart'), r = box.getBoundingClientRect(); box.firstElementChild.dispatchEvent(new PointerEvent('pointermove', { clientX: r.left + 54 + ${(back - from) / (curve.next.at(-1)[0] - from)} * (r.width - 68) })); }`);
  await is('the answer of eleven days ago has its date', `document.querySelector('dialog .tip')?.textContent.startsWith(shortDay('2026-12-28') + ':') + ${has('dialog .tip')}`, 2);
  await p.key('Escape');
  await is('five, and the others wait', `document.querySelectorAll('.train [data-pick]').length + document.querySelector('.idea').innerText`, `5${await p.run(`t('gym_rest', { n: ${late.rest} })`)}`);
  await looks('eleven days later');
  await practise(c);
  const low = (await engine()).kts[c];
  if (await finish(false) !== 4) bad(`${lang} the gym`, 'not four answers of practice');
  await is('enough of this one', title('gym_later'));
  const same = (await engine()).kts[c];
  near('practice moves nothing', same.recall, low.recall, .006);
  if (same.next !== low.next) bad(`${lang} the gym`, 'practice moved the next review');
  await looks('enough of this one');
  await open();
  await is('it waits for tomorrow', `[...document.querySelectorAll('.train [data-pick]')].some(b => b.dataset.pick === '${c}')`, false);

  // the server is gone right after an answer: this one is saved, and the next press goes on
  await open(d);
  await p.run(`{ const ask = window.fetch; window.off = true; window.fetch = (a, ...b) => off && !String(a).includes('/answer') ? Promise.reject(new Error('off')) : ask(a, ...b); }`);
  await p.run('off = false');
  const kept = (await engine()).lines;
  await p.run('off = true');
  await answer(await id(), false);
  await is('the page says so', has('.offline'));
  await on();
  await is('and stays', `${view} + document.querySelector('.turn .next').disabled`, 'quizfalse');
  await p.run('off = false');
  await on();
  await is('now it goes on', view, 'material');
  if ((await engine()).lines !== kept + 1) bad(`${lang} the gym`, 'the answer was not saved one time');

  // four in the morning comes in the middle of a training: after the material nobody can answer without help, so the gym starts again
  await on();
  await is('practice', view, 'quiz');
  const night = await id();
  await ask('clock', { at: '2027-01-09T04:10:00' });
  await answer(night, true);
  await on();
  await arrive('.look svg');
  await is('back at the list', `location.hash + App.d.today`, '2027-01-09');
  await is('and this one is on it, without help', `Pages.gym.o.list.find(x => x.kt === '${d}')?.step`, 'test');

  // a focus block: its time runs in the gym, the open question stays, and a window that was closed goes on here
  await ask('block', { do: 'start', seconds: 300 });
  await practise(f);
  const work = async seconds => { for (; seconds > 0; seconds -= 30) { await ask('clock', { plus: 30 }); await p.run('skip(30)'); await p.run(`dispatchEvent(new Event('wheel')); quiet()`); } };
  await work(60);
  await p.go(url);
  await arrive('.ask');
  await is('the block stands in the gym', `document.querySelector('.ask').innerText.includes(t('nav_gym')) + document.querySelector('.ask .next').dataset.on`, 'truegym');
  await click('.ask .next');
  await arrive('.look svg');
  await is('the line of the block', has('.focus'));
  await open(f);
  await is('the material', view, 'material');
  await on();
  await is('practice', view, 'quiz');
  await work(270);
  await is('the time is over, and the question is open', `Focus.over + ${view} + ${has('.say')}`, 'truequizfalse');
  await looks('the time is over');
  await answer(await id(), true);
  await is('the way leads out', way('block_see'));
  await on();
  await arrive('.watch');
  await is('where it stopped', `Pages.block.x.place.gym && document.querySelector('main').innerText.includes(t('nav_gym'))`);
  if (!await p.run('Pages.block.x.questions > 1')) bad(`${lang} the gym`, 'its answers are not in the block');
};

/** What went wrong once must not come back: drawings in steps, help before an answer, the drawing of the right error, extra practice, and the end of a class that was not saved. */
const care = lang => async p => {
  const url = s.urls[lang + '-care'], { ask, is, text, has, click, arrive, answer } = hands(p, url, lang, async () => {});
  const looks = async where => { for (const x of await p.run(LOOK)) bad(`${lang} ${where}`, x); };
  const step = () => p.run(`document.querySelector('.lesson').dataset.step`), said = key => p.run(`t('${key}')`);
  await p.before(TIME);
  await p.size(360, 740);
  await p.go(url);
  await arrive('.plan');
  const cls = await p.run('allClasses()[0].id');
  const open = async (what, reload = true) => {
    if (reload) { await p.go(`${url}${cls}.html`); await arrive('.lesson'); }
    await p.run(`window.open = () => {}; Pages.class.at = ${what}; memory.set(Pages.class.place(), Pages.class.at); Start.show()`);
  };
  const exercise = `App.lesson.steps.findIndex(s => s.kind === 'exercise')`;

  // a drawing in steps: one, the next, all of them. In a narrow window every arrow still points to the next thing
  await open(`App.lesson.steps.findIndex(s => s.figure?.includes('v-story'))`);
  const at = `[...document.querySelectorAll('.v-frame')].map(f => f.hidden ? '-' : 'x').join('') + (${text('.v-tools b:not([hidden])')})`, tool = name => click(`.v-tools [name="${name}"]`);
  const arrows = `[...document.querySelectorAll('.v-frame:not([hidden]) .v-arrow')].every(a => { const x = a.closest('.v-item'), [r, n] = [x, x.nextElementSibling].map(e => e.getBoundingClientRect()); return x.closest('.down') ? n.top >= r.bottom - 1 : n.left >= r.right - 1 && Math.abs(n.top - r.top) < 4; })`;
  for (const [name, want] of [[null, 'x-1/2'], ['visual_next', '-x2/2'], ['visual_prev', 'x-1/2'], ['visual_all', 'xx'], ['visual_zoom', 'xx'], ['visual_all', 'x-1/2']]) {
    if (name) await tool(name);
    await is(`the drawing after ${name}`, at, want);
    await is(`the arrows after ${name}`, arrows);
    await looks(`the drawing after ${name}`);
  }
  await is('large and too wide: it goes down', `document.querySelectorAll('.v-large .v-row.down').length > 0`);

  // no step is left out: the green button goes through them, and then to the next page. The arrow keys, too. Large windows show all steps at once
  const story = `App.lesson.steps.findIndex(s => s.figure?.includes('v-story'))`, page = await p.run(story), further = text('.turn .next');
  const label = await p.run(`t('visual_next') + ': ' + t('page_of_question', { n: 2, of: 2 })`);
  await open(story);
  await is('the button names the next step', `(${further}).trim()`, label);
  await click('.turn .next');
  await is('the next step, on the same page', `${at} + Pages.class.at + ((${further}).trim() === ${JSON.stringify(label)})`, `-x2/2${page}false`);
  await click('.turn .next');
  await is('now the next page', 'Pages.class.at', page + 1);
  await open(story);
  await p.run(`document.querySelector('.v-tools [name="visual_next"]').focus()`);
  await p.key('ArrowRight');
  await is('an arrow key on the drawing', `${at} + Pages.class.at + !!document.activeElement.closest('.v-tools')`, `-x2/2${page}true`);
  await p.size(1280, 800);
  await open(story);
  await is('a large window shows all of it', `${at} + (${further}).includes(${JSON.stringify(label)}) + ${has('.v-tools [name="visual_next"]:not([hidden])')}`, 'xxfalsefalse');
  await looks('all steps at once');

  // to read needs no hand. After a very long time one quiet line asks, and nothing stands in the way
  const still = async seconds => { await p.run(`skip(${seconds})`); await p.run(`dispatchEvent(new Event('wheel')); quiet()`); }, active = () => p.run('Clock.tick(); Clock.visit.active');
  const near = (what, got, want) => { steps++; if (Math.abs(got - want) > 3) bad(`${lang} ${what}`, `expected about ${want}, got ${got}`); };
  await still(100);
  near('100 seconds without a hand', await active(), 100);
  await is('nobody asks', has('.beside'), false);
  await still(420);
  const counted = await active();
  await is('one line asks', `${has('.beside')} && !${has('dialog')}`);
  if (counted > 260) bad(`${lang} the clock`, `${counted} seconds without a sign of the student`);
  await looks('were you reading');
  await is('it does not lie on the way on', `(([a, b]) => a.right <= b.left || a.bottom <= b.top)(['.beside', '.turn .next'].map(x => document.querySelector(x).getBoundingClientRect()))`);
  await p.size(360, 740);
  await looks('were you reading, on a phone');
  await is('not on a phone either', `(([a, b]) => a.right <= b.left || a.bottom <= b.top)(['.beside', '.turn .next'].map(x => document.querySelector(x).getBoundingClientRect()))`);
  await click('.beside .btn');
  await is('and it goes away', has('.beside'), false);
  near('counted', await active(), 520);
  await still(1500);
  await is('25 minutes: nobody reads one page for so long', has('.beside'), false);

  // the page was open before the answer. A new window does not forget it
  await open(exercise, false);
  const id = await p.run('Pages.class.question.id'), help = text('[data-study-help]') + '.trim()';
  await click('[data-study-help]');
  await is('with help', `(${text('[data-study-help]')}).trim()`, await said('practice_assisted'));
  await p.go(`${url}${cls}.html`);
  await arrive('.quiz');
  await is('still with help', `(${text('[data-study-help]')}).trim()`, await said('practice_assisted'));
  await answer(id, true);
  await is('it is practice', text('.onward p'), await said('practice_solo'));
  await looks('an answer with help');

  // two errors: the drawing of the first one does not stand under the second. Solved after the error: it does
  const { wrong, right } = (await ask('engine')).solutions[id];
  for (const [then, there] of [[wrong[1], false], [right[0], true]]) {
    await open(exercise, false);
    for (const x of [wrong[0], then]) { await p.key(String(await p.run(`Pages.class.question.options.indexOf(${JSON.stringify(x)})`) + 1)); await is('an answer', has('.say')); await p.wait(120); }
    await is(`the drawing of the first error after ${there ? 'the right answer' : 'another error'}`, `(${text('.v-feedback')}).includes('Moneda')`, there);
    await looks('feedback with a drawing');
  }

  // extra practice: one window, a way back, the same place, and the review of today stays as it is
  await p.go(`${url}review.html`);
  await arrive('.quiz');
  await p.run(`{ const mixed = Quiz.mixed; Quiz.mixed = q => tried = mixed.call(Quiz, q); } var tried`);
  for (let i = 0; i < 12; i++) {
    await answer(await p.run('Pages.review.question.id'), i % 2 > 0);
    if (await p.run(has('.site .onward [data-practice]'))) break;
    const before = await p.run('Pages.review.at');
    await click('.next');
    await is('next question', `Pages.review.at > ${before} && ${has('.next:disabled')}`);
  }
  const place = await p.run('Pages.review.at'), left = (await ask('review')).questions.length, tries = new Set();
  await click('.site .onward [data-practice]');
  await is('open', has('dialog[open] .quiz'));
  await p.key('Escape');                                                   // closed without an answer: Enter still goes on, and the button is still there
  await is('back at the way on', `!${has('dialog')} && document.activeElement.matches('.turn .next') && !document.querySelector('.onward [data-practice]').disabled`);
  await click('.site .onward [data-practice]');
  for (let i = 0; i < 4; i++) {
    await is('a practice question', `document.querySelectorAll('dialog[open] .quiz').length === 1 && !${has('dialog .say')} && !!document.querySelector('dialog [data-back]').hidden`);
    if (!i) await looks('practice');
    const q = await p.run('tried.id');
    if (tries.has(q)) bad(`${lang} practice`, `${q} came twice`);
    tries.add(q);
    await answer(q, i % 2 > 0, 'dialog', 'tried');
    await is('the way back', `document.activeElement === document.querySelector('dialog [data-back]')`);
    if (i < 2) await looks('practice, answered');
    if (!await p.run(has('dialog [data-practice]'))) break;
    if (i < 3) await click('dialog [data-practice]');
  }
  await click('dialog [data-back]');
  await is('back at the same question', `${has('dialog')} + ' ' + Pages.review.at + document.querySelector('.site .next').disabled`, `false ${place}false`);
  await is('and Enter goes on', `document.activeElement.matches('.turn .next')`);
  if ((await ask('review')).questions.length !== left) bad(`${lang} practice`, 'the review of today is another one now');

  // the last message of the class gets lost: nothing looks finished, and the next press repairs it
  await open('App.lesson.steps.length - 2');
  await p.run('quiet()');                                                  // nothing is on its way any more
  await p.run(`{ const ask = window.fetch; let lost = 0; window.fetch = (a, b) => String(a).includes('activity') && JSON.parse(b.body).state === 'complete' && !lost++ ? Promise.reject(new Error('off')) : ask(a, b); }`);
  await click('.next');
  await is('the page says that it was not saved', has('.offline'));
  if (await step() === 'finish') bad(`${lang} the end of a class`, 'it looks finished, but it was not saved');
  await click('.next');
  await is('now it is over', `document.querySelector('.lesson').dataset.step + ${has('.offline')} + App.d.done.includes('${cls}')`, 'finishfalsetrue');
  await looks('the end of the class');

  // the same drawing as material in the gym: no step is left out there either
  await open(story);
  const about = await p.run('App.lesson.steps[Pages.class.at].kt');
  await p.size(360, 740);
  await p.go(`${url}gym.html#${about}`);
  await is('the training', has('.turn .next'));
  if (await step() === 'quiz') { await answer(await p.run('Pages.gym.question.id'), false); await click('.turn .next:enabled'); }
  await is('the material', `${has('[data-step="material"]')} + ${at}`, 'truex-1/2');
  await is('the button names the next step', `(${further}).trim()`, label);
  await click('.turn .next');
  await is('the next step, still the material', `${has('[data-step="material"]')} + ${at}`, 'true-x2/2');
  await looks('the material with a drawing in steps');
  await click('.turn .next');
  await is('and then practice', has('[data-step="quiz"]'));
};

const own = process.env.MASTERY_COURSES;
const jobs = [...langs.map(l => ['student ' + l, student(l)]), ...langs.map(l => ['screens ' + l, everyScreen(l), true]), ...langs.map(l => ['focus ' + l, focus(l)]), ...langs.map(l => ['gym ' + l, gym(l)]), ...langs.map(l => ['care ' + l, care(l)])]
  .filter(j => (!part || j[0].includes(part)) && (!own || Object.keys(JSON.parse(own)).some(l => j[0] === 'student ' + l)));
s = await servers([...new Set(jobs.flatMap(j => ({ student: ['new'], screens: ['', 'new'], focus: ['focus'], gym: ['gym'], care: ['care'] })[j[0].split(' ')[0]]))]);
const first = jobs.splice(0, 3);                                           // 3 browsers side by side: more would be slower
await Promise.all(first.map(async j => { await browser(...j); while (jobs.length) await browser(...jobs.shift()); }));
await s.close();
const kinds = new Map();                                                     // the same thing in 4 widths is one line
for (const x of problems) { const k = x.replace(/ \d+/g, ' #').slice(0, 90); kinds.set(k, [...(kinds.get(k) ?? []), x]); }
console.log([...kinds.values()].slice(0, 45).map(v => v[0].slice(0, 240) + (v.length > 1 ? `   (${v.length} times)` : '')).join('\n'));
console.log(problems.size ? `${problems.size} problems` : 'No problem found', `| ${screens} screens, ${steps} steps, ${((Date.now() - start) / 1000).toFixed(0)} s`);
process.exit(problems.size ? 1 : 0);
