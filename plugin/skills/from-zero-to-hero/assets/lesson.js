/* One class: start, pages, easy exercises, end of a chapter, finish. */
Pages.class = {
  at: 0,
  html(d) {
    const l = App.lesson, c = classOf(l.id), s = l.steps[this.at], signs = { start: App.d.theme.icon, exercise: 'pencil', chapter: 'flag-3', finish: 'trophy' };
    return html`<div class="lesson ${hueOf(c.id)}" data-step="${s.kind}">
      ${guide(html`<button type="button" data-go="journey">${icon('arrow-left')}<span>${called('class', classNr(c.id))}: ${c.title}</span></button>`,
        l.steps.map((x, i) => ({ as: i < this.at ? 'past' : i === this.at ? 'at' : '', sign: x.n ?? icon(signs[x.kind]) })))}
      <main>${this[s.kind](s, c, d)}</main></div>`;
  },
  /** Below the words: help, back, and the name of what comes next. */
  foot(s) {
    const help = this.help(s), next = App.lesson.steps[this.at + 1], name = next?.title ?? (next?.kind === 'exercise' && t('exercise'));
    return foot(help.length > 0 && help, backTo('data-turn="-1"', !this.at), next
      ? html`<button type="button" class="btn next ${s.kind === 'exercise' ? 'light' : ''}" data-turn="1"><span>${this.at ? t('next') : t('start')}${this.at && name ? `: ${name}` : ''}</span>${icon('arrow-right')}</button>`
      : html`<button type="button" class="btn next" data-go="dashboard"><span>${t('done')}</span>${icon('check')}</button>`,
      s.kind === 'page' && html`<p class="keyhint"><kbd>←</kbd><kbd>→</kbd>${t('keys_turn')}</p>`);
  },

  get question() { return App.lesson.steps[this.at].q; },
  help: s => [s.q && pageHelp(s.q), ...[[s.more, 'notes', 'notes'], [s.sources?.length, 'original', 'file-text'], [s.kind === 'page' || s.kind === 'exercise', 'unclear', 'message-question']]
    .filter(x => x[0]).map(([, tool, i]) => html`<button type="button" data-tool="${tool}">${icon(i)}${t(tool)}</button>`),
    s.kind === 'page' && html`<button type="button" class="wide-page" data-pause>${icon('player-pause')}${t('pause')}</button>`].filter(Boolean),                                 // a phone pauses when it goes into the pocket

  start(s, c) {
    return desk(html`<p class="eyebrow"><span>${icon('school')}${called('class', classNr(c.id))}</span><span class="tag">${icon('clock')}${t('minutes', { n: c.minutes })}</span></p><h1>${c.title}</h1><p class="idea">${c.line}</p>`,
      html`<div class="stage ground">${Scene.group(c.kts, { numbers: true, flag: 'quiet' })}</div>`,
      html`<p class="label">${t('class_goal')}</p><p><b>${App.lesson.goal}</b></p>
        ${c.kts.length > 0 && html`<p class="label">${t('learn')}</p><ol class="known">${c.kts.map((k, i) => html`<li>${App.d.kts[k].status === 'new' ? html`<span class="n">${i + 1}</span>` : dot(App.d.kts[k].status, App.d.kts[k].days)}${App.d.kts[k].name}</li>`)}</ol>`}${this.foot(s)}`);
  },

  page(s, c) {
    const pages = App.lesson.steps.filter(x => x.n).length;
    return desk(html`<p class="eyebrow"><span>${s.chapter || called('class', classNr(c.id))}</span><span class="count">${t('page_of', { n: s.n, of: pages })}</span></p><h1>${s.title}</h1><p class="idea">${raw(s.idea)}</p>`,
      html`<figure class="stage">${raw(s.figure)}</figure>`,
      html`${s.bullets.length > 0 && html`<ul class="points">${s.bullets.map(b => html`<li>${raw(b)}</li>`)}</ul>`}${s.world && this.world(s)}${this.foot(s)}`, s.wide ? 'broad' : '');
  },
  world: s => html`<aside class="note t-amber">${tile(App.d.theme.icon)}<div><h3 class="label">${t('world')}: ${s.world.name}</h3><p>${s.world.text}</p>${s.differs && html`<p><b>${t('difference')}:</b> ${s.differs}</p>`}</div></aside>`,

  exercise(s) {
    if (!s.mixed) Object.assign(s, { mixed: true, q: Quiz.mixed(s.q) });
    return html`<div class="desk one"><div class="card">${questionCard(s.q, t('exercise'))}${this.foot(s)}</div></div>`;
  },

  known: kts => html`<ul class="known">${kts.map(k => html`<li>${dot(App.d.kts[k].status === 'new' ? 'learning' : App.d.kts[k].status, App.d.kts[k].days)}${App.d.kts[k].name}</li>`)}</ul>`,
  /** The new concepts stand on the platform now. The dashed line shows how high they can grow. */
  scene: (s, c) => html`<div class="stage ground">${Scene.group(c.kts, { up: s.kts, numbers: true, ghost: true, flag: s.kind === 'finish' ? 'on' : 'quiet' })}</div>`,
  chapter(s, c) {
    return desk(html`<p class="eyebrow"><span>${icon('flag-3')}${s.chapter || called('class', classNr(c.id))}</span></p><h1>${t('chapter_done')}</h1><p class="idea">${s.done}</p>`,
      this.scene(s, c), html`${this.known(s.kts)}${this.foot(s)}`);
  },
  finish(s, c, d) {
    const m = d.modules.find(x => x.classes.includes(c)), all = m.classes.every(x => d.done.includes(x.id) || x === c), feel = !Object.keys(d.settings.feeling).length && d.done.length < 2;
    const due = s.kts.map(k => d.kts[k].next).filter(Boolean).sort()[0], time = Math.round((d.lessonTimes?.[c.id]?.active ?? 0) / 60);
    const next = allClasses().find(x => !d.done.includes(x.id) && x !== c && x.ready), gym = Pages.gym.door(d, true);
    return html`${desk(html`<p class="eyebrow"><span>${icon('trophy')}${called('class', classNr(c.id))}: ${c.title}</span></p><h1>${t('class_done')}</h1><p class="idea">${s.done}</p>`,
      this.scene(s, c), html`${this.known(s.kts)}
        <p class="small">${due && daysTo(due) !== 1 ? t('next_review_on', { day: dayName(due) }) : t('first_review')}</p>
        ${time > 0 && html`<p class="small">${t('active_lesson', { n: time })}</p>`}
        ${feel && html`<section class="note t-violet feel">${tile('message-question')}<div><h2 class="label">${t('feel')}</h2><div class="go left">${[['easy', 'feel_easy'], ['good', 'feel_good'], ['hard', 'feel_hard']].map(([k, x]) => html`<button type="button" class="btn light slim" data-feel="${k}">${t(x)}</button>`)}</div></div></section>`}
        <div class="go left"><button type="button" class="btn light slim" data-go="journey">${icon('route')}${t('see_journey')}</button>
          ${all && d.exams && html`<button type="button" class="btn light slim" data-exam="${m.id}">${icon('clipboard-check')}${t('to_exam')}</button>`}
          ${!all && next && html`<button type="button" class="btn light slim" data-class="${next.id}">${t('next_class')}: ${next.title}</button>`}</div>${gym && html`<div class="ways">${gym}</div>`}${this.foot(s)}`, 'low')}
      ${(s.overview || all) && html`<div class="more">${s.overview && html`<section class="card drawing"><h2>${t('overview')}</h2>${raw(s.overview)}</section>`}
        ${all && html`<section class="card module-done"><h2>${icon('flag-3')}${t('module_done', { name: m.title })}</h2>${mapBox(m)}${legend()}</section>`}</div>`}`;
  },

  place: () => `mastery ${App.d.name} ${App.lesson.id}`,
  begin() {                                              // where the student was, or the page of a link: M01-C02.html#p3
    const n = Number(/^#p(\d+)$/.exec(location.hash)?.[1]), i = n ? App.lesson.steps.findIndex(s => s.n === n) : Number(memory.get(this.place()));
    this.at = i > 0 && i < App.lesson.steps.length - 1 ? i : 0;
    this.sent = new Set();
    this.solved = new Set();
  },
  async turn(way, show) {
    const s = App.lesson.steps[this.at], to = this.at + way;
    if (!App.lesson.steps[to] || this.busy) return;
    if (way > 0 && further()) return;
    this.busy = true;
    if (way > 0 && s.kind === 'page' && !this.sent.has(s.n)) {
      if (!await api('page', { class: App.lesson.id, page: s.n, seconds: Clock.seconds(), timing: Clock.snapshot() })) { this.busy = false; return; }
      this.sent.add(s.n);
    }
    const last = to === App.lesson.steps.length - 1, over = way > 0 && !last && Focus.over;
    if (!last) await Clock.finish();
    else if (!await Clock.complete() || !await Start.fresh()) { this.busy = false; return; }                               // not saved: the page says so, and nothing is over
    memory.set(this.place(), last ? '' : over && s.kind === 'exercise' && !this.solved.has(this.at) ? this.at : to);      // an exercise without an answer waits
    if (over && await Focus.close()) return;
    this.at = to;
    this.busy = false;
    show();
    scrollTo(0, 0);
  },

  ready(root, d, show) {
    const s = App.lesson.steps[this.at], next = root.querySelector('.next');
    let quiz;
    if (s.kind !== 'exercise' && s.kind !== 'finish') {
      Clock.start({ kind: s.kind === 'page' ? 'reading' : 'lesson', class: App.lesson.id, page: s.n });
      pausable(root);
    }
    stepwise(root, next);
    if (s.kind === 'exercise') quiz = ask(root, s.q, { place: 'class', tries: 2, done: () => { this.solved.add(this.at); next.classList.remove('light'); next.focus({ preventScroll: true }); } });       // green only when it is the next thing to do
    root.addEventListener('click', async e => {
      const way = e.target.closest('[data-turn]'), tool = e.target.closest('[data-tool]'), feel = e.target.closest('[data-feel]');
      if (way) this.turn(Number(way.dataset.turn), show);
      if (tool) this[tool.dataset.tool](s);
      if (feel && await api('settings', { feeling: [App.lesson.id, feel.dataset.feel] })) feel.closest('.feel').innerHTML = html`${tile('check')}<p>${t('feel_thanks')}</p>`;
    });
    this.keys = e => {
      if (e.target.closest?.('textarea, select, input') && e.key !== 'Enter') return;
      quiz?.key(e);
      if (e.key === 'ArrowRight' && next.dataset.turn) next.click();
      if (e.key === 'ArrowLeft') root.querySelector('[data-turn="-1"]')?.click();
    };
    if (s.kind === 'finish') {
      if (Focus.b) Clock.start({ kind: 'lesson', class: App.lesson.id });
      colourMap(root);
    }
    if (s.kind === 'chapter' || s.kind === 'finish') celebrate(root.querySelector('.lesson'));
  },

  notes: s => sheet(t('notes'), html`<p>${raw(s.more)}</p>`, 'notes'),
  original: s => sheet(t('original'), html`${s.sources.map(x => html`<h3 class="from">${x.file}</h3>${x.img ? html`<img class="photo" src="${x.img}" alt="${x.title}">`
    : html`<div class="leaf"><h3>${x.title}</h3>${x.lines.map(y => html`<p>${y}</p>`)}</div>`}`)}`, 'file-text').classList.add('large'),
  unclear: s => unclear(s.kind === 'exercise' ? s.q.id : s.kt, s.n && `${s.cls ?? App.lesson.id}-p${s.n}`)
};
/** A drawing in steps: the way on goes through all of them first, and the button says so. */
const further = () => !Focus.over && document.querySelector('.stage .v-story')?.further?.();
function stepwise(root, next) {
  const name = next.querySelector('span'), after = name.textContent;
  root.addEventListener('step', e => { if (!Focus.over) name.textContent = e.detail ? `${t('visual_next')}: ${t('page_of_question', e.detail)}` : after; });
}
/** The button for a pause of the student, on a page to read. */
function pausable(root) {
  root.querySelector('[data-pause]')?.addEventListener('click', () => {
    Clock.pause('manual');
    const modal = Clock.manual = sheet(t('pause_reading'), html`<button class="btn" data-resume>${t('resume_reading')}</button>`);
    modal.querySelector('[data-resume]').onclick = () => modal.close();
    modal.addEventListener('close', () => {
      if (Clock.manual !== modal) return;
      Clock.manual = null;
      Clock.resume();
    });
  });
}
/** "This is not clear": Claude reads it later. */
function unclear(id, page) {
  const box = sheet(t('unclear_title'), html`<p class="small">${t('unclear_hint')}</p><textarea aria-label="${t('unclear_title')}" maxlength="500"></textarea>
    <button type="button" class="btn slim">${icon('send')}${t('send')}</button>`, 'message-question');
  box.querySelector('.btn').addEventListener('click', async () => {
    if (!await api('mark', { id, page, note: box.querySelector('textarea').value })) return;
    box.querySelectorAll('.small, textarea, .btn').forEach(x => x.remove());
    box.querySelector('.sheet').append(Object.assign(document.createElement('p'), { textContent: t('unclear_thanks') }));
  });
}
