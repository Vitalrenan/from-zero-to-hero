/* Uses the real pages with the real study server: every screen in 3 languages and 4 widths, and a student who studies for 10 days, with exams.
   node dev/site/check.mjs        (about a minute)
   node dev/site/check.mjs screens dark        the same screens in the dark colours
   MASTERY_COURSES='{"en": "C:/folder of a course"}' node dev/site/check.mjs student        the same student in another course */
import { open } from '../browser.mjs';
import { servers } from './shots.mjs';

const [part, theme] = process.argv.slice(2);
const start = Date.now(), problems = new Set(), widths = [360, 700, 960, 1280], langs = ['en', 'es', 'pt-BR'];
let screens = 0, steps = 0;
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
      if (s.backgroundImage.includes('gradient')) return rgb(s.backgroundImage.match(/rgba?\([^)]+\)/)[0]);
      if (c.length === 3 || c[3] === 1) return c;
    }
    return [255, 255, 255];
  };
  if (document.documentElement.scrollWidth > W) out.push('the page is wider than the window: ' + document.documentElement.scrollWidth);
  for (const e of site.querySelectorAll('*')) {
    if (!seen(e) || e.closest('svg') && e.tagName !== 'svg') continue;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e), size = parseFloat(s.fontSize);
    if ((r.right > W + 1 || r.left < -1) && !e.closest('.hero, .mapbox, .formula > *, .gridbox > *, .scroll > *')) out.push('outside of the window: ' + e.tagName + ' ' + name(e));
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
}

/** Runs in the page: mistakes on purpose. Every kind must be found, or this check is worth nothing. */
function plant() {
  document.querySelector('.site').innerHTML = `<p style="color:var(--line)">pale</p><p style="font-size:11px">small</p><button style="width:20px;height:20px;padding:0">x</button><button style="width:50px;height:50px"></button>
    <p style="width:60px;white-space:nowrap">much too long for this box</p><p style="position:absolute;left:3000px">far</p><p>{name} undefined</p>
    <svg class="map" viewBox="0 0 200 60" width="100"><g class="kt"><text style="font-size:40px">Much too long a name</text></g></svg>
    <div class="road"><svg class="way" width="300" height="100"><path class="base" d="M650 0L650 300"/></svg><div class="stop"><div class="about"><h3>under the road, under the road</h3></div></div></div>`;
}
const PLANTED = ['letters too pale', 'small letters:', 'small button', 'button without a name', 'text wider', 'outside of the window', 'wider than the window', 'broken text',
  'name too long for the map', 'small letters in the map', 'the road runs over'];

