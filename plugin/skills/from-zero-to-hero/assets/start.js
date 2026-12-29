/* Starts a page: gets the state from the study server, draws the page, and connects the buttons that are the same everywhere. */
const memory = {                                         // only for comfort: the place in a class
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { v === '' ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch { /* not allowed: fine */ } }
};
/** One monotonic clock at a time. Snapshots overwrite the same visit after a reload. */
const Clock = {
  limit: 60000, away: false,                             // so long without a movement: the student is not there
  start(context) {
    this.finish();
    if (!context) return;
    const key = this.key = 'study:' + JSON.stringify([App.d.name, location.pathname, context]);
    let prior;
    try { prior = JSON.parse(sessionStorage.getItem(key)); } catch {}
    this.session ??= prior?.sessionId ?? crypto.randomUUID();
    if (prior) this.session = prior.sessionId;
    this.visit = prior ?? { ...context, sessionId: this.session, attemptId: crypto.randomUUID(),
      startedAt: new Date().toISOString(), events: [], seq: 0, elapsed: 0, active: 0 };
    this.last = this.seen = performance.now();
    this.limit = 1000 * (context.kind === 'reading' ? Math.max(120, words()) : context.kind === 'answer' ? 120 : 60);      // to read and to think needs no hand: one second for every word
    this.paused = false;
    this.idle = 0;
    this.away = !document.hasFocus();
    if (prior) {
      this.visit.elapsed = Math.max(this.visit.elapsed, (Date.now() - Date.parse(this.visit.startedAt)) / 1000);
      this.event('resume');
    }
    this.save(prior ? 'resume' : 'start');
    if (document.hidden || this.away) this.pause(document.hidden ? 'hidden' : 'blur');
  },
  tick() {
    if (!this.visit) return;
    const now = performance.now(), delta = now - this.last;
    this.visit.elapsed += delta / 1000;
    if (!this.paused) {
      const active = Math.max(0, Math.min(now, this.seen + this.limit) - this.last);
      this.visit.active += active / 1000;
      Focus.add(active / 1000);
      if (active < delta) {
        this.idle = delta - active;
        this.paused = 'idle';
        this.event('idle');
        this.save('pause');
      }
    } else if (this.paused === 'idle') this.idle += delta;
    this.last = now;
  },
  event(reason) { this.visit.events.push({ at: new Date().toISOString(), reason }); },
  save(state) {
    const v = this.visit;
    Focus.follow(state, this.paused);
    if (Focus.b) v.plannedSeconds = Focus.b.planned;
    v.state = state;
    v.seq++;
    if (state === 'pause' || state === 'start' || state === 'resume') {
      try { sessionStorage.setItem(this.key, JSON.stringify(v)); } catch {}
    }
    return api('activity', v);
  },
  pause(reason) {
    this.tick();
    if (!this.visit || this.paused === reason) return;
    this.idle = 0;
    this.paused = reason;
    this.event(reason);
    this.save('pause');
  },
  resume(input = false) {
    this.tick();
    if (!this.visit || this.away || document.hidden || this.manual || this.paused === 'idle' && !input) return;
    const still = this.paused === 'idle' ? this.idle / 1000 : 0;
    this.idle = 0;
    if (Focus.back()) return;
    this.seen = performance.now();
    if (!this.paused) return;
    this.paused = false;
    this.event('resume');
    this.save('resume');
    if (this.visit.kind === 'reading' && still >= 30 && still <= 900) this.offer(still);
  },
  /** Nobody moved for a long time: perhaps the student only read. One quiet line asks, and no answer is fine, too. */
  offer(seconds) {
    const visit = this.visit;
    beside(t('reading_confirm', { n: Math.round(seconds / 60) }), t('reading_count'), () => {
      if (this.visit !== visit) return;
      visit.active += seconds;
      Focus.add(seconds);
      this.event('confirmed');
      this.save('resume');
    });
  },
  /** The explanation was open during this question. Saved at once: after a reload the answer is still one with help. */
  help() {
    if (!this.visit) return;
    this.visit.assisted = true;
    this.save(this.paused ? 'pause' : 'resume');
  },
  snapshot() { this.tick(); return this.visit && { ...this.visit, answeredAt: new Date().toISOString() }; },
  seconds() { this.tick(); return this.visit?.active ?? 0; },
  finish() {
    if (!this.visit) return;
    this.tick();
    const saved = this.save('finish');
    this.forget();
    return saved;
  },
  /** The end of a class. It is over when the study server has it: without a reply nothing is forgotten, and the student presses again. */
  async complete() {
    if (!this.visit) return true;
    this.tick();
    if (!await this.save('complete')) return false;
    this.forget();
    return true;
  },
  forget() {
    try { sessionStorage.removeItem(this.key); } catch {}
    this.visit = null;
    document.querySelector('.beside')?.remove();
  }
};
/** How many words the student sees. */
const words = () => (document.querySelector('.site main')?.innerText ?? '').split(/\s+/).length;
/** One line at the edge of the page, with one button. It covers nothing that has to be read. */
function beside(text, name, run) {
  document.querySelector('.beside')?.remove();
  const box = document.createElement('div');
  box.className = 'beside';
  box.setAttribute('role', 'status');
  box.innerHTML = html`<p>${text}</p><button type="button" class="btn light slim">${name}</button><button type="button" class="x" aria-label="${t('close')}">${icon('x')}</button>`;
  box.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    box.remove();
    if (!b.matches('.x')) run();
  });
  document.querySelector('.site').append(box);
}
setInterval(() => Clock.tick(), 500);
for (const x of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchstart', 'scroll']) addEventListener(x, e => {
  if (x !== 'pointermove' || e.movementX || e.movementY) Clock.resume(true);                 // a page that changes under a mouse that rests is no movement
}, { passive: true, capture: true });
addEventListener('blur', () => { Clock.away = true; Clock.pause('blur'); });
addEventListener('focus', () => { Clock.away = false; Clock.resume(); });
document.addEventListener('visibilitychange', () => document.hidden ? Clock.pause('hidden') : Clock.resume());
addEventListener('pagehide', () => Clock.pause('leave'));

