/* Scenes: the concepts of a course as blocks. A dashed ring on the ground = not started. The block grows by one third with every right day.
   The ground: x goes to the right and down, y to the left and down, z up. What is further away is drawn first. */
const CELL = 46, TALL = 52, THICK = 11, PAD = 13;
const SKEW = 'matrix(.866 .5 -.866 .5 0 0)', LID = 'scale(1.2247 .7071)';      // lays a drawing down: an icon on a cube, a sign on a round lid
const flat = (x, y, z = 0) => [(x - y) * .866, (x + y) * .5 - z];
const r1 = v => Math.round(v * 10) / 10;
const spot = (x, y, z = 0, dx = 0, dy = 0) => { const [a, b] = flat(x, y, z); return `${r1(a + dx)} ${r1(b + dy)}`; };

/** Everything of one drawing, and how large it is. */
class Drawing {
  constructor() { this.parts = []; this.pills = []; this.box = [1e9, 1e9, -1e9, -1e9]; this.count = 0; }
  see(x, y, z = 0, more = 0) {
    const [a, b] = flat(x, y, z), m = this.box;
    this.box = [Math.min(m[0], a - more), Math.min(m[1], b - more), Math.max(m[2], a + more), Math.max(m[3], b + more)];
  }
  add(...svg) { this.parts.push(...svg); }

  /** A flat shape with round corners. */
  face(x, y, w, d, z, r) {
    const X = x + w, Y = y + d, arc = `A${r1(r * 1.2247)} ${r1(r * .7071)} 0 0 1 `;
    return `M${spot(x, y + r, z)}${arc}${spot(x + r, y, z)}L${spot(X - r, y, z)}${arc}${spot(X, y + r, z)}L${spot(X, Y - r, z)}${arc}${spot(X - r, Y, z)}L${spot(x + r, Y, z)}${arc}${spot(x, Y - r, z)}Z`;
  }
  /** A block with round corners: the top, two sides, and one line around it. */
  slab(x, y, w, d, h, { z = 0, r = 11, as = 'slab' } = {}) {
    const X = x + w, Y = y + d, up = z + h, a = r * 1.2247, b = r * .7071, arc = way => `A${r1(a)} ${r1(b)} 0 0 ${way} `;
    const left = q => spot(x + r, Y - r, q, -a), front = q => spot(X - r, Y - r, q, 0, b), right = q => spot(X - r, y + r, q, a);
    // the lower line of the left side goes from left to front, the one of the right side from front to right. back = the other way
    const one = (q, back) => back ? `${arc(1)}${spot(X - r, Y, q)}L${spot(x + r, Y, q)}${arc(1)}${left(q)}` : `${arc(0)}${spot(x + r, Y, q)}L${spot(X - r, Y, q)}${arc(0)}${front(q)}`;
    const two = (q, back) => back ? `${arc(1)}${spot(X, y + r, q)}L${spot(X, Y - r, q)}${arc(1)}${front(q)}` : `${arc(0)}${spot(X, Y - r, q)}L${spot(X, y + r, q)}${arc(0)}${right(q)}`;
    this.see(x, Y, z); this.see(X, y, z); this.see(X, Y, z); this.see(x, y, up);
    return `<g class="${as}"><path class="left" d="M${left(up)}${one(up)}L${front(z)}${one(z, 1)}Z"/><path class="right" d="M${front(up)}${two(up)}L${right(z)}${two(z, 1)}Z"/>`
      + `<path class="rim" d="M${left(up)}L${left(z)}${one(z)}${two(z)}L${right(up)}"/><path class="top" d="${this.face(x, y, w, d, up, r)}"/></g>`;
  }

