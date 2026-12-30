// SPDX-License-Identifier: AGPL-3.0-only. Copyright (C) 2026 Foyzul Islam. Editor Mama, https://github.com/designerfaisal3/editor-mama
// engine.js: every visual is a pure function of time. RE.seek(t) draws the two overlay layers and says how the
// speaker video should sit in the frame; scripts/render.py does the pixel work (cutout, warp, shake, light leak).
//   back  : graphics that touch the speaker (behind the head, around the shrunken card, full-screen type)
//   front : captions, stickers, name tag. Never warped, so the words stay sharp through every transition.
(function () {
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const span = (t, a, b) => b <= a ? (t >= b ? 1 : 0) : clamp((t - a) / (b - a));
  const lerp = (a, b, k) => a + (b - a) * k;
  const ease = {
    out: x => 1 - Math.pow(1 - clamp(x), 3), in: x => Math.pow(clamp(x), 3),
    io: x => { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
    expo: x => { x = clamp(x); return x >= 1 ? 1 : 1 - Math.pow(2, -10 * x); },
  };
  // closed-form damped spring 0 -> 1. f = speed (Hz), z = damping (1 = no overshoot)
  const still = x => Math.abs(1 - x) < .002 ? 1 : x;      // arrived: from here on the picture is the same and needn't be captured again
  const slow = t => Math.round(t * 15) / 15;              // for drifts nobody can see step: half the captures
  const spring = (t, t0, f = 2.4, z = .62) => {
    const x = t - t0; if (x <= 0) return 0;
    const w = 2 * Math.PI * f; if (z >= 1) return still(1 - Math.exp(-w * x) * (1 + w * x));
    const wd = w * Math.sqrt(1 - z * z); return still(1 - Math.exp(-z * w * x) * (Math.cos(wd * x) + z * w / wd * Math.sin(wd * x)));
  };
  const seg = new Intl.Segmenter('bn', {granularity: 'grapheme'});
  const graphemes = s => [...seg.segment(s)].map(x => x.segment);
  const bn = n => String(n).replace(/[0-9]/g, d => '০১২৩৪৫৬৭৮৯'[d]);
  const norm = s => s.normalize('NFC').replace(/[\s।,?!:;.'"“”‘’()\-–—]/g, '');
  const el = (tag, css, parent, html) => { const e = document.createElement(tag); if (css) Object.assign(e.style, css); if (html != null) e.innerHTML = html; if (parent) parent.appendChild(e); return e; };
  const RE = window.RE = {clamp, span, lerp, ease, spring, slow, graphemes, bn, norm, el, scenes: {}, graphics: {}};
  let P, W, H, U, list = [], back, front, cap;

  RE.scene = (name, def) => { RE.scenes[name] = def; };
  RE.graphic = (name, def) => { RE.graphics[name] = def; };

  // ---- text ---------------------------------------------------------------------------------------------------
  // one line of words, each in its own span. Never split below a word: Bangla conjuncts and matras must stay whole.
  RE.line = (parent, text, css) => {
    const ln = el('div', css, parent); ln.className = 'ln';
    let on = false;                                   // *one or more words* between stars carry the line
    ln._w = text.trim().split(/\s+/).map((w, i, a) => { const s = el('span', null, ln); s.className = 'w'; if (w.startsWith('*')) { on = true; w = w.slice(1); } s._em = on; if (/\*[।,?!…:]*$/.test(w)) { on = false; w = w.replace('*', ''); }
      s.textContent = w + (i < a.length - 1 ? ' ' : ''); s._t = w; return s; });
    return ln;
  };
  // biggest size that fits `width`, up to `max`. Long words may use the condensed width axis before shrinking.
  RE.fit = (ln, width, max, condense = true) => {
    const wide = () => { const a = ln._w[0].getBoundingClientRect(), b = ln._w.at(-1).getBoundingClientRect(); return Math.max(1, b.right - a.left); };
    ln.style.fontSize = '100px'; ln.style.fontStretch = '100%'; let size = width / wide() * 100;
    if (condense && size < max * .8) { ln.style.fontStretch = '82%'; size = width / wide() * 100; }
    size = Math.min(size * .995, max); ln.style.fontSize = size.toFixed(1) + 'px'; ln._size = size; return size;
  };
  // when each word should land: on the moment it is spoken if the voice says it inside the scene, else staggered
  RE.times = (words, s, step = .09, lead = .06) => {
    const spoken = P.words.filter(w => w.e > s.s - .25 && w.s < s.e); let k = 0, last = s.s;
    const hit = words.map(w => { for (let j = k; j < spoken.length; j++) if (norm(spoken[j].w) === norm(w)) { k = j + 1; return Math.max(s.s, spoken[j].s - lead); } return null; });
    const synced = s.sync !== false && hit.filter(x => x != null).length >= Math.ceil(words.length * .6);
    return words.map((w, i) => { last = synced && hit[i] != null ? Math.max(hit[i], last) : (i ? last + step : last + lead); return last; });
  };
  RE.rise = (sp, t, t0, o = {}) => {
    const k = spring(t, t0, o.f || 2.6, o.z || .68), a = ease.out(span(t, t0, t0 + .16));
    sp.style.opacity = a.toFixed(3);
    sp.style.transform = `translateY(${((1 - k) * (o.y ?? 46)).toFixed(1)}px) scale(${(lerp(o.from ?? .9, 1, k)).toFixed(4)}) rotate(${((1 - clamp(k)) * (o.r || 0)).toFixed(2)}deg)`;
  };

  // ---- icons (Lucide, ISC licence) drawn on as a stroke ---------------------------------------------------------
  RE.icon = (parent, name, size, sw = 2, css = {}) => {
    const nodes = window.ICONS[name]; if (!nodes) throw new Error('no icon called ' + name);
    const NS = 'http://www.w3.org/2000/svg', sv = document.createElementNS(NS, 'svg');
    sv.setAttribute('viewBox', '0 0 24 24'); sv.setAttribute('class', 'ic'); sv.style.width = sv.style.height = size + 'px'; sv.style.strokeWidth = sw; Object.assign(sv.style, css);
    sv._p = nodes.map(([tag, at]) => { const n = document.createElementNS(NS, tag); for (const k in at) if (k !== 'key') n.setAttribute(k, at[k]); n.setAttribute('pathLength', '1'); sv.appendChild(n); return n; });
    parent.appendChild(sv); return sv;
  };
  RE.draw = (sv, k) => { const n = sv._p.length; sv._p.forEach((p, i) => { const q = ease.io(span(k, i / n * .5, .5 + (i + 1) / n * .5));
    p.style.strokeDasharray = q >= 1 ? 'none' : '1 1.2'; p.style.strokeDashoffset = q >= 1 ? 0 : (1 - q).toFixed(4); p.style.opacity = q > .001 ? 1 : 0; }); };

  // ---- set up --------------------------------------------------------------------------------------------------
  RE.init = async plan => {
    P = RE.P = plan; W = P.w; H = P.h; U = RE.U = Math.min(W, H) / 1080;
    const st = document.getElementById('stage'); st.style.width = W + 'px'; st.style.height = H + 'px';
    for (const k in P.theme) st.style.setProperty('--' + k, P.theme[k]);
    st.style.setProperty('--face', `"${P.font}", "Hind", sans-serif`);
    await Promise.all(['400', '600', '700', '800'].flatMap(w => [document.fonts.load(`${w} 40px "${P.font}"`, 'কখ ক্ষ'), document.fonts.load(`${w} 40px "${P.font}"`, 'Ab1')]));
    await document.fonts.load('700 40px "Hind"', 'ক'); await document.fonts.ready;
    if (!document.fonts.check(`800 40px "${P.font}"`, 'ক')) throw new Error('Bangla font did not load: ' + P.font);
    back = document.getElementById('back'); front = document.getElementById('front');
    list = P.scenes.map(s => { const def = RE.scenes[s.type]; if (!def) throw new Error('unknown scene type ' + s.type);
      const box = el('div', null, def.layer === 'front' ? front : back); box.className = 'sc'; def.build(box, s, P); return {s, def, box}; });
    for (const L of list) L.box.style.display = 'none';
    P.hideCap = list.filter(L => L.s.captions === false || (L.def.hideCap && L.s.captions !== true)).map(L => [L.s.s, L.s.e]); cap = RE.captions(front, P); return true;
  };

  // ---- geometry shared by scenes ---------------------------------------------------------------------------------
  // a face that fills the frame gets a taller card, so the caption sits below the chin and not on the mouth
  RE.tall = s => H > W && s && (s.tall ?? (P.face[2] > .25 && ['chat', 'blooper', 'icon', 'number', 'search', 'media'].includes(s.graphic || 'icon') || P.face[2] > .33 && (s.items || []).length < 6));
  RE.geo = s => W > H
    ? {card: {x: W * .57, y: H * .09, w: W * .38, h: H * .82, r: 48 * U}, area: {x: W * .055, y: H * .12, w: W * .46, h: H * .72}}
    : RE.tall(s) ? {card: {x: W * .055, y: H * .355, w: W * .89, h: H * .53, r: 60 * U}, area: {x: W * .08, y: H * .06, w: W * .84, h: H * .275}}
    : {card: {x: W * .055, y: H * .47, w: W * .89, h: H * .435, r: 60 * U}, area: {x: W * .08, y: H * .075, w: W * .84, h: H * .365}};

  // ---- draw time t -----------------------------------------------------------------------------------------------
  RE.seek = t => {
    const shot = P.shots.findLast(q => t >= q.s - 1e-6) || P.shots[0], k = ease.io(span(t, shot.s, shot.e));
    let z = lerp(shot.z0, shot.z1, k);
    for (const p of P.punches) z *= 1 + (p.z - 1) * (spring(t, p.s, p.f || 3, .7) - (t > p.e ? spring(t, p.e, 2.2, .95) : 0));
    const st = {video: {x: 0, y: 0, w: W, h: H, r: 0, z, fx: shot.fx, fy: shot.fy, op: 1}, order: 'none', media: null, hideCap: false, capY: null};
    for (const L of list) {
      const on = t >= L.s.s - 1e-6 && t < L.s.e; L.box.style.display = on ? '' : 'none'; if (!on) continue;
      if (L.def.order) st.order = L.def.order;
      L.def.draw(L.box, L.s, t, st, P);
      if (L.s.captions === false || (L.def.hideCap && L.s.captions !== true)) st.hideCap = true;
      if (L.s.cap_y != null) st.capY = L.s.cap_y; else if (L.def.capY) st.capY = L.def.capY(W, H, L.s);
    }
    cap.draw(t, st.hideCap, st.capY, st.capScale, st.capX);
    return {...st, back: layer(back), front: layer(front)};
  };
  // box of what is visible on a layer, and a signature so the renderer can reuse an unchanged capture
  const showing = root => [...root.children].flatMap(n => n.classList.contains('cap') ? [...n.children] : [n]).filter(n => n.style.display !== 'none');
  const even = (x0, y0, x1, y1) => { x0 = Math.max(0, 2 * Math.floor(x0 / 2)); y0 = Math.max(0, 2 * Math.floor(y0 / 2)); x1 = Math.min(W, 2 * Math.ceil(x1 / 2)); y1 = Math.min(H, 2 * Math.ceil(y1 / 2)); return x1 <= x0 || y1 <= y0 ? null : [x0, y0, x1 - x0, y1 - y0]; };      // even, so a half-size draft lands on whole pixels
  const join = (a, b) => a && b ? [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])] : a || b;
  const spread = (r, m) => r.width && r.height ? [r.left - m, r.top - m, r.right + m, r.bottom + m] : null;
  function part(v) { let q = null; for (const n of v.classList.contains('bb') ? [v] : v.querySelectorAll('.bb')) q = join(q, spread(n.getBoundingClientRect(), +(n.dataset.m || 30) * U)); return q; }
  function layer(root) {      // only what is showing: hidden scenes and waiting captions cost nothing
    let q = null, h = 5381, len = 0;
    for (const v of showing(root)) { const s = v.outerHTML; len += s.length; for (let i = 0; i < s.length; i++) h = (h * 33 ^ s.charCodeAt(i)) >>> 0; q = join(q, part(v)); }
    const box = q && even(...q); return box ? {box, sig: h + ':' + len} : null;
  }
  // what moved since the last capture of the back layer. Only that rectangle is captured again. null = capture all of it
  let was = null;
  RE.moved = () => { const live = showing(back), now = new Map(); let q = null, same = was && was.live.length === live.length && live.every((n, i) => n === was.live[i]);
    const see = n => { const r = n.getBoundingClientRect(), k = (n.getAttribute('style') || '') + (n.childElementCount ? '' : n.textContent); now.set(n, [k, [r.left, r.top, r.right, r.bottom]]); const o = was && was.now.get(n);
      if (!o) same = false; else if (o[0] !== k || o[1].some((x, i) => x !== now.get(n)[1][i])) { const own = o[0] !== k; q = join(q, join(spread({left: o[1][0], top: o[1][1], right: o[1][2], bottom: o[1][3], width: 1, height: 1}, 110 * U), spread(r, 110 * U)));
        if (own) for (const c of n.querySelectorAll('*')) q = join(q, spread(c.getBoundingClientRect(), 110 * U)); }
      for (const c of n.children) see(c); };
    live.forEach(see); was = {live, now}; return same && q ? even(...q) : null; };
  // many moments in one picture: captions change in most frames but are small, so copies of them are laid out on one sheet and captured together
  RE.sheets = times => {
    let sh = document.getElementById('sheet'); if (!sh) { sh = el('div', null, back.parentNode); sh.id = 'sheet'; sh.className = 'layer'; } sh.textContent = '';
    const pages = [], seen = {}, out = []; let page = null, y = 0;
    for (const t of times) { const st = RE.seek(t), at = {};
      for (const [k, root] of [['back', back], ['front', front]]) { const b = st[k]; if (!b) continue; const [bx, by, w, h] = b.box, id = k + b.sig + b.box;
        const live = showing(root), put = (x, y0, ww, hh, nodes) => { if (!page || y + hh > H) { page = el('div', {position: 'absolute', inset: 0, display: 'none'}, sh); pages.push(page); y = 0; }
          const c = el('div', {position: 'absolute', left: 0, top: y + 'px', width: ww + 'px', height: hh + 'px', overflow: 'hidden'}, page), f = el('div', {position: 'absolute', left: -x + 'px', top: -y0 + 'px', width: W + 'px', height: H + 'px'}, c);
          for (const n of nodes) f.appendChild(n.cloneNode(true)); y += hh; page._h = y; return [pages.length - 1, y - hh, ww, hh, x, y0]; };
        if (live.some(n => n.querySelector('img,canvas,video'))) continue;
        if (!seen[id] && k === 'front' && h > H * .25 && live.length > 1) {      // a sticker up there and a caption down here: two small pictures instead of one tall one
          const ps = live.map(n => { const q = part(n); return [n, q && even(...q)]; }).filter(p => p[1]).sort((a, b) => a[1][1] - b[1][1]); if (ps.every((p, i) => !i || p[1][1] >= ps[i - 1][1][1] + ps[i - 1][1][3]) && ps.reduce((a, p) => a + p[1][3], 0) < H * .5) seen[id] = ps.map(([n, b]) => put(...b, [n])); }
        if (!seen[id] && h > H * .4) continue;      // big ones are captured by themselves
        if (!seen[id]) seen[id] = [put(bx, by, w, h, live)];
        at[k] = seen[id]; }
      out.push([st, at]); }
    return {out, pages: pages.map(p => p._h)};
  };
  RE.sheet = n => { back.style.visibility = front.style.visibility = 'hidden'; const sh = document.getElementById('sheet'); sh.style.visibility = 'visible'; [...sh.children].forEach((p, i) => p.style.display = i === n ? '' : 'none'); };
  RE.capGroups = () => (cap.groups || []).map(g => [g.in, g.off, g.hid, g.w.map(w => [w.w, w.s, w.e, w.i])]);      // render.py: which words belong to which stretch
  RE.only = which => { const sh = document.getElementById('sheet'); if (sh) sh.style.visibility = 'hidden'; back.style.visibility = which === 'back' ? 'visible' : 'hidden'; front.style.visibility = which === 'front' ? 'visible' : 'hidden'; };
  // where the dots of র ড় ঢ় য় are on screen. Hidden, they turn the letter into ব ড ঢ য
  const ctx = document.createElement('canvas').getContext('2d');
  RE.foot = ln => { const m = el('span', {display: 'inline-block', width: 0, height: 0}, ln), y = m.getBoundingClientRect().bottom; m.remove(); return y; };      // the line the letters stand on
  RE.dotsOf = root => { const out = [];
    for (const ln of root.querySelectorAll('.ln')) { const cs = getComputedStyle(ln), sz = parseFloat(cs.fontSize), r0 = ln.getBoundingClientRect(), k = r0.width / (ln.offsetWidth || 1), base = RE.foot(ln); ctx.font = `${cs.fontWeight} ${sz}px "${P.font}"`;
      const tw = document.createTreeWalker(ln, NodeFilter.SHOW_TEXT); let n; while (n = tw.nextNode()) { let at = 0, prev = ''; for (const g of graphemes(n.data)) { const dot = /[\u09dc\u09dd\u09df]|[\u09a1\u09a2\u09af]\u09bc/.test(g) || /^\u09b0(?!\u09cd)/.test(g) && !prev.endsWith('\u09cd');
        if (dot) { const q = document.createRange(); q.setStart(n, at); q.setEnd(n, at + g.length); const r = q.getBoundingClientRect(), c = g[0] === '\u09b0' ? g[0] : g.match(/^[^\u09be-\u09cc\u0981-\u0983]+/)[0], d = ctx.measureText(c), w = d.width / Math.max(1, ctx.measureText(g).width) * r.width, lead = /[\u09bf\u09c7\u09c8\u09cb\u09cc]/.test(g) ? r.width - w * (/[\u09cb\u09cc]/.test(g) ? 1.6 : 1) : 0;
          out.push({c, x: r.left + lead + w * (c === '\u09b0' ? .42 : .5), y: base + (d.actualBoundingBoxDescent - sz * .045) * k}); }
        at += g.length; prev = g; } } }
    return out; };
  RE.dots = t => { RE.seek(t); return list.filter(L => L.s.type === 'behind' && t >= L.s.s && t < L.s.e).flatMap(L => RE.dotsOf(L.box)); };
  // what check.py looks at: every visible text line with its box and size
  RE.audit = t => { RE.seek(t); RE.only('both'); back.style.visibility = front.style.visibility = 'visible';
    return [...document.querySelectorAll('.ln,.tx')].filter(n => n.offsetParent !== null).map(n => { const r = n.getBoundingClientRect(), c = n.closest('.sc,.cap');
      return {text: n.textContent.trim(), x: r.left, y: r.top, w: r.width, h: r.height, size: parseFloat(getComputedStyle(n).fontSize), where: c && c.classList.contains('cap') ? 'caption' : 'scene'}; }).filter(o => o.w > 0 && o.text); };
})();
