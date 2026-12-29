/* The gym: what went wrong, and what nobody asked for days. gym.html shows who trains today, gym.html#<concept> trains one of them: a question
   without help when its day has come, else the page of the class and then two questions. The study server says every time what comes next. */

/** yesterday, 5 days ago */
const ago = iso => new Intl.RelativeTimeFormat(App.d.lang, { numeric: 'auto' }).format(Math.min(0, daysTo(iso)), 'day');
const soon = iso => daysTo(iso) < 2 ? dayName(iso) : shortDay(iso);

/** The curve of forgetting of one concept: a line of ink for what was, dashed for what comes. An answer lets it jump, and after a right one it falls more slowly.
    c = {past, next, marks, review, without, part} from the study server: days from now, and the chance to know it */
const Curve = {
  html(k, c) {
    return html`<div class="memory ${hueOf(App.d.kts[k].page?.[0] ?? k)}"><div class="chart"></div><ul class="keys"><li><s></s>${t('gym_ahead')}</li>
      ${c.without && html`<li><s class="without"></s>${t('gym_without')}</li>`}<li><span class="back">${icon('refresh')}</span>${t('next_review')}: ${dayName(this.day(c.review[0]))}</li></ul></div>`;
  },
  show(box, k, c) { new ResizeObserver(() => this.draw(box.querySelector('.chart'), k, c)).observe(box.querySelector('.chart')); },
  /** The date of a moment. A day of study starts at 4 in the morning: `part` of today is over. */
  day(n, part = 0) {
    const d = asDate(App.d.today);
    d.setDate(d.getDate() + Math.floor(n + part + 1e-6));
    return d.toLocaleDateString('sv');                                                       // 2027-01-05
  },

  draw(box, k, c) {
    const W = box.clientWidth, H = box.clientHeight, T = 34, B = 30, L = 54, R = 14, from = Math.min(c.past[0][0], -1), to = c.next.at(-1)[0], now = c.next[0][1];
    if (!W) return;
    const x = t => L + (t - from) * (W - L - R) / (to - from), y = p => H - B - p * (H - T - B), day = t => shortDay(this.day(t, c.part));
    const line = some => some.map(([t, p], i) => `${i ? 'L' : 'M'}${x(t).toFixed(1)} ${y(p).toFixed(1)}`).join(''), under = some => `${line(some)}L${x(some.at(-1)[0]).toFixed(1)} ${y(0)}L${x(some[0][0]).toFixed(1)} ${y(0)}Z`;
    const names = [], put = (at, text) => {                                                  // one letter is 9 wide. The first ones are more important
      const half = text.length * 4.5, mid = Math.max(half, Math.min(W - half, at));
      if (names.every(n => Math.abs(n.at - mid) > n.half + half + 12)) names.push({ at: mid, half, text });
    };
    put(x(0), t('today')); put(x(from), day(from)); put(x(to), day(to));
    const signs = [], marks = c.marks.slice().reverse().map(([t, p, right, wrong]) => {      // the newest first. One that would lie on another gets small
      const at = [x(t), y(p)], i = c.past.findIndex(q => q[0] === t && q[1] === p), up = !wrong || right && i > 0 && p > c.past[i - 1][1], near = signs.some(([a, b]) => Math.hypot(a - at[0], b - at[1]) < 24);
      signs.push(at);
      const [as, sign] = !right && !wrong ? ['page', 'book-2'] : up ? ['ok', 'check'] : ['no', 'x'];
      return near ? html`<circle class="${as}" cx="${at[0]}" cy="${at[1]}" r="4.5"/>` : html`<g class="${as}" transform="translate(${at[0]} ${at[1]})"><circle r="11"/><use href="#i-${raw(sign)}" x="-7.5" y="-7.5" width="15" height="15"/></g>`;
    });
    const wait = c.review[0], today = [x(0), y(now)];
    box.innerHTML = html`<svg role="img" aria-label="${t('gym_curve')}, ${App.d.kts[k].name}. ${t('today')}: ${pct(now)}. ${t('next_review')}: ${dayName(this.day(wait))}, ${pct(c.review[1])}">
      ${[0, .5, 1].map(p => html`<line class="${p ? 'grid' : 'axis'}" x1="${L}" x2="${W - R}" y1="${y(p)}" y2="${y(p)}"/><text x="${L - 9}" y="${y(p) + 5}" text-anchor="end">${pct(p)}</text>`)}
      ${names.map(n => html`<text x="${n.at}" y="${H - 6}" text-anchor="middle">${n.text}</text>`)}
      <path class="area" d="${under(c.past)}"/><path class="area ahead" d="${under(c.next)}"/><line class="now" x1="${x(0)}" x2="${x(0)}" y1="${y(0)}" y2="${today[1]}"/>
      ${c.without && html`<path class="line without" d="${line(c.without)}"/>`}<path class="line ahead" d="${line(c.next)}"/><path class="line" d="${line(c.past)}"/>
      ${wait > 0 && html`<line class="now" x1="${x(wait)}" x2="${x(wait)}" y1="${y(0)}" y2="${y(c.review[1])}"/><g class="back" transform="translate(${x(wait)} ${y(0)})"><circle r="11"/><use href="#i-refresh" x="-7.5" y="-7.5" width="15" height="15"/></g>`}
      ${marks.reverse()}${signs.every(([a, b]) => Math.hypot(a - today[0], b - today[1]) > 13) && html`<circle class="end" cx="${today[0]}" cy="${today[1]}" r="6.5"/>`}
      <text class="last" x="${Math.min(W - 48, today[0] + 13)}" y="${today[1] - 13}">${pct(now)}</text></svg>`;
    const all = [...c.past, ...c.next];
    hover(box, T, H - B, at => {
      const [t0, p] = all.reduce((a, b) => Math.abs(x(b[0]) - at) <= Math.abs(x(a[0]) - at) ? b : a), m = c.marks.find(m => Math.abs(x(m[0]) - x(t0)) < 6);
      return { x: x(t0), y: y(p), text: [`${day(t0)}: ${pct(p)}`, m && (m[2] + m[3] ? [m[2] && `✓ ${m[2]}`, m[3] && `✗ ${m[3]}`].filter(Boolean).join('  ') : t('class'))].filter(Boolean).join(' · ') };
    });
  }
};

