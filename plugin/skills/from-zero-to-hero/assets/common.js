/* Helpers of all pages. A page is a function that turns the data of a course into HTML. */
'use strict';

const App = { d: null, text: {} };                       // d = the open course with the progress, text = the fixed texts of its language

class Html { constructor(s) { this.s = s; } toString() { return this.s; } }
const raw = s => new Html(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const put = v => v instanceof Html ? v.s : Array.isArray(v) ? v.map(put).join('') : v === false || v == null ? '' : esc(v);
/** html`<b>${text}</b>`: every value is made safe, except values that are already html`…` */
const html = (parts, ...values) => raw(parts.reduce((all, p, i) => all + put(values[i - 1]) + p));

/** 1.01^24 and H_2O in a question: small and high, or small and low. */
const up = s => raw(esc(s).replace(/(?<=[\p{L}\d)])\^(-?[\p{L}\d]+|\([^)]+\))/gu, (_, x) => `<sup>${x.replace(/^\((.*)\)$/, '$1')}</sup>`).replace(/(?<=\p{L})_(\d+)/gu, '<sub>$1</sub>'));

/** The fixed text in the language of the course. t('questions', {n: 1}) takes "questions_1". */
function t(key, o = {}) {
  const all = App.text[App.d.lang];
  return all[Number(o.n) === 1 && key + '_1' in all ? key + '_1' : key].replace(/\{(\w+)\}/g, (_, name) => o[name]);
}
const pick = (key, n) => { const all = App.text[App.d.lang][key]; return all[n % all.length]; };
const pct = x => new Intl.NumberFormat(App.d.lang, { style: 'percent' }).format(x).replace(/\s/g, ' ');
const time = min => min < 60 ? t('minutes', { n: min }) : `${Math.floor(min / 60)} h ${min % 60 ? `${min % 60} min` : ''}`.trim();
/** The day of the next review, and why then. */
const reviewTime = k => dayName(k.next) + (k.reason ? ` · ${t('spacing_' + k.reason)}` : '');
const asDate = iso => new Date(iso + 'T12:00:00');
const daysTo = iso => Math.round((asDate(iso) - asDate(App.d.today)) / 864e5);
const shortDay = iso => new Intl.DateTimeFormat(App.d.lang, { day: 'numeric', month: 'short' }).formatToParts(asDate(iso))
  .filter(p => p.type !== 'literal').map(p => p.value.replace('.', '')).join(' ');
const dayName = iso => (daysTo(iso) < 0 ? t('today') : [t('today'), t('tomorrow')][daysTo(iso)]) ??
  new Intl.DateTimeFormat(App.d.lang, { weekday: 'long', day: 'numeric', month: 'long' }).format(asDate(iso));

const icon = name => raw(`<svg class="i" aria-hidden="true"><use href="#i-${name}"/></svg>`);

/** The circle of a concept: it fills up by one third with every right day. */
const WEDGE = { 1: 'M12 12V3a9 9 0 0 1 7.79 13.5Z', 2: 'M12 12V3a9 9 0 1 1-7.79 13.5Z' };
const SIGN = { mastered: 'M7.6 12.5l3 3 5.8-6.3', refresh: 'M16.4 13.4a4.7 4.7 0 1 1-.7-4.2M16.4 6.6v3.2h-3.2' };
const inDot = (status, days = 0) => SIGN[status] ? `<path class="stroke" d="${SIGN[status]}"/>`
  : status === 'new' ? '' : days ? `<path class="wedge" d="${WEDGE[Math.min(days, 2)]}"/>` : '<circle class="core" cx="12" cy="12" r="3"/>';
const dot = (status, days = 0) => raw(`<svg class="dot ${status}" viewBox="0 0 24 24" aria-hidden="true"><circle class="ring" cx="12" cy="12" r="10"/>${inDot(status, days)}</svg>`);
const STATUS = ['mastered', 'refresh', 'almost', 'learning', 'new'];
const state = (status, days) => html`<span class="state">${dot(status, days)}${t('status_' + status)}</span>`;
const isDone = k => ['mastered', 'refresh'].includes(App.d.kts[k].status);
const count = ids => ids.filter(isDone).length;
const kdot = id => {
  const k = App.d.kts[id];
  return html`<button type="button" data-kt="${id}" title="${k.name}: ${t('status_' + k.status)}"><span class="hide">${k.name}: ${t('status_' + k.status)}</span>${dot(k.status, k.days)}</button>`;
};
const dots = ids => html`<div class="dots">${ids.map(kdot)}</div>`;
const legend = () => html`<ul class="legend">${STATUS.slice().reverse().map(s => html`<li>${state(s, { learning: 1, almost: 2 }[s])}</li>`)}</ul>`;