const s = await servers();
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
      for (const x of await p.run(LOOK)) bad(`${lang} ${width} ${where}`, x);
    }
  };
  const missing = `[...document.images].filter(i => i.complete && !i.naturalWidth).map(i => i.src)`;
  for (const [kind, page, at] of [['', 'index'], ['-new', 'index'], ['', 'journey'], ['-new', 'journey'], ['', 'review'], ['-new', 'review'], ['', 'exams'], ['', 'exams.html#M01', 1], ['', 'exams.html#M01', 8], ['', 'exams.html#M01-exam1/1']]) {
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

/** 10 days: one class a day, then the review. Every number of the pages must be the number of the engine. */
const student = lang => async p => {
  const url = s.urls[lang + '-new'], ask = (name, d = {}) => p.run(`fetch('/api/${name}', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: ${JSON.stringify(JSON.stringify(d))} }).then(r => r.json())`);
  const is = async (what, code, want = true) => {
    steps++;
    let got;
    for (let i = 0; i < 200 && got !== want; i++) { if (i) await p.wait(30); got = await p.run(code).catch(e => e.message.split('\n')[0]); }
    if (got !== want) { bad(`${lang} ${what}`, `expected ${want}, got ${got}`); throw new Error(`${lang} ${what}`); }
  };
  const text = css => `document.querySelector(${JSON.stringify(css)})?.innerText ?? ''`, has = css => `!!document.querySelector(${JSON.stringify(css)})`;
  const click = async css => { await is(`button ${css}`, has(css)); await p.run(`document.querySelector(${JSON.stringify(css)}).click()`); };
  const arrive = async css => { await is(`page with ${css}`, `document.readyState === 'complete' && ${has(css)}`); };
  await p.go(url);
  const solutions = (await ask('engine').catch(() => null))?.solutions ?? {}, clock = n => ask('clock', { at: `2027-01-${String(4 + n).padStart(2, '0')}T19:00:00` });
  /** Answers the question on the page by hand: with clicks, keys and typed text. */
  const choose = async (id, right) => {
    const q = solutions[id];
    await p.run('Clock.ms = 21000');                                       // like a student who thinks for a moment
    if (q.type === 'number' || q.type === 'word') await p.run(`document.querySelector('.typed').value = ${JSON.stringify(right ? q.answers[0] : 'x9')}; document.querySelector('.typed').dispatchEvent(new Event('input', { bubbles: true }))`);
    else if (q.type === 'pairs') await p.run(`(${(pairs, right) => { const all = pairs.map(x => x[1]); document.querySelectorAll('[data-left]').forEach(x => { const a = x.parentElement.innerText.split('\n')[0]; const i = [...document.querySelectorAll('[data-left]')].indexOf(x); x.value = right ? pairs[i][1] : all[(i + 1) % all.length]; x.dispatchEvent(new Event('input', { bubbles: true })); }); }})(${JSON.stringify(q.pairs)}, ${right})`);
    else if (q.type === 'order') await p.run(`(${(order, right) => { if (!right) { document.querySelector('.sort li:nth-child(2) [data-move="-1"]').click(); document.querySelector('.sort li:nth-child(2) [data-move="-1"]').click(); return; } for (let i = 0; i < order.length; i++) for (let j = 0; j < 20; j++) { const li = [...document.querySelectorAll('.sort li')], at = li.findIndex(x => x.dataset.text === order[i]); if (at === i) break; li[at].querySelector('[data-move="-1"]').click(); } }})(${JSON.stringify(q.order)}, ${right})`);
    else {
      const want = right ? q.right : q.type === 'two' ? [q.right[0], q.wrong[0]] : [q.wrong[0]];
      if (q.type === 'two') await p.run(`document.querySelectorAll('[data-option][aria-pressed="true"]').forEach(b => b.click())`);
      for (const w of want) {
        const at = await p.run(`Pages[document.querySelector('.site').dataset.page].question.options.indexOf(${JSON.stringify(w)})`);
        await p.key(String(at + 1));
      }
    }
  };
  const answer = async (id, right) => {
    await choose(id, right);
    if (!['one', 'picture'].includes(solutions[id].type)) await click('.check');
    await is(`answer ${id}`, right ? has('.say:not(.no)') : has('.say.no'));
  };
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
  let asked = 0;
  for (let day = 0; day < 10; day++) {
    await clock(day);
    await p.go(url);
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
        if (!await p.run(has('[data-round]'))) break;                      // more than 15, or an error of another concept: one more round
        await click('[data-round]');
        await is('one more round', has('.quiz'));
      }
      if (day === 3) for (const x of await p.run(LOOK)) bad(`${lang} end of the review`, x);
      if (await ask('review').then(r => r.questions.length)) bad(`${lang} day ${day}`, 'the list of today is not empty after the review');
      if (!n) bad(lang, 'no questions');
      await p.go(url);
    }
    const due = await p.run(`JSON.stringify(Object.entries({ ...App.d.exams.modules, final: App.d.exams.final, mock: App.d.exams.mock }).filter(([, x]) => x && (x.next && x.ready || x.retake?.open)).map(x => x[0]))`).then(JSON.parse);
    for (const key of due) { let e = await exam(key, day); for (let i = 0; e.next && i < 4 && key !== 'M01'; i++) e = await exam(key, day); }   // module 1: the second part on another day
    if (due.length) await p.go(url);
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
      } else await p.run('Clock.ms = 24000');
      if (i === 1 && day === 0) {
        for (const tool of ['original', 'unclear']) { await click(`.tools [data-tool="${tool}"]`); await is(`${tool} opens`, has('dialog[open]')); for (const x of await p.run(LOOK)) bad(`${lang} ${tool}`, x); if (tool === 'unclear') { await click('dialog .btn'); await is('marked', '!document.querySelector("dialog textarea")'); } await p.key('Escape'); await is('closes', '!document.querySelector("dialog")'); }
        await p.go(`${url}${cls}.html`);                                   // the window was closed: the class goes on at the same page
        await is('same page', 'Pages.class.at', i);
        await p.run('Clock.ms = 24000');
      }
      const at = await p.run('Pages.class.at');
      await click('.next');
      await is('next step', 'Pages.class.at', at + 1);
    }
    if (day === 0) { await click('[data-feel="good"]'); await is('thanks', '!document.querySelector("[data-feel]")'); }
    if (day === 1) await is('confetti', 'document.querySelectorAll(".paper").length > 20');
    await click('.next');
    await arrive('.plan');
    const e = await ask('engine'), page = await p.run(`Object.fromEntries(Object.entries(App.d.kts).map(([k, x]) => [k, [x.status, x.recall, x.days, x.next].join(' ')]))`);
    for (const [k, x] of Object.entries(e.kts)) if ([x.status, x.recall, x.right_days, x.next].join(' ') !== page[k]) bad(`${lang} day ${day} ${k}`, `the page says ${page[k]}, the engine ${[x.status, x.recall, x.right_days, x.next].join(' ')}`);
    if (JSON.stringify(e.saved.kts) !== JSON.stringify(e.kts)) bad(`${lang} day ${day}`, 'mastery.json is not what the engine says');
    await is('number on the dashboard', text('.howfar .num b'), String(e.mastered));
    await is('average on the dashboard', `(${text('.three li b')}).replace(/\\s/g, '')`, Math.round(e.average * 100) + '%');
    await is('in the exam', text('.three li:nth-child(2) b'), String(Object.values(e.kts).filter(x => x.exam === 'right').length));
    await is('to refresh', text('.three li:nth-child(3) b'), String(Object.values(e.kts).filter(x => x.status === 'refresh').length));
    await is('minutes of the last 7 days', 'App.d.dash.weeks[0].minutes', e.minutes);
    if (e.ready != null) await is('ready for the exam', `(${text('.num.ready b')}).replace(/\\s/g, '')`, Math.round(e.ready * 100) + '%');
    steps++;
  }
  const e = await ask('engine');
  if (e.mastered < 1) bad(lang, `only ${e.mastered} mastered after 10 days`);
  for (const k of [...await p.run('App.d.modules.map(m => m.id)'), 'final', ...(lang === 'en' && !own ? ['mock'] : [])]) if (!((taken[k] ?? 0) >= 1)) bad(lang, `the exam ${k} was never possible`);
  if (!own && (taken.M01 ?? 0) < 3) bad(lang, 'no retake of module 1');
  if (!own && e.lines < 60) bad(lang, `only ${e.lines} lines in the history`);
  await p.run(`document.querySelector('[data-settings]').click()`);
  await click('[data-party="false"]');
  await is('celebrations are off', 'App.d.settings.celebrate', false);
  await click('[data-goal="15"]');
  await is('goal', `document.querySelector('[data-goal="15"]').getAttribute('aria-pressed')`, 'true');
};

const own = process.env.MASTERY_COURSES;
const jobs = [...langs.map(l => ['student ' + l, student(l)]), ...langs.map(l => ['screens ' + l, everyScreen(l), true])].filter(j => (!part || j[0].includes(part)) && (!own || Object.keys(JSON.parse(own)).some(l => j[0] === 'student ' + l)));
const first = jobs.splice(0, 3);                                           // 3 browsers side by side: more would be slower
await Promise.all(first.map(async j => { await browser(...j); while (jobs.length) await browser(...jobs.shift()); }));
await s.close();
const kinds = new Map();                                                     // the same thing in 4 widths is one line
for (const x of problems) { const k = x.replace(/ \d+/g, ' #').slice(0, 90); kinds.set(k, [...(kinds.get(k) ?? []), x]); }
console.log([...kinds.values()].slice(0, 45).map(v => v[0].slice(0, 240) + (v.length > 1 ? `   (${v.length} times)` : '')).join('\n'));
console.log(problems.size ? `${problems.size} problems` : 'No problem found', `| ${screens} screens, ${steps} steps, ${((Date.now() - start) / 1000).toFixed(0)} s`);
process.exit(problems.size ? 1 : 0);
