/* One question in all its forms: choose one, choose two, picture, pairs, order, number, word. Class, review and exam use it. */
const shuffled = list => {
  const out = [...list];
  for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
  return out;
};
const Quiz = {
  single: q => q.type === 'one' || q.type === 'picture',
  mixed: q => ['one', 'two', 'picture', 'pairs'].includes(q.type) ? { ...q, options: shuffled(q.options) } : q,

  body(q) {
    const image = q.image && html`<img class="photo" src="${q.image}" alt="${t('original')}">`;
    if (q.type === 'pairs') return html`<div class="match">${q.left.map((x, i) => html`<label><b>${up(x)}</b><select data-left="${i}"><option value="">${t('choose')}</option>${q.options.map(o => html`<option>${o}</option>`)}</select></label>`)}</div>`;
    if (q.type === 'order') return html`<ol class="sort">${q.options.map(x => html`<li data-text="${x}"><span>${up(x)}</span><button type="button" data-move="-1" aria-label="${t('up')}: ${x}">${icon('chevron-down')}</button><button type="button" data-move="1" aria-label="${t('down')}: ${x}">${icon('chevron-down')}</button></li>`)}</ol>`;
    if (q.type === 'number' || q.type === 'word') return html`<input class="typed" ${q.type === 'number' && raw('inputmode="decimal"')} autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="80" aria-label="${t('your_answer')}">`;
    return html`${image}<div class="options">${q.options.map((o, i) => html`<button type="button" data-option="${i}" ${q.type === 'two' && raw('aria-pressed="false"')}><kbd>${i + 1}</kbd><span>${up(o)}</span></button>`)}</div>`;
  },
  hint: q => t({ two: 'choose_two', pairs: 'match', order: 'put_in_order', number: 'write_number', word: 'write_word' }[q.type] ?? 'keys'),

  /** What the student has chosen up to now, or null when something is missing. */
  given(root, q) {
    if (q.type === 'pairs') {
      const all = [...root.querySelectorAll('[data-left]')].map(s => [q.left[s.dataset.left], s.value]);
      return all.every(x => x[1]) ? all : null;
    }
    if (q.type === 'order') return [...root.querySelectorAll('.sort li')].map(li => li.dataset.text);
    if (q.type === 'number' || q.type === 'word') return root.querySelector('.typed').value.trim() || null;
    const some = [...root.querySelectorAll('[data-option][aria-pressed="true"]')].map(b => q.options[b.dataset.option]);
    return some.length === (q.type === 'two' ? 2 : 1) ? some : null;
  },
  /** Shows an answer from before (exam). */
  fill(root, q, given) {
    if (given == null) return;
    if (q.type === 'pairs') given.forEach(([a, b]) => { const s = root.querySelector(`[data-left="${q.left.indexOf(a)}"]`); if (s) s.value = b; });
    else if (q.type === 'order') given.forEach(x => root.querySelector('.sort').append([...root.querySelectorAll('.sort li')].find(li => li.dataset.text === x)));
    else if (q.type === 'number' || q.type === 'word') root.querySelector('.typed').value = given;
    else root.querySelectorAll('[data-option]').forEach(b => b.setAttribute('aria-pressed', given.includes(q.options[b.dataset.option])));
  },
  /** Calls changed() after every change of the student. */
  listen(root, q, changed) {
    root.addEventListener('click', e => {
      const o = e.target.closest('[data-option]'), m = e.target.closest('[data-move]');
      if (o && !o.disabled) {
        if (this.single(q)) root.querySelectorAll('[data-option]').forEach(b => b.setAttribute('aria-pressed', b === o));
        else {
          const on = o.getAttribute('aria-pressed') !== 'true', chosen = [...root.querySelectorAll('[data-option][aria-pressed="true"]')];
          if (on && chosen.length > 1) chosen[0].setAttribute('aria-pressed', 'false');
          o.setAttribute('aria-pressed', on);
        }
        changed();
      }
      if (m && !m.disabled) {
        const li = m.closest('li'), other = m.dataset.move === '1' ? li.nextElementSibling : li.previousElementSibling;
        if (other) { m.dataset.move === '1' ? other.after(li) : other.before(li); m.focus(); changed(); }
      }
    });
    root.addEventListener('input', changed);
  },
  lock: root => root.querySelectorAll('.quiz-body :is(button, select, input)').forEach(x => { x.disabled = true; }),
  /** Colours the options. all = the right one, too. */
  colour(root, q, given, right, solution) {
    if (!q.options || q.type === 'pairs' || q.type === 'order') return;
    root.querySelectorAll('[data-option]').forEach(b => {
      const text = q.options[b.dataset.option], mine = given.includes(text), good = right ? mine : solution?.includes(text);
      const sign = good ? 'right' : mine && (solution || this.single(q)) ? 'wrong' : '';
      if (!sign) return;
      b.classList.add(sign);
      b.setAttribute('aria-pressed', 'false');
      b.querySelector('kbd').innerHTML = icon(good ? 'check' : 'x');
      if (sign === 'wrong') b.disabled = true;
    });
  },
  solution: (q, list) => ['one', 'two', 'picture'].includes(q.type) ? '' : html`<p class="solution"><b>${t('right_answer')}:</b></p>${q.type === 'order' ? html`<ol>${list.map(x => html`<li>${up(x)}</li>`)}</ol>` : html`<ul>${list.map(x => html`<li>${up(x)}</li>`)}</ul>`}`
};

