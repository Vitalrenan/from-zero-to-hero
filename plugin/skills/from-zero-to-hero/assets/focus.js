/* A focus block: 5, 7 or 12 minutes of study. The clock of start.js counts, this file adds its seconds up, and the study server keeps them.
   The dashboard asks how long, a class and the review show the time that is left, and block.html shows how it went and offers the break. */
const minSec = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
/** A clock face with 12 minutes: `all` of them belong to the block, `on` are full. A dashed minute is not there yet. */
function dial(all, on, as = '') {
  const at = (r, a) => `${(24 + r * Math.sin(a * Math.PI / 180)).toFixed(2)} ${(24 - r * Math.cos(a * Math.PI / 180)).toFixed(2)}`;
  const part = (i, share, name) => { const a = i * 30 + 3, b = a + 24 * share; return `<path class="${name}" d="M${at(22, a)}A22 22 0 0 1 ${at(22, b)}L${at(13, b)}A13 13 0 0 0 ${at(13, a)}Z"/>`; };
  return raw(`<svg class="dial ${as}" viewBox="0 0 48 48" aria-hidden="true">${Array.from({ length: 12 }, (_, i) => part(i, 1, i < all ? 'of' : '') + (on > i ? part(i, Math.min(1, on - i), 'on') : '')).join('')}</svg>`);
}