/** A barbell with one plate on each side for every concept of today. Full = trained, dashed = it waits. */
function barbell(kts, done) {
  const plate = (k, i, way) => { const h = 112 - i * 9; return `<rect class="${done.includes(k) ? `on ${hueOf(App.d.kts[k].page?.[0] ?? k)}` : ''}" x="${way * (112 + i * 34) - 14}" y="${-h / 2}" width="28" height="${h}" rx="8"/>`; };
  const end = 112 + kts.length * 34 + 14;
  return html`<figure class="bell"><svg viewBox="-320 -60 640 120" aria-hidden="true">${raw(`<path class="rod" d="M${-end} 0H${end}"/><path class="stop" d="M-88 -17V17M88 -17V17"/>${kts.map((k, i) => plate(k, i, -1) + plate(k, i, 1)).join('')}`)}</svg>
    <figcaption>${t('gym_bar', { n: done.length, of: kts.length })}</figcaption></figure>`;
}

Pages.gym = {
  hash: true,
  async load() {
    const k = location.hash.slice(1);
    Object.assign(this, { k: App.d.kts[k]?.next ? k : null, x: null, o: null, past: [], next: null, helped: false, view: 'today' });
    if (this.k) await this.take(await api('gym', { kt: k }));
    else this.o = await api('gym', {});
  },
  /** What comes now. The material stands before the first practice, and only once: a button of every question opens its page again. */
  async take(x) {
    this.x = x;
    if (!x) return;
    if (x.question) x.question = Quiz.mixed(x.question);
    this.view = !x.question ? 'end' : x.step === 'train' && !this.helped ? 'material' : 'quiz';
    if (this.view !== 'material') return;
    this.helped = true;
    this.page = await this.pageOf(this.k);
    if (!this.page) this.view = 'quiz';
  },
  /** The page of the class that explains this concept. The file of the class has all its pages in one line. */
  async pageOf(k) {
    const [cls, n] = App.d.kts[k].page ?? [];
    try {
      const text = cls ? await (await fetch(`${cls}.html`)).text() : '', step = JSON.parse(/App\.lesson = (.*);$/m.exec(text)[1]).steps.find(s => s.n === n);
      return step ? { ...step, cls } : null;
    } catch { return null; }
  },
  get question() { return this.x?.question; },

  html(d) {
    if (!this.k) return html`${topLine('gym')}<main data-step="today">${this.o && this.overview(this.o, d)}</main>`;
    return html`<div class="lesson ${hueOf(d.kts[this.k].page?.[0] ?? this.k)}" data-step="${this.view}">
      ${guide(html`<button type="button" data-go="gym">${icon('arrow-left')}<span>${t('nav_gym')}: ${d.kts[this.k].name}</span></button>`, this.trail())}<main>${this.x && this[this.view](this.x, d)}</main></div>`;
  },
  /** The questions of this training, with the material between them. How many it will be depends on the answers. */
  trail() {
    const nr = this.past.filter(p => p.as).length, asks = this.view === 'quiz', left = this.x?.question ? this.x.n - asks : 0, sign = { material: 'book-2', end: 'trophy' }[this.view];
    return [...this.past.map(p => ({ as: `past ${p.as}`, sign: icon(p.sign) })), { as: 'at', sign: sign ? icon(sign) : nr + 1 },
      ...Array.from({ length: Math.max(0, left) }, (_, i) => ({ as: '', sign: nr + i + 1 + asks })), ...(this.view === 'end' ? [] : [{ as: '', sign: icon('trophy') }])];
  },

  /* ---- who trains today */

  overview(o, d) {
    const done = o.done.map(x => x.kt), some = o.list.map(x => x.kt);
    if (!some.includes(this.pick)) this.pick = some[0] ?? done.at(-1) ?? Object.keys(o.curves)[0];
    const idea = o.rest ? t('gym_rest', { n: o.rest }) : !some.length && !done.length && t(d.first ? 'gym_first' : 'gym_none_hint');
    return html`${desk(html`<p class="eyebrow"><span>${icon('barbell')}${t('nav_gym')}</span></p><h1>${some.length ? t('gym_n', { n: some.length }) : t(done.length ? 'gym_done' : 'gym_none')}</h1>${idea && html`<p class="idea">${idea}</p>`}`,
      this.pick ? html`<section class="stage gym">${this.look(o, d)}${barbell([...done, ...some], done)}</section>` : html`<section class="stage ground">${Scene.course(d)}</section>`,
      html`${some.length > 0 && html`<p class="label ends"><span>${t('gym_today')}</span><span>${t('recall')}</span></p>
          <div class="train" role="group" aria-label="${t('gym_today')}">${o.list.map(x => this.row(x, d.kts[x.kt]))}</div>`}
        <div class="ways">${some.length ? this.start(this.pick) : this.leave(d)}</div>
        ${done.length > 0 && html`<p class="label">${t('gym_trained')}</p><ul class="known">${o.done.map(x => html`<li><span class="badge mini">${icon('check')}</span><span>${d.kts[x.kt].name}<small>${t('next_review')}: ${dayName(x.next)}</small></span></li>`)}</ul>`}`, 'low home')}
      ${o.sure && html`<div class="page"><div class="pair">${this.powers(d)}${this.sure(o)}</div></div>`}`;
  },
  row(x, k) {
    return html`<button type="button" data-pick="${x.kt}" aria-pressed="${String(x.kt === this.pick)}">${dot(k.status, k.days)}<span><b>${k.name}</b><small>${this.why(x)}</small></span><b>${pct(x.now)}</b></button>`;
  },
  why(x) {
    if (x.why === 'wrong') return `${t({ review: 'gym_wrong_review', exam: 'wrong_in_exam' }[x.place] ?? 'gym_wrong_class')}, ${ago(x.day)} · ${t('difficulty_' + x.level)}`;
    return x.why === 'old' ? `${t('gym_old')}: ${ago(x.day)}` : x.why === 'base' ? t('gym_base', { other: App.d.kts[x.for].name }) : t('gym_check');
  },
  start: k => html`<button type="button" class="btn" data-gym="${k}"><span>${t('gym_train')}: ${App.d.kts[k].name}</span>${icon('arrow-right')}</button>`,
  /** The chosen concept on the stage: how likely the student still knows it, and how it came to this. */
  look(o, d) {
    const c = o.curves[this.pick];
    return html`<div class="look"><div class="head-line"><div><p class="small">${t('gym_curve')}</p><h2>${d.kts[this.pick].name}</h2></div></div>${c && Curve.html(this.pick, c)}</div>`;
  },
  /** The door from the other pages: how many concepts wait here. */
  door: (d, light) => d.dash.gym.n > 0 && html`<button type="button" class="btn ${light ? 'light' : ''}" data-go="gym"><span>${t('nav_gym')}: ${t('gym_n', { n: d.dash.gym.n })}</span>${icon('barbell')}</button>`,
  /** The training of today is over: what the day still has. */
  leave(d) {
    const r = d.dash.review, cls = d.now && classOf(d.now), way = (what, to, name, light) => html`<button type="button" class="btn ${light ? 'light' : ''}" data-${raw(what)}="${to}"><span>${name}</span>${icon(light ? 'layout-dashboard' : 'arrow-right')}</button>`;
    const on = r.questions ? way('go', 'review', `${t('review')}: ${t('questions', { n: r.questions })}`) : cls?.ready && r.room && way('class', cls.id, `${t('new_class')}: ${cls.title}`);
    return html`${on}${way('go', 'dashboard', t('nav_dashboard'), !!on)}`;
  },

  /** The weakest first: the chance to know a concept today. A click opens its window with the curve. */
  powers(d) {
    const all = Object.keys(d.kts).filter(k => d.kts[k].status !== 'new').sort((a, b) => d.kts[a].recall - d.kts[b].recall);
    return html`<section class="card"><h2>${t('gym_power')}</h2><p class="small">${t('gym_power_hint')}</p><ol class="hours powers">${all.map((k, i) => html`<li ${i > 7 && raw('hidden')}><button type="button" data-kt="${k}">${d.kts[k].name}</button><i style="width:${d.kts[k].recall * 100}%"></i><b>${pct(d.kts[k].recall)}</b></li>`)}</ol>
      ${all.length > 8 && html`<div class="go"><button type="button" class="btn light slim" data-all>${t('gym_all', { n: all.length })}</button></div>`}</section>`;
  },
  /** How many concepts are there today, and does the estimate fit the real answers of this student? */
  sure({ sure: s, fit }) {
    const share = n => `${n / s.of * 100}%`, bar = (name, n) => html`<li><span>${name}</span><i style="width:${n / fit.of * 100}%"></i><b>${n}</b></li>`;
    return html`<section class="card"><h2>${t('recall')}</h2><p class="num ready"><b>${s.n}</b><span>${t('gym_sure', { of: s.of })}</span></p>
      <div class="between" aria-hidden="true"><i style="width:${share(s.least)}"></i><u style="width:${share(s.most - s.least)}"></u></div><p class="small">${t('gym_range', { least: s.least, most: s.most })}</p>
      ${fit && html`<h3>${t('gym_fit', { n: fit.of })}</h3><ol class="hours">${bar(t('gym_expected'), fit.expected)}${bar(t('gym_real'), fit.right)}</ol><p class="small">${t(fit.fits ? 'gym_fits' : 'gym_fits_not')}</p>`}
      <div class="go"><button type="button" class="btn light slim" data-how>${icon('bulb')}${t('gym_how')}</button></div></section>`;
  },
  /** A tap on a concept shows its curve, and the green button trains it. */
  today(root, d) {
    const o = this.o, curve = () => { const box = root.querySelector('.look .memory'); if (box) Curve.show(box, this.pick, o.curves[this.pick]); };
    if (!o) return offline();
    Clock.finish();
    if (Focus.b) Clock.start({ kind: 'lesson', place: 'gym' });
    root.addEventListener('click', e => {
      const b = e.target.closest('[data-pick]');
      if (b) {
        this.pick = b.dataset.pick;
        root.querySelectorAll('[data-pick]').forEach(x => x.setAttribute('aria-pressed', x === b));
        root.querySelector('.look').outerHTML = this.look(o, d);
        root.querySelector('.ways [data-gym]').outerHTML = this.start(this.pick);
        curve();
        Focus.mark(root);
      }
      if (e.target.closest('[data-all]')) { root.querySelectorAll('.powers [hidden]').forEach(x => { x.hidden = false; }); e.target.closest('.go').remove(); }
      if (e.target.closest('[data-how]')) sheet(t('gym_how'), html`<ul class="points">${App.text[d.lang].gym_how_list.map(x => html`<li>${x}</li>`)}</ul>`, 'bulb');
    });
    curve();
  },

  /* ---- one training */

  /** The page of the class again, and beside it what went wrong. */
  material(x) {
    const s = this.page;
    return desk(html`<p class="eyebrow"><span>${icon('book-2')}${t('gym_material')}</span><span class="count">${called('class', classNr(s.cls))}, ${t('page_nr', { n: s.n })}</span></p><h1>${s.title}</h1><p class="idea">${raw(s.idea)}</p>`,
      html`<figure class="stage">${raw(s.figure)}</figure>`,
      html`${this.base(x)}${x.error?.q && this.mistake(x.error)}${s.bullets.length > 0 && html`<ul class="points">${s.bullets.map(b => html`<li>${raw(b)}</li>`)}</ul>`}
        ${foot(Pages.class.help(s), '', html`<button type="button" class="btn next"><span>${t('gym_go')}</span>${icon('arrow-right')}</button>`)}`, s.wide ? 'broad' : '');
  },
  base: x => x.why === 'base' && html`<aside class="note t-blue">${tile('bulb')}<p>${t('gym_base_why', { other: App.d.kts[x.for].name })}</p></aside>`,
  mistake(e) {
    const many = list => list.map((x, i) => html`${i > 0 && ' · '}${up(x)}`);
    return html`<section class="note t-red mistake">${tile('x')}<div><h2 class="label">${t('gym_error')}</h2><p>${up(e.q)}</p>
      <ul>${e.yours.length > 0 && html`<li class="verdict no">${icon('x')}<span>${many(e.yours)}</span></li>`}<li class="verdict">${icon('check')}<span>${many(e.right)}</span></li></ul><p class="small">${up(e.why)}</p>
      ${e.compare && html`<button type="button" class="btn light slim" data-compare="${this.k} ${e.other}">${icon('arrows-left-right')}${t('compare')}</button>`}</div></section>`;
  },
  quiz(x) {
    return html`<div class="desk one"><div class="card">${!this.past.length && this.base(x)}${questionCard(x.question, t(this.helped ? 'gym_practice' : 'gym_free'))}
      ${foot(Pages.review.help(x.question), '', html`<button type="button" class="btn next" disabled><span>${t('next')}</span>${icon('arrow-right')}</button>`)}</div></div>`;
  },
  /** How it ended. The answers without help moved the curve, practice did not: the review of the next days asks again. */
  end(x, d) {
    const r = x.result, held = r.free.length > 0 && r.free.every(Boolean), box = (tone, n, text) => html`<li class="${tone}"><b>${n}</b>${text}</li>`, first = x.today.kts[0];
    return desk(html`<p class="eyebrow"><span>${icon('barbell')}${d.kts[this.k].name}</span></p><h1>${t(r.later ? 'gym_later' : r.practice.length ? 'gym_ready' : held ? 'gym_held' : 'gym_empty')}</h1>${r.practice.length > 0 && html`<p class="idea">${t('gym_counts')}</p>`}`,
      html`<section class="stage gym"><div class="look"><p class="small">${t('gym_curve')}</p>${x.curve && Curve.html(this.k, x.curve)}</div></section>`,
      html`<ol class="beads" aria-hidden="true">${[...r.free, ...r.practice].map(ok => html`<li class="${ok ? '' : 'no'}">${icon(ok ? 'check' : 'x')}</li>`)}</ol>
        <ul class="three">${held && box('', pct(r.before), t('before'))}${box('t-green', pct(r.now), t('today'))}${r.practice.length > 0 && box('t-amber', pct(r.hope), t('gym_hope'))}${box('t-blue', soon(r.next), t('next_review'))}</ul>
        ${r.won && html`<p class="won">${dot('mastered', 3)}<b>${t('status_mastered')}:</b> ${t('about_mastered')}</p>`}
        <div class="ways">${first ? html`${this.start(first)}<button type="button" class="btn light" data-go="gym"><span>${t('nav_gym')}</span>${icon('barbell')}</button>` : this.leave(d)}</div>`);
  },

  ready(root, d, show) {
    this.keys = null;
    if (!this.k) return this.today(root, d);
    const x = this.x, next = root.querySelector('.turn .next');
    if (!x) return offline();
    if (this.view === 'end') {
      Clock.finish();
      if (Focus.b) Clock.start({ kind: 'lesson', place: 'gym', kt: this.k });
      if (x.curve) Curve.show(root.querySelector('.memory'), this.k, x.curve);
      if (!x.result.later && [...x.result.free, ...x.result.practice].at(-1)) celebrate(root.querySelector('.lesson'));
      return;
    }
    let quiz;
    if (this.view === 'material') {
      Clock.start({ kind: 'reading', place: 'gym', kt: this.k });
      pausable(root);
      stepwise(root, next);
    } else quiz = ask(root, x.question, { place: 'gym', training: this.helped, done: async r => {
      this.past.push({ as: r.right ? 'right' : 'wrong', sign: r.right ? 'check' : 'x' });
      this.next = await api('gym', { kt: this.k });
      if (this.next && !Focus.over) next.querySelector('span').textContent = t(!this.next.question ? 'gym_result' : this.next.step === 'train' && !this.helped ? 'gym_see' : 'next');
      next.disabled = false;
      next.focus({ preventScroll: true });
    } });
    const go = async () => {
      if (next.disabled || this.view === 'material' && further()) return;
      next.disabled = true;
      if (this.view === 'material') {
        if (Focus.over && await Focus.close()) return;
        this.past.push({ as: '', sign: 'book-2' });
        this.view = 'quiz';
      } else {
        const to = this.next ??= await api('gym', { kt: this.k });
        if (!to) { next.disabled = false; return; }
        if (to.question && Focus.over && await Focus.close()) return;
        if (this.helped && to.step === 'test') return Start.open('gym.html');               // the day turned in the middle: after the material nobody can answer without help
        this.next = null;
        await this.take(to);
        if (this.view === 'end') await Start.fresh();
      }
      show();
      scrollTo(0, 0);
    };
    next.addEventListener('click', go);
    root.addEventListener('click', e => { const tool = e.target.closest('[data-tool]')?.dataset.tool; if (tool) this.view === 'material' ? Pages.class[tool](this.page) : unclear(x.question.id); });
    this.keys = e => { quiz?.key(e); if (e.key === 'ArrowRight' && !e.target.matches('input, select')) go(); };
  }
};
