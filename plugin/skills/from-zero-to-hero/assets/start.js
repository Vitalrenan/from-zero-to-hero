/* Starts a page: gets the state from the study server, draws the page, and connects the buttons that are the same everywhere. */
const memory = {                                         // only for comfort: the place in a class
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { v === '' ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* not allowed: fine */ } }
};
/** Active time: it stops when the window is not in front, and when nothing happens for a minute. */
const Clock = {
  ms: 0, last: 0, seen: 0, away: false, limit: 60000,
  start() { this.ms = 0; this.last = this.seen = performance.now(); },
  tick() {
    const now = performance.now(), step = Math.min(2000, now - this.last);
    if (!this.away && !document.hidden && now - this.seen < this.limit) this.ms += step;
    this.last = now;
  },
  seconds() { this.tick(); return Math.round(this.ms / 100) / 10; }
};
setInterval(() => Clock.tick(), 500);
for (const x of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll']) addEventListener(x, () => { Clock.tick(); Clock.seen = performance.now(); }, { passive: true, capture: true });
addEventListener('blur', () => { Clock.tick(); Clock.away = true; });
addEventListener('focus', () => { Clock.tick(); Clock.away = false; Clock.seen = performance.now(); });
document.addEventListener('visibilitychange', () => Clock.tick());

/** Asks the study server. null = it did not work, and the student has read why. */
async function api(name, d = {}) {
  try {
    const r = await fetch(`/api/${name}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
    if (r.ok) { document.querySelector('.offline')?.remove(); return await r.json(); }
  } catch { /* the window of the server is closed */ }
  offline();
  return null;
}
function offline() {
  if (document.querySelector('.offline')) return;
  const p = Object.assign(document.createElement('p'), { className: 'offline', textContent: t('offline') });
  p.setAttribute('role', 'alert');
  document.querySelector('.site').prepend(p);
}

/** Drawings that do not fit. A long formula gets smaller, but never too small to read: after that it can be moved with the finger.
    A row of boxes, years or stations that is too long goes down instead of to the right. */
function fit() {
  for (const f of document.querySelectorAll('.formula')) {
    f.style.fontSize = '';
    const size = parseFloat(getComputedStyle(f).fontSize), most = f.scrollWidth / f.clientWidth;
    if (most > 1) f.style.fontSize = `${Math.max(16, Math.floor(size / most * 10) / 10)}px`;
  }
  const all = [...document.querySelectorAll('.boxes, .timeline, .cycle')];
  all.forEach(x => { x.classList.remove('down'); x.parentElement.classList.remove('columns'); });
  const long = all.filter(x => {
    const parts = [...x.children].filter(p => p.tagName === 'LI'), first = parts[0];
    if (x.matches('.cycle')) return x.clientWidth < 440;
    if (x.matches('.timeline')) return parts.some(p => p.clientWidth < 104 || [...p.children].some(y => y.scrollWidth > p.clientWidth));
    return parts.some(p => p.offsetTop >= first.offsetTop + first.offsetHeight || p.scrollWidth > p.clientWidth + 1) || x.scrollWidth > x.clientWidth + 1;
  });
  for (const x of long) {                                                   // two rows of one drawing always look the same
    const same = all.filter(y => y.parentElement === x.parentElement && y.className === x.className);
    x.parentElement.classList.toggle('columns', same.length > 1);
    same.forEach(y => y.classList.add('down'));
  }
  document.querySelectorAll('figure.stage').forEach(grow);
}
/** A small drawing grows until it fills the stage, at most 1.3 times: the picture is what the student looks at first. No word moves to another line for it. */
function grow(stage) {
  const parts = [...stage.children], s = getComputedStyle(stage);
  parts.forEach(x => { x.style.zoom = ''; });
  const high = stage.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom), tops = parts.map(x => x.getBoundingClientRect());
  const wide = x => {                                                       // how many times its width fits
    if (x.matches('.cycle')) return x.parentElement.clientWidth / x.offsetWidth;
    if (!x.matches('.boxes, .timeline, .tree, .howto, .duo, .gridbox, .formula, .code')) return 1;
    const room = x.matches('.tree, .howto, .down') && !stage.matches('.columns') ? stage.clientWidth - parseFloat(s.paddingLeft) * 2 : x.offsetWidth;
    x.style.width = 'max-content';
    const own = x.offsetWidth;                                              // so wide that every text is one line
    x.style.width = '';
    return room / own;
  };
  const size = Math.min(1.3, high / (Math.max(...tops.map(r => r.bottom)) - Math.min(...tops.map(r => r.top))), ...parts.map(wide)) * .985;
  if (size > 1.04) parts.forEach(x => { x.style.zoom = size.toFixed(3); });
}

/** Light or dark. The course keeps it, and the browser remembers it for the first moment of the next page. */
function paint(theme) {
  document.documentElement.dataset.theme = theme;
  memory.set('mastery theme', theme === 'dark' ? theme : '');
}

const Start = {
  async fresh() {
    const s = await api('state');
    if (!s) return false;
    const c = App.course, kts = Object.fromEntries(Object.entries(c.kts).map(([k, x]) => [k, { ...x, ...(s.kts[k] ?? { status: 'new', days: 0, recall: 0, next: null, exam: null, last: [] }) }]));
    App.d = { ...c, ...s, kts, modules: c.modules.map(m => ({ ...m, exam: s.exams?.modules[m.id] })) };
    paint(s.settings.theme);
    return true;
  },
  async go() {
    App.d = App.course;
    document.body.insertAdjacentHTML('afterbegin', `<svg width="0" height="0" style="position:absolute" aria-hidden="true">${App.sprite}</svg>`);
    const site = document.querySelector('.site'), page = Pages[{ index: 'dashboard' }[site.dataset.page] ?? site.dataset.page];
    if (!await this.fresh()) return;
    page.begin?.();
    await page.load?.();
    const show = () => {
      const root = document.createElement('div');
      root.innerHTML = page.html(App.d);
      site.replaceChildren(root);
      page.ready?.(root, App.d, show);
      fit();
    };
    this.show = show;
    site.addEventListener('click', e => this.click(e));
    document.addEventListener('keydown', e => { if (!document.querySelector('.site dialog') && !e.ctrlKey && !e.altKey && !e.metaKey) page.keys?.(e); });
    addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
    addEventListener('resize', fit);
    if (page.hash) addEventListener('hashchange', async () => { if (await this.fresh()) { await page.load(); show(); scrollTo(0, 0); } });
    show();
  },
  open(name) { location.href = name; },
  click(e) {
    const at = key => e.target.closest(`[data-${key}]`)?.dataset[key];
    if (at('go')) this.open({ dashboard: 'index.html' }[at('go')] ?? `${at('go')}.html`);
    else if (at('exam') != null) { if (document.querySelector('.site').dataset.page === 'exams' && location.hash.slice(1) !== at('exam')) location.hash = at('exam'); else this.open(`exams.html#${at('exam')}`); }
    else if (at('class')) this.open(`${at('class')}.html`);
    else if (at('see')) { const [cls, n] = App.d.kts[at('see')].page; window.open(`${cls}.html#p${n}`, '_blank'); }
    else if (at('compare')) compareSheet(...at('compare').split(' '));
    else if (at('settings') != null) settingsSheet();
    else if (at('kt')) conceptSheet(at('kt'));
  }
};
function settingsSheet() {
  const s = App.d.settings, box = sheet(t('settings'), html`<h3>${t('daily_goal')}</h3><div class="switch" data-goals>${App.d.goals.map(n => html`<button type="button" data-goal="${n}" aria-pressed="${String(n === s.goal)}">${n}</button>`)}</div><p class="small">${t('daily_goal_hint')}</p>
    <h3>${t('appearance')}</h3><div class="switch">${['light', 'dark'].map(x => html`<button type="button" data-theme="${x}" aria-pressed="${String(x === s.theme)}">${icon({ light: 'sun', dark: 'moon' }[x])}${t(x)}</button>`)}</div>
    <h3>${t('celebrations')}</h3><div class="switch">${[true, false].map(x => html`<button type="button" data-party="${String(x)}" aria-pressed="${String(x === s.celebrate)}">${t(x ? 'on' : 'off')}</button>`)}</div>`, 'settings');
  box.addEventListener('click', async e => {
    const goal = e.target.closest('[data-goal]'), party = e.target.closest('[data-party]'), theme = e.target.closest('button[data-theme]'), b = goal ?? party ?? theme;
    if (!b || !await api('settings', goal ? { goal: Number(goal.dataset.goal) } : theme ? { theme: theme.dataset.theme } : { celebrate: party.dataset.party === 'true' })) return;
    b.parentElement.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
    if (theme) paint(App.d.settings.theme = theme.dataset.theme);
    if (goal) box.addEventListener('close', async () => { await Start.fresh(); Start.show(); }, { once: true });
    if (party) App.d.settings.celebrate = party.dataset.party === 'true';
  });
}
/** Two concepts that are easy to confuse, side by side. */
function compareSheet(a, b) {
  const c = App.d.compare.find(x => x.kts.includes(a) && x.kts.includes(b));
  if (!c) return conceptSheet(a);
  const [x, y] = c.kts.map(k => App.d.kts[k].name);
  sheet(t('compare'), html`<p class="same">${icon('check')}<span><b>${t('same')}:</b> ${c.same}</span></p><div class="scroll"><table class="grid compare"><thead><tr><th></th><th>${x}</th><th>${y}</th></tr></thead><tbody>
    ${c.differs.map(([what, one, two]) => html`<tr><th>${what}</th><td>${one}</td><td>${two}</td></tr>`)}</tbody></table></div>
    <div class="note t-violet">${tile('bulb')}<p><b>${c.remember}</b></p></div>`, 'arrows-left-right').classList.add('large');
}
