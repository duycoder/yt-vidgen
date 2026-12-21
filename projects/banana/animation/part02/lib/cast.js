/* toondoc cast — nhân vật dựng bằng code (SVG), vẽ MỘT LẦN, dùng lại mọi cảnh → giữ đồng nhất.
   Mỗi nhân vật = Puppet có trạng thái s để tween bằng T.tw():
     x,y (chân, toạ độ lớp) · sc · flip (1 / -1 quay mặt) · rot · op
     aL,aR (giơ tay trái/phải, độ: 0 buông, 90 ngang, 160 giơ cao) · walk (0..1 đi bộ tại chỗ)
     look,lookY (-1..1 liếc) · expr ('neutral','happy','sad','angry','surprised','worried','smug','thinking','scared')
     talk (0..1: nhép miệng theo biên độ giọng ENV) · bob (độ thở) · jump (nhảy lên px) · lean (nghiêng người, độ)
   Chớp mắt tự động 2.5–4 s một lần (tất định theo id). */
(function () {
  const { el, grp } = T;
  const INK = T.INK, SW = T.SW;
  const C = window.Cast = {};

  // ----- biểu cảm: lông mày (nghiêng trong, nâng), miệng (độ cong, mở sẵn), mí mắt trên (0..1) -----
  const EX = {
    neutral:  { bt: 0,   br: 0,   cv: .12, open: 0,   lid: 0 },
    happy:    { bt: -4,  br: 7,   cv: .42, open: 0,   lid: 0 },
    laugh:    { bt: -4,  br: 8,   cv: .45, open: .55, lid: .25 },
    sad:      { bt: -16, br: 2,   cv: -.28, open: 0,  lid: .15 },
    angry:    { bt: 20,  br: -5,  cv: -.2, open: 0,   lid: .3 },
    shout:    { bt: 22,  br: -4,  cv: -.1, open: .7,  lid: .2 },
    surprised:{ bt: -6,  br: 16,  cv: 0,   open: .55, lid: 0, o: true },
    scared:   { bt: -18, br: 12,  cv: -.2, open: .35, lid: 0 },
    worried:  { bt: -14, br: 6,   cv: -.12, open: 0,  lid: .05 },
    smug:     { bt: 8,   br: 0,   cv: .3,  open: 0,   lid: .42, smirk: 1 },
    thinking: { bt: 4,   br: 4,   cv: .02, open: 0,   lid: .12, smirk: .6, raise: 1 },
    sly:      { bt: 14,  br: -2,  cv: .32, open: 0,   lid: .45, smirk: 1 },
  };
  C.EXPR = EX;

  /** Khuôn mặt tham số: hai mắt, đồng tử, mí, lông mày, miệng. g = nhóm cha; geo = toạ độ. */
  function Face(g, geo) {
    const F = { geo };
    const eyes = [];
    for (const side of [-1, 1]) {
      const ex = side < 0 ? geo.e1 : geo.e2;
      const clipId = T.uid('eye');
      const cp = el('clipPath', { id: clipId }, T.defs);
      el('ellipse', { cx: 0, cy: 0, rx: geo.rx, ry: geo.ry }, cp);
      const eg = el('g', {}, g);
      el('ellipse', { cx: 0, cy: 0, rx: geo.rx, ry: geo.ry, fill: '#fff', stroke: INK, 'stroke-width': geo.esw || SW * .8 }, eg);
      const inner = el('g', { 'clip-path': `url(#${clipId})` }, eg);
      const pup = el('g', {}, inner);
      el('circle', { cx: 0, cy: 0, r: geo.pr, fill: geo.iris || INK }, pup);
      if (geo.iris) el('circle', { cx: 0, cy: 0, r: geo.pr * .55, fill: INK }, pup);
      el('circle', { cx: geo.pr * .35, cy: -geo.pr * .4, r: geo.pr * .32, fill: '#fff' }, pup);
      const lid = el('rect', { x: -geo.rx - 4, y: -geo.ry * 2.2, width: geo.rx * 2 + 8, height: geo.ry * 2.2, fill: geo.lidc || geo.skin }, inner);
      const lidLine = el('path', { fill: 'none', stroke: INK, 'stroke-width': SW * .8, 'stroke-linecap': 'round' }, eg);
      el('ellipse', { cx: 0, cy: 0, rx: geo.rx, ry: geo.ry, fill: 'none', stroke: INK, 'stroke-width': geo.esw || SW * .8 }, eg);
      const brow = el('path', { d: `M${-geo.rx * .9},0 Q0,${-geo.ry * .28} ${geo.rx * .9},0`, fill: 'none', stroke: geo.browc || INK, 'stroke-width': geo.bw || SW * 1.3, 'stroke-linecap': 'round' }, g);
      eyes.push({ side, ex, eg, pup, lid, lidLine, brow });
    }
    const mouth = el('path', { fill: '#6b1f24', stroke: INK, 'stroke-width': SW * .85, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, g);
    const tongue = el('path', { fill: '#e4686f' }, g);
    F.update = (t, s, seed) => {
      const ex = EX[s.expr] || EX.neutral;
      // chớp mắt tự động + mí theo biểu cảm
      const per = 2.6 + seed * 1.6, ph = ((t + seed * 7) % per);
      const blink = ph < .07 ? ph / .07 : ph < .16 ? 1 - (ph - .07) / .09 : 0;
      const lidp = T.clamp(Math.max(ex.lid + (s.lid || 0), blink, 1 - s.eyes));
      for (const e of eyes) {
        e.eg.setAttribute('transform', `translate(${e.ex[0]} ${e.ex[1]})`);
        e.pup.setAttribute('transform', `translate(${(s.look * geo.rx * .42).toFixed(1)} ${(s.lookY * geo.ry * .4).toFixed(1)})`);
        const yy = -geo.ry + lidp * geo.ry * 2.02;          // mép dưới của mí
        e.lid.setAttribute('y', (yy - geo.ry * 2.2).toFixed(1));
        e.lidLine.setAttribute('d', lidp > .02 ? `M${-geo.rx},${(yy - 1).toFixed(1)} L${geo.rx},${(yy - 1).toFixed(1)}` : '');
        // lông mày: nghiêng phía trong (bt>0 = cau có), nâng br
        let tilt = ex.bt * (-e.side), raise = ex.br;
        if (ex.raise && e.side > 0) raise += 10;
        const bx = e.ex[0], by = e.ex[1] - geo.ry - geo.bgap - raise * geo.k;
        e.brow.setAttribute('transform', `translate(${bx} ${by}) rotate(${tilt})`);
      }
      // miệng
      const w = geo.mw, k = geo.k;
      let open = Math.max(ex.open, s.talk ? T.clamp(T.env(t) * 1.25) * s.talk * .95 : 0);
      const cv = ex.cv * w, sm = (ex.smirk || 0) * w * .18;
      const [mx, my] = geo.m;
      if (ex.o && !s.talk) {
        const r = w * .22;
        mouth.setAttribute('d', `M${mx - r},${my} a${r},${r * 1.25} 0 1,0 ${2 * r},0 a${r},${r * 1.25} 0 1,0 ${-2 * r},0Z`);
        tongue.setAttribute('d', '');
      } else if (open < .06) {
        mouth.setAttribute('d', `M${mx - w / 2},${my} Q${mx},${my + cv} ${mx + w / 2},${my - sm * 2}`);
        mouth.setAttribute('fill', 'none');
        tongue.setAttribute('d', '');
        return;
      } else {
        const h = (6 + open * 34) * k;
        const top = my + Math.min(0, cv) * .4;
        mouth.setAttribute('d', `M${mx - w / 2},${top} Q${mx},${top + cv * .5} ${mx + w / 2},${top - sm * 2} Q${mx},${top + Math.max(cv, 0) + h} ${mx - w / 2},${top}Z`);
        tongue.setAttribute('d', `M${mx - w * .22},${top + Math.max(cv, 0) * .5 + h * .62} Q${mx},${top + Math.max(cv, 0) * .5 + h * .35} ${mx + w * .22},${top + Math.max(cv, 0) * .5 + h * .62} Q${mx},${top + Math.max(cv, 0) * .5 + h * .85} ${mx - w * .22},${top + Math.max(cv, 0) * .5 + h * .62}Z`);
      }
      mouth.setAttribute('fill', '#6b1f24');
    };
    return F;
  }
  C.Face = Face;

  // tay / chân dạng "ống mì" có viền
  function limb(parent, len, color, w, hand) {
    const g = el('g', {}, parent);
    el('path', { d: `M0,0 Q5,${len / 2} 0,${len}`, fill: 'none', stroke: INK, 'stroke-width': w + SW * 1.6, 'stroke-linecap': 'round' }, g);
    el('path', { d: `M0,0 Q5,${len / 2} 0,${len}`, fill: 'none', stroke: color, 'stroke-width': w, 'stroke-linecap': 'round' }, g);
    if (hand) el('circle', { cx: 0, cy: len + 4, r: hand.r, fill: hand.c, stroke: INK, 'stroke-width': SW * .8 }, g);
    const item = el('g', { transform: `translate(0 ${len + 4})` }, g);   // chỗ cầm đồ vật
    return { g, item };
  }

  /** Puppet chung: dựng khung (rig) và render theo trạng thái */
  function Puppet(parent, id, o, build) {
    const P = { id };
    P.seed = T.hash(id);
    P.s = Object.assign({ x: 0, y: 0, sc: 1, flip: 1, rot: 0, op: 1, aL: 8, aR: 8, walk: 0, look: 0, lookY: 0, expr: 'neutral', talk: 0, bob: 1, jump: 0, lean: 0, eyes: 1, lid: 0, wave: 0, legs: 0 }, o);
    P.root = el('g', { 'data-char': id }, parent);
    P.flipG = el('g', {}, P.root);
    P.bodyG = el('g', {}, P.flipG);
    /** đặt đồ vật (svg) vào tay 'L' hoặc 'R' */
    P.hold = (side, html, tr = '') => grp((side === 'L' ? P.armL : P.armR).item, html, { transform: tr });
    build(P);
    P.render = t => {
      const s = P.s;
      if (s.op <= .001) { P.root.setAttribute('display', 'none'); return; }
      P.root.setAttribute('display', 'inline');
      P.root.setAttribute('opacity', s.op.toFixed(3));
      const ph = (t + P.seed * 3) * 2 * Math.PI * 1.7;
      const walkBob = -Math.abs(Math.sin(ph)) * 10 * s.walk;
      P.root.setAttribute('transform', `translate(${s.x.toFixed(1)} ${(s.y - s.jump + walkBob).toFixed(1)}) rotate(${s.rot.toFixed(2)}) scale(${s.sc})`);
      P.flipG.setAttribute('transform', `scale(${s.flip} 1)`);
      const br = 1 + Math.sin((t + P.seed * 5) * 2 * Math.PI / 3.2) * .012 * s.bob;
      P.bodyG.setAttribute('transform', `rotate(${s.lean}) scale(${2 - br} ${br})`);
      const sw = Math.sin(ph) * 24 * s.walk;
      const wv = s.wave ? Math.sin(t * 2 * Math.PI * 2.2) * 22 * s.wave : 0;
      if (P.armL) P.armL.g.setAttribute('transform', `translate(${P.shL[0]} ${P.shL[1]}) rotate(${s.aL + sw})`);
      if (P.armR) P.armR.g.setAttribute('transform', `translate(${P.shR[0]} ${P.shR[1]}) rotate(${-(s.aR - sw) + wv})`);
      if (P.legL) P.legL.g.setAttribute('transform', `translate(${P.hipL[0]} ${P.hipL[1]}) rotate(${-sw * .9 + s.legs})`);
      if (P.legR) P.legR.g.setAttribute('transform', `translate(${P.hipR[0]} ${P.hipR[1]}) rotate(${sw * .9 - s.legs})`);
      if (P.face) P.face.update(t, s, P.seed);
      if (P.extra) P.extra(t, s);
    };
    T.drive(P.render);
    return P;
  }
  C.Puppet = Puppet;

  // =====================================================================
  // NGƯỜI (dùng cho tổng thống, nông dân, công nhân, đặc vụ, người cổ đại, đám đông)
  // o: skin, hair ('slick','short','long','bald','bun'), hairc, top ('suit','shirt','tunic','coat'), topc, pants,
  //    tie, sash [màu1, màu2], hat ('straw','fedora','cap','band', null), hatc, shades, mustache, beard
  // Gốc toạ độ = giữa hai bàn chân. Cao ≈ 400.
  // =====================================================================
  C.human = (parent, id, o = {}) => {
    o = Object.assign({ skin: '#c98d5c', hair: 'short', hairc: '#2b211c', top: 'shirt', topc: '#e8e2d0', pants: '#4a3f35', shoes: '#3a2a20' }, o);
    return Puppet(parent, id, o.state || {}, P => {
      const g = P.bodyG;
      P.hipL = [-26, -122]; P.hipR = [26, -122]; P.shL = [-66, -252]; P.shR = [66, -252];
      const legc = o.top === 'tunic' ? o.skin : o.pants;
      P.legL = limb(g, 112, legc, 30); P.legR = limb(g, 112, legc, 30);
      for (const L of [P.legL, P.legR]) el('ellipse', { cx: 8, cy: 116, rx: 26, ry: 13, fill: o.top === 'tunic' ? '#7a5a3a' : o.shoes, stroke: INK, 'stroke-width': SW * .8 }, L.g);
      // thân
      const torso = o.top === 'coat' || o.top === 'tunic'
        ? 'M-70,-262 Q-84,-180 -78,-96 L78,-96 Q84,-180 70,-262 Q0,-282 -70,-262Z'
        : 'M-70,-262 Q-80,-190 -62,-116 L62,-116 Q80,-190 70,-262 Q0,-282 -70,-262Z';
      const armc = o.top === 'tunic' ? o.skin : o.topc;
      P.armL = limb(g, 118, armc, 28, { r: 17, c: o.skin });
      P.armR = limb(g, 118, armc, 28, { r: 17, c: o.skin });
      const body = el('g', {}, g);
      // vẽ thân trước tay để tay nằm trên thân
      g.insertBefore(body, P.armL.g);
      el('path', { d: torso, fill: o.topc, stroke: INK, 'stroke-width': SW, 'stroke-linejoin': 'round' }, body);
      if (o.top === 'suit' || o.top === 'coat') {
        el('path', { d: 'M-24,-268 L0,-200 L24,-268Z', fill: '#f5f1e6', stroke: INK, 'stroke-width': SW * .7 }, body);
        el('path', { d: 'M-24,-268 L-6,-205 L-40,-232Z M24,-268 L6,-205 L40,-232Z', fill: o.topc, stroke: INK, 'stroke-width': SW * .7, 'stroke-linejoin': 'round' }, body);
        if (o.top === 'coat') el('path', { d: 'M-70,-170 L70,-170', stroke: INK, 'stroke-width': SW * .6, opacity: .5 }, body);
        for (const y of [-180, -150]) el('circle', { cx: 0, cy: y, r: 5, fill: INK }, body);
      }
      if (o.tie) el('path', { d: 'M-7,-258 L7,-258 L10,-212 L0,-198 L-10,-212Z', fill: o.tie, stroke: INK, 'stroke-width': SW * .6 }, body);
      if (o.top === 'shirt') el('path', { d: 'M-22,-266 L0,-238 L22,-266', fill: 'none', stroke: INK, 'stroke-width': SW * .7, 'stroke-linejoin': 'round' }, body);
      if (o.top === 'tunic') el('path', { d: 'M-78,-120 L78,-120', stroke: '#6b4a2a', 'stroke-width': 12 }, body);
      if (o.belt) el('rect', { x: -64, y: -136, width: 128, height: 14, fill: o.belt, stroke: INK, 'stroke-width': SW * .6 }, body);
      if (o.sash) {
        el('path', { d: 'M-66,-264 L-34,-268 L66,-150 L60,-118 Z', fill: o.sash[0], stroke: INK, 'stroke-width': SW * .7, 'stroke-linejoin': 'round' }, body);
        el('path', { d: 'M-50,-266 L-40,-267 L63,-140 L61,-128 Z', fill: o.sash[1] }, body);
      }
      // cổ + đầu
      const head = el('g', { transform: 'translate(0 -330)' }, g);
      P.head = head;
      el('rect', { x: -16, y: 40, width: 32, height: 30, fill: o.skin, stroke: INK, 'stroke-width': SW * .8 }, head);
      for (const sx of [-1, 1]) el('ellipse', { cx: sx * 60, cy: 4, rx: 12, ry: 16, fill: o.skin, stroke: INK, 'stroke-width': SW * .8 }, head);
      if (o.hair === 'long') el('path', { d: 'M-66,-10 Q-74,60 -50,80 L50,80 Q74,60 66,-10Z', fill: o.hairc, stroke: INK, 'stroke-width': SW * .8 }, head);
      el('circle', { cx: 0, cy: 0, r: 62, fill: o.skin, stroke: INK, 'stroke-width': SW }, head);
      el('ellipse', { cx: -38, cy: 22, rx: 11, ry: 7, fill: '#e07a6a', opacity: .35 }, head);
      el('ellipse', { cx: 38, cy: 22, rx: 11, ry: 7, fill: '#e07a6a', opacity: .35 }, head);
      const HAIR = {
        slick: 'M-62,-6 Q-66,-68 0,-68 Q66,-68 62,-6 Q54,-38 10,-44 Q-30,-46 -62,-6Z',
        short: 'M-62,-4 Q-66,-70 0,-70 Q66,-70 62,-4 Q56,-30 40,-36 Q10,-26 -20,-40 Q-50,-32 -62,-4Z',
        long: 'M-64,8 Q-70,-70 0,-70 Q70,-70 64,8 Q50,-36 0,-40 Q-50,-36 -64,8Z',
        bun: 'M-62,-6 Q-66,-68 0,-68 Q66,-68 62,-6 Q54,-38 0,-42 Q-54,-38 -62,-6Z M-22,-70 a22,20 0 1,1 44,0 a22,20 0 1,1 -44,0Z',
      };
      if (HAIR[o.hair]) el('path', { d: HAIR[o.hair], fill: o.hairc, stroke: INK, 'stroke-width': SW * .8, 'stroke-linejoin': 'round' }, head);
      P.face = Face(head, { e1: [-23, -4], e2: [23, -4], rx: 13, ry: 16, pr: 7, skin: o.skin, m: [0, 32], mw: 36, k: .55, bgap: 8, bw: 7, browc: o.hairc === '#2b211c' ? INK : o.hairc });
      el('path', { d: 'M-3,6 Q9,15 -1,20', fill: 'none', stroke: INK, 'stroke-width': SW * .7, 'stroke-linecap': 'round' }, head);
      if (o.mustache) el('path', { d: 'M-24,25 Q-12,14 0,21 Q12,14 24,25 Q12,31 0,25 Q-12,31 -24,25Z', fill: o.hairc, stroke: INK, 'stroke-width': SW * .5 }, head);
      if (o.beard) el('path', { d: 'M-52,18 Q-46,74 0,76 Q46,74 52,18 Q30,52 0,50 Q-30,52 -52,18Z', fill: o.hairc, stroke: INK, 'stroke-width': SW * .6 }, head);
      if (o.shades) el('path', { d: 'M-44,-16 L-4,-16 L-8,8 L-40,8Z M4,-16 L44,-16 L40,8 L8,8Z M-4,-12 L4,-12', fill: '#111', stroke: INK, 'stroke-width': SW * .6 }, head);
      const HAT = {
        straw: `<ellipse cx="0" cy="-40" rx="100" ry="20" fill="${o.hatc || '#e3c27a'}" stroke="${INK}" stroke-width="${SW * .8}"/><path d="M-50,-42 Q-48,-96 0,-98 Q48,-96 50,-42Z" fill="${o.hatc || '#e3c27a'}" stroke="${INK}" stroke-width="${SW * .8}"/><path d="M-49,-52 Q0,-44 49,-52 L49,-62 Q0,-54 -49,-62Z" fill="#b5452e"/>`,
        fedora: `<ellipse cx="0" cy="-44" rx="88" ry="15" fill="${o.hatc || '#3d3a36'}" stroke="${INK}" stroke-width="${SW * .8}"/><path d="M-54,-46 Q-56,-108 -6,-104 L0,-94 L6,-104 Q56,-108 54,-46Z" fill="${o.hatc || '#3d3a36'}" stroke="${INK}" stroke-width="${SW * .8}"/><rect x="-54" y="-62" width="108" height="14" fill="#111"/>`,
        cap: `<path d="M-60,-30 Q-60,-86 0,-86 Q60,-86 60,-30Z" fill="${o.hatc || '#6b7a8f'}" stroke="${INK}" stroke-width="${SW * .8}"/><path d="M20,-34 L96,-30 Q90,-18 20,-20Z" fill="${o.hatc || '#6b7a8f'}" stroke="${INK}" stroke-width="${SW * .8}"/>`,
        band: `<path d="M-63,-26 Q0,-44 63,-26 L62,-12 Q0,-30 -62,-12Z" fill="${o.hatc || '#c0392b'}" stroke="${INK}" stroke-width="${SW * .6}"/>`,
      };
      if (o.hat) grp(head, HAT[o.hat]);
    });
  };

  // =====================================================================
  // GEORGE — thám tử chuối (người dẫn chuyện của kênh). Cao ≈ 470 tính cả mũ.
  // o.hat=false / o.glass=true (cầm kính lúp tay phải)
  // =====================================================================
  C.george = (parent, id = 'george', o = {}) => Puppet(parent, id, o.state || {}, P => {
    const g = P.bodyG;
    P.hipL = [-22, -40]; P.hipR = [34, -40]; P.shL = [-92, -175]; P.shR = [82, -175];
    P.legL = limb(g, 36, '#3b2a1e', 12); P.legR = limb(g, 36, '#3b2a1e', 12);
    for (const L of [P.legL, P.legR]) el('ellipse', { cx: 12, cy: 40, rx: 24, ry: 12, fill: '#6b3f22', stroke: INK, 'stroke-width': SW * .8 }, L.g);
    P.armL = limb(g, 92, '#3b2a1e', 11, { r: 17, c: '#fff' });
    P.armR = limb(g, 92, '#3b2a1e', 11, { r: 17, c: '#fff' });
    const body = el('g', {}, g); g.insertBefore(body, P.armL.g);
    const shape = 'M34,-412 C-60,-382 -108,-262 -98,-150 C-90,-72 -46,-28 12,-26 C52,-24 80,-42 88,-72 C98,-170 84,-300 52,-404Z';
    el('path', { d: shape, fill: '#ffd23f', stroke: INK, 'stroke-width': SW, 'stroke-linejoin': 'round' }, body);
    el('path', { d: 'M52,-404 C84,-300 98,-170 88,-72 C80,-42 60,-30 40,-27 C66,-80 70,-250 40,-398Z', fill: '#efb21a' }, body);
    el('path', { d: 'M-60,-330 C-82,-260 -84,-170 -60,-100', fill: 'none', stroke: '#fff2a8', 'stroke-width': 12, 'stroke-linecap': 'round', opacity: .8 }, body);
    el('path', { d: shape, fill: 'none', stroke: INK, 'stroke-width': SW, 'stroke-linejoin': 'round' }, body);
    el('ellipse', { cx: 14, cy: -28, rx: 14, ry: 8, fill: '#4a3520' }, body);
    // nơ
    el('path', { d: 'M-6,-150 L-40,-166 L-40,-132Z M-6,-150 L28,-166 L28,-132Z', fill: '#b5452e', stroke: INK, 'stroke-width': SW * .7, 'stroke-linejoin': 'round' }, body);
    el('circle', { cx: -6, cy: -150, r: 8, fill: '#8e3322', stroke: INK, 'stroke-width': SW * .6 }, body);
    const face = el('g', {}, g);
    el('ellipse', { cx: -62, cy: -210, rx: 14, ry: 9, fill: '#f08a5d', opacity: .45 }, face);
    el('ellipse', { cx: 50, cy: -210, rx: 14, ry: 9, fill: '#f08a5d', opacity: .45 }, face);
    P.face = Face(face, { e1: [-36, -262], e2: [26, -262], rx: 25, ry: 30, pr: 12, skin: '#ffd23f', lidc: '#ffd23f', m: [-6, -205], mw: 58, k: 1, bgap: 10, bw: 9 });
    if (o.hat !== false) {
      P.hat = grp(g, `<g transform="translate(14 -398) rotate(-7)">
        <ellipse cx="0" cy="0" rx="98" ry="17" fill="#8a6440" stroke="${INK}" stroke-width="${SW * .9}"/>
        <path d="M-58,-2 Q-62,-74 -10,-70 L0,-58 L10,-70 Q62,-74 58,-2Z" fill="#8a6440" stroke="${INK}" stroke-width="${SW * .9}" stroke-linejoin="round"/>
        <path d="M-58,-6 Q0,4 58,-6 L58,-22 Q0,-12 -58,-22Z" fill="#3b2a1e"/></g>`);
    }
    if (o.glass) P.hold('R', `<g transform="rotate(-30)"><rect x="-6" y="0" width="12" height="60" rx="5" fill="#5b3a22" stroke="${INK}" stroke-width="5"/>
        <circle cx="0" cy="-34" r="38" fill="#cdeaf7" fill-opacity=".55" stroke="#9aa3ab" stroke-width="12"/><circle cx="0" cy="-34" r="38" fill="none" stroke="${INK}" stroke-width="5"/>
        <path d="M-18,-48 Q-10,-60 4,-60" stroke="#fff" stroke-width="6" fill="none" stroke-linecap="round"/></g>`, 'translate(0 -10)');
  });

  // =====================================================================
  // EL PULPO — bạch tuộc đội mũ chóp (biệt danh lịch sử của United Fruit). 8 xúc tu với tới mục tiêu.
  // P.tent[i] = {wx,wy (toạ độ lớp), reach 0..1}. P.reach(i, wx, wy, t0, dur)
  // =====================================================================
  C.octopus = (parent, id = 'pulpo', o = {}) => {
    const skin = o.skin || '#8e3d91', dark = '#6a2a6d', spot = '#ad62b0';
    const P = Puppet(parent, id, Object.assign({ aL: 0, aR: 0 }, o.state || {}), P => {
      const g = P.bodyG;
      P.tentG = el('g', {}, g);
      P.tent = []; P.tentEl = [];
      const N = 8;
      for (let i = 0; i < N; i++) {
        const u = i / (N - 1);
        const bx = -112 + u * 224, by = -190 + Math.sin(u * Math.PI) * 25;
        const rest = [-300 + u * 600 + (u - .5) * 120, -10 - Math.sin(u * Math.PI) * 10];
        P.tent.push({ base: [bx, by], rest, wx: 0, wy: 0, reach: 0, curl: (i % 2 ? 1 : -1) });
        const tg = el('g', {}, P.tentG);
        const path = el('path', { fill: skin, stroke: INK, 'stroke-width': SW, 'stroke-linejoin': 'round' }, tg);
        const suck = el('g', { fill: '#e8b9e9', stroke: INK, 'stroke-width': 2 }, tg);
        P.tentEl.push({ path, suck, dots: Array.from({ length: 5 }, () => el('circle', { r: 6 }, suck)) });
      }
      // đầu (thân)
      const head = el('g', {}, g);
      el('path', { d: 'M-150,-260 C-160,-420 -80,-500 0,-500 C80,-500 160,-420 150,-260 C140,-180 80,-170 0,-170 C-80,-170 -140,-180 -150,-260Z', fill: skin, stroke: INK, 'stroke-width': SW, 'stroke-linejoin': 'round' }, head);
      el('path', { d: 'M150,-260 C160,-420 80,-500 40,-498 C110,-460 130,-360 118,-250 C110,-200 80,-180 40,-172 C90,-172 142,-190 150,-260Z', fill: dark, opacity: .55 }, head);
      for (const [x, y, r] of [[-96, -400, 14], [-70, -450, 9], [92, -420, 11], [-110, -340, 8], [70, -462, 7]]) el('circle', { cx: x, cy: y, r, fill: spot }, head);
      P.face = Face(head, { e1: [-56, -330], e2: [56, -330], rx: 32, ry: 38, pr: 13, skin, lidc: skin, iris: '#d9a521', m: [0, -238], mw: 104, k: 1.2, bgap: 12, bw: 11 });
      // kính một mắt
      el('circle', { cx: 56, cy: -330, r: 46, fill: 'none', stroke: '#e0b43a', 'stroke-width': 8 }, head);
      el('circle', { cx: 56, cy: -330, r: 46, fill: '#fff', 'fill-opacity': .12, stroke: INK, 'stroke-width': 3 }, head);
      el('path', { d: 'M100,-316 Q130,-260 112,-200', fill: 'none', stroke: '#e0b43a', 'stroke-width': 4, 'stroke-dasharray': '3 7', 'stroke-linecap': 'round' }, head);
      // mũ chóp + dải chuối
      P.hat = grp(head, `<g transform="translate(10 -488) rotate(8)">
        <path d="M-72,0 L-64,-140 Q0,-150 64,-140 L72,0Z" fill="#1d1a22" stroke="${INK}" stroke-width="${SW}" stroke-linejoin="round"/>
        <path d="M-70,-12 L-68,-40 Q0,-48 68,-40 L70,-12 Q0,-20 -70,-12Z" fill="#e0b43a" stroke="${INK}" stroke-width="3"/>
        <path d="M-10,-36 Q8,-34 18,-20 Q2,-26 -12,-20Z" fill="#ffd23f" stroke="${INK}" stroke-width="2.5"/>
        <ellipse cx="0" cy="2" rx="118" ry="20" fill="#1d1a22" stroke="${INK}" stroke-width="${SW}"/>
        <path d="M-40,-128 Q-20,-134 -8,-132" stroke="#4b4655" stroke-width="7" fill="none" stroke-linecap="round"/></g>`);
    });
    // xúc tu: đa giác thuôn dọc theo đường cong bậc ba
    function bez(p0, p1, p2, p3, u) {
      const a = 1 - u;
      return [a * a * a * p0[0] + 3 * a * a * u * p1[0] + 3 * a * u * u * p2[0] + u * u * u * p3[0],
              a * a * a * p0[1] + 3 * a * a * u * p1[1] + 3 * a * u * u * p2[1] + u * u * u * p3[1]];
    }
    P.extra = (t, s) => {
      const inv = 1 / s.sc;
      P.tent.forEach((tn, i) => {
        // mục tiêu từ toạ độ lớp → toạ độ riêng
        const lx = (tn.wx - s.x) * inv * s.flip, ly = (tn.wy - s.y + s.jump) * inv;
        const tip = [T.lerp(tn.rest[0], lx, tn.reach), T.lerp(tn.rest[1], ly, tn.reach)];
        const wob = Math.sin(t * 2.1 + i * 1.3) * 26, wob2 = Math.cos(t * 1.7 + i) * 30;
        const p0 = tn.base, p3 = tip;
        const p1 = [p0[0] + (p0[0]) * .35 + wob, p0[1] + 110];
        const p2 = [p3[0] - (p3[0] - p0[0]) * .25 + tn.curl * 50 * (1 - tn.reach * .6) + wob2, p3[1] - 60 + wob * .6];
        const L = [], R = [], NS = 22, w0 = 34, w1 = 7;
        for (let k = 0; k <= NS; k++) {
          const u = k / NS, p = bez(p0, p1, p2, p3, u), q = bez(p0, p1, p2, p3, Math.min(1, u + .02)), r = bez(p0, p1, p2, p3, Math.max(0, u - .02));
          let dx = q[0] - r[0], dy = q[1] - r[1]; const d = Math.hypot(dx, dy) || 1; dx /= d; dy /= d;
          const w = T.lerp(w0, w1, u);
          L.push([p[0] - dy * w, p[1] + dx * w]); R.push([p[0] + dy * w, p[1] - dx * w]);
        }
        const pts = L.concat(R.reverse());
        const e = P.tentEl[i];
        e.path.setAttribute('d', 'M' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L') + 'Z');
        e.dots.forEach((c, j) => { const u = .3 + j * .13, p = L[Math.round(u * NS)], m = bez(p0, p1, p2, p3, u); c.setAttribute('cx', ((p[0] + m[0]) / 2).toFixed(1)); c.setAttribute('cy', ((p[1] + m[1]) / 2).toFixed(1)); c.setAttribute('r', (T.lerp(w0, w1, u) * .28).toFixed(1)); });
      });
    };
    P.reach = (i, wx, wy, t0, dur = .7) => { const tn = P.tent[i]; if (tn.reach === 0 && !tn._init) { tn.wx = wx; tn.wy = wy; tn._init = 1; } T.tw(tn, { wx, wy }, t0, dur * .5, 'out'); return T.tw(tn, { reach: 1 }, t0, dur, 'back'); };
    P.release = (i, t0, dur = .7) => T.tw(P.tent[i], { reach: 0 }, t0, dur, 'io');
    return P;
  };

  // =====================================================================
  // KIỂU NGƯỜI QUE (window.STYLE = 'stick') — cùng nét skill stick-figure: đầu tròn trắng to có bóng,
  // tay chân nét mực dày, thân hạt đậu màu (có sọc tuỳ chọn), bóng chân. Cùng API/trạng thái với human/george.
  // Gốc = giữa hai bàn chân, cao ≈ 385 (đầu r = 76).
  // =====================================================================
  const HEAD = '#f6f2ea', HEAD_SH = '#dcd5ca';
  function stickRig(parent, id, o, extra) {
    return Puppet(parent, id, o.state || {}, P => {
      const g = P.bodyG;
      el('ellipse', { cx: 0, cy: 2, rx: 80, ry: 14, fill: 'rgba(40,20,30,.22)' }, g);
      P.hipL = [-22, -122]; P.hipR = [22, -122]; P.shL = [-40, -212]; P.shR = [40, -212];
      P.legL = limb(g, 118, INK, 2); P.legR = limb(g, 118, INK, 2);
      for (const L of [P.legL, P.legR]) el('ellipse', { cx: 8, cy: 120, rx: 17, ry: 9, fill: INK }, L.g);
      P.armL = limb(g, 104, INK, 2, { r: 12, c: INK });
      P.armR = limb(g, 104, INK, 2, { r: 12, c: INK });
      const body = el('g', {}, g); g.insertBefore(body, P.armL.g);
      const cid = T.uid('torso');
      const torso = 'M-50,-208 Q-50,-248 -10,-248 L10,-248 Q50,-248 50,-208 L50,-150 Q50,-108 2,-108 L-2,-108 Q-50,-108 -50,-150Z';
      el('path', { d: torso }, el('clipPath', { id: cid }, T.defs));
      el('path', { d: torso, fill: o.topc || '#e0392f' }, body);
      const inside = el('g', { 'clip-path': `url(#${cid})` }, body);
      if (o.stripe) for (let i = 0; i < 6; i++) el('rect', { x: -60, y: -234 + i * 28, width: 120, height: 14, fill: o.stripe }, inside);
      if (o.sash) { el('path', { d: 'M-60,-250 L-34,-250 L60,-130 L60,-104Z', fill: o.sash[0] }, inside); el('path', { d: 'M-50,-250 L-42,-250 L60,-120 L60,-112Z', fill: o.sash[1] }, inside); }
      if (o.tie) el('path', { d: 'M-7,-248 L7,-248 L10,-196 L0,-184 L-10,-196Z', fill: o.tie, stroke: INK, 'stroke-width': 3 }, inside);
      if (o.belt !== false && o.top !== 'tunic') { el('rect', { x: -60, y: -140, width: 120, height: 14, fill: '#4a2c1c' }, inside); el('rect', { x: -9, y: -141, width: 18, height: 16, fill: '#e8c04a' }, inside); }
      el('path', { d: 'M20,-248 Q50,-248 50,-208 L50,-150 Q50,-108 2,-108 L14,-108 Q38,-120 36,-160Z', fill: 'rgba(0,0,0,.18)' }, inside);
      el('path', { d: torso, fill: 'none', stroke: INK, 'stroke-width': 7, 'stroke-linejoin': 'round' }, body);
      if (extra && extra.body) extra.body(body);
      const head = el('g', { transform: 'translate(0 -306)' }, g); P.head = head;
      const hid = T.uid('head');
      el('circle', { cx: 0, cy: 0, r: 76 }, el('clipPath', { id: hid }, T.defs));
      el('circle', { cx: 0, cy: 0, r: 76, fill: HEAD }, head);
      el('path', { d: 'M0,-80 A80,80 0 1,1 0,80 A78,78 0 1,0 0,-80Z', fill: HEAD_SH, transform: 'translate(-18 -16)', 'clip-path': `url(#${hid})` }, head);
      if (o.blush !== false) { el('ellipse', { cx: -40, cy: 24, rx: 14, ry: 8, fill: 'rgba(240,120,120,.35)' }, head); el('ellipse', { cx: 40, cy: 24, rx: 14, ry: 8, fill: 'rgba(240,120,120,.35)' }, head); }
      el('circle', { cx: 0, cy: 0, r: 76, fill: 'none', stroke: INK, 'stroke-width': 7 }, head);
      P.face = Face(head, { e1: [-29, -2], e2: [29, -2], rx: 17, ry: 17, pr: 8, skin: HEAD, lidc: HEAD, m: [0, 34], mw: 36, k: .6, bgap: 9, bw: 6, esw: 5 });
      const hs = el('g', { transform: 'scale(1.22)' }, head);
      if (o.mustache) el('path', { d: 'M-24,25 Q-12,14 0,21 Q12,14 24,25 Q12,31 0,25 Q-12,31 -24,25Z', fill: INK }, hs);
      if (o.beard) el('path', { d: 'M-52,18 Q-46,62 0,64 Q46,62 52,18 Q30,48 0,46 Q-30,48 -52,18Z', fill: o.hairc || INK, stroke: INK, 'stroke-width': 3 }, hs);
      if (o.shades) el('path', { d: 'M-44,-16 L-4,-16 L-8,8 L-40,8Z M4,-16 L44,-16 L40,8 L8,8Z M-4,-12 L4,-12', fill: '#111', stroke: INK, 'stroke-width': 3 }, hs);
      if (o.hair === 'long' || o.hair === 'bun' || o.hair === 'slick') {
        const HAIR = { slick: 'M-60,-10 Q-62,-64 0,-64 Q62,-64 60,-10 Q50,-40 10,-44 Q-30,-46 -60,-10Z', long: 'M-62,2 Q-66,-64 0,-64 Q66,-64 62,2 Q50,-36 0,-40 Q-50,-36 -62,2Z', bun: 'M-60,-10 Q-62,-64 0,-64 Q62,-64 60,-10 Q52,-38 0,-42 Q-52,-38 -60,-10Z M-20,-66 a20,18 0 1,1 40,0 a20,18 0 1,1 -40,0Z' };
        el('path', { d: HAIR[o.hair], fill: o.hairc || INK, stroke: INK, 'stroke-width': 3 }, hs);
      }
      const HAT = {
        straw: `<ellipse cx="0" cy="-40" rx="100" ry="20" fill="${o.hatc || '#e3c27a'}" stroke="${INK}" stroke-width="5"/><path d="M-50,-42 Q-48,-96 0,-98 Q48,-96 50,-42Z" fill="${o.hatc || '#e3c27a'}" stroke="${INK}" stroke-width="5"/><path d="M-49,-52 Q0,-44 49,-52 L49,-62 Q0,-54 -49,-62Z" fill="#b5452e"/>`,
        fedora: `<ellipse cx="0" cy="-44" rx="88" ry="15" fill="${o.hatc || '#3d3a36'}" stroke="${INK}" stroke-width="5"/><path d="M-54,-46 Q-56,-108 -6,-104 L0,-94 L6,-104 Q56,-108 54,-46Z" fill="${o.hatc || '#3d3a36'}" stroke="${INK}" stroke-width="5"/><rect x="-54" y="-62" width="108" height="14" fill="#111"/>`,
        cap: `<path d="M-60,-30 Q-60,-86 0,-86 Q60,-86 60,-30Z" fill="${o.hatc || '#6b7a8f'}" stroke="${INK}" stroke-width="5"/><path d="M20,-34 L96,-30 Q90,-18 20,-20Z" fill="${o.hatc || '#6b7a8f'}" stroke="${INK}" stroke-width="5"/>`,
        band: `<path d="M-63,-26 Q0,-44 63,-26 L62,-12 Q0,-30 -62,-12Z" fill="${o.hatc || '#c0392b'}" stroke="${INK}" stroke-width="4"/>`,
      };
      if (o.hat) grp(hs, HAT[o.hat]);
      if (extra && extra.head) extra.head(head);
    });
  }
  if (T.STYLE === 'stick') {
    const stripeFor = { shirt: '#f6f1e8' };
    C.human = (parent, id, o = {}) => stickRig(parent, id, Object.assign({}, o, {
      topc: o.top === 'tunic' ? (o.topc || '#a7643a') : (o.topc || '#e0392f'),
      stripe: o.top === 'shirt' ? stripeFor.shirt : null,
    }));
    C.george = (parent, id = 'george', o = {}) => {
      const P = stickRig(parent, id, { state: o.state, topc: '#ffd23f', hat: 'fedora', hatc: '#8a6440', belt: false }, {
        body: b => { b.insertAdjacentHTML('beforeend', `<path d="M0,-230 L-30,-244 L-30,-214Z M0,-230 L30,-244 L30,-214Z" fill="#b5452e" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/><circle cx="0" cy="-230" r="7" fill="#8e3322" stroke="${INK}" stroke-width="3"/><path d="M-30,-196 Q-36,-150 -22,-118" fill="none" stroke="#efb21a" stroke-width="10" stroke-linecap="round"/>`); },
      });
      if (o.glass) P.hold('R', `<g transform="rotate(-30)"><rect x="-6" y="0" width="12" height="56" rx="5" fill="#5b3a22" stroke="${INK}" stroke-width="5"/><circle cx="0" cy="-32" r="36" fill="#cdeaf7" fill-opacity=".55" stroke="#9aa3ab" stroke-width="11"/><circle cx="0" cy="-32" r="36" fill="none" stroke="${INK}" stroke-width="5"/></g>`, 'translate(0 -8)');
      return P;
    };
  }
})();
