// SPDX-License-Identifier: AGPL-3.0-only. Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
// scenes.js: the built-in looks. Each scene = {layer, order, build(box, s, P), draw(box, s, t, st, P)}.
// order says how a back-layer scene meets the speaker video:
//   mask  : drawn over the video but cut out around the person, so it reads as standing behind them
//   under : an opaque ground with the video on top of it, shrunk into a rounded card
//   top   : drawn over the video (full-screen type)
(function () {
  const {el, line, fit, times, rise, icon, draw, spring, slow, span, lerp, ease, clamp, bn, norm, graphemes} = RE;
  const out = (s, t, d = .2) => ease.in(span(t, s.e - d, s.e));
  const px = n => n * RE.U;
  // ground -> [background, text, accent] as plain colours
  const ground = s => { const T = RE.P.theme, d = [T.ink, T.paper, T.mainOnInk]; return {ink: d, glow: d, main: [T.main, T.onMain, T.altOnMain]}[s.ground] || [T.paper, T.ink, T.mainOnPaper]; };
  // glow: a dark room with light in the main colour. grid: squared paper. The rest are plain
  const paint = s => { const [bg, tx] = ground(s), m = (k, d = bg) => `color-mix(in srgb, var(--main) ${k}%, ${d})`, g = `color-mix(in srgb, ${tx} 7%, transparent)`, q = 90 * RE.U; return s.ground === 'glow' ? `radial-gradient(95% 55% at 88% -4%, ${m(62)} 0%, transparent 70%), radial-gradient(85% 50% at -5% 102%, ${m(38)} 0%, transparent 70%), ${bg}`
    : s.ground === 'grid' ? `repeating-linear-gradient(0deg, ${g} 0 ${2 * RE.U}px, transparent ${2 * RE.U}px ${q}px), repeating-linear-gradient(90deg, ${g} 0 ${2 * RE.U}px, transparent ${2 * RE.U}px ${q}px), ${bg}` : bg; };
  // "*word*" is the word that carries the line: it takes the main colour
  const emph = (ln, col) => ln._w.forEach(w => { if (w._em) w.style.color = col; });
  // the starred words of a line on one block in the text colour of the ground, their letters in the colour of the ground
  const chips = (ln, [bg, tx]) => ln._w.forEach((w, i, a) => { if (!w._em) return; const l = !(a[i - 1] || {})._em, r = !(a[i + 1] || {})._em; Object.assign(w.style, {color: bg, background: tx, padding: `.07em ${r ? '.16em' : 0} 0 ${l ? '.16em' : 0}`, marginRight: r && i < a.length - 1 ? '.18em' : 0, borderRadius: `${l ? '.16em' : 0} ${r ? '.16em' : 0} ${r ? '.16em' : 0} ${l ? '.16em' : 0}`}); if (r) w.textContent = w._t; });
  const under = (b, s) => { if (!s.prevGround) return; const P = RE.P, u = el('div', {position: 'absolute', inset: 0, background: paint({ground: s.prevGround})}, b); u.className = 'bb'; u.dataset.m = 0; if (!s.prevCard) return;
    const {x, y, w, h, r} = RE.geo(s.prevCard).card, R = `a${r} ${r} 0 0 1 `; u.style.clipPath = `path(evenodd, "M0 0H${P.w}V${P.h}H0Z M${x + r} ${y}H${x + w - r}${R}${r} ${r}V${y + h - r}${R}${-r} ${r}H${x + r}${R}${-r} ${-r}V${y + r}${R}${r} ${-r}Z")`;      // a window where the speaker was
    el('div', {position: 'absolute', left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', borderRadius: r + 'px', boxShadow: `0 ${px(26)}px ${px(70)}px rgba(0,0,0,.28)`}, u); };
  // the speaker stays in the card until the new ground has covered them, so there is never an empty frame
  const stay = (s, t, st) => { if (!s.prevCard || t > s.s + .5) return; const g = RE.geo(s.prevCard).card; Object.assign(st.video, {x: g.x, y: g.y, w: g.w, h: g.h, r: g.r, tight: 1, z: 1}); st.card = 1; };
  const SZ = {s: 88, m: 140, l: 210, xl: 330};
  const lines = (parent, defs, width, o) => defs.map(d => { if (typeof d === 'string') d = {t: d};
    const ln = line(parent, d.t, {color: d.c === 'main' ? o.main : d.c === 'dim' ? o.dim : o.text, fontWeight: d.weight || (d.size === 's' ? 600 : 800), textAlign: o.align || 'left', lineHeight: 1.18, marginTop: px(o.gap ?? 0) + 'px'});
    emph(ln, o.main); if (o.chip) chips(ln, o.chip); fit(ln, width * (o.chip && ln._w.some(w => w._em) ? .95 : 1), px(SZ[d.size] || o.max || 330), d.condense !== false); ln._d = d; return ln; });

  // ---- behind: giant word standing behind the speaker ---------------------------------------------------------------
  RE.scene('behind', {layer: 'back', order: 'mask',
    build(b, s, P) {
      const fill = s.fill || 'white', w = P.w * .9, floor = P.h * .06;
      b._in = el('div', {position: 'absolute', left: P.w * .05 + 'px', width: w + 'px', textAlign: 'center'}, b); b._in.className = 'bb'; b._in.dataset.m = 60;
      const col = fill === 'main' ? 'var(--main)' : fill === 'ink' ? 'var(--ink)' : '#fff';
      const height = () => b._in.getBoundingClientRect().height, z = () => parseFloat(b._l.at(-1).style.fontSize);
      // the head's outline from above: how far down it starts, x pixels from its middle
      const hh = (s.head.bottom - s.head.top) * P.h, crown = x => { const q = Math.abs(x - s.head.x * P.w) / (hh * .4); return (s.head.high ?? s.head.top) * P.h + (q < 1 ? hh * .5 * (1 - Math.sqrt(1 - q * q)) : 1e6); };
      const lay = rows => {
        b._in.textContent = ''; b._l = rows.map(r => { const ln = line(b._in, r, {color: col, fontWeight: 800, lineHeight: 1.2, textAlign: 'center', textShadow: fill === 'white' ? `0 ${px(8)}px ${px(44)}px rgba(0,0,0,.4)` : 'none'}); emph(ln, 'var(--main)'); fit(ln, w, px(s.size || 560)); return ln; });
        // equal weight when there are two rows: a short word should not dwarf its partner
        if (rows.length > 1) { const m = Math.min(...b._l.map(l => l._size)) * 1.35; b._l.forEach(l => { if (l._size > m) l.style.fontSize = m + 'px'; }); }
        if (s.y != null) return {rows, y: s.y * P.h - height() / 2, bad: 0, size: 1};
        // the head may hide about a third of the letters' height: more and nobody can read the word, less and it does not look behind
        const place = () => s.head.top * P.h + z() * .46 - height(); for (let k = 0; place() < floor && k < 40; k++) b._l.forEach(l => { l._size = parseFloat(l.style.fontSize) * .96; l.style.fontSize = l._size + 'px'; });
        // র ড় ঢ় য় lose their dot behind the hair and turn into another letter. Lift the words until the dot is free; if the top of the screen is in the way, make them a little smaller
        const low = () => RE.dotsOf(b).map(d => d.y + z() * .1 - crown(d.x)).reduce((a, q) => Math.max(a, q), 0), z0 = z(); let y, over;
        for (;;) { y = place(); b._in.style.top = y + 'px'; over = low(); const up = Math.min(y, P.h * .046 - z() * .16 * rows.length); if (over > 0) y = Math.max(y - over, up); b._in.style.top = y + 'px'; if (low() <= 1 || z() < z0 * .78) break; b._l.forEach(l => { l._size = parseFloat(l.style.fontSize) * .97; l.style.fontSize = l._size + 'px'; }); }
        const flat = RE.foot(b._l.at(-1)) - s.head.top * P.h < z() * .08;
        b._in.style.top = y + 'px'; return {rows, y, bad: low() > 1 ? 2 : flat ? 1 : 0, size: Math.min(...b._l.map(l => parseFloat(l.style.fontSize)))};
      };
      const words = s.text.split(/\s+/), sets = [s.text.split('|')]; if (sets[0].length === 1 && s.y == null) for (let k = 1; k < words.length; k++) sets.push([words.slice(0, k).join(' '), words.slice(k).join(' ')]);
      let best = lay(sets[0]); // two lines, when that keeps the words behind the head and they stay about as big
      if (best.bad) { const one = best; for (const q of sets.slice(1)) { const r = lay(q); if (r.bad < best.bad && r.size > one.size * .75 || r.bad === best.bad && best !== one && r.size > best.size) best = r; } best = lay(best.rows); }
      if (s.echo) { const base = b._l[0]; [1, 2].forEach(k => { const c = base.cloneNode(true); c._w = [...c.children]; Object.assign(c.style, {position: 'absolute', left: 0, right: 0, top: 0, color: 'transparent', webkitTextStroke: `${px(3)}px ${col}`}); c._echo = k; b._in.insertBefore(c, base); (b._e = b._e || []).push(c); }); }
      b._h = height(); b._in.style.top = best.y + 'px'; b._t = times(b._l.flatMap(l => l._w.map(x => x._t)), s, .1);
    },
    draw(b, s, t, st, P) {
      const o = out(s, t, .22), k = spring(t, s.s, 1.5, .8); let i = 0; b._in.dataset.m = t < b._t.at(-1) + .45 ? 250 : 60;      // a word on its way up is still outside its own box
      b._in.style.transform = `translateY(${(-o * px(60)).toFixed(1)}px) scale(${(1 + .035 * span(slow(t), s.s, s.e)).toFixed(4)})`; b._in.style.opacity = (1 - o).toFixed(3);
      for (const l of b._l) for (const w of l._w) rise(w, t, b._t[i++], {y: px(230), from: .82, f: 2, z: .74});
      (b._e || []).forEach(c => { const q = ease.out(span(t, s.s + .22, s.s + .75)); c.style.transform = `translateY(${(q * c._echo * b._l[0]._size * .62 * (s.echo === 'up' ? -1 : 1)).toFixed(1)}px)`; c.style.opacity = (q * (.75 - .3 * (c._echo - 1))).toFixed(3); });
    }});

  // ---- full: full-screen type -----------------------------------------------------------------------------------------
  RE.scene('full', {layer: 'back', order: 'top', hideCap: true,
    build(b, s, P) {
      const [bg, tx, mn] = ground(s); under(b, s); b._g = el('div', {position: 'absolute', inset: 0, background: paint(s)}, b); b._g.className = 'bb'; b._g.dataset.m = 0;
      const w = P.w * (P.w > P.h ? .7 : .84); b._in = el('div', {position: 'absolute', left: (P.w - w) / 2 + 'px', width: w + 'px'}, b._g);
      if (s.icon) { b._ic = icon(b._in, s.icon, px(230), 1.6, {color: mn, marginBottom: px(36) + 'px', marginLeft: s.align === 'center' ? 'auto' : 0, marginRight: 'auto'}); }
      b._l = lines(b._in, s.lines, w, {text: tx, main: mn, chip: s.ground === 'main' && [bg, tx], dim: `color-mix(in srgb, ${tx} 58%, ${bg})`, align: s.align});
      const h = b._in.getBoundingClientRect().height; b._in.style.top = Math.max(P.h * .1, P.h * (s.y ?? .45) - h / 2) + 'px';
      b._t = b._l.map((l, i) => l._d.at != null ? l._w.map((_, k) => l._d.at + k * .07) : null);
      const all = times(b._l.flatMap(l => l._w.map(x => x._t)), s, .08, .1); let i = 0; b._t = b._t.map((x, k) => { const n = b._l[k]._w.length, r = x || all.slice(i, i + n); i += n; if (!x) for (let j = 1; j < n; j++) if (r[j] - r[j - 1] > .8) r[j] = r[j - 1] + .4; return r; });      // half a line never stands waiting for its last word
    },
    draw(b, s, t, st, P) {
      stay(s, t, st); const en = s.enter || 'wipe', a = s.joinPrev || en === 'cut' ? 1 : ease.io(span(t, s.s, s.s + .42)), o = s.joinNext || s.exit === 'cut' ? 0 : ease.io(span(t, s.e - .34, s.e));
      const R = Math.hypot(P.w, P.h) * 1.02;
      b._g.style.clipPath = o > 0 ? `inset(0 0 ${(o * 100).toFixed(2)}% 0)` : a < 1 ? (en === 'slide' ? `inset(${((1 - a) * 100).toFixed(2)}% 0 0 0)` : `circle(${(a * R).toFixed(1)}px at ${(P.face[0] * 100).toFixed(1)}% ${(P.face[1] * 100).toFixed(1)}%)`) : 'none';
      if (b._ic) draw(b._ic, span(t, s.s + .1, s.s + .9));
      b._l.forEach((l, i) => l._w.forEach((w, k) => rise(w, t, b._t[i][k], {y: px(70), f: 2.4, z: .72})));
      b._in.style.transform = `translateY(${(-o * px(160)).toFixed(1)}px) scale(${(1 + .02 * span(slow(t), s.s, s.e)).toFixed(4)})`;
    }});

  // ---- card: the speaker shrinks into a rounded card, a graphic takes the freed space -----------------------------------
  RE.scene('card', {layer: 'back', order: 'under', capY: (W, H, s) => W > H ? .84 : RE.tall(s) ? .795 : .785,
    build(b, s, P) {
      const c = ground(s), geo = RE.geo(s); under(b, s); b._g = el('div', {position: 'absolute', inset: 0, background: paint(s), color: c[1]}, b); b._g.className = 'bb'; b._g.dataset.m = 0;
      b._sh = el('div', {position: 'absolute', boxShadow: `0 ${px(26)}px ${px(70)}px rgba(0,0,0,.28)`}, b._g);
      const a = geo.area; b._a = el('div', {position: 'absolute', left: a.x + 'px', top: a.y + 'px', width: a.w + 'px', height: a.h + 'px', display: 'flex', flexDirection: 'column', justifyContent: 'center'}, b._g);
      if (s.ground === 'main') { b._a.style.setProperty('--main', P.theme.paper); b._a.style.setProperty('--onMain', P.theme.mainOnPaper); }      // tiles must stand out from their own colour
      let h = a.h; if (s.title) { b._t = line(b._a, s.title, {color: c[1], marginBottom: px(22) + 'px'}); emph(b._t, c[2]); fit(b._t, a.w, px(104)); h -= b._t.getBoundingClientRect().height + px(22); b._tt = times(b._t._w.map(x => x._t), s, .07, .2); }
      const g = RE.graphics[s.graphic || 'icon']; if (!g) throw new Error('unknown graphic ' + s.graphic);
      b._gr = g; b._gb = el('div', {position: 'relative', width: '100%'}, b._a); g.build(b._gb, s, {w: a.w, h, bg: c[0], text: c[1], main: c[2], x: a.x, y: a.y}, P);
    },
    draw(b, s, t, st, P) {
      const g = RE.geo(s).card, a = s.joinPrev ? 1 : spring(t, s.s, 1.7, .86), o = s.joinNext ? 0 : ease.io(span(t, s.e - .36, s.e)), p = clamp(a) * (1 - o), q = a > 1 && !o ? a : p;
      const v = st.video;
      if (s.prevGround) { const u = ease.io(span(t, s.s, s.s + .4)), r = spring(t, s.s + .06, 1.7, .8); b._g.style.clipPath = u < 1 ? `inset(${((1 - u) * 100).toFixed(2)}% 0 0 0)` : 'none'; v.x = lerp(0, g.x, 1 - o); v.w = lerp(P.w, g.w, 1 - o); v.h = lerp(P.h, g.h, 1 - o); v.y = o ? lerp(0, g.y, 1 - o) : lerp(P.h * 1.03, g.y, r); if (r < .9 && t < s.s + .5) st.hideCap = true; }
      else { v.x = lerp(0, g.x, q); v.y = lerp(0, g.y, q); v.w = lerp(P.w, g.w, q); v.h = lerp(P.h, g.h, q); } const pp = s.prevGround ? 1 - o : p; v.r = g.r * clamp(pp * 1.6); v.tight = pp; v.z = lerp(v.z, 1, pp); st.capScale = lerp(1, P.w > P.h ? .6 : .84, pp); if (P.w > P.h) st.capX = pp * (g.x + g.w / 2 - P.w / 2);
      Object.assign(b._sh.style, {left: v.x + 'px', top: v.y + 'px', width: v.w + 'px', height: v.h + 'px', borderRadius: v.r + 'px', opacity: pp.toFixed(3)});
      const fade = 1 - ease.in(span(t, s.e - .3, s.e - .06)); b._a.style.opacity = fade.toFixed(3); b._a.style.transform = `translateY(${((1 - fade) * -px(50)).toFixed(1)}px)`;
      if (b._t) b._t._w.forEach((w, i) => rise(w, t, b._tt[i], {y: px(40)}));
      b._gr.draw(b._gb, s, t, st, P);
    }});

  // ---- b-roll: a picture or clip fills the frame. render.py draws the pixels, this adds the words --------------------------
  RE.scene('broll', {layer: 'back', order: 'top',
    build(b, s, P) { if (!s.text) return; b._sc = el('div', {position: 'absolute', left: 0, right: 0, bottom: 0, height: '60%', background: 'linear-gradient(to top, color-mix(in srgb, var(--ink) 88%, transparent), transparent)'}, b); b._sc.className = 'bb'; b._sc.dataset.m = 0;
      b._in = el('div', {position: 'absolute', left: P.w * .08 + 'px', width: P.w * .8 + 'px', bottom: P.h * .3 + 'px'}, b); b._l = lines(b._in, s.text.split('|'), P.w * .8, {text: '#fff', main: 'var(--mainOnInk)', max: 200}); b._t = times(b._l.flatMap(l => l._w.map(x => x._t)), s); },
    draw(b, s, t, st, P) { const k = span(t, s.s, s.e), z = s.move === 'out' ? 1.12 - .1 * k : 1.02 + .1 * k;
      st.media = {src: s.src, t: t - s.s + (s.from || 0), x: 0, y: 0, w: P.w, h: P.h, r: 0, z, op: 1, dx: s.move === 'left' ? -.03 * k : s.move === 'right' ? .03 * k : 0}; st.mediaFirst = true;
      if (s.text) { st.hideCap = s.captions !== true; let i = 0; b._l.forEach(l => l._w.forEach(w => rise(w, t, b._t[i++], {y: px(60)}))); } }});

  // ---- stack: the key phrase set big over the speaker, in place of captions --------------------------------------------------
  RE.scene('stack', {layer: 'front', hideCap: true,
    build(b, s, P) {
      b._sc = el('div', {position: 'absolute', left: 0, right: 0, bottom: 0, height: '62%', background: 'linear-gradient(to top, color-mix(in srgb, var(--ink) 92%, transparent) 12%, color-mix(in srgb, var(--ink) 62%, transparent) 52%, transparent)'}, b); b._sc.className = 'bb'; b._sc.dataset.m = 0;
      const w = P.w * .84; b._in = el('div', {position: 'absolute', left: P.w * .08 + 'px', width: w + 'px'}, b); b._l = lines(b._in, s.lines || s.text.split('|'), w, {text: '#fff', main: 'var(--mainOnInk)', dim: 'rgba(255,255,255,.7)', max: 230, align: s.align}); if (s.scrim != null) b._l.forEach(l => l.style.textShadow = `0 ${px(5)}px ${px(30)}px rgba(0,0,0,.55), 0 0 ${px(8)}px rgba(0,0,0,.35)`);
      // keep it between the chin and the app's own buttons, never on the face
      const lo = Math.min(.66, s.head.bottom + .015) * P.h, hi = P.h * (P.w > P.h ? .93 : .815); let h = b._in.getBoundingClientRect().height; if (h > hi - lo) { const k = (hi - lo) / h; b._l.forEach(l => l.style.fontSize = l._size * k + 'px'); h = b._in.getBoundingClientRect().height; }
      b._in.style.top = (s.y != null ? P.h * s.y - h / 2 : lo + (hi - lo - h) * .6) + 'px'; b._t = times(b._l.flatMap(l => l._w.map(x => x._t)), s, .1);
    },
    draw(b, s, t) { const o = out(s, t); b._sc.style.opacity = (ease.out(span(t, s.s, s.s + .3)) * (1 - o) * (s.scrim ?? 1)).toFixed(3); b._in.style.opacity = (1 - o).toFixed(3); b._in.style.transform = `translateY(${(o * px(40)).toFixed(1)}px)`;
      let i = 0; for (const l of b._l) for (const w of l._w) rise(w, t, b._t[i++], {y: px(80), from: .8, f: 2.8, z: .6}); }});

  // ---- pop: an icon sticker beside the head ------------------------------------------------------------------------------------
  RE.scene('pop', {layer: 'front',
    build(b, s, P) {
      const sz = px(s.size || 200), left = (s.side || (P.face[0] > .5 ? 'left' : 'right')) === 'left', dark = s.fill === 'ink';
      b._in = el('div', {position: 'absolute', top: P.h * (s.y ?? .16) + 'px', [left ? 'left' : 'right']: P.w * (s.x ?? .075) + 'px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: px(16) + 'px', transformOrigin: left ? '70% 100%' : '30% 100%'}, b); b._in.className = 'bb'; b._in.dataset.m = 60; b._s = left ? -1 : 1;
      const tile = el('div', {width: sz + 'px', height: sz + 'px', borderRadius: sz * .28 + 'px', background: dark ? 'var(--ink)' : 'var(--main)', color: dark ? 'var(--mainOnInk)' : 'var(--onMain)', display: 'grid', placeItems: 'center', boxShadow: `0 ${px(18)}px ${px(44)}px rgba(0,0,0,.35)`}, b._in);
      b._ic = icon(tile, s.icon, sz * .56, 2);
      if (s.label) { const c = el('div', {background: 'var(--paper)', color: 'var(--ink)', borderRadius: px(26) + 'px', padding: `${px(4)}px ${px(26)}px`, fontWeight: 700, fontSize: px(52) + 'px', lineHeight: 1.4, whiteSpace: 'nowrap', boxShadow: `0 ${px(10)}px ${px(26)}px rgba(0,0,0,.25)`}, b._in, s.label); c.className = 'tx'; }
    },
    draw(b, s, t) { const k = spring(t, s.s, 2.6, .5), o = out(s, t, .16), bob = Math.sin((slow(t) - s.s) * 2.4) * 1.6;
      b._in.style.transform = `translateY(${((1 - clamp(k)) * px(70) + bob * px(3)).toFixed(1)}px) scale(${(Math.max(0, k) * (1 - o)).toFixed(4)}) rotate(${(b._s * (7 - 3 * clamp(k)) + bob * .5).toFixed(2)}deg)`; b._in.style.opacity = clamp(k * 3).toFixed(3); draw(b._ic, span(t, s.s + .08, s.s + .62)); }});

  // ---- tag: who is speaking -------------------------------------------------------------------------------------------------------
  RE.scene('tag', {layer: 'front', capY: (W, H) => W > H ? .9 : .775,
    build(b, s, P) { b._in = el('div', {position: 'absolute', left: P.w * .08 + 'px', top: P.h * (s.y ?? Math.min(.66, s.head.bottom + .012)) + 'px'}, b); b._in.className = 'bb'; b._in.dataset.m = 50;
      b._n = line(b._in, s.name, {fontSize: px(92 * (s.scale || 1)) + 'px', color: '#fff', lineHeight: 1.25, textShadow: `0 ${px(4)}px ${px(24)}px rgba(0,0,0,.55)`});
      if (s.role) { b._r = el('div', {display: 'inline-block', background: 'var(--main)', color: 'var(--onMain)', fontWeight: 700, fontSize: px(46 * (s.scale || 1)) + 'px', lineHeight: 1.45, padding: `${px(3)}px ${px(24)}px`, borderRadius: px(18) + 'px'}, b._in, s.role); b._r.className = 'tx'; } },
    draw(b, s, t) { const o = out(s, t); b._n._w.forEach((w, i) => rise(w, t, s.s + i * .07, {y: px(50)})); if (b._r) { const k = ease.expo(span(t, s.s + .18, s.s + .6)); b._r.style.clipPath = `inset(0 ${((1 - k) * 100).toFixed(1)}% 0 0 round ${px(18)}px)`; } b._in.style.opacity = (1 - o).toFixed(3); b._in.style.transform = `translateX(${(-o * px(60)).toFixed(1)}px)`; }});

  // ---- title: a short line above the picture, icon optional ------------------------------------------------------------------------
  RE.scene('title', {layer: 'front',
    build(b, s, P) { const col = s.fill === 'ink' ? 'var(--ink)' : '#fff', w = P.w * (s.width || .8); b._in = el('div', {position: 'absolute', left: (P.w - w) / 2 + 'px', width: w + 'px', textAlign: 'center'}, b); b._in.className = 'bb'; b._in.dataset.m = 60;
      if (s.icon) { b._t = el('div', {width: px(130) + 'px', height: px(130) + 'px', margin: `0 auto ${px(18)}px`, borderRadius: px(38) + 'px', background: 'var(--main)', color: 'var(--onMain)', display: 'grid', placeItems: 'center'}, b._in); b._ic = icon(b._t, s.icon, px(74), 2.2); }
      b._l = lines(b._in, s.text.split('|'), w, {text: col, main: s.fill === 'ink' ? 'var(--mainOnPaper)' : 'var(--main)', align: 'center', max: s.size || 150}); b._l.forEach(l => { if (s.fill === 'ink') l._w.forEach(w => { if (w._em) Object.assign(w.style, {color: 'var(--onMain)', background: 'var(--main)', borderRadius: '.2em', padding: '0 .14em', margin: '0 -.04em'}); }); else l.style.textShadow = `0 ${px(5)}px ${px(30)}px rgba(0,0,0,.6), 0 0 ${px(8)}px rgba(0,0,0,.4)`; });
      b._in.style.top = P.h * (s.y ?? .16) - b._in.getBoundingClientRect().height / 2 + 'px'; b._tt = times(b._l.flatMap(l => l._w.map(x => x._t)), s, .1, .1); },
    draw(b, s, t) { const o = out(s, t); let i = 0; b._l.forEach(l => l._w.forEach(w => rise(w, t, b._tt[i++], {y: px(56), f: 2.6, z: .6}))); if (b._ic) { const k = spring(t, s.s + .04, 2.4, .52); b._t.style.transform = `scale(${Math.max(0, k).toFixed(4)}) rotate(${((1 - clamp(k)) * -16).toFixed(1)}deg)`; draw(b._ic, span(t, s.s + .12, s.s + .7)); }
      b._in.style.opacity = (1 - o).toFixed(3); b._in.style.transform = `translateY(${(-o * px(40)).toFixed(1)}px)`; }});

  // ---- end: logo, one line, where to go next ------------------------------------------------------------------------------------------
  RE.scene('end', {layer: 'back', order: 'top', hideCap: true,
    build(b, s, P) { const [bg, tx, mn] = ground({ground: s.ground || 'main'}); under(b, s); b._g = el('div', {position: 'absolute', inset: 0, background: paint({ground: s.ground || 'main'})}, b); b._g.className = 'bb'; b._g.dataset.m = 0;
      b._in = el('div', {position: 'absolute', left: P.w * .1 + 'px', width: P.w * .8 + 'px', textAlign: 'center'}, b._g);
      if (s.logo) { b._lg = el('img', {width: px(s.logo_w || 300) + 'px', display: 'block', margin: `0 auto ${px(44)}px`}, b._in); b._lg.src = s.logo; }
      b._l = lines(b._in, (s.text || '').split('|').filter(Boolean), P.w * .8, {text: tx, main: mn, chip: (s.ground || 'main') === 'main' && [bg, tx], align: 'center', max: 200});
      if (s.handle) { b._h = el('div', {display: 'inline-block', marginTop: px(40) + 'px', background: tx, color: bg, borderRadius: px(60) + 'px', padding: `${px(12)}px ${px(48)}px`, fontWeight: 700, fontSize: px(56) + 'px', lineHeight: 1.4}, b._in, s.handle); b._h.className = 'tx'; }
      b._in.style.top = P.h * .44 - (b._in.getBoundingClientRect().height || px(500)) / 2 + 'px'; b._t = times(b._l.flatMap(l => l._w.map(x => x._t)), s, .07, .1); },
    draw(b, s, t, st, P) { stay(s, t, st); const a = s.joinPrev ? 1 : ease.io(span(t, s.s, s.s + .36)); b._g.style.clipPath = a < 1 ? `circle(${(a * Math.hypot(P.w, P.h)).toFixed(1)}px at 50% 44%)` : 'none'; let i = 0; b._l.forEach(l => l._w.forEach(w => rise(w, t, b._t[i++], {y: px(60)})));
      if (b._lg) { const k = spring(t, s.s + .12, 2, .6); b._lg.style.transform = `scale(${Math.max(0, k).toFixed(4)})`; } if (b._h) { const k = spring(t, s.s + .55, 2.4, .6); b._h.style.transform = `scale(${Math.max(0, k).toFixed(4)})`; b._h.style.opacity = clamp(k * 2).toFixed(3); } }});

  // =========================== graphics for `card` scenes ===========================
  const itemTimes = (s, n) => s.at_items || Array.from({length: n}, (_, i) => s.s + .45 + i * Math.min(.9, (s.e - s.s - 1.2) / n));
  RE.graphic('icon', {
    build(b, s, a) { const sz = Math.min(a.h * .86, px(s.size || 420)); b.style.display = 'grid'; b.style.placeItems = 'center'; b._t = el('div', {width: sz + 'px', height: sz + 'px', borderRadius: sz * .27 + 'px', background: 'var(--main)', color: 'var(--onMain)', display: 'grid', placeItems: 'center'}, b); b._i = icon(b._t, s.icon || 'lightbulb', sz * .56, 1.7); },
    draw(b, s, t) { const k = spring(t, s.s + .16, 2, .56); b._t.style.transform = `scale(${Math.max(0, k).toFixed(4)}) rotate(${((1 - clamp(k)) * -14).toFixed(2)}deg)`; draw(b._i, span(t, s.s + .26, s.s + 1)); }});
  RE.graphic('list', {   // items: ["text", {t, icon, at}]
    build(b, s, a) { const n = s.items.length, gap = px(20), rh = Math.min(px(158), (a.h - gap * (n - 1)) / n); b._a = a; b._r = s.items.map((it, i) => { if (typeof it === 'string') it = {t: it};
      const r = el('div', {display: 'flex', alignItems: 'center', gap: px(28) + 'px', height: rh + 'px', marginTop: (i ? gap : 0) + 'px', padding: `0 ${px(30)}px 0 ${px(20)}px`, borderRadius: rh * .28 + 'px', transformOrigin: '0 50%'}, b);
      r._c = el('div', {flex: 'none', width: rh * .7 + 'px', height: rh * .7 + 'px', borderRadius: rh * .2 + 'px', display: 'grid', placeItems: 'center', fontSize: rh * .46 + 'px', lineHeight: 1}, r);
      if (it.icon) r._i = icon(r._c, it.icon, rh * .42, 2.2); else r._c.textContent = bn(i + 1);
      const ln = line(r, it.t, {fontWeight: 700}); fit(ln, a.w - rh * .7 - px(80), rh * .5); r._l = ln; return r; }); b._t = itemTimes(s, n); },
    draw(b, s, t) { let cur = -1; b._t.forEach((x, i) => { if (t >= x) cur = i; });
      b._r.forEach((r, i) => { const k = spring(t, b._t[i], 2.3, .7), on = ease.out(span(t, b._t[i], b._t[i] + .22)) * (i < b._r.length - 1 ? 1 - ease.out(span(t, b._t[i + 1], b._t[i + 1] + .25)) : 1), a = b._a;
        r.style.opacity = clamp(k * 2.4).toFixed(3); r.style.transform = `translateX(${((1 - k) * px(-90)).toFixed(1)}px)`;
        r.style.background = `color-mix(in srgb, var(--main) ${(on * 100).toFixed(1)}%, color-mix(in srgb, ${a.text} 8%, ${a.bg}))`; r.style.color = on > .5 ? 'var(--onMain)' : a.text;
        r._c.style.background = on > .5 ? 'color-mix(in srgb, var(--onMain) 16%, transparent)' : `color-mix(in srgb, ${a.text} 10%, transparent)`; if (r._i) draw(r._i, span(t, b._t[i] + .05, b._t[i] + .55)); }); }});
  RE.graphic('number', {   // value, prefix, suffix, label. Bangla digits
    build(b, s, a) { b._n = line(b, bn((s.prefix || '') + s.value + (s.suffix || '')), {color: a.main, lineHeight: 1.12}); fit(b._n, a.w, Math.min(px(440), a.h * (s.label ? .62 : .85))); b._n._w[0].style.fontVariantNumeric = 'tabular-nums'; if (s.label) { b._l = line(b, s.label, {color: a.text, fontWeight: 700}); fit(b._l, a.w, px(92)); b._lt = times(b._l._w.map(x => x._t), s, .07, .5); } },
    draw(b, s, t) { const v = +s.value, dec = (String(s.value).split('.')[1] || '').length, k = ease.expo(span(t, s.s + .2, s.s + Math.min(1.5, (s.e - s.s) * .6))); b._n._w[0].textContent = bn((s.prefix || '') + (v * k).toFixed(dec) + (s.suffix || '')); rise(b._n._w[0], t, s.s + .12, {y: px(60)}); if (b._l) b._l._w.forEach((w, i) => rise(w, t, b._lt[i], {y: px(36)})); }});
  RE.graphic('compare', {   // no: "...", yes: "..."
    build(b, s, a) { const h = Math.min(px(250), (a.h - px(26)) / 2); b._a = a; b._r = [['x', s.no], ['check', s.yes]].map(([ic, tx], i) => { const r = el('div', {display: 'flex', alignItems: 'center', gap: px(30) + 'px', height: h + 'px', marginTop: i ? px(26) + 'px' : 0, padding: `0 ${px(34)}px`, borderRadius: h * .24 + 'px', background: i ? 'var(--main)' : `color-mix(in srgb, ${a.text} 9%, ${a.bg})`, color: i ? 'var(--onMain)' : a.text}, b); r._i = icon(r, ic, h * .42, 3, {flex: 'none'}); const w = el('div', {position: 'relative'}, r), ln = line(w, tx, {}); fit(ln, a.w - h * .42 - px(100), h * .44); r._l = ln; if (!i) r._x = el('div', {position: 'absolute', left: '-2%', top: '54%', height: px(9) + 'px', width: '104%', background: 'currentColor', borderRadius: '9px', transformOrigin: '0 50%'}, w); return r; }); b._t = itemTimes(s, 2); },
    draw(b, s, t) { b._r.forEach((r, i) => { const k = spring(t, b._t[i], 2.2, .66); r.style.opacity = clamp(k * 2.4).toFixed(3); r.style.transform = `translateY(${((1 - k) * px(70)).toFixed(1)}px)`; draw(r._i, span(t, b._t[i] + .12, b._t[i] + .5)); }); const q = ease.io(span(t, b._t[1] - .1, b._t[1] + .3)); b._r[0]._x.style.transform = `scaleX(${q.toFixed(4)})`; b._r[0]._l.style.opacity = (1 - .5 * q).toFixed(3); }});
  RE.graphic('flow', {   // items: [{icon, t, at}] joined by a line that draws itself
    build(b, s, a) { const n = s.items.length, cw = a.w / n, d = Math.min(cw * .66, px(230)); b.style.display = 'flex'; b._ln = el('div', {position: 'absolute', left: cw / 2 + 'px', width: cw * (n - 1) + 'px', top: d / 2 - px(4) + 'px', height: px(8) + 'px', borderRadius: '9px', background: a.main, transformOrigin: '0 50%'}, b);
      b._r = s.items.map(it => { const c = el('div', {position: 'relative', width: cw + 'px', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: px(20) + 'px'}, b); c._t = el('div', {width: d + 'px', height: d + 'px', borderRadius: d * .28 + 'px', display: 'grid', placeItems: 'center', background: 'var(--main)', color: 'var(--onMain)'}, c); c._i = icon(c._t, it.icon, d * .52, 2); c._l = line(c, it.t, {fontWeight: 700, textAlign: 'center', color: a.text}); fit(c._l, cw * .92, px(66)); return c; }); b._t = itemTimes(s, n); },
    draw(b, s, t) { const n = b._r.length; let L = 0; for (let i = 1; i < n; i++) L += ease.io(span(t, b._t[i] - .3, b._t[i] + .05)) / (n - 1); b._ln.style.transform = `scaleX(${L.toFixed(4)})`; b._r.forEach((c, i) => { const k = spring(t, b._t[i], 2.4, .56); c._t.style.transform = `scale(${Math.max(0, k).toFixed(4)})`; draw(c._i, span(t, b._t[i] + .06, b._t[i] + .55)); c._l._w.forEach((w, j) => rise(w, t, b._t[i] + .12 + j * .05, {y: px(30)})); }); }});
  RE.graphic('bars', {   // items: [{t, v, main}] real numbers only
    build(b, s, a) { const n = s.items.length, mx = Math.max(...s.items.map(i => i.v)), lh = px(84), bh = a.h - lh * 2, cw = a.w / n; Object.assign(b.style, {height: a.h + 'px', display: 'flex', alignItems: 'flex-end'}); b._r = s.items.map(it => { const c = el('div', {width: cw + 'px', display: 'flex', flexDirection: 'column', alignItems: 'center'}, b); c._v = el('div', {fontSize: px(64) + 'px', lineHeight: lh + 'px', color: it.main ? a.main : a.text}, c, '০'); c._v.className = 'tx'; c._h = bh * it.v / mx; c._b = el('div', {width: cw * .62 + 'px', height: c._h + 'px', borderRadius: px(20) + 'px', background: it.main ? 'var(--main)' : `color-mix(in srgb, ${a.text} 22%, ${a.bg})`, transformOrigin: '50% 100%'}, c); const l = line(c, it.t, {fontWeight: 700, color: a.text, lineHeight: lh + 'px', textAlign: 'center'}); fit(l, cw * .92, px(56)); c._it = it; return c; }); b._t = itemTimes(s, n); },
    draw(b, s, t) { b._r.forEach((c, i) => { const k = ease.expo(span(t, b._t[i], b._t[i] + .9)); c._b.style.clipPath = `inset(${((1 - k) * 100).toFixed(2)}% 0 0 0 round ${px(20)}px)`; c._v.style.transform = `translateY(${((1 - k) * c._h).toFixed(1)}px)`; c._v.style.opacity = clamp(k * 3).toFixed(3); c._v.textContent = bn((c._it.v * k).toFixed((String(c._it.v).split('.')[1] || '').length) + (s.suffix || '')); }); }});
  RE.graphic('search', {   // text typed into a search bar, whole Bangla letters at a time
    build(b, s, a) { const h = px(150); b._b = el('div', {display: 'flex', alignItems: 'center', gap: px(26) + 'px', height: h + 'px', padding: `0 ${px(40)}px`, borderRadius: h / 2 + 'px', background: '#fff', color: '#17171a', boxShadow: `0 ${px(16)}px ${px(50)}px rgba(0,0,0,.16)`}, b); icon(b._b, 'search', px(66), 2.6, {flex: 'none', color: 'var(--mainOnPaper)'}); b._l = line(b._b, s.text, {fontWeight: 700}); fit(b._l, a.w - px(220), px(74)); b._g = graphemes(s.text); b._l.innerHTML = '<span></span>'; b._c = el('div', {width: px(5) + 'px', height: px(74) + 'px', background: 'var(--mainOnPaper)', marginLeft: px(-16) + 'px'}, b._b); },
    draw(b, s, t) { const k = spring(t, s.s + .14, 2, .7), T = Math.min(1.8, (s.e - s.s) * .55), n = Math.floor(span(t, s.s + .5, s.s + .5 + T) * b._g.length + 1e-6); b._b.style.transform = `translateY(${((1 - k) * px(80)).toFixed(1)}px) scale(${(.9 + .1 * k).toFixed(4)})`; b._b.style.opacity = clamp(k * 2).toFixed(3); b._l.firstChild.textContent = b._g.slice(0, n).join(''); b._c.style.opacity = n < b._g.length || (t * 1.8) % 1 < .5 ? 1 : 0; }});
  RE.graphic('chat', {   // items: [{t, me, at}]
    build(b, s, a) { b._r = s.items.map((it, i) => { const c = el('div', {display: 'flex', justifyContent: it.me ? 'flex-end' : 'flex-start', marginTop: i ? px(22) + 'px' : 0}, b), q = el('div', {background: it.me ? 'var(--main)' : `color-mix(in srgb, ${a.text} 10%, ${a.bg})`, color: it.me ? 'var(--onMain)' : a.text, padding: `${px(14)}px ${px(38)}px`, borderRadius: px(48) + 'px', [it.me ? 'borderBottomRightRadius' : 'borderBottomLeftRadius']: px(12) + 'px', transformOrigin: it.me ? '100% 100%' : '0 100%'}, c); const l = line(q, it.t, {fontWeight: 700}); fit(l, a.w * .78, px(84)); return q; }); b._t = itemTimes(s, s.items.length); },
    draw(b, s, t) { b._r.forEach((q, i) => { const k = spring(t, b._t[i], 2.6, .6); q.style.transform = `scale(${Math.max(0, k).toFixed(4)})`; q.style.opacity = clamp(k * 3).toFixed(3); }); }});
  // the slip that was cut, played again beside what was said. `cutmark` is added by bre.py and goes on top
  RE.graphic('blooper', {
    build(b, s, a) { b._a = a; b.style.height = a.h + 'px'; const x = a.w * .55, w = a.w - x, c = el('div', {position: 'absolute', left: x + 'px', width: w + 'px', top: 0, height: a.h + 'px', display: 'flex', flexDirection: 'column', justifyContent: 'center'}, b);
      b._l = [[s.said[0], a.text, 100, 700], [s.said[1], a.main, 210, 800]].map(([t, col, z, g]) => { const l = line(c, t, {color: col, fontWeight: g, lineHeight: 1.25}); fit(l, w, px(z)); return l; }); },
    draw(b, s, t, st, P) { const a = b._a, r = b.getBoundingClientRect(), k = spring(t, s.s + .1, 1.9, .72), o = ease.in(span(t, s.e - .3, s.e - .06)), z = .86 + .14 * k, w = a.w * .5, h = a.h, q = w / h, [bw, bh] = P.base; RE.bloop = {x: r.left, y: r.top, w, h};
      st.media = {src: s.src, t: t - s.s + s.from, x: r.left + w * (1 - z) / 2, y: r.top + h * (1 - z) / 2 + (1 - k) * px(60), w: w * z, h: h * z, r: px(46), z: Math.max(1, Math.min(bw, bh * q) / (s.fh * bh / .64 * q)), fx: s.fx, fy: s.fy, op: clamp(k * 2) * (1 - o), dx: 0};
      b._l.forEach((l, i) => l._w.forEach((v, j) => rise(v, t, s.s + .2 + i * .34 + j * .06, {y: px(56)}))); }});
  RE.scene('cutmark', {layer: 'front',
    build(b, s) { b._in = el('div', {position: 'absolute', overflow: 'hidden', borderRadius: px(46) + 'px'}, b); b._in.className = 'bb'; b._in.dataset.m = 60;
      b._d = el('div', {position: 'absolute', inset: 0, background: 'color-mix(in srgb, var(--ink) 55%, transparent)'}, b._in); b._l = el('div', {position: 'absolute', left: '-10%', top: '50%', width: '120%', height: px(14) + 'px', marginTop: -px(7) + 'px', background: 'var(--main)', transform: 'rotate(-32deg)'}, b._in);
      b._w = el('div', {position: 'absolute', display: 'flex', alignItems: 'center', gap: px(20) + 'px', background: 'var(--main)', color: 'var(--onMain)', borderRadius: px(36) + 'px', padding: `${px(6)}px ${px(36)}px`, fontWeight: 800, fontSize: px(124) + 'px', lineHeight: 1.3, whiteSpace: 'nowrap', boxShadow: `0 ${px(20)}px ${px(50)}px rgba(0,0,0,.45)`}, b); b._w.className = 'bb'; b._w.dataset.m = 60;
      b._i = icon(b._w, 'scissors', px(104), 2.2); el('div', null, b._w, s.text).className = 'tx'; },
    draw(b, s, t) { const g = RE.bloop; if (!g) return; const k = ease.io(span(t, s.s, s.s + .16)), o = ease.in(span(t, s.e - .3, s.e - .06)), z = spring(t, s.s + .08, 2.8, .5);
      Object.assign(b._in.style, {left: g.x + 'px', top: g.y + 'px', width: g.w + 'px', height: g.h + 'px', opacity: (1 - o).toFixed(3)}); b._d.style.opacity = k.toFixed(3); b._l.style.clipPath = `inset(0 ${((1 - k) * 100).toFixed(1)}% 0 0)`;
      Object.assign(b._w.style, {left: g.x + g.w / 2 + 'px', top: g.y + g.h / 2 + 'px', opacity: clamp(z * 3).toFixed(3), transform: `translate(-50%,-50%) rotate(-6deg) scale(${(Math.max(0, z) * (1 - o)).toFixed(4)})`}); draw(b._i, span(t, s.s + .08, s.s + .4)); }});
  RE.graphic('media', {   // src: a picture or clip in a rounded frame above the speaker
    build(b, s, a) { b._a = a; b.style.height = a.h + 'px'; },
    draw(b, s, t, st) { const r = b.getBoundingClientRect(), k = spring(t, s.s + .12, 1.9, .72), o = ease.in(span(t, s.e - .3, s.e - .06)), z = .86 + .14 * k; st.media = {src: s.src, t: t - s.s + (s.from || 0), x: r.left + r.width * (1 - z) / 2, y: r.top + r.height * (1 - z) / 2 + (1 - k) * px(60), w: r.width * z, h: r.height * z, r: px(46), z: 1.02 + .06 * span(t, s.s, s.e), op: clamp(k * 2) * (1 - o), dx: 0}; }});

  // =========================== captions ===========================
  const mixInk = k => `color-mix(in srgb, var(--ink) ${k}%, transparent)`;
  RE.captions = (root, P) => {
    const C = Object.assign({style: 'mark', y: P.w > P.h ? .86 : .7, size: null, key: []}, {max_words: 3, max_letters: 17}, ['line', 'bar'].includes((P.captions || {}).style) ? {max_words: 5, max_letters: 25} : {}, P.captions), U = RE.U;
    const box = el('div', null, root); box.className = 'layer cap'; if (C.style === 'off') return {draw() {}};
    const brk = new Set(C.breaks || []), key = new Set(C.key), size = px(C.size || ({clean: 70, line: 74, bar: 66, outline: 104, key: 96}[C.style] || 92)), groups = []; let cur = [];
    // words that a big-type scene already shows never appear as a caption too, not even for the frame before it
    const inside = w => P.hideCap.some(([a, b]) => (w.s + w.e) / 2 >= a && (w.s + w.e) / 2 < b);
    const flush = () => { if (cur.length) groups.push({w: cur, s: cur[0].s, e: cur[cur.length - 1].e, hid: inside(cur[0])}); cur = []; };
    const len = ws => ws.reduce((a, x) => a + graphemes(x.w).length + 1, -1);
    P.words.forEach((w, i) => { if (!w.w) return; const p = cur[cur.length - 1], n = cur.reduce((a, x) => a + graphemes(x.w).length + 1, 0) + graphemes(w.w).length;
      if (p && (inside(p) !== inside(w) || w.s - p.e > .32 || w.piece !== p.piece && w.s - p.e > .12 || cur.length >= C.max_words || n > C.max_letters || /([।,?!;:…]|\.\.\.)$/.test(p.w) || brk.has(w.i))) flush(); cur.push(w); }); flush();
    // a lone short word after a full group reads as a stutter: hand it to its neighbour when there is room
    for (let i = 1; i < groups.length; i++) { const g = groups[i], q = groups[i - 1]; if (g.hid === q.hid && g.w.length === 1 && g.e - g.s < .3 && q.w.length <= C.max_words && len([...q.w, ...g.w]) <= C.max_letters + 2 && g.s - q.e < .2 && !/[।,?!]$/.test(q.w.at(-1).w)) { q.w.push(...g.w); q.e = g.e; groups.splice(i--, 1); } }
    // and three words followed by one read better as two and two
    for (let i = 1; i < groups.length; i++) { const g = groups[i], q = groups[i - 1], m = q.w.at(-1); if (g.hid === q.hid && g.w.length === 1 && q.w.length >= 3 && g.s - q.e < .2 && m.piece === g.w[0].piece && !/[।,?!;:…]$/.test(m.w) && !brk.has(g.w[0].i) && len([m, ...g.w]) <= C.max_letters) { g.w.unshift(q.w.pop()); g.s = g.w[0].s; q.e = q.w.at(-1).e; } }
    groups.forEach((g, i) => { const nx = groups[i + 1]; g.in = Math.max(i ? groups[i - 1].off || 0 : 0, g.s - .06); g.off = Math.min(nx ? nx.s - .06 : 1e9, g.e + .55, Math.max(g.e, P.cuts[g.w.at(-1).piece] ?? 1e9));
      g.box = el('div', {position: 'absolute', left: P.w * .06 + 'px', width: P.w * .88 + 'px', textAlign: 'center', fontSize: size + 'px', lineHeight: 1.36, fontWeight: C.style === 'clean' ? 700 : 800, color: '#fff'}, box); g.box.className = 'bb'; g.box.dataset.m = 34;
      if (C.style === 'line') Object.assign(g.box.style, {lineHeight: 1.42, fontWeight: 700});
      if (C.style === 'bar') { g.bar = el('div', {position: 'absolute', background: mixInk(86), borderRadius: px(18) + 'px'}, g.box); g.box.style.fontWeight = 700; }
      if (C.style === 'pill') g.pill = el('div', {position: 'absolute', left: 0, top: 0, background: 'var(--main)', borderRadius: size * .24 + 'px'}, g.box);
      g.sp = g.w.map(w => { const s = el('span', {position: 'relative', display: 'inline-block', margin: `0 ${size * .13}px`, transformOrigin: '50% 75%', textShadow: `0 ${px(3)}px ${px(16)}px rgba(0,0,0,.6), 0 0 ${px(5)}px rgba(0,0,0,.45)`}, g.box);
        if (C.style === 'outline') Object.assign(s.style, {webkitTextStroke: `${(size * .17).toFixed(1)}px #111`, paintOrder: 'stroke fill', textShadow: `0 ${px(8)}px 0 #111`});
        if (C.style === 'bar') s.style.textShadow = 'none';
        if (C.style === 'key' && key.has(w.i)) s.style.fontSize = '1.2em';
        if (C.style === 'mark' && key.has(w.i)) { s._m = el('span', {position: 'absolute', left: -size * .1 + 'px', right: -size * .1 + 'px', top: '12%', bottom: '8%', background: 'var(--main)', borderRadius: size * .12 + 'px', transformOrigin: '0 50%'}, s); s.appendChild(document.createTextNode('')); }
        s._x = el('span', {position: 'relative'}, s, w.w.replace(/।$/, '')); s._x.className = 'tx'; return s; });
      // one line whenever it can be: a slightly smaller line reads faster than a broken one
      const two = C.style === 'line' || C.style === 'bar', foot = s => s.offsetTop + s.offsetHeight, broken = () => !two && g.sp.some(s => Math.abs(foot(s) - foot(g.sp[0])) > size * .6); let k = 1; while (broken() && k > .74) { k -= .02; g.box.style.fontSize = size * k + 'px'; } if (broken()) g.box.style.fontSize = size + 'px';
      const h = g.box.offsetHeight; g.h = h; g.r = g.sp.map(s => ({x: s.offsetLeft, y: s.offsetTop, w: s.offsetWidth, h: s.offsetHeight})); if (g.bar) { const x0 = Math.min(...g.r.map(r => r.x)) - px(30), x1 = Math.max(...g.r.map(r => r.x + r.w)) + px(30); Object.assign(g.bar.style, {left: x0 + 'px', width: x1 - x0 + 'px', top: -px(8) + 'px', height: h + px(18) + 'px'}); } g.box.style.display = 'none'; });
    return {groups, draw(t, hide, y, cs = 1, cx = 0) { 
      for (const g of groups) { const Y = (y ?? (C.at || [])[g.w[0].piece] ?? C.y) * P.h; const on = !hide && !g.hid && t >= g.in && t < g.off; g.box.style.display = on ? '' : 'none'; if (!on) continue; g.box.style.top = Y - g.h / 2 + 'px';
        const a = spring(t, g.in, 3.2, .72); g.box.style.transform = `translate(${cx.toFixed(1)}px,${((1 - a) * px(26)).toFixed(1)}px) scale(${((.92 + .08 * a) * cs).toFixed(4)})`; g.box.style.opacity = clamp((t - g.in) / .09).toFixed(3);
        let c = 0; g.w.forEach((w, i) => { if (t >= w.s - .04) c = i; });
        if (g.pill) { const from = g.r[Math.max(0, c - 1)], to = g.r[c], k = c ? ease.out(span(t, g.w[c].s - .04, g.w[c].s + .1)) : 1, far = Math.abs(from.y - to.y) > 4, q = far ? 1 : k, pw = size * .13; const m = (n) => lerp(from[n], to[n], q);
          Object.assign(g.pill.style, {width: (m('w') + pw * 2).toFixed(1) + 'px', height: (m('h') * .86).toFixed(1) + 'px', transform: `translate(${(m('x') - pw).toFixed(1)}px,${(m('y') + m('h') * .05).toFixed(1)}px)`}); }
        g.sp.forEach((s, i) => { const w = g.w[i], act = i === c, said = t >= w.s - .04, K = key.has(w.i); let sc = 1, op = 1, col = '#fff', yy = 0;
          if (C.style === 'pill') { col = act ? 'var(--onMain)' : '#fff'; s.style.textShadow = act ? 'none' : `0 ${px(3)}px ${px(16)}px rgba(0,0,0,.6), 0 0 ${px(5)}px rgba(0,0,0,.45)`; }
          else if (C.style === 'pop') { const k = spring(t, w.s - .05, 3, .52); op = said || t > w.s - .05 ? clamp(k * 3) : 0; sc = .7 + .3 * k; if (K) { col = 'var(--key)'; sc *= 1.06; } }
          else if (C.style === 'key') { op = said ? 1 : .5; const k = spring(t, w.s - .05, 3, .55); if (K) { col = said ? 'var(--key)' : '#fff'; sc = .92 + .08 * k; } }
          else if (C.style === 'outline') { const k = spring(t, w.s - .05, 3.2, .46); op = said ? clamp(k * 4) : 0; sc = .5 + .5 * k; if (K) { col = 'var(--key)'; sc *= 1.12; yy = -px(4); } }
          else if (C.style === 'line') { op = said ? 1 : .42; if (K && said) col = 'var(--key)'; }
          else if (C.style === 'bar') { op = said ? 1 : .6; if (K && said) col = 'var(--key)'; }
          else if (C.style === 'clean') { op = said ? 1 : .45; if (K) col = 'var(--key)'; }
          else if (C.style === 'mark') { op = said ? 1 : .55; if (s._m) { const k = ease.out(span(t, w.s - .05, w.s + .2)); s._m.style.transform = `scaleX(${k.toFixed(4)})`; col = k > .5 ? 'var(--onMain)' : '#fff'; if (k > .5) s.style.textShadow = 'none'; } }
          s.style.color = col; s.style.opacity = op.toFixed(3); s.style.transform = `translateY(${yy}px) scale(${sc.toFixed(4)})`; }); } }};
  };
})();
