/* A hidden Chrome for tests, without any extra package (Node 22 or newer). One page per browser: a page in
   the background gets no animation frames. Every step has a time limit, so a test never hangs.

   import { open } from './browser.mjs';
   const b = await open();  const p = await b.page(url, {width: 1280, height: 800});
   await p.run('document.title');  await p.key('1');  await p.shot('file.png', {full: true});  await b.close();
*/
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const PLACES = ['C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'];
const wait = ms => new Promise(r => setTimeout(r, ms));

export async function open() {
  const home = mkdtempSync(join(tmpdir(), 'mastery-chrome-'));
  const chrome = spawn(PLACES.find(existsSync), ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${home}`, '--no-first-run', '--disable-extensions',
    '--disable-background-networking', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--hide-scrollbars', 'about:blank'], { stdio: 'ignore' });
  let port;
  for (let i = 0; i < 100 && !port; i++) {
    await wait(100);
    try { port = readFileSync(join(home, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { /* not ready */ }
  }
  if (!port) throw new Error('Chrome did not start');

  async function page(url, { width = 1280, height = 800, calm = false } = {}) {
    const tab = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: 'PUT' })).json();
    const ws = new WebSocket(tab.webSocketDebuggerUrl);
    await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
    let id = 0;
    const open = new Map(), errors = [], requests = [], seen = [];
    ws.onmessage = e => {
      const m = JSON.parse(e.data);
      if (m.id) { const [ok, no] = open.get(m.id); open.delete(m.id); return m.error ? no(new Error(m.error.message)) : ok(m.result); }
      seen.push(m.method);
      if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description ?? m.params.exceptionDetails.text);
      if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errors.push(m.params.args.map(a => a.value ?? a.description).join(' '));
      if (m.method === 'Network.requestWillBeSent' && !/^(file|data|about|blob):/.test(m.params.request.url)) requests.push(m.params.request.url);
    };
    const send = (method, params = {}) => new Promise((ok, no) => {
      const limit = setTimeout(() => no(new Error(`${method} took more than 15 seconds: ${JSON.stringify(params).slice(0, 120)}`)), 15000);
      open.set(++id, [r => { clearTimeout(limit); ok(r); }, e => { clearTimeout(limit); no(e); }]);
      ws.send(JSON.stringify({ id, method, params }));
    });
    await Promise.all([send('Page.enable'), send('Runtime.enable'), send('Network.enable'), send('Emulation.setFocusEmulationEnabled', { enabled: true })]);      // a hidden window is never in front: the clock of the student would stand still
    const size = (w, h) => send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: w < 600 });
    await size(width, height);
    if (calm) await send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] });
    const run = async code => {
      const r = await send('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true });
      if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
      return r.result.value;
    };
    const go = async to => {
      const at = seen.length;
      await send('Page.navigate', { url: 'about:blank' });
      await send('Page.navigate', { url: to });
      for (let i = 0; i < 100 && !(await run('document.readyState === "complete" && location.href !== "about:blank"')); i++) await wait(50);
      await run('Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 3000))]).then(() => new Promise(r => setTimeout(r, 150)))');
      return seen.length - at;
    };
    await go(url);
    return {
      run, go, size, errors, requests, wait,
      before: source => send('Page.addScriptToEvaluateOnNewDocument', { source }),       // runs in every page before its own code
      async key(key) {
        const code = key.length === 1 ? { text: key, windowsVirtualKeyCode: key.toUpperCase().charCodeAt(0) }
          : { windowsVirtualKeyCode: { Enter: 13, Escape: 27, Tab: 9, ArrowLeft: 37, ArrowRight: 39 }[key], ...(key === 'Enter' ? { text: '\r' } : {}) };
        await send('Input.dispatchKeyEvent', { type: 'keyDown', key, ...code });
        await send('Input.dispatchKeyEvent', { type: 'keyUp', key, ...code });
      },
      async mouse(x, y, type = 'mouseMoved') { await send('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: type === 'mouseMoved' ? 0 : 1 }); },
      async shot(file, { full = false, clip } = {}) {
        const box = full ? await run('({width: document.documentElement.clientWidth, height: document.documentElement.scrollHeight})') : null;
        const r = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: full, ...(clip || box ? { clip: { x: 0, y: 0, scale: 1, ...box, ...clip } } : {}) });
        writeFileSync(file, Buffer.from(r.data, 'base64'));
      },
      async pdf(file, { contents = false } = {}) { writeFileSync(file, Buffer.from((await send('Page.printToPDF', { printBackground: true, preferCSSPageSize: true, generateDocumentOutline: contents })).data, 'base64')); },
      close: () => { ws.close(); return fetch(`http://127.0.0.1:${port}/json/close/${tab.id}`).catch(() => {}); }
    };
  }
  return { page, async close() { chrome.kill(); await wait(400); for (let i = 0; i < 10; i++) { try { rmSync(home, { recursive: true, force: true }); break; } catch { await wait(300); } } } };
}