const Focus = {
  b: null,                                               // the open block, only on a page where the student studies
  time: 0, seq: 0, sent: 0,                              // its seconds up to now, the messages, and when the last one went out
  since: null, why: '',                                  // when the student stopped, and why
  hold: false,                                           // a block from before: nothing counts until the student has decided
  LONG: 60, IDLE: 300,                                   // away for so many seconds: ask how it goes on

  get left() { return Math.max(0, Math.ceil(this.b.planned - this.time)); },
  get over() { return !!this.b && this.time >= this.b.planned; },

  /* ---- on a page of a class, in the review and in the gym */

  begin(page) {
    const open = App.d.dash.block?.open;
    if (!open || !['class', 'review', 'gym'].includes(page)) return;
    this.take(open);
    this.hold = open.away >= this.LONG && !this.over;
    document.querySelector('.site').addEventListener('click', e => {
      const what = e.target.closest('[data-focus]')?.dataset.focus;
      if (what === 'pause') this.wait('block_paused', 'player-pause');
      if (what === 'end') this.close();
      if (what === 'clock') { memory.set('mastery clock', memory.get('mastery clock') ? '' : 'hidden'); this.mark(); document.querySelector('[data-focus="clock"]').focus(); }
    });
  },
  take(open) {
    const [id, seconds] = (memory.get('mastery block') ?? '').split(' ');                 // the last seconds before a window was closed
    this.b = open;
    this.time = Math.max(open?.active ?? 0, id === open?.id ? Number(seconds) || 0 : 0);
  },
  place() {
    const read = App.lesson?.steps.slice(0, Pages.class.at + 1).filter(s => s.n);
    return read ? { class: App.lesson.id, page: read.at(-1)?.n ?? 1 } : { [document.querySelector('.site').dataset.page]: true };                     // review or gym
  },
  async send(what, more) {
    const id = this.b.id;
    this.sent = performance.now();
    this.tab ??= crypto.randomUUID();
    const r = await api('block', { do: what, id, tab: this.tab, seq: ++this.seq, active: Math.round(this.time * 10) / 10, session: Clock.visit?.sessionId, place: this.place(), ...more });
    if (!r || what === 'end' || this.b?.id !== id) return r;
    if (r.open?.id === id) this.time = Math.max(this.time, r.open.active);                 // the student studied in another window, too
    else {                                                                                 // the block was closed there
      this.take(r.open);
      this.mark();
      if (this.b) this.send('go');
    }
    return r;
  },
  /** What the clock of the page says: the student studies, or stops. After "finish" the next page or question starts at once. */
  follow(state, why) {
    if (!this.b || this.hold || state === 'finish' || state === 'complete') return;
    if (state === 'pause') {
      const ago = why === 'idle' ? Clock.idle : 0;
      this.why = why;
      this.since ??= performance.now() - ago;
      this.send('stop', { why, ago: Math.round(ago / 1000) });
    } else {
      this.since = null;
      this.send('go');
    }
    this.draw();
  },
  /** Seconds of study. When the time is over the page only says so: the open question stays open, and nothing is sent for the student. */
  add(s) {
    if (!this.b || this.hold) return;
    const before = this.over;
    this.time += s;
    Clock.visit.focus = (Clock.visit.focus ?? 0) + s;
    if (this.over && !before) { this.send('go'); this.mark(); }
    else if (performance.now() - this.sent > 15000) this.send('go');
    this.draw();
  },
  draw() {
    const box = document.querySelector('.focus .left'), second = Math.floor(this.time);
    if (box && !this.over) {
      box.classList.toggle('still', !!Clock.paused);
      if (box.dataset.at !== String(this.left)) { box.dataset.at = this.left; box.innerHTML = this.clock(); }
    }
    if (this.second !== second) memory.set('mastery block', `${this.b.id} ${this.second = second}`);
  },
  clock() {
    const hidden = memory.get('mastery clock');
    return html`${hidden ? icon('hourglass') : dial(this.b.planned / 60, this.left / 60)}<b>${hidden ? t('block_on') : minSec(this.left)}</b>`;
  },

  /** The block on the page. Called again after every new drawing of the page. */
  mark(root = document.querySelector('.site')) {
    root.querySelector('.focus')?.remove();
    if (!this.b) return;
    const line = root.querySelector('.guide') ?? root.querySelector('.head .eyebrow'), eye = memory.get('mastery clock') ? 'block_show' : 'block_hide';
    const button = (what, name, sign) => html`<button type="button" data-focus="${what}" aria-label="${t(name)}" title="${t(name)}">${icon(sign)}</button>`;
    line.insertAdjacentHTML('beforeend', html`<span class="focus">${this.over
      ? html`<span class="left" role="status">${icon('hourglass')}<b>${t('block_over')}</b>${root.querySelector('.turn .next:not([data-go], [data-focus])') && html`<span class="wide-page small">${t('block_calm')}</span>`}</span>${button('end', 'block_end', 'flag-3')}`
      : html`<span class="left ${Clock.paused ? 'still' : ''}" role="timer" aria-label="${t('block')}">${this.clock()}</span>${button('clock', eye, eye === 'block_show' ? 'eye' : 'eye-off')}${button('pause', 'block_pause', 'player-pause')}`}</span>`);
    root.querySelector('[data-pause]')?.remove();                                          // one way to pause is enough
    if (this.over) this.lead(root);
    if (this.hold && !document.querySelector('.site dialog')) this.wait('block_back', 'hourglass');
  },
  /** The time is over: the way forward leads to the page after the block. An open page or question is finished first. */
  lead(root) {
    const next = root.querySelector('.turn .next'), ways = root.querySelector(':is([data-step="end"], [data-step="today"]) .ways');
    if (next) {
      next.querySelector('span').textContent = t('block_see');
      if (next.dataset.go) { delete next.dataset.go; next.dataset.focus = 'end'; }
    }
    if (ways && !ways.querySelector('[data-focus]')) {
      ways.querySelectorAll('.btn').forEach(b => b.classList.add('light'));
      ways.insertAdjacentHTML('afterbegin', html`<button type="button" class="btn" data-focus="end"><span>${t('block_see')}</span>${icon('arrow-right')}</button>`);
    }
  },
  /** The student comes back to the page. After a long time they decide first. */
  back() {
    if (!this.b || this.hold || this.over || !this.since || (performance.now() - this.since) / 1000 < (this.why === 'idle' ? this.IDLE : this.LONG)) return false;
    this.wait('block_back', 'hourglass');
    return true;
  },
  /** A small window with the time that is left. The clock stands still until it is closed, and to close it means to go on. */
  wait(title, sign) {
    Clock.pause('manual');
    const n = this.b.planned / 60, opened = performance.now();
    const box = Clock.manual = sheet(t(title), html`<div class="concept">${dial(n, this.left / 60, 'large')}<div><p><b>${t('block_left_of', { time: minSec(this.left), n })}</b></p><p>${t('block_kept')}</p></div></div>
      <div class="ways"><button type="button" class="btn" data-on autofocus><span>${t('block_go_on')}</span>${icon('player-play')}</button><button type="button" class="btn light" data-end><span>${t('block_end')}</span>${icon('flag-3')}</button></div>${this.others()}`, sign, true);
    box.addEventListener('click', e => { if (e.detail && performance.now() - opened < 500) e.stopImmediatePropagation(); }, true);      // this click only brought the window to the front
    box.addEventListener('click', async e => {
      const b = e.target.closest('[data-on], [data-begin], [data-end]');
      if (!b) return;
      if (b.matches('[data-end]')) { this.close(); return; }
      if (b.dataset.begin) {
        const r = await api('block', { do: 'start', seconds: Number(b.dataset.begin) });
        if (!r) return;
        this.take(r.open);
      }
      box.close();
    });
    box.addEventListener('close', () => {
      if (Clock.manual !== box) return;                                                    // another window is open by now, and the clock waits for that one
      Clock.manual = this.since = null;
      this.hold = false;
      Clock.resume();
      this.mark();
    });
  },
  others: () => html`<p class="label">${t('block_other')}</p><div class="go left">${App.d.dash.block.lengths.map(x => html`<button type="button" class="btn light slim" data-begin="${x.seconds}">${t('minutes', { n: x.seconds / 60 })}</button>`)}</div>`,
  /** The block is over, because the time is over or the student wants it. true = the page after it opens. */
  async close() {
    if (this.closing) return true;
    this.closing = true;
    const r = await this.send('end');
    this.closing = false;
    if (!r) return false;
    this.b = null;
    this.show(r);
    return true;
  },
  show: r => Start.open(r.kept === false ? 'index.html' : 'block.html'),                  // a few seconds are no block: there is nothing to show

  /* ---- on the dashboard, and on the page after a block */

  /** The block that is open, or the question how long the next one is. Nothing to study: nothing to ask. */
  card(d, title = true) {
    const b = d.dash.block;
    this.title = title;
    return (b.open || b.to) && html`<section class="ask" data-ask>${b.open ? this.opened(d, b.open) : this.chooser(d)}</section>`;
  },
  where: p => p?.class && classOf(p.class) ? `${called('class', classNr(p.class))}: ${classOf(p.class).title}, ${t('page_nr', { n: p.page })}` : p?.review ? t('review') : p?.gym ? t('nav_gym') : '',
  opened(d, o) {
    const n = o.planned / 60, left = Math.max(0, Math.ceil(o.planned - o.active)), on = left && o.to;
    return html`<div class="concept">${dial(n, left / 60 || n, 'large')}<div><h2 class="label">${t('block')}</h2><p><b>${left ? t('block_left_of', { time: minSec(left), n }) : t('block_over')}</b></p><p class="small">${this.where(o.place)}</p></div></div>
      <button type="button" class="btn next" ${raw(on ? `data-on="${esc(o.to)}"` : 'data-end')}><span>${t(on ? 'block_go_on' : 'block_see')}</span>${icon('arrow-right')}</button>${d.dash.block.to && this.others()}`;
  },
  chooser(d) {
    const b = d.dash.block, chosen = this.pick ?? b.suggest, x = b.lengths.find(l => l.seconds === chosen), wait = x ? d.dash.review.questions - x.questions : 0;
    const fits = x ? [['questions', 'refresh', 'questions'], ['pages', 'book-2', 'block_pages'], ['exercises', 'pencil', 'block_exercises']].filter(([k]) => x[k]) : [];
    return html`${this.title && html`<h2 class="${b.last ? 'label' : ''}">${t(b.last ? 'block' : 'block_ask')}</h2>`}
      <div class="picks" role="group" aria-label="${t('block_ask')}">${b.lengths.map(l => html`<button type="button" data-pick="${l.seconds}" aria-pressed="${String(l === x)}">${dial(l.seconds / 60, l.seconds / 60)}<b>${t('minutes', { n: l.seconds / 60 })}</b><small>${t('block_use_' + l.seconds)}</small></button>`)}</div>
      ${b.suggest && b.suggest !== b.last && html`<p class="small">${t('block_suggest', { left: b.left, n: b.suggest / 60 })}</p>`}
      ${fits.length > 0 && html`<div class="fits"><p class="small">${t('block_fits')}</p><ul class="tags">${fits.map(([k, sign, text]) => html`<li class="tag">${icon(sign)}${t(text, { n: x[k] })}</li>`)}</ul>${wait > 0 && html`<p class="small">${t('block_wait', { n: wait })}</p>`}</div>`}
      ${x && html`<button type="button" class="btn next" data-begin="${chosen}"><span>${t('block_start', { n: chosen / 60 })}</span>${icon('arrow-right')}</button>`}${this.balance(b)}`;
  },
  /** The goal of the day. The blocks fill it, and nothing here changes it. */
  balance: b => html`<div class="balance"><p><span>${t('block_goal', { n: b.today, of: b.goal })}</span><span>${b.left ? t('block_goal_left', { n: b.left }) : t('block_goal_done')}</span></p><span class="meter"><i style="width:${Math.min(100, Math.round(b.today / b.goal * 100))}%"></i></span></div>`,

  listen(root, d) {
    const b = d.dash.block, open = to => Start.open(to === 'review' ? 'review.html' : `${to}.html`);
    root.querySelector('[data-ask]')?.addEventListener('click', async e => {
      const pick = e.target.closest('[data-pick]')?.dataset.pick, x = e.target.closest('[data-begin], [data-on], [data-end]');
      if (pick) {
        this.pick = Number(pick);
        e.currentTarget.innerHTML = this.chooser(d);
        e.currentTarget.querySelector(`[data-pick="${pick}"]`)?.focus();
      }
      if (!x || x.disabled) return;
      x.disabled = true;
      const say = more => api('block', { ...more, id: b.open?.id, tab: crypto.randomUUID(), seq: 1 });
      const r = await say(x.dataset.begin ? { do: 'start', seconds: Number(x.dataset.begin) } : { do: x.dataset.on ? 'go' : 'end' });
      if (!r) x.disabled = false;
      else if (x.matches('[data-end]')) this.show(r);
      else open(x.dataset.on ?? b.to);
    });
  }
};

