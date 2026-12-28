/* What to do today, how far it is, where it is weak. */
const verdictIcon = ok => html`<span class="badge mini ${ok ? '' : 'no'}">${icon(ok ? 'check' : 'refresh')}</span>`;
Pages.dashboard = {
  html(d) {
    const s = d.dash, ids = Object.keys(d.kts), done = count(ids), cls = d.now && classOf(d.now), refresh = ids.filter(k => d.kts[k].status === 'refresh').length;
    return html`${topLine('dashboard')}<main>
      ${desk(html`<p class="eyebrow"><span>${new Intl.DateTimeFormat(d.lang, { weekday: 'long', day: 'numeric', month: 'long' }).format(asDate(d.today))}</span></p><h1>${this.sum(d, cls)}</h1>
          ${d.away >= 4 && html`<p class="idea">${t('welcome_back')}</p>`}
          ${(s.streak > 0 || d.examIn > 0) && html`<ul class="tags">${s.streak > 0 && html`<li class="tag t-orange">${icon('flame')}${t('streak', { n: s.streak })}</li>`}${d.examIn > 0 && html`<li class="tag t-violet">${icon('calendar-event')}${t('exam_in', { n: d.examIn })}</li>`}</ul>`}`,
        html`<section class="stage ground"><p class="small">${t('blocks')}</p>${Scene.course(d)}
          <div class="howfar"><p class="num t-green"><b>${done}</b><span>${t('mastered_big', { of: ids.length })}</span></p>
            <ul class="three"><li class="t-amber"><b>${pct(s.average)}</b>${t('average')}</li>${d.exams && html`<li class="t-violet"><b>${s.examRight}</b>${t('in_exam')}</li>`}<li class="t-blue"><b>${refresh}</b>${t('to_refresh')}</li></ul></div></section>`,
        html`<ol class="todo">
          ${this.today(d, cls).map((x, i) => html`<li>${x.ok ? html`<span class="n ok">${icon('check')}</span>` : html`<span class="n">${i + 1}</span>`}<div><b>${x.title}</b><small>${x.small}</small></div>${x.button}</li>`)}</ol>`, 'low home plan')}

      <div class="page"><section class="section">
        <div class="head-line"><h2>${t('path')}</h2><div class="switch" data-switch="path"><button type="button" aria-pressed="true" data-show="circles">${t('view_circles')}</button><button type="button" aria-pressed="false" data-show="map">${t('view_map')}</button></div></div>
        <div data-view="circles"><ol class="pathway">${d.modules.map((m, i) => {
          const k = m.classes.flatMap(c => c.kts), n = count(k);
          return html`<li class="${hue(i)} ${k.length ? '' : 'soon'}"><p class="nr"><span class="folder">${icon('folder')}</span>${called('module', i + 1)}</p><h3>${m.title}</h3>${k.length ? html`${dots(k)}<p class="sum">${t('mastered_of', { n, of: k.length })}</p><span class="meter"><i style="width:${n / k.length * 100}%"></i></span>` : html`<p class="sum">${t('module_soon')}</p>`}</li>`;
        })}</ol></div>
        <div data-view="map" hidden>${d.modules.map((m, i) => html`<div class="card ${hue(i)}"><p class="nr"><span class="folder">${icon('folder')}</span>${m.title}</p>${mapBox(m)}</div>`)}</div>${legend()}</section>

      ${!d.first && html`<div class="pair"><section class="card"><h2>${t('improve')}</h2>${!s.weak.length && html`<p>${t('no_weak')}</p>`}<ol class="weak">${s.weak.map(w => {
          const k = d.kts[w.kt], other = w.other && d.kts[w.other].name;
          return html`<li>${dot(k.status, k.days)}<div><b>${k.name}</b><span class="small">${t(w.why, { other, n: w.n })}</span></div>${w.why === 'confused' ? html`<button type="button" class="btn light slim" data-compare="${w.kt} ${w.other}">${t('compare')}</button>`
            : html`<button type="button" class="btn light slim" data-see="${w.why === 'base_weak' ? w.other : w.kt}">${t(w.why === 'base_weak' ? 'base_first' : 'read')}</button>`}</li>`;
        })}</ol></section>
        <section class="card"><div class="head-line"><h2>${t('progress')}</h2><div class="switch" data-switch="growth"><button type="button" aria-pressed="true" data-show="chart">${t('view_chart')}</button><button type="button" aria-pressed="false" data-show="table">${t('view_table')}</button></div></div><p class="small">${t('growth')}</p>
          <div data-view="chart"><div class="chart"></div></div>
          <div data-view="table" hidden><table class="plain"><tr><th>${t('week_until')}</th><th>${t('status_mastered')}</th></tr>${s.growth.filter((g, i, all) => (all.length - 1 - i) % 7 === 0).map(g => html`<tr><td>${shortDay(g.day)}</td><td>${g.n}</td></tr>`)}</table></div></section>
        ${this.time(s.weeks)}${d.exams && this.results(d)}${s.ready && this.readiness(s.ready)}</div>`}</div></main>`;
  },

  /** The plan of today: first the review, then a new class. */
  today(d, cls) {
    const r = d.dash.review, open = (kind, name, light) => html`<button type="button" class="btn ${light ? 'light' : ''}" data-${raw(kind)}="${name}">${t(light ? 'open' : 'start')}</button>`;
    return [
      !d.first && (r.questions ? { title: `${t('review')}: ${t('questions', { n: r.questions })}`, small: t('about_minutes', { n: r.minutes }), button: open('go', 'review') }
        : { title: t(r.asked ? 'review_done' : 'no_review'), small: r.asked ? t('questions', { n: r.asked }) : '', ok: true }),
      ...this.exams(d),
      cls && (cls.ready ? { title: `${t('new_class')}: ${cls.title}`, small: `${called('class', classNr(cls.id))}, ${t('minutes', { n: cls.minutes })}${r.room ? '' : `. ${t('review_first')}`}`, button: open('class', cls.id, r.questions > 0) }
        : { title: `${t('new_class')}: ${cls.title}`, small: t('not_ready') }),
      !cls && { title: t('all_classes'), small: t('all_classes_hint'), ok: true }].filter(Boolean);
  },
  /** Minutes of study in the last weeks. The last bar ends today. */
  time(weeks) {
    const list = weeks.slice(0, 6).reverse(), most = Math.max(1, ...list.map(w => w.minutes));
    return html`<section class="card"><h2>${t('time_weeks')}</h2><ol class="hours">${list.map((w, i) => html`<li><span>${i === list.length - 1 ? t('this_week') : `${t('week_until')} ${shortDay(w.until)}`}</span><i style="width:${(w.minutes / most * 100).toFixed(1)}%"></i><b>${time(w.minutes)}</b></li>`)}</ol></section>`;
  },
  results(d) {
    const some = d.exams.results.slice(0, 3);
    return html`<section class="card"><div class="head-line"><h2>${t('exam_results')}</h2>${some.length > 0 && html`<button type="button" class="btn light slim" data-go="exams">${t('see_all')}</button>`}</div>
      ${some.length ? html`<ol class="weak">${some.map(r => html`<li>${verdictIcon(r.right / r.of >= .8)}<div><b>${Pages.exams.name(r)}</b><span class="small">${shortDay(r.day)}: ${t('part_done', { p: r.part, right: r.right, of: r.of })}</span></div>
        <button type="button" class="btn light slim" data-exam="${r.exam}/${r.part}">${t('result')}</button></li>`)}</ol>` : html`<p>${t('no_results')}</p>`}</section>`;
  },
  /** Only with an exam guide. */
  readiness(r) {
    return html`<section class="card"><h2>${t('ready_for_exam')}</h2><p class="num ready"><b>${pct(r.now)}</b><span>${t('an_estimate')}</span></p>${r.pass && html`<p>${t('pass_needed', { share: pct(r.pass) })}</p>`}<p class="small">${t('ready_hint')}</p>
      <ol class="hours">${r.rows.map(x => html`<li><span>${x.name}<small>${t('weight')} ${pct(x.share)}</small></span><i style="width:${x.recall * 100}%"></i><b>${pct(x.recall)}</b></li>`)}</ol></section>`;
  },

  /** The exam that is open, or the one of a module that was read. */
  exams(d) {
    const e = d.exams, button = k => html`<button type="button" class="btn light" data-exam="${k}">${t(e.open?.key === k ? 'continue' : 'start')}</button>`;
    if (!e) return [];
    const all = [...d.modules.map(m => [m.id, `${t('module_exam')}: ${m.title}`, e.modules[m.id]]), ['final', t('final_exam'), e.final], ['mock', t('mock_exam'), e.mock]];
    const [k, title, x] = all.find(([k]) => k === e.open?.key) ?? all.find(([, , x]) => x?.next && x.ready) ?? [];
    return x?.next ? [{ title, small: `${t('part_open', { p: x.next.part, n: x.next.questions })}, ${t('about_minutes', { n: x.next.minutes })}`, button: button(k), minutes: x.next.minutes }] : [];
  },
  sum(d, cls) {
    const n = d.dash.review.minutes + (this.exams(d)[0]?.minutes ?? 0) + (cls?.ready && d.dash.review.room ? cls.minutes : 0);
    return d.first ? t('first_day') : n ? t('today_sum', { n }) : t('today_done');
  },

  ready(root, d) {
    colourMap(root);
    const box = root.querySelector('.chart');
    root.addEventListener('click', e => {
      const b = e.target.closest('[data-show]');
      if (!b) return;
      const part = b.closest('section');
      b.parentElement.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
      const names = [...b.parentElement.children].map(x => x.dataset.show);
      part.querySelectorAll('[data-view]').forEach(v => { if (names.includes(v.dataset.view)) v.hidden = v.dataset.view !== b.dataset.show; });
    });
    if (box) new ResizeObserver(() => this.chart(box, d.dash.growth, Object.keys(d.kts).length)).observe(box);
  },

  /** One line: mastered concepts on every day. */
  chart(box, list, all) {
    const W = box.clientWidth, H = box.clientHeight, L = 30, R = 44, T = 14, B = 30;
    if (!W || !list.length) return;
    const top = Math.max(5, Math.ceil(Math.max(...list.map(g => g.n)) * 1.15 / 5) * 5);
    const x = i => L + i * (W - L - R) / Math.max(1, list.length - 1), y = n => H - B - n * (H - T - B) / top;
    const line = list.map((g, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(g.n).toFixed(1)}`).join(''), last = list.length - 1;
    const ticks = Array.from({ length: top / 5 + 1 }, (_, i) => i * 5), weeks = list.map((g, i) => i).filter(i => (last - i) % 7 === 0);
    box.innerHTML = html`<svg role="img" aria-label="${t('growth')}: ${list[last].n}">
      ${ticks.map(n => html`<line class="${n ? 'grid' : 'axis'}" x1="${L}" x2="${W - R}" y1="${y(n)}" y2="${y(n)}"/><text x="${L - 9}" y="${y(n) + 5}" text-anchor="end">${n}</text>`)}
      ${weeks.map(i => html`<text x="${x(i)}" y="${H - 6}" text-anchor="middle">${shortDay(list[i].day)}</text>`)}
      <path class="area" d="${line}L${x(last)} ${y(0)}L${x(0)} ${y(0)}Z"/><path class="line" d="${line}"/>
      <circle class="end" cx="${x(last)}" cy="${y(list[last].n)}" r="5.5"/><text class="last" x="${x(last) + 12}" y="${Math.min(y(list[last].n) + 7, H - B - 7)}">${list[last].n}</text></svg>`;
    const svg = box.firstElementChild;
    const show = e => {
      const i = Math.max(0, Math.min(last, Math.round((e.clientX - box.getBoundingClientRect().left - L) / (W - L - R) * last)));
      box.querySelectorAll('.tip, .hair').forEach(n => n.remove());
      svg.insertAdjacentHTML('beforeend', `<line class="hair" x1="${x(i)}" x2="${x(i)}" y1="${T}" y2="${H - B}"/>`);
      const tip = Object.assign(document.createElement('div'), { className: 'tip', textContent: `${shortDay(list[i].day)}: ${t('mastered_of', { n: list[i].n, of: all })}` });
      box.append(tip);
      const half = tip.offsetWidth / 2;
      tip.style.cssText = `left:${Math.max(half, Math.min(W - half, x(i)))}px;top:${y(list[i].n) - 12}px`;
    };
    svg.addEventListener('pointermove', show);
    svg.addEventListener('pointerleave', () => box.querySelectorAll('.tip, .hair').forEach(n => n.remove()));
  }
};
