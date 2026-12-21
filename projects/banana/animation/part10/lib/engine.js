/* toondoc engine — hoạt hình 2D thuần hàm theo thời gian t.
   Mọi thứ phụ thuộc t: tw()/set() (tween), drive(t) của nhân vật (chớp mắt, thở, đi, nhép miệng), camera, cảnh.
   Không dùng setTimeout / requestAnimationFrame / CSS animation → seek(t) bất kỳ cho ra đúng khung. */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const W = 1920, H = 1080;
  const T = {};
  window.T = T;
  T.W = W; T.H = H;
  T.FPS = window.FPS || 30;
  T.STYLE = window.STYLE || 'classic';   // 'classic' (vector viền đậm) | 'stick' (người que đầu trắng, như skill stick-figure)
  T.INK = T.STYLE === 'stick' ? '#221c22' : '#2a1a12';           // màu viền chung của mọi nhân vật / đồ vật
  T.SW = 6;                    // độ dày viền

  // ---------- DOM ----------
  function el(tag, attrs, parent) {
    const e = document.createElementNS(NS, tag);
    if (attrs) for (const k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function grp(parent, html, attrs) { const g = el('g', attrs || {}, parent); if (html) g.innerHTML = html; return g; }
  T.el = el; T.grp = grp;
  let uid = 0; T.uid = (p = 'u') => p + (++uid);

  // ---------- lời thoại ----------
  const SEG = {};
  (window.TIMING ? TIMING.segs : []).forEach(s => SEG[s.id] = s);
  function seg(id) { const s = SEG[id]; if (!s) throw new Error('không có câu ' + id); return s; }
  T.st = id => seg(id).start;
  T.en = id => seg(id).end;
  /** giây (ước lượng theo vị trí ký tự) khi từ `word` được nói trong câu id; n = lần xuất hiện thứ n */
  T.at = (id, word, n = 0) => {
    const s = seg(id), txt = s.text.toLowerCase(); let i = -1;
    for (let k = 0; k <= n; k++) { i = txt.indexOf(word.toLowerCase(), i + 1); if (i < 0) throw new Error(`không thấy từ "${word}" trong ${id}`); }
    return s.start + (s.end - s.start) * i / txt.length;
  };
  T.env = t => { const E = window.ENV || []; const i = Math.round(t * T.FPS); return E[i] || 0; };

  // ---------- easing + tween ----------
  const EASE = {
    lin: p => p, in: p => p * p * p, out: p => 1 - Math.pow(1 - p, 3),
    io: p => p < .5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2,
    sine: p => -(Math.cos(Math.PI * p) - 1) / 2,
    back: p => { const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(p - 1, 3) + c1 * Math.pow(p - 1, 2); },
    pop: p => p === 0 ? 0 : p === 1 ? 1 : Math.pow(2, -9 * p) * Math.sin((p * 9 - .75) * (2 * Math.PI) / 3) + 1,
    bounce: p => { const n = 7.5625, d = 2.75; if (p < 1 / d) return n * p * p; if (p < 2 / d) return n * (p -= 1.5 / d) * p + .75; if (p < 2.5 / d) return n * (p -= 2.25 / d) * p + .9375; return n * (p -= 2.625 / d) * p + .984375; },
  };
  T.EASE = EASE;
  const TRK = new Map();
  /** tween các thuộc tính số của obj tới giá trị mới, bắt đầu t0, kéo dài dur. Giá trị chữ → đổi bậc tại t0. Trả về t0+dur. */
  T.tw = (obj, props, t0, dur = .6, ease = 'io') => {
    let m = TRK.get(obj); if (!m) { m = {}; TRK.set(obj, m); }
    for (const k in props) {
      const tr = m[k] || (m[k] = { base: obj[k], segs: [] });
      tr.segs.push({ t0, dur: Math.max(0, dur), v: props[k], e: typeof ease === 'function' ? ease : EASE[ease] });
      tr.sorted = false;
    }
    return t0 + dur;
  };
  T.set = (obj, props, t0) => T.tw(obj, props, t0, 0, 'lin');
  /** bật lên kiểu hoạt hình: 0 → 1 có nảy */
  T.popIn = (obj, t0, dur = .5, key = 'sc', to = 1) => { T.set(obj, { [key]: 0 }, -1); return T.tw(obj, { [key]: to }, t0, dur, 'back'); };
  function evalTweens(t) {
    for (const [obj, m] of TRK) for (const k in m) {
      const tr = m[k];
      if (!tr.sorted) { tr.segs.sort((a, b) => a.t0 - b.t0); tr.sorted = true; }
      let v = tr.base;
      for (const s of tr.segs) {
        if (t < s.t0) break;
        if (typeof s.v !== 'number' || typeof v !== 'number') { v = s.v; continue; }
        const p = s.dur ? Math.min(1, (t - s.t0) / s.dur) : 1;
        v = v + (s.v - v) * s.e(p);
      }
      obj[k] = v;
    }
  }
  T.clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  T.lerp = (a, b, p) => a + (b - a) * p;
  T.ramp = (t, t0, t1) => T.clamp((t - t0) / (t1 - t0));
  T.hash = s => { let h = 2166136261; for (const c of String(s)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return ((h >>> 0) % 10000) / 10000; };

  // ---------- âm thanh ----------
  window.SFX = [];
  T.fx = (t, kind, g = 1) => window.SFX.push({ t: Math.max(0, t), kind, g });

  // ---------- sân khấu, cảnh, camera, lớp thị sai ----------
  const DRV = [];               // hàm chạy mỗi khung: f(t)
  T.drive = f => DRV.push(f);
  T.stage = null;
  T.init = (host) => {
    const svg = el('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, id: 'stage' }, host);
    T.defs = el('defs', {}, svg);
    T.root = el('g', {}, svg);
    T.top = el('g', {}, svg);    // lớp trên cùng (phụ đề, chữ)
    T.svg = svg;
    return svg;
  };

  /** Cảnh: nhóm có camera riêng {x,y,z,r} (điểm nhìn ở giữa khung), độ mờ op, mở/đóng kiểu iris.
      layer(depth): depth 0 = trời xa đứng yên, 1 = mặt đất bình thường, >1 = tiền cảnh trôi nhanh hơn */
  T.scene = (name, opts = {}) => {
    const g = el('g', { 'data-scene': name }, T.root);
    const clipId = T.uid('iris');
    const clip = el('clipPath', { id: clipId }, T.defs);
    const circ = el('circle', { cx: W / 2, cy: H / 2, r: 1300 }, clip);
    const inner = el('g', { 'clip-path': `url(#${clipId})` }, g);
    const sc = { name, g, inner, layers: [], cam: { x: W / 2, y: H / 2, z: 1, r: 0, shake: 0 }, s: { op: 0, iris: 1300, ix: W / 2, iy: H / 2, tint: 0 } , items: [] };
    sc.layer = (depth = 1) => { const lg = el('g', {}, inner); sc.layers.push({ g: lg, d: depth }); return lg; };
    sc.show = (t0, t1, inDur = 0, outDur = 0) => {
      T.set(sc.s, { op: 0 }, -1);
      if (inDur) T.tw(sc.s, { op: 1 }, t0, inDur, 'sine'); else T.set(sc.s, { op: 1 }, t0);
      if (t1 !== undefined) { if (outDur) T.tw(sc.s, { op: 0 }, t1 - outDur, outDur, 'sine'); else T.set(sc.s, { op: 0 }, t1); }
      sc.t0 = t0; sc.t1 = t1;
      return sc;
    };
    /** mở cảnh bằng vòng tròn nở ra từ (x,y) màn hình */
    sc.irisIn = (t0, dur = .7, x = W / 2, y = H / 2) => { T.set(sc.s, { iris: 0, ix: x, iy: y }, -1); T.set(sc.s, { iris: 0, ix: x, iy: y }, t0 - .001); T.tw(sc.s, { iris: 2300 }, t0, dur, 'in'); };
    sc.irisOut = (t0, dur = .7, x = W / 2, y = H / 2) => { T.set(sc.s, { ix: x, iy: y }, t0); T.tw(sc.s, { iris: 0 }, t0, dur, 'out'); };
    sc.camTo = (props, t0, dur = 1.2, ease = 'io') => T.tw(sc.cam, props, t0, dur, ease);
    sc.render = (t) => {
      const vis = sc.s.op > 0.001 && sc.s.iris > 0.5;
      g.setAttribute('display', vis ? 'inline' : 'none');
      if (!vis) return false;
      g.setAttribute('opacity', sc.s.op.toFixed(3));
      circ.setAttribute('r', sc.s.iris.toFixed(1)); circ.setAttribute('cx', sc.s.ix); circ.setAttribute('cy', sc.s.iy);
      const c = sc.cam;
      for (const L of sc.layers) {
        const z = 1 + (c.z - 1) * L.d, cx = W / 2 + (c.x - W / 2) * L.d, cy = H / 2 + (c.y - H / 2) * L.d;
        L.g.setAttribute('transform', `translate(${W / 2} ${H / 2}) rotate(${c.r * L.d}) scale(${z}) translate(${-cx} ${-cy})`);
      }
      return true;
    };
    T.scenes.push(sc);
    return sc;
  };
  T.scenes = [];

  // ---------- vật (đồ vật / nhân vật) đặt trên lớp ----------
  /** bọc một khối SVG thành vật có trạng thái {x,y,sc,sx,sy,rot,op} để tween */
  T.prop = (parent, html, o = {}) => {
    const root = el('g', {}, parent);
    const body = grp(root, html);
    const s = Object.assign({ x: 0, y: 0, sc: 1, sx: 1, sy: 1, rot: 0, op: 1, flip: 1 }, o);
    const P = { root, body, s, el: body };
    P.render = () => {
      if (s.op <= 0.001 || s.sc <= 0.001) { root.setAttribute('display', 'none'); return; }
      root.setAttribute('display', 'inline');
      root.setAttribute('opacity', s.op.toFixed(3));
      root.setAttribute('transform', `translate(${s.x.toFixed(2)} ${s.y.toFixed(2)}) rotate(${s.rot.toFixed(2)}) scale(${(s.sc * s.sx * s.flip).toFixed(4)} ${(s.sc * s.sy).toFixed(4)})`);
    };
    T.drive(P.render);
    return P;
  };

  // ---------- phụ đề ----------
  T.captions = (opts = {}) => {
    const o = Object.assign({ y: 1000, size: 40, maxChars: 62, skip: [] }, opts);
    const g = el('g', {}, T.top);
    const bg = el('rect', { rx: 14, fill: 'rgba(15,10,8,.55)' }, g);
    const tx = el('text', { x: W / 2, y: o.y, 'text-anchor': 'middle', 'font-family': 'BVP, sans-serif', 'font-weight': 800, 'font-size': o.size, fill: '#fff' }, g);
    // chia câu thành các khúc ≤ maxChars, thời gian theo tỉ lệ ký tự
    const chunks = [];
    for (const s of (window.TIMING ? TIMING.segs : [])) {
      if (o.skip.includes(s.id)) continue;
      const words = s.text.split(/\s+/); let cur = '', parts = [];
      for (const w of words) { if ((cur + ' ' + w).trim().length > o.maxChars && cur) { parts.push(cur); cur = w; } else cur = (cur + ' ' + w).trim(); }
      if (cur) parts.push(cur);
      const tot = parts.reduce((a, p) => a + p.length, 0); let acc = 0;
      for (const p of parts) { const a = s.start + (s.end - s.start) * acc / tot; acc += p.length; chunks.push({ a, b: s.start + (s.end - s.start) * acc / tot + .15, text: p }); }
    }
    let last = null;
    T.drive(t => {
      const c = chunks.find(c => t >= c.a && t < c.b);
      if (!c) { g.setAttribute('display', 'none'); return; }
      g.setAttribute('display', 'inline');
      if (c !== last) {
        tx.textContent = c.text; last = c;
        const bb = tx.getBBox(); bg.setAttribute('x', bb.x - 22); bg.setAttribute('y', bb.y - 8); bg.setAttribute('width', bb.width + 44); bg.setAttribute('height', bb.height + 16);
      }
    });
  };

  // ---------- chạy ----------
  T.render = t => {
    evalTweens(t);
    for (const sc of T.scenes) sc.render(t);
    for (const f of DRV) f(t);
  };
  T.start = (duration) => {
    window.DURATION = duration || (window.TIMING ? TIMING.total : 10);
    window.seek = t => T.render(t);
    T.render(0);
    window.READY = true;
  };
})();
