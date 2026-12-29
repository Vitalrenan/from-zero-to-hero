/* The exams. The address says what is shown: exams.html = all exams, #M01 = take this exam, #M01-exam1/2 = the result of part 2. */
Pages.exams = {
  hash: true,
  async load() {
    const where = decodeURIComponent(location.hash.slice(1)), [exam, part] = where.split('/');
    Object.assign(this, { mode: 'list', paper: null, result: null });
    if (part) {
      this.result = await api('exam-result', { exam, part: Number(part) });
      if (this.result) this.mode = 'result';
    } else if (where) {
      const p = await api('exam', { key: where });
      if (p?.busy) location.replace(`#${p.busy}`);
      else if (p) {
        this.paper = p;
        this.mode = 'paper';
        this.at = Object.keys(p.answers).length || p.on ? p.on : -1;     // -1 = the page before the first question
      }
    }
  },
  html(d) { return { list: this.all, paper: this.part, result: this.after }[this.mode].call(this, d); },
  get question() { return this.paper?.questions[this.at]; },

  /* all exams */
  all(d) {
    const e = d.exams, mods = d.modules.filter(m => e.modules[m.id]);
    return html`${topLine('exams')}<main class="page exams"><h1>${t('nav_exams')}</h1><p class="idea">${t('exams_hint')}</p>
      <div class="${e.results.length ? 'pair' : 'single'}"><section class="card"><ol class="todo">${mods.map(m => this.row(m.id, `${t('module_exam')}: ${m.title}`, e.modules[m.id], t('after_classes'), e))}
        ${e.final && this.row('final', t('final_exam'), e.final, t('after_all'), e)}${e.mock && this.row('mock', t('mock_exam'), e.mock, t('after_all'), e, t('mock_hint'))}</ol></section>
      ${e.results.length > 0 && html`<section class="card"><h2>${t('your_results')}</h2><ol class="todo results">${e.results.map(r => html`<li><span class="n ${r.right === r.of ? 'ok' : ''}">${icon(r.right === r.of ? 'check' : 'clipboard-check')}</span>
        <div><b>${this.name(r)}</b><small>${shortDay(r.day)}: ${t('part_done', { p: r.part, right: r.right, of: r.of })}</small></div><button type="button" class="btn light slim" data-exam="${r.exam}/${r.part}">${t('result')}</button></li>`)}</ol></section>`}</div></main>`;
  },
  name(x) {
    const m = App.d.modules.find(m => m.id === x.key);
    return `${m ? `${t(x.kind === 'retake' ? 'repeat_exam' : 'module_exam')}: ${m.title}` : t(x.key === 'mock' ? 'mock_exam' : 'final_exam')}${!m && x.kind === 'retake' ? ` (${t('repeat_exam')})` : ''}`;
  },
  row(k, name, x, later, e, hint) {
    const n = x.parts.reduce((a, b) => a + b, 0), size = `${t('questions', { n })}, ${t('in_parts', { n: x.parts.length })}, ${t('about_minutes', { n: x.minutes })}`;
    const open = e.open?.key === k, busy = e.open && !open, some = x.done.some(v => v != null), button = (word, light) => html`<button type="button" class="btn slim ${light || busy ? 'light' : ''}" data-exam="${k}" ${busy && raw('disabled')}>${t(word)}</button>`;
    const go = x.next && (x.ready || some) ? button(open || some ? 'continue' : 'start') : x.retake?.open ? button('start') : '';
    const about = x.retake ? `${t('retake', { n: x.retake.n })}, ${x.retake.open ? t('new_questions') : t('from_tomorrow')}`
      : x.next && (open || some) ? `${t('part_open', { p: x.next.part, n: x.next.questions })}, ${t('about_minutes', { n: x.next.minutes })}` : some ? t('all_right') : x.ready ? size : `${later}. ${size}`;
    return html`<li><span class="n ${some && !x.next && !x.retake ? 'ok' : ''}">${icon(some && !x.next && !x.retake ? 'check' : k === 'final' ? 'trophy' : k === 'mock' ? 'school' : 'clipboard-check')}</span>
      <div><b>${name}</b><small>${about}${hint && html`<br>${hint}`}${busy && go && html`<br>${t('finish_first')}`}</small></div>${go}</li>`;
  },

  /* one part */
  part(d) {
    const p = this.paper, n = p.questions.length, q = p.questions[this.at], over = this.at >= n;
    const part = p.parts > 1 && t('part_of', { p: p.part, parts: p.parts });
    const top = guide(html`<button type="button" data-exam="">${icon('arrow-left')}<span>${this.name(p)}${part && ` · ${part}`}</span></button>`,
      p.questions.map((x, i) => ({ as: i === this.at ? 'at' : p.answers[x.id] ? 'past' : '', sign: i + 1 })));
    if (this.at < 0) return html`<div class="lesson" data-step="before">${top}<main>${desk(html`<p class="eyebrow"><span>${icon('clipboard-check')}${t('exam')}</span>${part && html`<span class="tag">${part}</span>`}</p><h1>${this.name(p)}</h1>
          <p class="idea">${t('questions', { n })}, ${t('about_minutes', { n: p.minutes })}</p>`,
        html`<div class="stage ground">${Scene.course(d, d.exams.modules[p.key] && [p.key])}</div>`,
        html`<ul class="points">${App.text[d.lang].exam_rules.map(x => html`<li>${x}</li>`)}</ul>${p.seen > 0 && html`<p class="small">${t('not_new', { n: p.seen })}</p>`}
          ${foot(null, '', html`<button type="button" class="btn next" data-step-to="0"><span>${t('start')}</span>${icon('arrow-right')}</button>`)}`)}</main></div>`;
    if (over) return html`<div class="lesson" data-step="overview">${top}<main class="desk one"><div class="card"><p class="eyebrow"><span>${icon('clipboard-check')}${t('exam')}</span></p><h1>${t('overview')}</h1><p class="idea">${this.missing() ? t('without_answer', { n: this.missing() }) : t('all_answered')}</p>
        <ol class="numbers">${p.questions.map((x, i) => html`<li><button type="button" class="${p.answers[x.id] ? 'has' : ''} ${p.later.includes(x.id) ? 'later' : ''}" data-step-to="${i}" aria-label="${this.label(x, i)}">${i + 1}${p.later.includes(x.id) && icon('flag-3')}</button></li>`)}</ol>
        <ul class="keys"><li><u class="has"></u>${t('answered')}</li><li><u></u>${t('no_answer')}</li><li>${icon('flag-3')}${t('later')}</li></ul><p class="small hand">${t('send_hint')}</p>
        ${foot(null, backTo(`data-step-to="${n - 1}"`), html`<button type="button" class="btn next" data-send><span>${t('send_part')}</span>${icon('send')}</button>`)}</div></main></div>`;
    return html`<div class="lesson" data-step="question">${top}<main class="desk one"><div class="card">${questionCard(q, `${t('exam')} · ${t('page_of_question', { n: this.at + 1, of: n })}`, true)}
      ${foot(this.help(q), backTo(`data-step-to="${this.at - 1}"`, !this.at), html`<button type="button" class="btn next" data-step-to="${this.at + 1}"><span>${t(this.at === n - 1 ? 'overview' : 'next')}</span>${icon('arrow-right')}</button>`)}</div></main></div>`;
  },
  label(x, i) { return `${t('page_of_question', { n: i + 1, of: this.paper.questions.length })}: ${t(this.paper.answers[x.id] ? 'answered' : 'no_answer')}${this.paper.later.includes(x.id) ? `, ${t('later')}` : ''}`; },
  missing() { return this.paper.questions.filter(q => !this.paper.answers[q.id]).length; },
  help(q) {
    const on = this.paper.later.includes(q.id);
    return html`<button type="button" data-later aria-pressed="${String(on)}">${icon('flag-3')}${t('later')}</button><button type="button" data-step-to="${this.paper.questions.length}">${icon('layout-dashboard')}${t('overview')}</button>`;
  },
  /** Sends everything that the student has chosen up to now. One message after the other, so an old one never wins. */
  keep(send, on = this.at) {
    const p = this.paper, d = { exam: p.exam, part: p.part, answers: p.answers, later: p.later, on: Math.max(0, on) };
    clearTimeout(this.wait);
    return this.line = (this.line ?? Promise.resolve()).then(() => api(send ? 'exam-send' : 'exam-save', d));
  },
  time() {                                               // the seconds of this question, over all visits
    const q = this.question, a = q && this.paper.answers[q.id];
    if (!q) return;
    const visit = Clock.snapshot(), base = this.base;
    this.measured = { ...visit, startedAt: base.startedAt ?? visit.startedAt,
      attemptId: base.attemptId ?? visit.attemptId, active: base.active + visit.active,
      elapsed: base.elapsed + visit.elapsed, seconds: base.active + visit.active };
    if (a) Object.assign(a, this.measured, { answeredAt: a.answeredAt ?? visit.answeredAt });
  },
  take(root, d, show) {
    const p = this.paper, q = this.question, body = root.querySelector('.quiz-body');
    Clock.start(q && { kind: 'answer', place: 'exam', question: q.id });
    const prior = q && p.answers[q.id];
    const resumed = prior && prior.attemptId === Clock.visit?.attemptId;
    if (resumed) {
      Clock.visit.active = Math.max(Clock.visit.active, prior.active);
      Clock.visit.elapsed = Math.max(Clock.visit.elapsed, prior.elapsed);
    }
    this.base = { startedAt: prior?.startedAt, attemptId: prior?.attemptId,
      active: resumed ? 0 : prior?.active ?? prior?.seconds ?? 0,
      elapsed: resumed ? 0 : prior?.elapsed ?? prior?.seconds ?? 0 };
    if (q) {
      Quiz.fill(body, q, p.answers[q.id]?.given);
      Quiz.listen(body, q, () => {
        const given = Quiz.given(body, q);
        this.time();
        if (given == null) delete p.answers[q.id];
        else p.answers[q.id] = { given, ...this.measured };
        clearTimeout(this.wait);
        this.wait = setTimeout(() => this.keep(), 250);
      });
      root.querySelector('.typed')?.focus({ preventScroll: true });
    }
    const to = async n => {
      if (this.busy) return;
      this.busy = true;
      this.time();
      const ok = await this.keep(false, n);
      this.busy = false;
      if (!ok) return;
      this.at = n;
      show();
      scrollTo(0, 0);
    };
    root.addEventListener('click', async e => {
      const b = e.target.closest('[data-step-to]'), later = e.target.closest('[data-later]'), send = e.target.closest('[data-send]');
      if (b) to(Number(b.dataset.stepTo));
      if (later) {
        p.later = p.later.includes(q.id) ? p.later.filter(x => x !== q.id) : [...p.later, q.id];
        root.querySelectorAll('[data-later]').forEach(x => x.setAttribute('aria-pressed', p.later.includes(q.id)));
        this.keep();
      }
      if (send && !send.disabled) {
        send.disabled = true;
        const r = await this.keep(true);
        if (r) location.hash = `${r.exam}/${r.part}`;
        else send.disabled = false;
      }
    });
    this.keys = e => {
      const typing = e.target.matches('input, select');
      if (q && /^[1-5]$/.test(e.key) && !typing) root.querySelector(`[data-option="${e.key - 1}"]`)?.click();
      if (this.at >= 0 && this.at < p.questions.length && (e.key === 'ArrowRight' && !typing || e.key === 'Enter' && !e.target.closest('button'))) to(this.at + 1);
      if (e.key === 'ArrowLeft' && !typing && this.at > 0) to(this.at - 1);
    };
  },

  /* the result */
  after(d) {
    const e = this.result, info = d.exams.modules[e.key] ?? d.exams[e.key], up = e.rows.filter(r => r.ok && r.after > r.before).length, down = e.rows.filter(r => !r.ok).length;
    const asked = new Set(e.rows.map(r => r.kt)), maps = d.modules.filter(m => m.id === e.key || !d.exams.modules[e.key] && m.classes.some(c => c.kts.some(k => asked.has(k))));
    const gym = d.dash.gym;
    const part = info?.next && { title: t('part_open', { p: info.next.part, n: info.next.questions }), small: t('about_minutes', { n: info.next.minutes }), button: html`<button type="button" class="btn slim" data-exam="${e.key}">${t('start')}</button>` };
    const steps = [part,
      gym.why.wrong > 0 && { title: `${t('nav_gym')}: ${t('concepts', { n: gym.n })}`, small: t('gym_exam'), button: html`<button type="button" class="btn slim ${info?.next ? 'light' : ''}" data-go="gym">${t('gym_train')}</button>` },
      e.read.pages.length > 0 && { title: t('read_pages', { n: e.read.pages.length }), small: t('about_minutes', { n: e.read.minutes }), more: e.read.pages.map(([c, n]) => html`<a class="btn slim light" href="${c}.html#p${n}" target="_blank">${classOf(c).title}, ${t('page_nr', { n })}</a>`) },
      info?.retake && { title: t('retake', { n: info.retake.n }), small: info.retake.open ? t('new_questions') : t('from_tomorrow'), button: info.retake.open && html`<button type="button" class="btn slim ${gym.why.wrong ? 'light' : ''}" data-exam="${e.key}">${t('start')}</button>` }].filter(Boolean);
    return html`${topLine('exams')}<main data-step="result">
      ${desk(html`<p class="eyebrow"><span>${icon('clipboard-check')}${t('result')}</span><span class="tag">${e.parts > 1 ? t('part_of', { p: e.part, parts: e.parts }) : shortDay(e.day)}</span></p><h1>${this.name(e)}</h1>`,
        html`<section class="stage score"><div><p class="num"><b>${e.right}</b><span>${t('right_of', { of: e.of })}</span></p>
          <ol class="beads" aria-hidden="true">${e.answers.map(r => html`<li class="${r.ok ? '' : 'no'}">${icon(r.ok ? 'check' : 'x')}</li>`)}</ol>
          ${up > 0 && html`<p>${t('stronger', { n: up })}</p>`}${down > 0 && html`<p>${t('second_look', { n: down })}</p>`}
          ${e.total && html`<p><b>${t('all_parts', { right: e.total.right, of: e.total.of, share: pct(e.total.right / e.total.of) })}</b></p>`}${e.pass && html`<p>${t('pass_needed', { share: pct(e.pass) })}</p>`}</div>${Scene.course(d, d.exams.modules[e.key] && [e.key])}</section>`,
        html`<h2 class="label">${t('next_steps')}</h2>${steps.length ? html`<ol class="todo">${steps.map((s, i) => html`<li><span class="n">${i + 1}</span><div><b>${s.title}</b><small>${s.small}</small>${s.more && html`<div class="go left">${s.more}</div>`}</div>${s.button}</li>`)}</ol>`
          : html`<p>${t('all_right')}. ${t('all_classes_hint')}</p>`}`, 'low result')}
      <div class="page"><section class="card"><div class="head-line"><h2>${t('changed')}</h2><ul class="keys"><li><u></u>${t('before')}</li><li><u class="after"></u>${t('after')}</li></ul></div>
        <p class="small">${t('changed_hint')}</p>
        <ol class="change"><li><span></span><span></span><div class="scale" aria-hidden="true">${[0, .25, .5, .75, 1].map(x => html`<span>${pct(x)}</span>`)}</div><span></span></li>
          ${e.rows.map(r => this.change(r, d.kts[r.kt]))}</ol></section>

      <section class="card section"><h2>${t(maps.length > 1 ? 'your_map' : 'module_map')}</h2><p class="small wide-page">${t('map_hint')}</p><p class="small small-page">${t('map_hint_small')}</p>${maps.map(m => html`${maps.length > 1 && html`<h3>${m.title}</h3>`}${mapBox(m)}`)}${legend()}</section>

      <section class="section"><h2>${t('answers')}</h2><div class="answers">${e.answers.map(a => this.answer(a))}</div></section></div></main>`;
  },

  change(r, k) {
    const [a, b] = [r.before, r.after].sort((x, y) => x - y);
    return html`<li title="${k.name}: ${pct(r.before)} → ${pct(r.after)}">${dot(k.status, k.days)}<span class="name">${k.name}</span>
      <div class="track" role="img" aria-label="${t('before')} ${pct(r.before)}, ${t('after')} ${pct(r.after)}" data-tip="${pct(r.before)} → ${pct(r.after)}">
        <i style="left:${a * 100}%;width:${(b - a) * 100}%"></i><u style="left:${r.before * 100}%"></u><u class="after" style="left:${r.after * 100}%"></u></div>${verdict(r.ok)}</li>`;
  },

  answer(a) {
    const many = list => list.length > 1 ? html`<ul>${list.map(x => html`<li>${up(x)}</li>`)}</ul>` : up(list[0] ?? t('no_answer')), k = App.d.kts[a.kt], took = a.took && App.d.kts[a.took];
    return html`<details ${!a.ok && raw('open')}><summary><span class="badge ${a.ok ? '' : 'no'}">${icon(a.ok ? 'check' : 'x')}</span><span>${up(a.q)} ${a.level && html`<small class="level-label">${t('difficulty_' + a.level)}</small>`}</span>${icon('chevron-down')}</summary>
      <dl>${!a.ok && html`<dt>${t('your_answer')}</dt><dd class="yours-no">${many(a.yours)}</dd>`}<dt>${t('right_answer')}</dt><dd class="yes">${many(a.right)}</dd><dt>${t('why')}</dt><dd class="why">${up(a.why)}</dd>
        ${took && html`<dt>${t('took_it_for')}</dt><dd class="why">${took.name}</dd>`}</dl>
      ${a.visual && html`<figure class="stage v-feedback">${raw(a.visual)}</figure>`}
      <div class="foot">${k?.page && html`<button type="button" class="btn light slim" data-see="${a.kt}">${icon('book-2')}${k.name}</button>`}<button type="button" class="btn light slim" data-doubt="${a.id}">${icon('message-question')}${t('unclear')}</button></div></details>`;
  },

  ready(root, d, show) {
    this.keys = null;
    if (this.mode === 'paper') return this.take(root, d, show);
    if (this.mode !== 'result') return;
    colourMap(root);
    tips(root);
    root.addEventListener('click', e => { const b = e.target.closest('[data-doubt]'); if (b) unclear(b.dataset.doubt); });
    if (this.result.right / this.result.of >= .8) celebrate(root.querySelector('.result'));
  }
};

/** Shows the exact numbers next to the mouse. */
function tips(root) {
  let tip;
  root.addEventListener('pointerover', e => {
    const x = e.target.closest('[data-tip]');
    tip?.remove();
    if (!x) return;
    tip = Object.assign(document.createElement('div'), { className: 'tip', textContent: x.dataset.tip });
    tip.style.cssText = 'left:50%;top:0';
    x.append(tip);
  });
}