/** Names of the theme: "Practice 2", "Grand Prix 1", "Race". Without a theme: "Class 2". */
const called = (what, n) => {
  const name = App.d.theme.names?.[what] ?? t(what);
  return n ? `${name} ${n}` : name;
};
const allClasses = () => App.d.modules.flatMap(m => m.classes);
const classOf = id => allClasses().find(c => c.id === id);
const classNr = id => Number(id.slice(-2));
/** Every module has its colour, on every page. */
const hue = i => `m${i % 8 + 1}`;
const hueOf = id => hue(Math.max(0, App.d.modules.findIndex(m => m.id === id.slice(0, 3))));

/* the parts that many pages share */
const tile = (name, tone = '') => html`<span class="tile ${tone}">${icon(name)}</span>`;
/** The scene, and next to it a few words. A small window shows: title, scene, words. */
const desk = (head, stage, body, as = '') => html`<div class="desk ${as}"><div class="head">${head}</div>${stage}<div class="body">${body}</div></div>`;
/** The line at the top of a class, a review or an exam: the way out, and the trail. trail: [{as, sign}] */
const guide = (out, trail) => html`<div class="guide">${out}<ol class="trail ${trail.length > 16 ? 'many' : ''}" aria-hidden="true">${trail.map(x => html`<li class="${x.as}"><span><b>${x.sign}</b></span></li>`)}</ol></div>`;
/** Below the words: help, then the way back and the way on. */
const foot = (help, back, next, more) => html`<div class="tools">${help && html`<div class="help">${help}</div>`}<div class="turn">${back}${next}</div>${more}</div>`;
const backTo = (attribute, hidden) => html`<button type="button" class="btn light" ${raw(attribute)} aria-label="${t('back')}" title="${t('back')}" ${hidden && raw('hidden')}>${icon('arrow-left')}</button>`;

/* one small window for notes, the original page and the concepts. above = the one that is open stays open under it */
function sheet(title, body, before = '', above = false) {
  for (const old of document.querySelectorAll('.site dialog')) if (!above || !old.open) old.remove();        // also one that was closed a moment ago
  const box = document.createElement('dialog');
  box.innerHTML = html`<div class="sheet"><header>${typeof before === 'string' ? before && tile(before) : before}<h2>${title}</h2><button type="button" class="x" aria-label="${t('close')}">${icon('x')}</button></header>${body}</div>`;
  document.querySelector('.site').append(box);
  box.addEventListener('click', e => { if (e.target === box || e.target.closest('.x')) box.close(); });
  box.addEventListener('close', () => box.remove());
  box.showModal();
  return box;
}
function conceptSheet(id) {
  const k = App.d.kts[id], about = t('about_' + k.status, { n: k.days });
  const base = k.needs.map(n => App.d.kts[n].name).join(', ');
  const box = sheet(k.name, html`<div class="concept">${Scene.one(id)}<div><p>${state(k.status, k.days)}</p><p>${about}</p></div></div>
    ${k.page && classOf(k.page[0]).ready && html`<p class="links">${k.next && html`<button type="button" class="btn slim" data-gym="${id}">${icon('barbell')}${t('gym_train')}</button>`}<button type="button" class="btn light slim" data-see="${id}">${icon('book-2')}${t('see_page')}</button></p>`}
    ${k.next && html`<div class="memory"></div>`}<dl>
    ${k.next && html`<dt>${t('next_review')}</dt><dd>${reviewTime(k)}</dd>`}
    ${k.exam && html`<dt>${t('exam_mark')}</dt><dd>${verdict(k.exam === 'right')}</dd>`}
    ${base && html`<dt>${t('needs')}</dt><dd>${base}</dd>`}
    ${k.last?.length > 0 && html`<dt>${t('last_answers')}</dt><dd class="last">${k.last.map(a => html`<span class="verdict ${a.right ? '' : 'no'}" title="${t(a.right ? 'right_word' : 'wrong_word')}">${icon(a.right ? 'check' : 'x')}${shortDay(a.day)}${a.level && html` · ${t('difficulty_' + a.level)}`}</span>`)}</dd>`}</dl>`);
  if (k.next) api('gym', { curve: id }).then(r => {                                          // how likely the student still knows it, and how it came to this
    const place = box.querySelector('.memory');
    if (!r?.curve) return place.remove();
    place.outerHTML = Curve.html(id, r.curve);
    Curve.show(box.querySelector('.memory'), id, r.curve);
  });
}
const verdict = ok => html`<span class="verdict ${ok ? '' : 'no'}">${icon(ok ? 'check' : 'x')}${t(ok ? 'right_word' : 'wrong_word')}</span>`;

