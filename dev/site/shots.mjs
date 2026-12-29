/* Pictures of some screens:  node dev/site/shots.mjs <folder> [en|es|pt-BR] */
import { spawn } from 'node:child_process';
import { open } from '../browser.mjs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
/** kinds: see harness.py */
export async function servers(kinds = ['', 'new']) {
  const p = spawn('python', ['-X', 'utf8', join(dirname(fileURLToPath(import.meta.url)), 'harness.py'), kinds.join(',')], { stdio: ['pipe', 'pipe', 'inherit'] });
  let text = '';
  const urls = await new Promise((ok, no) => { p.stdout.on('data', d => { text += d; if (text.includes('\n')) ok(JSON.parse(text)); }); p.on('exit', no); });
  return { urls, close: () => new Promise(r => { p.on('exit', r); p.stdin.end(); }) };
}
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [folder, lang = 'en'] = process.argv.slice(2), s = await servers(), b = await open(), p = await b.page('about:blank', { width: 1280, height: 860, calm: true });
  const shot = async (name, url, code) => { await p.go(url); if (code) await p.run(code); await p.wait(200); await p.shot(join(folder, `${lang}-${name}.png`)); };
  const u = s.urls[lang], at = n => `Pages.class.at = ${n}; Start.show()`;
  await shot('dash', u); await shot('dash-end', u, 'scrollTo(0, 1e5)'); await shot('dash-new', s.urls[lang + '-new']); await shot('journey', u + 'journey.html'); await shot('review', u + 'review.html');
  await shot('gym', u + 'gym.html', `new Promise(r => { const wait = setInterval(() => document.querySelector('.memory svg') && r(clearInterval(wait)), 20); })`);
  for (const n of [0, 1, 2, 3, 4]) await shot(`class${n}`, u + 'M01-C02.html', at(n));
  await shot('exams', u + 'exams.html'); await shot('exam', u + 'exams.html#M01'); await shot('exam-over', u + 'exams.html#M01', 'Pages.exams.at = 8; Start.show()'); await shot('exam-result', u + 'exams.html#M01-exam1/1'); await shot('exam-before', s.urls[lang] + 'exams.html#M01', 'Pages.exams.at = -1; Start.show()');
  await shot('finish', u + 'M01-C02.html', at('App.lesson.steps.length - 1'));
  await shot('pairs', u + 'M01-C02.html', `Pages.class.at = App.lesson.steps.findIndex(s => s.kind === 'exercise'); App.lesson.steps[Pages.class.at].q = {id:'x', type:'pairs', q:'Match', left:['A long word','B','C'], options:['one thing','two','three']}; Start.show()`);
  await shot('order', u + 'M01-C02.html', `Pages.class.at = App.lesson.steps.findIndex(s => s.kind === 'exercise'); App.lesson.steps[Pages.class.at].q = {id:'x', type:'order', q:'Order', options:['one thing','two','three']}; Start.show()`);
  await shot('original', u + 'M01-C02.html', at(1) + `; document.querySelector('.tools [data-tool="original"]').click()`);
  await shot('compare', u, `compareSheet(...App.d.compare[0].kts)`); await shot('settings', u, 'settingsSheet()'); await shot('kt', u, `conceptSheet(Object.keys(App.d.kts)[3])`);
  console.log([...p.errors, ...p.requests.filter(r => !r.startsWith('http://127.0.0.1'))].join('\n') || 'no errors');
  await b.close(); await s.close();
}