/** A question on the page that the student answers now (class and review). tries: how often. done(result) after the last one. */
function ask(root, q, { place, tries = 1, done }) {
  let n = 0, busy = false, over = false;
  const check = root.querySelector('.check'), box = root.querySelector('.feedback');
  const given = () => Quiz.given(root, q);
  const send = async () => {
    const mine = given();
    if (busy || over || mine == null) return;
    busy = true;
    const r = await api('answer', { question: q.id, given: mine, seconds: Clock.seconds(), place: n ? 'again' : place });
    busy = false;
    if (!r) return;
    n += 1;
    over = r.right || n >= tries;
    if (over) Quiz.lock(root);
    if (!Quiz.single(q) && !over) root.querySelectorAll('.wrong').forEach(b => b.classList.remove('wrong'));
    Quiz.colour(root, q, mine, r.right, over ? r.solution : null);
    if (!over) root.querySelectorAll('[data-option][aria-pressed="true"]').forEach(b => b.setAttribute('aria-pressed', 'false'));
    const row = App.row = r.right && n === 1 ? (App.row ?? 0) + 1 : 0;
    const links = !over || r.right ? [] : [r.compare && html`<button type="button" class="btn light slim" data-compare="${r.compare.join(' ')}">${icon('arrows-left-right')}${t('compare')}</button>`,
      place !== 'class' && App.d.kts[r.kt].page && html`<button type="button" class="btn light slim" data-see="${r.kt}">${icon('book-2')}${t('see_page')}</button>`].filter(Boolean);
    const title = r.right ? (n > 1 ? t('fixed') : row > 2 && row % 3 === 0 ? t('in_a_row', { n: row }) : say('right')) : say('wrong');
    box.innerHTML = html`<div class="say ${r.right ? '' : 'no'}"><span class="badge ${r.right ? '' : 'no'}">${icon(r.right ? 'check' : over ? 'x' : 'refresh')}</span><h2>${title}</h2><div>
      ${over ? html`${!r.right && Quiz.solution(q, r.solution)}<p>${up(r.why)}</p>` : html`<p>${t('try_again')}</p>`}
      ${r.mastered.map(k => html`<p class="won">${dot('mastered', 3)}<b>${App.d.kts[k].name}:</b> ${t('about_mastered')}</p>`)}
      ${links.length > 0 && html`<p class="links">${links}</p>`}</div></div>`;
    if (r.mastered.length) celebrate(root.querySelector('.lesson'));
    if (check) check.hidden = over;
    if (over) done({ ...r, first: n === 1 });
    box.firstElementChild.scrollIntoView({ block: 'nearest', behavior: calm() ? 'auto' : 'smooth' });
  };
  const ready = () => { if (check) check.disabled = given() == null; };
  Quiz.listen(root.querySelector('.quiz-body'), q, () => { ready(); if (Quiz.single(q)) send(); });
  check?.addEventListener('click', send);
  ready();
  root.querySelector('.typed')?.focus({ preventScroll: true });
  return { send, key(e) {
    if (/^[1-5]$/.test(e.key) && !e.target.matches('input, select')) root.querySelector(`[data-option="${e.key - 1}"]`)?.click();
    if (e.key === 'Enter' && !over && !e.target.closest('button') && check) { e.preventDefault(); send(); }
  } };
}
const questionCard = (q, kicker, exam) => html`<div class="quiz"><p class="eyebrow"><span>${icon('pencil')}${kicker}</span></p><h1>${up(q.q)}</h1><div class="quiz-body">${Quiz.body(q)}</div>
  ${!exam && !Quiz.single(q) && html`<button type="button" class="btn check" disabled>${t('check')}</button>`}
  <div class="feedback" aria-live="polite"><p class="small hint ${Quiz.single(q) ? 'wide-page' : ''}">${Quiz.hint(q)}</p></div></div>`;
/** Different sentences, one after the other. */
const say = key => { const n = App.said ??= {}; n[key] = (n[key] ?? Math.floor(Math.random() * 6)) + 1; return pick(key, n[key]); };