  /** One concept. ghost: also shows how high it can grow. name: a number for a concept that is not started. */
  peg(id, x, y, z, { r = 15, ghost = false, name = '', up = false, press = true } = {}) {
    const k = App.d.kts[id], status = up && k.status === 'new' ? 'learning' : k.status, a = r1(r * 1.2247), b = r1(r * .7071), n = this.count++;
    const days = k.days, h = status === 'new' ? 0 : r1(TALL * (['mastered', 'refresh'].includes(status) ? 1 : days ? Math.min(days, 2) / 3 : .17));
    this.see(x, y, z + (ghost ? TALL : h), a);
    const wall = h ? `<path class="wall" d="M-${a} -${h}V0A${a} ${b} 0 0 0 ${a} 0V-${h}Z"/>` : '';
    const over = ghost && h < TALL ? `<path class="ghost" d="M-${a} -${h}V-${TALL}A${a} ${b} 0 0 1 ${a} -${TALL}V-${h}M-${a} -${TALL}A${a} ${b} 0 0 0 ${a} -${TALL}"/>` : '';
    const inside = status === 'new' ? name && `<text y="${r1(r * .36)}" style="font-size:${r}px">${name}</text>` : `<g transform="translate(0 -${h}) ${LID} scale(${r1(r) / 10}) translate(-12 -12)">${inDot(status, days)}</g>`;
    return `<g class="peg ${status}" ${press ? `data-kt="${id}"` : ''} transform="translate(${spot(x, y, z)})" style="--n:${Math.min(n, 40)};--h:${h}px"><title>${esc(k.name)}: ${esc(t('status_' + status))}</title>${over}${wall}<g class="cap"><ellipse class="lid" cy="-${h}" rx="${a}" ry="${b}"/>${inside}</g></g>`;
  }
  /** A block with an icon on it: something from the world of the student. */
  cube(name, x, y, z, s, h, tone) {
    return this.slab(x - s / 2, y - s / 2, s, s, h, { z, r: s * .17, as: `cube ${tone}` })
      + `<g class="cube" transform="translate(${spot(x, y, z + h)}) ${SKEW} scale(${r1(s * .64) / 24}) translate(-12 -12)"><use href="#i-${name}" width="24" height="24"/></g>`;
  }
  /** Where the student is. */
  flag(name, x, y, z, { on = true, size = 1 } = {}) {
    const [a, b] = flat(x, y, z), w = 33 * size, h = 27 * size, up = 74 * size;
    this.see(x, y, z + up, 3); this.box[2] = Math.max(this.box[2], a + w + 3);
    return `<g class="flagpole ${on ? '' : 'quiet'}" transform="translate(${r1(a)} ${r1(b)})"><ellipse class="foot" rx="${r1(4.6 * size)}" ry="${r1(2.7 * size)}"/><path class="pole" d="M0 0V-${up}"/>`
      + `<path class="cloth" d="M0 -${up}H${w}L${r1(w - 6 * size)} -${r1(up - h / 2)}L${w} -${r1(up - h)}H0Z"/><use href="#i-${name}" x="${r1(4.5 * size)}" y="-${r1(up - 4.5 * size)}" width="${r1(18 * size)}" height="${r1(18 * size)}"/></g>`;
  }

  /** The lines on the ground. They get pale to the outside. */
  ground() {
    const [x0, y0, x1, y1] = this.box, a = (x0 + x1) / 2, b = (y0 + y1) / 2 + 8, far = Math.max((x1 - x0) * .8, (y1 - y0) * 1.3), step = CELL * Math.max(1, Math.round((x1 - x0) / 620)), id = `fade${Drawing.n = (Drawing.n ?? 0) + 1}`;
    const gx = a / 1.732 + b, gy = b - a / 1.732, n = Math.ceil(far * 1.25 / step), at = v => Math.round(v / step) * step;     // the middle, on the ground
    let d = '';
    for (let i = -n; i <= n; i++) d += `M${spot(at(gx) + i * step, at(gy) - n * step)}L${spot(at(gx) + i * step, at(gy) + n * step)}M${spot(at(gx) - n * step, at(gy) + i * step)}L${spot(at(gx) + n * step, at(gy) + i * step)}`;
    return `<radialGradient id="${id}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="1" gradientTransform="translate(${r1(a)} ${r1(b)}) scale(${r1(far)} ${r1(far * .62)})"><stop class="near" offset=".45"/><stop class="far" offset="1"/></radialGradient><path class="lattice" stroke="url(#${id})" d="${d}"/>`;
  }
  /** pad: free room around it. big: 1 unit is never more than so many pixels. */
  done(label, { pad = 8, big = 2.3, ground = true } = {}) {
    const lines = ground ? this.ground() : '';
    const [x0, y0, x1, y1] = [this.box[0] - pad, this.box[1] - pad, this.box[2] + pad, this.box[3] + pad].map(r1), w = r1(x1 - x0), h = r1(y1 - y0);
    const pills = this.pills.map(p => { const [a, b] = p.at; return html`<span class="pill ${p.as}" style="left:${r1((a - x0) / w * 100)}%;top:${r1((b - y0) / h * 100)}%"><i>${p.n}</i>${p.name && html`<b>${p.name}</b>`}</span>`; });
    return html`<div class="scene" style="--w:${w};--h:${h};--big:${big}px"><svg viewBox="${x0} ${y0} ${w} ${h}" role="img" aria-label="${label}">${raw(lines + this.parts.join(''))}</svg>${pills}</div>`;
  }
}
const amount = kts => t('mastered_of', { n: count(kts), of: kts.length });

