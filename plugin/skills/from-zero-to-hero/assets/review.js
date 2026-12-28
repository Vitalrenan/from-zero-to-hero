/* The daily review: rounds of 15 questions at most. What was wrong comes back at the end, only to learn. */
Pages.review = {
  async load() {
    const r = await api('review', {});
    this.list = (r?.questions ?? []).map(q => ({ q: Quiz.mixed(q) }));
    Object.assign(this, { left: r?.left ?? 0, at: 0, right: 0, wrong: [], won: [], seen: [], asked: this.list.length });
  },
  html(d) {
    const x = this.list[this.at];
    if (!x) return this.end(d);
    return html`<div class="lesson" data-step="review">
      ${guide(html`<button type="button" data-go="dashboard">${icon('arrow-left')}<span>${t('review')}</span></button>`,
        this.list.map((x, i) => ({ as: i < this.at ? `past ${x.ok ? 'right' : 'wrong'}` : i === this.at ? 'at' : '', sign: i < this.at ? icon(x.ok ? 'check' : 'x') : i + 1 })))}
      <main class="desk one"><div class="card">${questionCard(x.q, `${x.again ? t('again') : t('review')} · ${t('page_of_question', { n: this.at + 1, of: this.list.length })}`)}
        ${foot(this.help(), '', html`<button type="button" class="btn next" disabled><span>${t('next')}</span>${icon('arrow-right')}</button>`)}</div></main></div>`;
  },
  get question() { return this.list[this.at]?.q; },
  help: () => html`<button type="button" data-tool="unclear">${icon('message-question')}${t('unclear')}</button>`,

  end(d) {
    const cls = d.now && classOf(d.now), nothing = !this.asked, won = [...new Set(this.won)], next = Object.values(d.kts).map(k => k.next).filter(Boolean).sort()[0];
    return html`<div class="lesson" data-step="end">${topLine('')}<main>${desk(html`<p class="eyebrow"><span>${icon('refresh')}${t('review')}</span></p><h1>${nothing ? t('no_review') : t('review_done')}</h1>
        <p class="idea">${nothing ? next && t('next_review_on', { day: dayName(next) }) : t('right_sum', { n: this.right, of: this.asked })}</p>`,
      html`<div class="stage ground">${this.seen.length ? Scene.group([...new Set(this.seen)], { ghost: true }) : Scene.course(d)}</div>`,
      html`${won.length > 0 && html`<p class="label">${t('now_mastered')}</p><ul class="known">${won.map(k => html`<li>${dot('mastered', 3)}${d.kts[k].name}</li>`)}</ul>`}
        ${this.wrong.length > 0 && html`<p class="label">${t('look_again')}</p><ul class="known">${[...new Set(this.wrong)].map(k => html`<li><button type="button" data-see="${k}">${icon('book-2')}${d.kts[k].name}</button></li>`)}</ul>`}
        <div class="ways">${this.left > 0 && html`<button type="button" class="btn" data-round><span>${t('more_review', { n: this.left })}</span>${icon('arrow-right')}</button>`}
          ${cls?.ready && d.dash.review.room && html`<button type="button" class="btn ${this.left ? 'light' : ''}" data-class="${cls.id}"><span>${t('new_class')}: ${cls.title}</span>${icon('arrow-right')}</button>`}
          <button type="button" class="btn light" data-go="dashboard">${icon('layout-dashboard')}<span>${t('nav_dashboard')}</span></button></div>`)}</main></div>`;
  },

  ready(root, d, show) {
    const x = this.list[this.at];
    this.keys = null;
    if (!x) {
      if (this.asked) celebrate(root.querySelector('.lesson'));
      root.querySelector('[data-round]')?.addEventListener('click', async () => { await this.load(); show(); });
      return;
    }
    const next = root.querySelector('.next');
    Clock.start();
    const quiz = ask(root, x.q, { place: x.again ? 'again' : 'review', done: r => {
      x.ok = r.right;
      if (!x.again) {
        this.right += r.right;
        this.seen.push(r.kt);
        this.won.push(...r.mastered);
        if (!r.right) { this.wrong.push(r.kt); this.list.push({ q: Quiz.mixed(x.q), again: true }); }
      }
      next.disabled = false;
      next.focus({ preventScroll: true });
    } });
    const go = async () => {
      if (next.disabled) return;
      next.disabled = true;
      if (!this.list[this.at + 1] && await Start.fresh()) this.left = App.d.dash.review.questions;     // an error that belonged to another concept: one more question
      this.at += 1;
      show();
      scrollTo(0, 0);
    };
    next.addEventListener('click', go);
    root.addEventListener('click', e => { if (e.target.closest('[data-tool]')) unclear(x.q.id); });
    this.keys = e => { quiz.key(e); if (e.key === 'ArrowRight' && !e.target.matches('input, select')) go(); };
  }
};
