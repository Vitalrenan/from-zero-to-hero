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

/** A question on the page that the student answers now (class, review, practice). tries: how often. done(result) after the last one.
    more(question, button): where one more question about the same idea opens. training = the material was open just before: the answer is one with help. */
function ask(root, q, { place, tries = 1, done, more = practiceDialog, training = false }) {
  const context = { question: q.id, place, class: App.lesson?.id };
  Clock.start({ ...context, kind: 'answer' });
  const help = root.querySelector('[data-study-help]'), check = root.querySelector('.check'), box = root.querySelector('.feedback');
  let assisted = training || !!Clock.visit.assisted, n = 0, busy = false, over = false, correction;
  const helped = () => { if (help && assisted && !training) help.innerHTML = html`${icon('book-2')}${t('practice_assisted')}`; };
  help?.addEventListener('click', () => { assisted = true; Clock.help(); helped(); });
  helped();
  const given = () => Quiz.given(root, q);
  const send = async () => {
    const mine = given();
    if (busy || over || mine == null) return;
    busy = true;
    const r = await api('answer', { question: q.id, given: mine, seconds: Clock.seconds(), timing: Clock.snapshot(), assisted, place: n ? 'again' : place });
    busy = false;
    if (!r) return;
    n += 1;
    over = r.right || n >= tries;
    Clock.start(over ? { ...context, kind: 'feedback' } : { ...context, kind: 'answer', place: 'again' });
    if (over) Quiz.lock(root);
    if (help) help.hidden = true;
    if (!Quiz.single(q) && !over) root.querySelectorAll('.wrong').forEach(b => b.classList.remove('wrong'));
    Quiz.colour(root, q, mine, r.right, over ? r.solution : null);
    if (!over) root.querySelectorAll('[data-option][aria-pressed="true"]').forEach(b => b.setAttribute('aria-pressed', 'false'));
    const row = App.row = r.right && n === 1 && !r.assisted ? (App.row ?? 0) + 1 : 0;
    const title = r.right ? (n > 1 ? t('fixed') : row > 2 && row % 3 === 0 && !Focus.b ? t('in_a_row', { n: row }) : say('right')) : say('wrong');
    if (r.targeted) correction = r.visual;                                                   // solved now: the drawing still explains the error before it
    const drawing = over && (r.right && correction || r.visual);
    box.innerHTML = html`<div class="say ${r.right ? '' : 'no'}"><span class="badge ${r.right ? '' : 'no'}">${icon(r.right ? 'check' : over ? 'x' : 'refresh')}</span><h2>${title}</h2><div>
      ${over ? html`${!r.right && Quiz.solution(q, r.solution)}<p>${up(r.why)}</p>` : html`<p>${t('try_again')}</p>`}
      ${!Focus.b && r.mastered.map(k => html`<p class="won">${dot('mastered', 3)}<b>${App.d.kts[k].name}:</b> ${t('about_mastered')}</p>`)}</div></div>
      ${drawing && html`<figure class="stage v-feedback">${raw(drawing)}</figure>`}${over && onward(r, place)}`;
    if (drawing) fit();
    box.querySelector('[data-practice]')?.addEventListener('click', e => more(r.practice.question, e.currentTarget));
    if (r.mastered.length) celebrate(root.querySelector('.lesson'));
    if (check) check.hidden = over;
    if (over) done({ ...r, first: n === 1 });
    box.scrollIntoView({ block: 'nearest', behavior: calm() ? 'auto' : 'smooth' });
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
/** After an answer: one sentence about what would help now, the page of this idea, and one more question of the right level. The green button of the page stays the only one. */
function onward(r, place) {
  const plan = r.practice;
  if (!plan) return '';                                                                      // the gym has its own way on
  const k = App.d.kts[plan.kt], q = plan.question;
  const page = !r.right && k?.page && (place !== 'class' || ['revisit', 'base', 'verify'].includes(plan.reason));
  return (page || q || r.compare) && html`<div class="onward"><p>${plan.kt !== r.kt && html`<b>${k.name}:</b> `}${t('practice_' + (q || !page || plan.reason === 'base' ? plan.reason : 'page'))}</p><div class="go left">
    ${r.compare && html`<button type="button" class="btn light slim" data-compare="${r.compare.join(' ')}">${icon('arrows-left-right')}${t('compare')}</button>`}
    ${page && html`<button type="button" class="btn light slim" data-see="${plan.kt}">${icon('book-2')}${t('see_page')}</button>`}
    ${q && html`<button type="button" class="btn light slim" data-practice>${icon('barbell')}${t('practice_start')} · ${t('difficulty_' + q.level)}</button>`}</div></div>`;
}
/** Extra practice stands in a small window: the student never loses the place in the class or in the review. */
function practiceDialog(question, trigger) {
  const parent = Clock.visit, box = sheet(t('practice_title'), html`<div class="try"></div>`, 'barbell');
  let quiz, answered = false;
  box.classList.add('large');
  const show = next => {
    const q = Quiz.mixed(next), root = document.createElement('div');
    root.className = 'try';
    root.innerHTML = html`${questionCard(q, t('exercise'))}<div class="tools">${pageHelp(q) && html`<div class="help">${pageHelp(q)}</div>`}<button type="button" class="btn" data-back hidden><span>${t('back')}</span>${icon('check')}</button></div>`;
    box.querySelector('.try').replaceWith(root);
    box.scrollTop = 0;
    root.querySelector('[data-back]').addEventListener('click', () => box.close());
    quiz = ask(root, q, { place: 'class', more: show, done: () => {
      answered = true;
      root.querySelector('[data-back]').hidden = false;
      root.querySelector('[data-back]').focus({ preventScroll: true });
    } });
    if (root.contains(document.activeElement)) return;                                       // a field to write in
    const title = root.querySelector('h1');                                                  // the keys 1 to 5 work at once, and a screen reader reads the new question
    title.tabIndex = -1;
    title.focus({ preventScroll: true });
  };
  trigger.disabled = true;
  box.addEventListener('keydown', e => quiz.key(e));
  box.addEventListener('close', () => {
    Clock.finish();
    if (parent && parent.kind !== 'answer') Clock.start({ kind: parent.kind, question: parent.question, place: parent.place, class: parent.class });
    if (!answered) trigger.disabled = false;
    (document.querySelector('.turn .next:enabled') ?? trigger).focus({ preventScroll: true });       // Enter goes on
  });
  show(question);
}

const questionCard = (q, kicker, exam) => html`<div class="quiz"><p class="eyebrow"><span>${icon('pencil')}${kicker}</span>
  ${q.level && html`<span class="level-label">${t('difficulty_' + q.level)}</span>`}</p><h1>${up(q.q)}</h1><div class="quiz-body">${Quiz.body(q)}</div>
  ${!exam && !Quiz.single(q) && html`<button type="button" class="btn check" disabled>${t('check')}</button>`}
  <div class="feedback" aria-live="polite"><p class="small hint ${Quiz.single(q) ? 'wide-page' : ''}">${Quiz.hint(q)}</p></div></div>`;
/** The page that explains this question, while it is open. The answer is practice then. */
const pageHelp = q => {
  const k = q.id.replace(/-[emh]\d+$/, '');
  return App.d.kts[k]?.page && html`<button type="button" data-study-help data-see="${k}">${icon('book-2')}${t('practice_help')}</button>`;
};
/** Different sentences, one after the other. */
const say = key => { const n = App.said ??= {}; n[key] = (n[key] ?? Math.floor(Math.random() * 6)) + 1; return pick(key, n[key]); };