/** Colours the boxes of a map, and shows the way from and to a concept. */
function colourMap(root) {
  for (const box of root.querySelectorAll('.map .kt')) {
    const k = App.d.kts[box.dataset.kt];
    box.setAttribute('class', `kt ${k.status}`);
    box.setAttribute('aria-label', `${k.name}: ${t('status_' + k.status)}`);
    box.insertAdjacentHTML('beforeend', `<svg x="-9" y="-9" width="23" height="23" viewBox="0 0 24 24">${dot(k.status, k.days).s.replace(/^<svg/, '<svg width="24" height="24"')}</svg>`);
    const near = on => box.closest('svg.map').querySelectorAll('.lines path').forEach(p =>
      p.classList.toggle('on', on && [p.dataset.from, p.dataset.to].includes(box.dataset.kt)));
    box.addEventListener('pointerenter', () => near(true));
    box.addEventListener('pointerleave', () => near(false));
    box.addEventListener('focus', () => near(true));
    box.addEventListener('blur', () => near(false));
    box.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); conceptSheet(box.dataset.kt); } });
  }
}
/** The map of one module. On a small page: the same concepts as a list of levels, the base first. */
function mapBox(m) {
  const ids = m.classes.flatMap(c => c.kts), level = {}, kts = App.d.kts;
  const depth = (k, seen = []) => level[k] ??= 1 + Math.max(-1, ...kts[k].needs.filter(n => ids.includes(n) && !seen.includes(n)).map(n => depth(n, [...seen, k])));
  ids.forEach(k => depth(k));
  const rows = [...new Set(Object.values(level))].sort((a, b) => a - b).map(n => ids.filter(k => level[k] === n));
  if (!ids.length) return html`<p class="small">${t('module_soon')}</p>`;
  return html`<div class="mapbox wide-page">${raw(m.map)}</div>
    <ol class="levels small-page">${rows.map(row => html`<li>${row.map(k => html`<button type="button" class="${kts[k].status}" data-kt="${k}">${dot(kts[k].status, kts[k].days)}${kts[k].name}</button>`)}</li>`)}</ol>`;
}

/** The numbers of a chart, where the mouse is. find(x) = {x, y, text} */
function hover(box, top, bottom, find) {
  const clear = () => box.querySelectorAll('.tip, .hair').forEach(n => n.remove()), svg = box.firstElementChild;
  svg.addEventListener('pointermove', e => {
    const at = find(e.clientX - box.getBoundingClientRect().left), tip = Object.assign(document.createElement('div'), { className: 'tip', textContent: at.text });
    clear();
    svg.insertAdjacentHTML('beforeend', `<line class="hair" x1="${at.x}" x2="${at.x}" y1="${top}" y2="${bottom}"/>`);
    box.append(tip);
    const half = tip.offsetWidth / 2;
    tip.style.cssText = `left:${Math.max(half, Math.min(box.clientWidth - half, at.x))}px;top:${at.y - 12}px`;
  });
  svg.addEventListener('pointerleave', clear);
}

const topLine = now => html`<div class="top"><span class="course">${tile(App.d.theme.icon)}${App.d.name}</span><nav>
  ${[['dashboard', 'layout-dashboard'], ['journey', 'route'], ['gym', 'barbell'], ['exams', 'clipboard-check']].filter(([page]) => page !== 'exams' || App.d.exams).map(([page, i]) => html`<button type="button" data-go="${page}" ${now === page && raw('aria-current="page"')}>${icon(i)}${t('nav_' + page)}</button>`)}<button type="button" class="gear" data-settings aria-label="${t('settings')}" title="${t('settings')}">${icon('settings')}</button></nav></div>`;

const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
/** One second of paper, cut at the edge of its page. Not if the student or the computer is set to less movement, and not in the middle of a focus block. */
function celebrate(place) {
  if (calm() || Focus.b || !App.d.settings.celebrate) return;
  const colours = ['#ffe07a', '#93cd72', '#93bfee', '#f3a055', '#e58ba3'], box = document.createElement('div');
  box.className = 'papers';
  for (let i = 0; i < 46; i++) {
    const p = document.createElement('i'), way = Math.random() * Math.PI * 2, far = 120 + Math.random() * 230;
    p.className = 'paper';
    p.style.cssText = `--c:${colours[i % 5]};--x:${Math.cos(way) * far}px;--y:${Math.sin(way) * far * .8 + 90}px;--turn:${Math.random() * 900 - 450}deg;animation-delay:${Math.random() * .12}s`;
    box.append(p);
  }
  place.append(box);
  setTimeout(() => box.remove(), 1500);
}

const Pages = {};                                        // name: {html(d), ready(root, d)}