/** Asks the study server. null = it did not work, and the student has read why. */
async function api(name, d = {}) {
  try {
    const r = await fetch(`/api/${name}`, { method: 'POST', keepalive: name === 'activity' || name === 'block', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(d) });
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
/** Progressive enhancement: the complete explanation stays readable without controls. */
function prepareVisuals(root) {
  for (const figure of root.querySelectorAll('.v-story, .v-branch')) {
    if (figure.dataset.ready) continue;
    figure.dataset.ready = '1';
    const frames = [...figure.querySelectorAll('.v-frame')];
    const tools = document.createElement('div');
    tools.className = 'v-tools';
    const action = (name, run, sign) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'btn light slim';
      button.name = name;
      if (sign) label(button, name, sign);
      else button.textContent = t(name);
      button.addEventListener('click', run);
      tools.append(button);
      return button;
    };
    const label = (button, name, sign) => {
      button.innerHTML = icon(sign);
      button.title = t(name);
      button.setAttribute('aria-label', t(name));
    };
    if (frames.length > 1) {
      let current = 0, seen = 0;
      const last = frames.length - 1, stage = figure.closest('.stage:not(.v-feedback)'), high = () => stage.clientHeight;
      const prev = action('visual_prev', () => show(current - 1), 'arrow-left');
      const at = document.createElement('b');
      tools.append(at);
      const next = action('visual_next', () => show(current + 1), 'arrow-right');
      const all = action('visual_all', () => show(current === -1 ? 0 : -1));
      const show = i => {
        const here = tools.contains(document.activeElement);
        current = i;
        seen = i === -1 ? last : Math.max(seen, i);
        frames.forEach((frame, j) => { frame.hidden = i !== -1 && i !== j; });
        prev.hidden = at.hidden = next.hidden = i === -1;
        prev.disabled = i <= 0;
        next.disabled = i === last;
        at.textContent = `${i + 1}/${frames.length}`;
        all.textContent = i === -1 ? t('visual_steps') : t('visual_all');
        rows(figure);
        if (here && !document.activeElement.matches('.v-tools :enabled')) (i === last ? prev : i === -1 ? all : next).focus();      // the keyboard stays at the drawing
        figure.dispatchEvent(new CustomEvent('step', { bubbles: true, detail: seen < last && { n: seen + 2, of: frames.length } }));
      };
      /** The way on goes through all steps first. false = the student has seen them all. */
      figure.further = () => {
        if (seen === last) return false;
        show(seen + 1);
        figure.scrollIntoView({ block: 'nearest', behavior: calm() ? 'auto' : 'smooth' });
        return true;
      };
      tools.addEventListener('keydown', e => {
        const to = current + ({ ArrowRight: 1, ArrowLeft: -1 }[e.key] ?? 0);
        e.stopPropagation();
        if (to !== current && current !== -1 && frames[to]) show(to);
      });
      const one = stage && (frames.forEach((frame, j) => { frame.hidden = j > 0; }), high());
      if (stage) frames.forEach(frame => { frame.hidden = false; });
      show(stage && high() <= one + 1 ? -1 : 0);                             // all of them at once, if the stage has room for it
    } else tools.addEventListener('keydown', e => e.stopPropagation());
    const zoom = action('visual_zoom', () => {
      const large = figure.classList.toggle('v-large');
      label(zoom, large ? 'visual_reset' : 'visual_zoom', large ? 'minus' : 'plus');
      rows(figure);
    }, 'plus');
    figure.setAttribute('aria-live', 'polite');
    figure.append(tools);
  }
}

/** An arrow always points to the next thing. A row with an arrow never breaks in the middle: it goes down, and the arrow turns. */
function rows(root) {
  for (const row of root.querySelectorAll('.v-row')) {
    const parts = [...row.children];
    row.classList.remove('down');
    row.classList.toggle('down', !!row.querySelector('.v-arrow') && parts.some(x => x.offsetTop > parts[0].offsetTop + 4));
  }
}

function fit() {
  prepareVisuals(document);
  rows(document);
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
    Focus.begin(site.dataset.page);
    page.begin?.();
    await page.load?.();
    const show = () => {
      const root = document.createElement('div');
      root.innerHTML = page.html(App.d);
      site.replaceChildren(root);
      page.ready?.(root, App.d, show);
      Focus.mark(root);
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
    else if (at('gym')) { if (document.querySelector('.site').dataset.page === 'gym') location.hash = at('gym'); else this.open(`gym.html#${at('gym')}`); }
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