const Scene = {
  /** Some concepts on one platform. up: these stand, also when they are new. icon, flag: what stands at the end. */
  group(kts, { up = [], numbers = false, ghost = false, icon: name, flag, small = false } = {}) {
    const g = new Drawing(), n = kts.length + (name || flag ? 1 : 0), rows = n < 4 ? 1 : n < 9 ? 2 : 3, cols = Math.ceil(n / rows), W = rows * CELL + 2 * PAD, D = cols * CELL + 2 * PAD;
    const place = i => [PAD + (Math.floor(i / cols) + .5) * CELL, D - PAD - (i % cols + .5) * CELL];                        // the first one stands left, the next ones go up to the right
    g.add(g.slab(0, 0, W, D, THICK, { r: 14 }));
    const all = kts.map((k, i) => { const [x, y] = place(i); return [x + y, () => g.peg(k, x, y, THICK, { ghost, name: numbers ? i + 1 : '', up: up.includes(k), press: !small })]; });
    const [x, y] = place(name || flag ? rows * cols - 1 : 0);
    if (name) all.push([x + y, () => g.cube(name, x, y, THICK, 32, 24, 't-amber')]);
    if (flag) all.push([x + y, () => g.flag(App.d.theme.icon, x, y, THICK, { on: flag === 'on' })]);
    g.add(...all.sort((a, b) => a[0] - b[0]).map(p => p[1]()));
    return g.done(amount(kts), small ? { ground: false, big: 1.15, pad: 2 } : {});
  },

  /** One thing alone, like the paper of an exam. */
  thing(name, tone = 't-violet') {
    const g = new Drawing();
    g.add(g.slab(0, 0, 92, 92, THICK, { r: 14 }), g.cube(name, 46, 46, THICK, 56, 34, tone));
    return g.done('', { ground: false, big: 1.15, pad: 2 });
  },

  /** One concept, and how high it can grow. */
  one(id) {
    const g = new Drawing();
    g.add(g.slab(0, 0, 58, 58, THICK, { r: 14 }), g.peg(id, 29, 29, THICK, { r: 17, ghost: true, press: false }));
    return g.done(t('status_' + App.d.kts[id].status), { ground: false, big: 1.25, pad: 2 });
  },

  /** The size of a module: every class is a strip. Many classes stand in 2 or 3 columns, so the platform is never very long. */
  module(m) {
    const long = m.classes.map(c => Math.max(1, c.kts.length)), forms = [1, 2, 3].filter(k => k === 1 || m.classes.length > k).map(k => {
      const rows = Math.ceil(long.length / k), cols = Array.from({ length: k }, (_, j) => Math.max(...long.slice(j * rows, (j + 1) * rows), 0)).filter(Boolean);
      return { rows, cols, w: rows * CELL + 2 * PAD, d: cols.reduce((a, b) => a + b) * CELL + 2 * PAD };
    });
    return forms.reduce((a, b) => Math.max(b.w, b.d) < Math.max(a.w, a.d) - 1 ? b : a);
  },

  /** All modules, and the way from one to the next. only: the ids of some modules. */
  course(d, only) {
    const g = new Drawing(), mods = d.modules.map((m, i) => ({ m, i, ...this.module(m) })).filter(x => !only || only.includes(x.m.id)), n = mods.length;
    const side = Math.max(...mods.map(x => Math.max(x.w, x.d))), step = side + CELL * .8, wide = Math.max(...mods.map(x => (x.w + x.d) * .866)), high = Math.max(...mods.map(x => (x.w + x.d) * .5)) + TALL;
    const form = document.querySelector('.site').clientWidth < 700 ? 1.15 : 1.75;                                              // a phone is narrow: less modules beside each other
    const shape = c => Math.abs(Math.log(((c - 1) * .866 * step + wide) / ((Math.ceil(n / c) - 1 + (c > 1 ? .5 : 0)) * step + high) / form));
    const cols = mods.map((_, i) => i + 1).reduce((a, b) => shape(b) < shape(a) - .01 ? b : a), names = n <= cols && n < 5;
    mods.forEach((x, i) => {                                                // to the right, then back to the left; every second one stands higher
      const row = Math.floor(i / cols), c = row % 2 ? cols - 1 - i % cols : i % cols, v = 2 * row - c % 2;
      Object.assign(x, { c, v, x: (c + v) / 2 * step, y: (v - c) / 2 * step });
    });
    const read = x => x.m.classes.every(c => d.done.includes(c.id)), now = d.now, wires = [];
    mods.slice(1).forEach((b, i) => {
      const a = mods[i], on = read(a), turn = a.c === b.c, way = a.c === cols - 1 ? 1 : -1;
      const via = turn ? (way > 0 ? [b.x, a.y] : [a.x, b.y]) : null, dx = turn ? (way > 0 ? 0 : 1) : Math.sign(b.x - a.x), dy = turn ? (way > 0 ? 1 : 0) : Math.sign(b.y - a.y);
      const end = [b.x - dx * (b.w / 2 + 9), b.y - dy * (b.d / 2 + 9)], bend = via && [[via[0] - (via[0] - a.x && Math.sign(via[0] - a.x) * 22), via[1] - (via[1] - a.y && Math.sign(via[1] - a.y) * 22)], [via[0] + dx * 22, via[1] + dy * 22]];
      if (via) g.see(...via);
      wires.push(`<path class="wire ${on ? 'on' : ''}" d="M${spot(a.x, a.y)}${via ? `L${spot(...bend[0])}Q${spot(...via)} ${spot(...bend[1])}` : ''}L${spot(...end)}"/>`
        + `<path class="tip-end ${on ? 'on' : ''}" d="M${spot(end[0] + dx * 8, end[1] + dy * 8)}L${spot(end[0] - dx * 3 + dy * 6, end[1] - dy * 3 + dx * 6)}L${spot(end[0] - dx * 3 - dy * 6, end[1] - dy * 3 - dx * 6)}Z"/>`);
    });
    g.add(...wires, ...mods.slice().sort((a, b) => a.v - b.v || a.c - b.c).map(x => this.platform(g, x, now)));
    for (const x of mods) {                                                 // the name stands where nothing else is: above a high one, below a low one
      const above = names && x.c % 2 === 1, [a, b] = above ? flat(x.x - x.w / 2, x.y - x.d / 2, THICK + TALL * .8) : flat(x.x + x.w / 2, x.y + x.d / 2, 0), y = b + (above ? -20 : names ? 24 : 7);
      g.pills.push({ n: x.i + 1, name: names && x.m.title, at: [a, y], as: `${hue(x.i)} ${names ? '' : 'short'}` });
      if (names) { g.box[1] = Math.min(g.box[1], y - 18); g.box[3] = Math.max(g.box[3], y + 18); }
    }
    return g.done(amount(mods.flatMap(x => x.m.classes.flatMap(c => c.kts))), { big: 1.35, pad: 6 });
  },
  platform(g, { m, i, x, y, w, d, rows, cols }, now) {
    const X = x - w / 2, Y = y - d / 2, open = !m.ready, pegs = [];
    let out = `<g class="${hue(i)}">${g.slab(X, Y, w, d, THICK, { r: 14, as: `slab ${open ? 'open' : ''}` })}`;
    m.classes.forEach((c, j) => {
      const col = Math.floor(j / rows), before = cols.slice(0, col).reduce((a, b) => a + b, 0), left = X + PAD + j % rows * CELL, low = Y + d - PAD - before * CELL, here = c.id === now;
      out += `<path class="strip ${here ? 'on' : ''}" d="${g.face(left + 3, low - cols[col] * CELL + 3, CELL - 6, cols[col] * CELL - 6, open ? 0 : THICK, 12)}"/>`;
      c.kts.forEach((k, n) => { const a = left + CELL / 2, b = low - (n + .5) * CELL; pegs.push([a + b, () => g.peg(k, a, b, open ? 0 : THICK)]); });
      if (here) pegs.push([1e9, () => g.flag(App.d.theme.icon, left + CELL / 2, low + PAD * .45, THICK, { size: 1.05 })]);
    });
    return `${out}${pegs.sort((a, b) => a[0] - b[0]).map(p => p[1]()).join('')}</g>`;
  },

  /** The world of the student: their icons as blocks. The first icon is the theme and stands in the middle. */
  town(icons) {
    const g = new Drawing(), S = 62, tones = ['t-amber', 't-green', 't-blue', 't-violet', 't-orange', 't-red', 't-green', 't-blue'], high = [58, 24, 36, 18, 28, 40, 16, 22];
    const places = [[1, 1], [2, 1], [1, 2], [0, 1], [1, 0], [2, 2], [0, 2], [2, 0]];
    g.add(g.slab(0, 0, 3 * S + 24, 3 * S + 24, THICK, { r: 20 }));
    g.add(...icons.slice(0, 8).map((name, i) => [places[i], name, i]).sort((a, b) => a[0][0] + a[0][1] - b[0][0] - b[0][1])
      .map(([[a, b], name, i]) => g.cube(name, 12 + (a + .5) * S, 12 + (b + .5) * S, THICK, i ? 44 : 50, high[i], tones[i])));
    return g.done('', { big: 1.75 });
  }
};