/* The page after a block: what was done, the break, and the next block. None of them starts by itself. */
Pages.block = {
  async load() {
    this.x = await api('block', { do: 'last' }) ?? {};
    const [id, until] = (memory.get('mastery break') ?? '').split(' ');
    this.until = id && id === this.x.id ? Number(until) : null;                             // when the break ends. null = not decided yet, 0 = no break
  },
  get mode() { return !this.x.id ? 'next' : this.until === null ? 'sum' : this.until > Date.now() ? 'break' : 'next'; },

  html(d) {
    const { x, mode } = this, b = d.dash.block, n = x.planned / 60;
    const title = mode === 'sum' ? x.how === 'done' ? t('block_done', { n }) : t('block_early', { time: minSec(x.active), n }) : t(mode === 'break' ? 'block_resting' : 'block_next');
    const idea = mode === 'sum' ? [x.pages > 0 && t('block_read', { n: x.pages }), x.questions > 0 && t('block_answers', { right: x.right, of: x.questions })].filter(Boolean).join(', ') : mode === 'break' ? t('block_rest_hint') : this.until > 0 && t('block_rest_over');
    const body = mode === 'break' ? html`${Focus.balance(b)}<div class="ways"><button type="button" class="btn light" data-skip><span>${t('block_rest_end')}</span>${icon('arrow-right')}</button></div>`
      : html`${mode === 'sum' && this.after(x, d)}${mode === 'sum' && !b.open ? this.ways(x, b) : html`${Focus.card(d, !!b.open)}<div class="ways">${this.home(b.open || b.to)}</div>`}`;
    return html`<div class="lesson" data-step="${mode}">${topLine('')}<main>${desk(html`<p class="eyebrow"><span>${icon('hourglass')}${t('block')}</span></p><h1>${title}</h1>${idea && html`<p class="idea">${idea}</p>`}`,
      mode === 'break' ? html`<div class="stage watch">${this.rest()}</div>` : x.id ? this.result(x) : html`<div class="stage ground">${Scene.course(d)}</div>`, body)}</main></div>`;
  },
  home: light => html`<button type="button" class="btn ${light ? 'light' : ''}" data-go="dashboard">${light ? html`${icon('layout-dashboard')}<span>${t('nav_dashboard')}</span>` : html`<span>${t('block_enough')}</span>${icon('check')}`}</button>`,
  /** Up to the goal: first the break, then the next block. After it, or with nothing left to do: enough for today. */
  ways(x, b) {
    const on = b.to && b.left > 0;
    const more = b.to && html`<button type="button" class="btn ${on ? '' : 'light'}" data-break><span>${t('block_rest', { n: x.rest / 60 })}</span>${icon('coffee')}</button><button type="button" class="btn light" data-skip><span>${t('block_skip')}</span>${icon('arrow-right')}</button>`;
    return html`${Focus.balance(b)}<div class="ways">${on ? html`${more}${this.home(true)}` : html`${this.home()}${more}`}</div>`;
  },

  /** The minutes of the block, and beside them the longest time without a pause: together is not the same as in one go. */
  result(x) {
    const cut = [...x.pauses.map(p => p.after), x.active + x.extra], runs = cut.map((at, i) => Math.max(1, at - (cut[i - 1] ?? 0)));
    const box = (tone, n, text) => html`<li class="${tone}"><b>${n}</b>${text}</li>`;
    return html`<section class="stage watch"><div class="face">${dial(x.planned / 60, x.active / 60, 'large')}<b>${minSec(x.active)}</b></div>
      ${runs.length > 1 && html`<div class="runs" aria-hidden="true">${runs.map(r => html`<i style="flex-grow:${r}">${r * 6 > x.active && minSec(r)}</i>`)}</div>`}
      <ul class="three">${box('t-green', minSec(x.active), t('block_active'))}${box('t-blue', minSec(Math.min(x.longest, x.active)), t('block_longest'))}${x.extra >= 10 && box('t-amber', minSec(x.extra), t('block_extra'))}${box('', x.pauses.length, t('block_stops', { n: x.pauses.length }))}</ul></section>`;
  },
  /** Where the student stopped, what is mastered now, and what comes back with the reason. */
  after(x, d) {
    const left = d.dash.review.questions, place = x.place?.review ? left ? t('block_still', { n: left }) : t('review_done') : Focus.where(x.place);
    const at = k => d.kts[k].nextAt ?? d.kts[k].next, back = x.kts.filter(k => at(k) && !x.won.includes(k)).sort((a, b) => at(a).localeCompare(at(b))).slice(0, 3);
    return html`${place && html`<p class="label">${t('block_where')}</p><p><b>${place}</b></p>`}
      ${x.won.length > 0 && html`<p class="label">${t('now_mastered')}</p><ul class="known">${x.won.map(k => html`<li>${dot('mastered', 3)}${d.kts[k].name}</li>`)}</ul>`}
      ${back.length > 0 && html`<p class="label">${t('block_again')}</p><ul class="known">${back.map(k => html`<li>${dot(d.kts[k].status, d.kts[k].days)}<span>${d.kts[k].name}<small>${reviewTime(d.kts[k])}</small></span></li>`)}</ul>`}`;
  },
  rest() {
    const left = Math.max(0, Math.ceil((this.until - Date.now()) / 1000));
    return html`<div class="face" role="timer">${dial(this.x.rest / 60, left / 60, 'large')}<b>${minSec(left)}</b></div>`;
  },

  ready(root, d, show) {
    const mode = this.mode, decide = until => { this.until = until; memory.set('mastery break', `${this.x.id} ${until}`); show(); scrollTo(0, 0); };
    clearInterval(this.timer);
    this.name ??= document.title;
    document.title = mode === 'next' && this.until ? t('block_next') : this.name;           // the student can be in another window during the break
    Focus.listen(root, d);
    root.querySelector('[data-break]')?.addEventListener('click', () => decide(Date.now() + this.x.rest * 1000));
    root.querySelector('[data-skip]')?.addEventListener('click', () => decide(mode === 'break' ? Date.now() - 1 : 0));
    if (mode === 'sum' && this.x.how === 'done' && this.x.ago < 20) celebrate(root.querySelector('.lesson'));
    if (mode === 'break') this.timer = setInterval(async () => {
      if (this.until > Date.now()) {
        root.querySelector('.watch').innerHTML = this.rest();
        document.title = `${minSec(Math.ceil((this.until - Date.now()) / 1000))} · ${t('block_resting')}`;
      } else if (!document.querySelector('dialog[open]')) {
        clearInterval(this.timer);
        await Start.fresh();
        show();
      }
    }, 500);
  }
};
