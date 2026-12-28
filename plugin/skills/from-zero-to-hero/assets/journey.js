/* The whole way, from the first concept to the last task. */
Pages.journey = {
  html(d) {
    const classes = allClasses(), now = d.now && classOf(d.now), module = now ? d.modules.find(m => m.classes.includes(now)) : d.modules.at(-1);
    const total = classes.reduce((a, c) => a + c.minutes, 0) + d.modules.reduce((a, m) => a + (m.exam?.minutes ?? 0), 0);
    return html`${topLine('journey')}<main>
      ${desk(html`<p class="eyebrow"><span>${icon('route')}${t('journey')}</span></p><h1>${d.name}</h1>`,
        html`<div class="stage ground" aria-hidden="true">${Scene.town(d.icons)}</div>`,
        html`<div class="fromto">
            <span></span><div><dt>${t('journey_from')}</dt><dd>${d.kts[classes[0].kts[0]]?.name ?? classes[0].title}</dd></div>
            <span class="end"></span><div><dt>${t('journey_to')}</dt><dd>${d.goal}</dd></div>
          </div>
          <ul class="tags"><li class="tag">${icon('route')}${t('journey_size', { classes: classes.length, time: time(total) })}</li>${d.examIn > 0 && html`<li class="tag t-violet">${icon('calendar-event')}${t('exam_in', { n: d.examIn })}</li>`}</ul>
          ${now?.ready && html`<div class="ways"><button type="button" class="btn" data-class="${now.id}"><span>${t(d.first ? 'start' : 'continue')}: ${called('class', classNr(now.id))}</span>${icon('arrow-right')}</button></div>`}`, 'low hero')}
      <div class="page"><div class="journey-legend"><p class="small">${t('legend')}</p>${legend()}</div>
      <div class="road"><svg class="way" aria-hidden="true"></svg><ol>
        ${d.modules.map((m, i) => this.module(m, i, m.id <= module.id, now))}
        <li class="goal" data-point><span class="flag">${icon('trophy')}</span><h2>${t('finish')}</h2><p>${t('finish_text')}</p>
          <p>${t('mission')}<strong>${d.goal}</strong></p></li>
      </ol></div></div></main>`;
  },

  module(m, i, open, now) {
    const ids = m.classes.flatMap(c => c.kts);
    return html`<li class="sign ${hue(i)}" data-point><span class="folder">${icon('folder')}</span><div class="part"><p class="nr">${called('module', i + 1)}</p><h2>${m.title}</h2><p>${m.line}</p></div>
        <button type="button" class="open" data-open="${m.id}" aria-expanded="${open}" aria-label="${t(open ? 'hide_classes' : 'show_classes')}">${icon(open ? 'minus' : 'plus')}</button>
        <div class="closed" ${open && raw('hidden')}>${dots(ids)}</div></li>
      ${m.classes.map((c, j) => this.stop(m, c, j, !open, c === now))}${m.exam && this.exam(m, m.classes.length, !open)}`;
  },

  stop(m, c, j, hidden, now) {
    return html`<li class="stop ${hueOf(m.id)} ${j % 2 ? 'b' : ''} ${now ? 'here' : ''}" data-of="${m.id}" ${hidden && raw('hidden')}>
      ${this.scenery(m, j, c)}<span class="mark" data-point style="--done:${count(c.kts) / (c.kts.length || 1)}">${now ? icon(App.d.theme.icon) : j + 1}</span>
      <div class="about">${now && html`<span class="herechip">${t('here')}</span>`}
        <p class="nr"><span>${called('class', j + 1)}</span><span>${icon('clock')}${t('minutes', { n: c.minutes })}</span></p>
        <h3>${c.title}</h3><p>${c.line}</p>${dots(c.kts)}
        ${!c.ready ? html`<p class="small">${t('not_ready')}</p>` : now ? html`<button type="button" class="btn slim" data-class="${c.id}">${t(App.d.first ? 'start' : 'continue')}${icon('arrow-right')}</button>`
          : html`<button type="button" class="btn light slim" data-class="${c.id}">${t(App.d.done.includes(c.id) ? 'read_again' : 'open')}</button>`}</div></li>`;
  },

  /** The free side of the road: the concepts of the class as blocks, and something from the world of the student. */
  scenery(m, j, c) {
    const d = App.d, before = d.modules.slice(0, d.modules.indexOf(m)).reduce((n, x) => n + x.classes.length + 1, 0);
    return html`<div class="scenery" aria-hidden="true">${c ? Scene.group(c.kts, { icon: d.icons[(before + j + 1) % d.icons.length], small: true }) : Scene.thing('clipboard-check')}</div>`;
  },

  exam(m, j, hidden) {
    const e = m.exam, some = e.done.length > 0, last = App.d.exams.results.find(r => r.key === m.id);
    return html`<li class="stop exam ${hueOf(m.id)} ${j % 2 ? 'b' : ''} ${some ? 'some' : ''}" data-of="${m.id}" ${hidden && raw('hidden')}>
      ${this.scenery(m, j)}<span class="mark" data-point>${icon('clipboard-check')}</span>
      <div class="about"><p class="nr"><span>${called('exam')}</span><span>${icon('clock')}${t('minutes', { n: e.minutes })}</span></p>
        <h3>${t('module_exam')}</h3>
        ${some ? html`<ul class="parts">${e.parts.map((n, i) => e.done[i] == null
          ? html`<li>${icon('player-play')}${t('part_open', { p: i + 1, n })}</li>`
          : html`<li><span class="ok">${icon('check')}</span>${t('part_done', { p: i + 1, right: e.done[i], of: n })}</li>`)}</ul>
          ${e.next ? html`<button type="button" class="btn slim" data-exam="${m.id}">${t('continue')}</button>` : last && html`<button type="button" class="btn light slim" data-exam="${last.exam}/${last.part}">${t('result')}</button>`}`
        : html`<p>${t('questions', { n: e.parts.reduce((a, b) => a + b) })}</p>${e.ready && html`<button type="button" class="btn slim" data-exam="${m.id}">${t('start')}</button>`}`}</div></li>`;
  },

  ready(root) {
    const road = root.querySelector('.road'), way = root.querySelector('.way');
    const draw = () => {
      const box = road.getBoundingClientRect(), points = [];
      let here = 0;
      for (const p of road.querySelectorAll('[data-point]')) {
        const r = p.getBoundingClientRect();
        if (!r.width) continue;
        if (p.closest('.here')) here = points.length;
        const small = box.width < 610 && !p.classList.contains('mark');
        const li = p.closest('li').getBoundingClientRect();
        points.push([small ? 35 : r.left + r.width / 2 - box.left, r.top + r.height / 2 - box.top, li.top - box.top, li.bottom - box.top]);
      }
      const line = list => list.map(([x, y, top], i) => {
        if (!i) return `M${x} ${y}`;
        const [a, b, , low] = list[i - 1], middle = (low + top) / 2, far = (y - b) * .34;      // straight beside the texts, the curve is in the free space between two stops
        return `C${a} ${middle + far} ${x} ${middle - far} ${x} ${y}`;
      }).join('');
      way.innerHTML = `<path class="edge" d="${line(points)}"/><path class="base" d="${line(points)}"/><path class="done" d="${line(points.slice(0, here + 1))}"/><path class="dash" d="${line(points)}"/>`;
    };
    root.addEventListener('click', e => {
      const b = e.target.closest('[data-open]');
      if (!b) return;
      const open = b.getAttribute('aria-expanded') !== 'true';
      b.setAttribute('aria-expanded', open);
      b.setAttribute('aria-label', t(open ? 'hide_classes' : 'show_classes'));
      b.innerHTML = icon(open ? 'minus' : 'plus');
      b.closest('.sign').querySelector('.closed').hidden = open;
      road.querySelectorAll(`[data-of="${b.dataset.open}"]`).forEach(x => { x.hidden = !open; });
      draw();
    });
    new ResizeObserver(draw).observe(road);
    document.fonts?.ready.then(draw);
  }
};
