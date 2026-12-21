/* Shared Kurzgesagt-style flat vector design system (KZ) & recurring cast for "The Banana Wars" (1920x1080).
   Lineless geometric shapes, deep saturated palettes, consistent right-side key light with left shadow crescent,
   soft glow halos, twinkling cosmic/atmospheric sparkles, and bright rounded pill tags. */
(function () {
  const NS = 'http://www.w3.org/2000/svg';
  const KZ = window.KZ = {};
  let uid = 0;
  const id = (p = 'kz') => p + (++uid);

  // Palette themes: [top, mid, bot, haze, starA, starB]
  KZ.THEMES = {
    cosmos:  ['#140c3f', '#0c0830', '#26103f', '#4424a8', '#7566e0', '#e0daff'],
    teal:    ['#072038', '#0c304f', '#124a5e', '#1c7ea8', '#52b8db', '#d6f6ff'],
    emerald: ['#062429', '#0b3838', '#144f42', '#1f9978', '#5be0b5', '#d9fff1'],
    crimson: ['#200a2e', '#381038', '#54183b', '#a82252', '#e06694', '#ffd6e6'],
    dusk:    ['#180e3d', '#341852', '#612554', '#b54663', '#f08aa3', '#ffe5cc'],
    slate:   ['#0b132e', '#142047', '#202b59', '#3b58ab', '#7795e6', '#dce6ff'],
  };

  KZ.PAL = {
    pink: '#ff3d6e', blue: '#2f8cff', mint: '#3cf2a0', gold: '#ffc93b',
    violet: '#8d7dff', orange: '#ff7a3d', cyan: '#2fc6c9', purple: '#9b4dff',
    red: '#ff4757', cream: '#fff6de', navy: '#130b36', shadow: '#130b38',
  };

  /* Inject shared SVG filters & theme gradients into T.defs once per page */
  KZ.initDefs = () => {
    if (!window.T || !T.defs || KZ._defsReady) return;
    KZ._defsReady = true;
    const h = [
      `<filter id="kz-glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="16"/></filter>`,
      `<filter id="kz-glow-sm" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter>`,
      `<filter id="kz-shadow" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="#08041c" flood-opacity="0.45"/></filter>`,
    ];
    for (const [k, [c0, c1, c2, hz]] of Object.entries(KZ.THEMES)) {
      h.push(`<linearGradient id="kzg-${k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${c0}"/><stop offset=".55" stop-color="${c1}"/><stop offset="1" stop-color="${c2}"/></linearGradient>`);
      h.push(`<radialGradient id="kzh-${k}" cx=".58" cy=".46" r=".62"><stop offset="0" stop-color="${hz}" stop-opacity=".46"/><stop offset="1" stop-color="${hz}" stop-opacity="0"/></radialGradient>`);
    }
    T.defs.innerHTML += h.join('');
  };

  /* Deterministic PRNG */
  KZ.rng = (seed = 11) => {
    let s = seed | 0;
    return () => {
      s = (s + 0x6D2B79F5) | 0;
      let t = Math.imul(s ^ (s >>> 15), 1 | s);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };

  /* Deep saturated Kurzgesagt backdrop + radial haze + twinkling dots & 4-point sparkles */
  KZ.backdrop = (layer, theme = 'cosmos', seed = 11, starCount = 70) => {
    KZ.initDefs();
    const th = KZ.THEMES[theme] || KZ.THEMES.cosmos;
    T.grp(layer, `<rect x="-600" y="-400" width="3120" height="1880" fill="url(#kzg-${theme})"/>` +
      `<rect x="-600" y="-400" width="3120" height="1880" fill="url(#kzh-${theme})"/>`);
    const rnd = KZ.rng(seed);
    const sg = T.el('g', {}, layer);
    const twinklers = [];
    for (let i = 0; i < starCount; i++) {
      const x = -120 + rnd() * 2160, y = -60 + rnd() * 940;
      const r = rnd() < .82 ? 1.4 + rnd() * 2.4 : 3.2 + rnd() * 1.8;
      const base = .28 + rnd() * .55;
      const c = T.el('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: r.toFixed(1), fill: rnd() < .55 ? th[4] : th[5], opacity: base.toFixed(2) }, sg);
      if (i % 4 === 0) twinklers.push({ el: c, base, sp: 1.5 + rnd() * 2.2, ph: rnd() * 6.28 });
    }
    for (let i = 0; i < 12; i++) {
      const x = 60 + rnd() * 1800, y = 40 + rnd() * 780, s = 7 + rnd() * 8;
      const p = T.el('path', {
        d: `M${x},${y - s} Q${x},${y} ${x + s},${y} Q${x},${y} ${x},${y + s} Q${x},${y} ${x - s},${y} Q${x},${y} ${x},${y - s}Z`,
        fill: th[5], opacity: '0.65'
      }, sg);
      twinklers.push({ el: p, base: .65, sp: 1.8 + rnd() * 1.6, ph: rnd() * 6.28 });
    }
    T.drive(t => {
      for (const twk of twinklers) {
        const op = Math.max(.08, twk.base * (.55 + .45 * Math.sin(t * twk.sp + twk.ph)));
        twk.el.setAttribute('opacity', op.toFixed(2));
      }
    });
    return sg;
  };

  /* Layered flat vector hills & ground (lit from right, lineless) */
  KZ.hills = (c1 = '#1f2359', c2 = '#2c2f70', y = 780) =>
    `<path d="M-600,1400 L-600,${y} Q-120,${y - 130} 360,${y - 20} T1320,${y - 35} T2520,${y - 15} L2520,1400Z" fill="${c1}"/>` +
    `<path d="M-600,1400 L-600,${y + 55} Q160,${y - 45} 740,${y + 45} T1840,${y + 20} T2520,${y + 55} L2520,1400Z" fill="${c2}"/>`;

  KZ.ground = (topC = '#21265c', deepC = '#14173d', y = 830, x0 = -600, w = 3120) =>
    `<rect x="${x0}" y="${y}" width="${w}" height="650" fill="${deepC}"/>` +
    `<rect x="${x0}" y="${y}" width="${w}" height="24" rx="12" fill="${topC}"/>`;

  KZ.waves = (c1 = '#176999', c2 = '#228bc4', y = 825, x0 = -600, w = 3120) => {
    let p1 = `M${x0},1400 L${x0},${y}`, p2 = `M${x0},1400 L${x0},${y + 34}`;
    for (let x = x0; x < x0 + w; x += 140) {
      p1 += ` Q${x + 35},${y - 20} ${x + 70},${y} T${x + 140},${y}`;
      p2 += ` Q${x + 35},${y + 18} ${x + 70},${y + 34} T${x + 140},${y + 34}`;
    }
    return `<path d="${p1} L${x0 + w},1400Z" fill="${c1}"/><path d="${p2} L${x0 + w},1400Z" fill="${c2}" opacity=".75"/>`;
  };

  /* Glowing Kurzgesagt sun/orb */
  KZ.orb = (r = 90, col = '#ffc93b', halo = '#ff7a3d') =>
    `<circle r="${r * 1.45}" fill="${halo}" opacity=".35" filter="url(#kz-glow)"/>` +
    `<circle r="${r}" fill="${col}"/>` +
    `<circle cx="${r * .28}" cy="${-r * .28}" r="${r * .26}" fill="#fff" opacity=".28"/>`;

  /* Kurzgesagt planet / globe (lit from right, shadow crescent on left, soft glow halo) */
  KZ.planet = (r = 120, base = '#2f8cff', patch = '#3cf2a0', opts = {}) => {
    const cid = id('pl');
    const bands = opts.bands
      ? opts.bands.map((c, i) => `<rect x="${-r}" y="${-r + i * (2 * r / opts.bands.length)}" width="${2 * r}" height="${2 * r / opts.bands.length * .65}" fill="${c}" opacity=".78"/>`).join('')
      : `<ellipse cx="${-r * .28}" cy="${-r * .18}" rx="${r * .46}" ry="${r * .3}" fill="${patch}" opacity=".9"/>` +
        `<ellipse cx="${r * .32}" cy="${r * .22}" rx="${r * .38}" ry="${r * .28}" fill="${patch}" opacity=".9"/>` +
        `<ellipse cx="${r * .1}" cy="${-r * .52}" rx="${r * .28}" ry="${r * .16}" fill="${patch}" opacity=".9"/>`;
    return `<g>` +
      `<defs><clipPath id="${cid}"><circle r="${r}"/></clipPath></defs>` +
      `<circle r="${r * 1.18}" fill="${base}" opacity=".42" filter="url(#kz-glow)"/>` +
      (opts.rings ? `<ellipse rx="${r * 2.0}" ry="${r * .38}" fill="none" stroke="#ffd885" stroke-width="${r * .18}" opacity=".82" transform="rotate(-14)"/>` : '') +
      `<g clip-path="url(#${cid})">` +
        `<circle r="${r}" fill="${base}"/>${bands}` +
        `<ellipse cx="${-r * .56}" cy="0" rx="${r * 1.02}" ry="${r * 1.25}" fill="#140c3f" opacity=".52"/>` +
        `<circle cx="${r * .35}" cy="${-r * .36}" r="${r * .24}" fill="#fff" opacity=".2" filter="url(#kz-glow-sm)"/>` +
      `</g>` +
      (opts.rings ? `<path d="M${-r * 2.0},0 A${r * 2.0},${r * .38} 0 0 0 ${r * 2.0},0" fill="none" stroke="#ffe7ad" stroke-width="${r * .18}" opacity=".95" transform="rotate(-14)"/>` : '') +
    `</g>`;
  };

  /* Bright rounded Kurzgesagt pill label (auto-sized with generous padding, zero clipping) */
  KZ.pill = (text, bg = '#2f8cff', fg = '#fff', size = 34, rot = 0) => {
    const clean = String(text).trim();
    const w = Math.max(150, clean.length * size * .64 + 64);
    const h = size + 30;
    return `<g transform="rotate(${rot})" filter="url(#kz-shadow)">` +
      `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="${h / 2}" fill="${bg}"/>` +
      `<rect x="${-w / 2 + 8}" y="${-h / 2 + 4}" width="${w - 16}" height="${h * .32}" rx="${h / 4}" fill="#fff" opacity=".16"/>` +
      `<text x="0" y="${size * .35}" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="${size}" fill="${fg}" letter-spacing=".5">${clean}</text>` +
    `</g>`;
  };

  /* Hero payoff badge pill with circular icon on left (like Kurzgesagt #big) */
  KZ.heroTag = (icon = '★', text = '', bg = '#ff3d6e', badgeBg = '#ffc93b', badgeFg = '#210d42', size = 38, rot = -2) => {
    const clean = String(text).trim();
    const fg = (bg === '#3cf2a0' || bg === '#ffc93b' || bg === '#ffd447') ? '#130b36' : '#fff';
    const h = size + 36, r = (h - 16) / 2;
    const w = Math.max(240, clean.length * size * .68 + h + 78);
    const icX = -w / 2 + r + 12;
    return `<g transform="rotate(${rot})" filter="url(#kz-shadow)">` +
      `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="${h / 2}" fill="${bg}"/>` +
      `<circle cx="${icX}" cy="0" r="${r}" fill="${badgeBg}"/>` +
      `<text x="${icX}" y="${size * .31}" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="${size * .82}" fill="${badgeFg}">${icon}</text>` +
      `<text x="${r * .78}" y="${size * .35}" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="${size}" fill="${fg}">${clean}</text>` +
    `</g>`;
  };

  /* Sleek translucent dark Kurzgesagt info card (for stats, comparisons, dates) */
  KZ.card = (w = 460, h = 280, accent = '#2f8cff', title = '', bodySvg = '') => {
    const tfg = (accent === '#3cf2a0' || accent === '#ffc93b' || accent === '#ffd447') ? '#130b36' : '#fff';
    return `<g filter="url(#kz-shadow)">` +
      `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="${h}" rx="28" fill="#181242" fill-opacity=".92"/>` +
      `<rect x="${-w / 2}" y="${-h / 2}" width="${w}" height="64" rx="28" fill="${accent}"/>` +
      `<rect x="${-w / 2}" y="${-h / 2 + 32}" width="${w}" height="32" fill="${accent}"/>` +
      `<rect x="${-w / 2 + 2}" y="${-h / 2 + 2}" width="${w - 4}" height="${h - 4}" rx="26" fill="none" stroke="${accent}" stroke-width="3" opacity=".55"/>` +
      (title ? `<text x="0" y="${-h / 2 + 44}" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="28" fill="${tfg}" letter-spacing="1.5">${title}</text>` : '') +
      bodySvg +
    `</g>`;
  };

  /* =================== KURZGESAGT RECURRING CHARACTERS (LINELESS GEOMETRIC) =================== */
  /* 1. Narrator — George (Kurzgesagt Banana Explorer, only one who lip-syncs) */
  KZ.narrator = (parent, cid, st0 = {}) => {
    const root = T.el('g', {}, parent);
    const s = Object.assign({ x: 320, y: 950, sc: 1, flip: 1, rot: 0, op: 1, expr: 'happy', look: 0, talk: 0, aL: 25, aR: 35 }, st0);
    const g = T.el('g', {}, root);
    const clip = id('ng');
    g.innerHTML =
      `<defs><clipPath id="${clip}"><path d="M-64,-180 C-76,-95 -68,-10 -48,18 C-28,46 28,46 48,18 C68,-10 76,-95 64,-180 C52,-250 28,-285 0,-292 C-28,-285 -52,-250 -64,-180Z"/></clipPath></defs>` +
      `<ellipse cx="0" cy="48" rx="68" ry="16" fill="#090524" opacity=".45"/>` +
      // Legs
      `<rect x="-34" y="18" width="22" height="34" rx="11" fill="#2e225c"/>` +
      `<rect x="12" y="18" width="22" height="34" rx="11" fill="#2e225c"/>` +
      `<ellipse cx="-24" cy="48" rx="20" ry="10" fill="#ff7a3d"/>` +
      `<ellipse cx="24" cy="48" rx="20" ry="10" fill="#ff7a3d"/>` +
      // Left & Right rounded arms
      `<g class="aL" transform="translate(-56 -110)"><rect x="-46" y="-12" width="54" height="24" rx="12" fill="#e6a825"/><circle cx="-46" cy="0" r="14" fill="#ffc93b"/></g>` +
      `<g class="aR" transform="translate(56 -110)"><rect x="-8" y="-12" width="54" height="24" rx="12" fill="#ffd952"/><circle cx="46" cy="0" r="14" fill="#ffe680"/></g>` +
      // Glowing banana body lit from right
      `<ellipse cx="0" cy="-135" rx="95" ry="165" fill="#ffc93b" opacity=".2" filter="url(#kz-glow)"/>` +
      `<g clip-path="url(#${clip})">` +
        `<rect x="-100" y="-310" width="200" height="370" fill="#ffd447"/>` +
        `<path d="M-100,-310 L-10,-310 C-38,-210 -40,-80 -8,60 L-100,60Z" fill="#e6a422"/>` +
        `<ellipse cx="36" cy="-190" rx="16" ry="52" fill="#fff6cc" opacity=".48"/>` +
      `</g>` +
      // Bowtie
      `<g transform="translate(0 -52)"><path d="M-24,-13 L0,0 L-24,13Z M24,-13 L0,0 L24,13Z" fill="#ff3d6e"/><circle r="7" fill="#ffc93b"/></g>` +
      // Explorer Hat (clean lineless geometric)
      `<g transform="translate(0 -276)">` +
        `<ellipse cx="0" cy="8" rx="76" ry="16" fill="#291f5c"/>` +
        `<path d="M-46,6 C-44,-44 -28,-62 0,-62 C28,-62 44,-44 46,6Z" fill="#3b2f80"/>` +
        `<path d="M-46,6 C-44,-44 -28,-62 0,-62 L-8,6Z" fill="#241b52"/>` +
        `<rect x="-45" y="-10" width="90" height="14" rx="5" fill="#ff3d6e"/>` +
      `</g>` +
      // Cute Expressive Eyes (ALWAYS crisp pupils + catchlights!)
      `<g class="eyes" transform="translate(0 -168)">` +
        `<circle cx="-24" cy="0" r="20" fill="#fff"/><circle cx="24" cy="0" r="20" fill="#fff"/>` +
        `<g class="pup">` +
          `<circle cx="-22" cy="0" r="10.5" fill="#17103b"/><circle cx="-18" cy="-4" r="3.8" fill="#fff"/>` +
          `<circle cx="26" cy="0" r="10.5" fill="#17103b"/><circle cx="30" cy="-4" r="3.8" fill="#fff"/>` +
        `</g>` +
        `<path class="bL" d="M-40,-26 Q-24,-34 -8,-26" fill="none" stroke="#3b2615" stroke-width="5.5" stroke-linecap="round"/>` +
        `<path class="bR" d="M8,-26 Q24,-34 40,-26" fill="none" stroke="#3b2615" stroke-width="5.5" stroke-linecap="round"/>` +
      `</g>` +
      // Mouth
      `<g class="mouth" transform="translate(0 -112)"><path class="ms" d="M-20,0 Q0,18 20,0" fill="none" stroke="#3b2615" stroke-width="6" stroke-linecap="round"/><ellipse class="mo" cx="0" cy="4" rx="14" ry="0" fill="#5e1b33"/></g>`;

    const aL = g.querySelector('.aL'), aR = g.querySelector('.aR');
    const pup = g.querySelector('.pup'), bL = g.querySelector('.bL'), bR = g.querySelector('.bR');
    const ms = g.querySelector('.ms'), mo = g.querySelector('.mo'), eyes = g.querySelector('.eyes');
    const ph = T.hash(cid || 'g') * 6.28;
    T.drive(t => {
      if (s.op <= .001 || s.sc <= .001) { root.setAttribute('display', 'none'); return; }
      root.setAttribute('display', 'inline');
      root.setAttribute('opacity', s.op.toFixed(3));
      const bob = Math.sin(t * 2.4 + ph) * 5;
      root.setAttribute('transform', `translate(${s.x.toFixed(1)} ${(s.y + bob).toFixed(1)}) rotate(${s.rot.toFixed(1)}) scale(${(s.sc * s.flip).toFixed(3)} ${s.sc.toFixed(3)})`);
      const sw = Math.sin(t * 2.2 + ph) * 6;
      aL.setAttribute('transform', `translate(-56 -110) rotate(${(s.aL - 30 + sw).toFixed(1)})`);
      aR.setAttribute('transform', `translate(56 -110) rotate(${(-s.aR + 30 - sw).toFixed(1)})`);
      pup.setAttribute('transform', `translate(${(s.look * 5).toFixed(1)} 0)`);
      const blink = ((t + ph) % 3.9) < 0.11;
      eyes.setAttribute('transform', `translate(0 -168) scale(1 ${blink ? 0.12 : 1})`);
      if (s.expr === 'worried' || s.expr === 'sad') {
        bL.setAttribute('d', 'M-40,-20 Q-24,-28 -8,-30'); bR.setAttribute('d', 'M8,-30 Q24,-28 40,-20');
      } else if (s.expr === 'thinking') {
        bL.setAttribute('d', 'M-40,-24 Q-24,-28 -8,-24'); bR.setAttribute('d', 'M8,-34 Q24,-40 40,-30');
      } else {
        bL.setAttribute('d', 'M-40,-26 Q-24,-34 -8,-26'); bR.setAttribute('d', 'M8,-26 Q24,-34 40,-26');
      }
      const env = s.talk ? T.env(t) : 0;
      if (env > .08) {
        ms.setAttribute('display', 'none'); mo.setAttribute('display', 'inline');
        mo.setAttribute('ry', (4 + env * 13).toFixed(1));
      } else {
        ms.setAttribute('display', 'inline'); mo.setAttribute('display', 'none');
        ms.setAttribute('d', (s.expr === 'worried' || s.expr === 'sad') ? 'M-18,8 Q0,-6 18,8' : 'M-20,0 Q0,18 20,0');
      }
    });
    return { root, s };
  };

  /* 2. El Pulpo — Kurzgesagt Purple Octopus (United Fruit) */
  KZ.octopus = (parent, cid, st0 = {}) => {
    const root = T.el('g', {}, parent);
    const s = Object.assign({ x: 960, y: 680, sc: 1, rot: 0, op: 1, expr: 'smug' }, st0);
    const g = T.el('g', {}, root);
    const clip = id('oc');
    const tents = [-190, -120, -52, 52, 120, 190].map((tx, i) =>
      `<path class="t${i}" d="M${tx * .42},0 Q${tx * .9},95 ${tx},140" fill="none" stroke="${i < 3 ? '#7732d1' : '#9b4dff'}" stroke-width="34" stroke-linecap="round"/>`
    ).join('');
    g.innerHTML =
      `<defs><clipPath id="${clip}"><ellipse cx="0" cy="-85" rx="145" ry="135"/></clipPath></defs>` +
      `<circle cx="0" cy="-85" r="195" fill="#9b4dff" opacity=".28" filter="url(#kz-glow)"/>` +
      `<g class="tents">${tents}</g>` +
      `<g clip-path="url(#${clip})">` +
        `<ellipse cx="0" cy="-85" rx="145" ry="135" fill="#9b4dff"/>` +
        `<ellipse cx="-82" cy="-85" rx="110" ry="160" fill="#6424b8"/>` +
        `<ellipse cx="64" cy="-145" rx="28" ry="44" fill="#d9b3ff" opacity=".32"/>` +
      `</g>` +
      // Sleek Top Hat
      `<g transform="translate(0 -208)">` +
        `<ellipse cx="0" cy="6" rx="115" ry="20" fill="#181038"/>` +
        `<rect x="-68" y="-110" width="136" height="114" rx="12" fill="#271c54"/>` +
        `<rect x="-68" y="-110" width="54" height="114" rx="12" fill="#181038"/>` +
        `<rect x="-68" y="-26" width="136" height="22" fill="#ffc93b"/>` +
      `</g>` +
      // Glowing eyes with pupils
      `<g transform="translate(0 -92)">` +
        `<circle cx="-46" cy="0" r="28" fill="#fff"/><circle cx="46" cy="0" r="28" fill="#fff"/>` +
        `<circle cx="-42" cy="2" r="14" fill="#170f38"/><circle cx="-37" cy="-4" r="5" fill="#fff"/>` +
        `<circle cx="50" cy="2" r="14" fill="#170f38"/><circle cx="55" cy="-4" r="5" fill="#fff"/>` +
        `<path d="M-74,-28 L-18,-14" stroke="#24114a" stroke-width="9" stroke-linecap="round"/>` +
        `<path d="M74,-28 L18,-14" stroke="#24114a" stroke-width="9" stroke-linecap="round"/>` +
      `</g>` +
      `<path d="M-36,-32 Q0,-12 36,-32" fill="none" stroke="#24114a" stroke-width="8" stroke-linecap="round"/>`;

    const tentEls = [0, 1, 2, 3, 4, 5].map(i => g.querySelector(`.t${i}`));
    const baseTx = [-190, -120, -52, 52, 120, 190];
    T.drive(t => {
      if (s.op <= .001 || s.sc <= .001) { root.setAttribute('display', 'none'); return; }
      root.setAttribute('display', 'inline');
      root.setAttribute('opacity', s.op.toFixed(3));
      const bob = Math.sin(t * 1.9) * 8;
      root.setAttribute('transform', `translate(${s.x.toFixed(1)} ${(s.y + bob).toFixed(1)}) rotate(${s.rot.toFixed(1)}) scale(${s.sc.toFixed(3)})`);
      tentEls.forEach((el, i) => {
        const tx = baseTx[i], w = Math.sin(t * 2.8 + i * 1.1) * 26;
        el.setAttribute('d', `M${(tx * .42).toFixed(1)},0 Q${(tx * .85 + w).toFixed(1)},85 ${(tx + w * 1.3).toFixed(1)},${(138 + Math.cos(t * 2.5 + i) * 14).toFixed(1)}`);
      });
    });
    return { root, s };
  };

  /* 3. Generic Kurzgesagt flat-vector rounded human (directional right light, crisp eyes+pupils, zero outline) */
  KZ.person = (parent, cid, opts = {}) => {
    const o = Object.assign({
      skin: '#e8ad82', skinS: '#c4865c', hair: 'short', hairc: '#251a38',
      top: '#2f8cff', topS: '#1d62bd', pants: '#1e2754', tie: null, sash: null, hat: null, hatc: '#261f4d', shades: false, mustache: false
    }, opts);
    const s = Object.assign({ x: 960, y: 950, sc: 1, flip: 1, rot: 0, op: 1, expr: 'neutral', aL: 25, aR: 25 }, opts.state || {});
    const root = T.el('g', {}, parent);
    const g = T.el('g', {}, root);
    const hc = id('hd'), tc = id('tp');

    let hairSvg = '';
    if (o.hair === 'long') hairSvg = `<path d="M-54,-245 C-62,-195 -64,-150 -48,-130 L48,-130 C64,-150 62,-195 54,-245 C44,-288 -44,-288 -54,-245Z" fill="${o.hairc}"/>`;
    else if (o.hair === 'bun') hairSvg = `<circle cx="0" cy="-292" r="24" fill="${o.hairc}"/><path d="M-52,-242 C-52,-285 52,-285 52,-242 Z" fill="${o.hairc}"/>`;
    else hairSvg = `<path d="M-50,-238 C-52,-286 52,-286 50,-238 C32,-254 -32,-254 -50,-238Z" fill="${o.hairc}"/>`;

    let hatSvg = '';
    if (o.hat === 'fedora') hatSvg = `<g transform="translate(0 -272)"><ellipse cx="0" cy="4" rx="68" ry="13" fill="${o.hatc}"/><path d="M-40,2 L-32,-42 L32,-42 L40,2Z" fill="${o.hatc}"/><rect x="-38" y="-12" width="76" height="10" fill="#ff3d6e" opacity=".85"/></g>`;
    else if (o.hat === 'straw') hatSvg = `<g transform="translate(0 -268)"><ellipse cx="0" cy="4" rx="76" ry="15" fill="#f5c75d"/><path d="M-42,2 C-40,-38 40,-38 42,2Z" fill="#ffd878"/><rect x="-41" y="-10" width="82" height="10" fill="#ff7a3d"/></g>`;
    else if (o.hat === 'cap') hatSvg = `<g transform="translate(0 -266)"><path d="M-48,4 C-48,-40 48,-40 48,4Z" fill="${o.hatc}"/><path d="M-10,0 L70,4 Q62,14 20,12 L-10,6Z" fill="${o.hatc}"/></g>`;
    else if (o.hat === 'band') hatSvg = `<rect x="-50" y="-258" width="100" height="15" rx="7" fill="${o.hatc}"/>`;

    const tieSvg = o.tie ? `<path d="M-9,-150 L9,-150 L13,-85 L0,-70 L-13,-85Z" fill="${o.tie}"/>` : '';
    const sashSvg = o.sash ? `<path d="M-50,-152 L50,-56 L36,-42 L-64,-138Z" fill="${o.sash[0]}"/><path d="M-44,-146 L44,-62" stroke="${o.sash[1]}" stroke-width="8"/>` : '';
    const eyeSvg = o.shades
      ? `<rect x="-42" y="-228" width="36" height="22" rx="8" fill="#140d33"/><rect x="6" y="-228" width="36" height="22" rx="8" fill="#140d33"/><rect x="-6" y="-221" width="12" height="5" fill="#140d33"/><rect x="-36" y="-224" width="14" height="5" rx="2" fill="#5b6ee1" opacity=".6"/><rect x="12" y="-224" width="14" height="5" rx="2" fill="#5b6ee1" opacity=".6"/>`
      : `<g class="eyes" transform="translate(0 -216)"><circle cx="-20" cy="0" r="14" fill="#fff"/><circle cx="20" cy="0" r="14" fill="#fff"/>` +
        `<circle cx="-18" cy="0" r="7.5" fill="#160f36"/><circle cx="-15" cy="-3" r="2.8" fill="#fff"/>` +
        `<circle cx="22" cy="0" r="7.5" fill="#160f36"/><circle cx="25" cy="-3" r="2.8" fill="#fff"/></g>`;

    g.innerHTML =
      `<defs><clipPath id="${hc}"><circle cx="0" cy="-215" r="50"/></clipPath><clipPath id="${tc}"><rect x="-56" y="-158" width="112" height="134" rx="34"/></clipPath></defs>` +
      `<ellipse cx="0" cy="48" rx="62" ry="14" fill="#080420" opacity=".45"/>` +
      // Legs
      `<rect x="-34" y="-34" width="26" height="82" rx="13" fill="${o.pants}"/>` +
      `<rect x="8" y="-34" width="26" height="82" rx="13" fill="${o.pants}"/>` +
      // Arms
      `<g class="aL" transform="translate(-52 -136)"><rect x="-12" y="-12" width="24" height="88" rx="12" fill="${o.topS}"/><circle cx="0" cy="76" r="13" fill="${o.skinS}"/></g>` +
      `<g class="aR" transform="translate(52 -136)"><rect x="-12" y="-12" width="24" height="88" rx="12" fill="${o.top}"/><circle cx="0" cy="76" r="13" fill="${o.skin}"/></g>` +
      // Torso (lit from right)
      `<g clip-path="url(#${tc})"><rect x="-56" y="-158" width="112" height="134" fill="${o.top}"/><rect x="-56" y="-158" width="44" height="134" fill="${o.topS}"/>${tieSvg}${sashSvg}</g>` +
      // Neck + Head
      `<rect x="-14" y="-176" width="28" height="26" rx="8" fill="${o.skinS}"/>` +
      (o.hair === 'long' ? hairSvg : '') +
      `<g clip-path="url(#${hc})"><circle cx="0" cy="-215" r="50" fill="${o.skin}"/><ellipse cx="-32" cy="-215" rx="38" ry="56" fill="${o.skinS}" opacity=".68"/></g>` +
      (o.hair !== 'long' ? hairSvg : '') +
      hatSvg + eyeSvg +
      `<path class="bL" d="M-33,-236 Q-20,-242 -8,-236" fill="none" stroke="${o.hairc}" stroke-width="4.5" stroke-linecap="round"/>` +
      `<path class="bR" d="M8,-236 Q20,-242 33,-236" fill="none" stroke="${o.hairc}" stroke-width="4.5" stroke-linecap="round"/>` +
      (o.mustache ? `<path d="M-20,-192 Q-8,-202 0,-194 Q8,-202 20,-192 Q10,-186 0,-190 Q-10,-186 -20,-192Z" fill="${o.hairc}"/>` : '') +
      `<path class="ms" d="M-14,-186 Q0,-176 14,-186" fill="none" stroke="#522c1d" stroke-width="4.5" stroke-linecap="round"/>`;

    const aL = g.querySelector('.aL'), aR = g.querySelector('.aR'), eyes = g.querySelector('.eyes');
    const bL = g.querySelector('.bL'), bR = g.querySelector('.bR'), ms = g.querySelector('.ms');
    const ph = T.hash(cid || 'p') * 6.28;
    T.drive(t => {
      if (s.op <= .001 || s.sc <= .001) { root.setAttribute('display', 'none'); return; }
      root.setAttribute('display', 'inline');
      root.setAttribute('opacity', s.op.toFixed(3));
      const bob = Math.sin(t * 2.1 + ph) * 3.5;
      root.setAttribute('transform', `translate(${s.x.toFixed(1)} ${(s.y + bob).toFixed(1)}) rotate(${s.rot.toFixed(1)}) scale(${(s.sc * s.flip).toFixed(3)} ${s.sc.toFixed(3)})`);
      const sw = Math.sin(t * 2.0 + ph) * 4;
      aL.setAttribute('transform', `translate(-52 -136) rotate(${(s.aL + sw).toFixed(1)})`);
      aR.setAttribute('transform', `translate(52 -136) rotate(${(-s.aR - sw).toFixed(1)})`);
      if (eyes) {
        const blink = ((t + ph) % 4.3) < 0.11;
        eyes.setAttribute('transform', `translate(0 -216) scale(1 ${blink ? 0.12 : 1})`);
      }
      if (s.expr === 'worried' || s.expr === 'sad') {
        bL.setAttribute('d', 'M-33,-231 Q-20,-237 -8,-240'); bR.setAttribute('d', 'M8,-240 Q20,-237 33,-231');
        ms.setAttribute('d', 'M-13,-180 Q0,-190 13,-180');
      } else if (s.expr === 'angry') {
        bL.setAttribute('d', 'M-33,-242 L-8,-232'); bR.setAttribute('d', 'M8,-232 L33,-242');
        ms.setAttribute('d', 'M-13,-182 Q0,-188 13,-182');
      } else if (s.expr === 'happy') {
        bL.setAttribute('d', 'M-33,-238 Q-20,-245 -8,-238'); bR.setAttribute('d', 'M8,-238 Q20,-245 33,-238');
        ms.setAttribute('d', 'M-16,-186 Q0,-172 16,-186');
      } else {
        bL.setAttribute('d', 'M-33,-236 Q-20,-240 -8,-236'); bR.setAttribute('d', 'M8,-236 Q20,-240 33,-236');
        ms.setAttribute('d', 'M-12,-184 L12,-184');
      }
    });
    return { root, s };
  };

  /* =================== KURZGESAGT FLAT-VECTOR PROPS =================== */
  KZ.bananaBunch = (c = '#ffd447', cs = '#e09f1f') =>
    `<g><rect x="-12" y="-12" width="24" height="24" rx="6" fill="#52b860"/>` +
    [-38, -19, 0, 19, 38].map((dx, i) => {
      const col = i < 2 ? cs : c;
      return `<path d="M${dx * .55},4 Q${dx * 1.45},68 ${dx * .85},112 Q${dx * .45},74 ${dx * .12},12Z" fill="${col}"/>`;
    }).join('') + `</g>`;

  KZ.singleBanana = (c = '#ffd447', cs = '#e09f1f') =>
    `<g><path d="M-95,30 Q-28,84 65,36 Q112,2 118,-48 Q92,-48 78,-22 Q24,28 -68,6 Q-90,4 -95,30Z" fill="${c}"/>` +
    `<path d="M-95,30 Q-28,84 65,36 Q20,50 -68,18Z" fill="${cs}" opacity=".75"/>` +
    `<rect x="106" y="-60" width="16" height="16" rx="4" fill="#6b5226"/></g>`;

  KZ.wildBanana = () =>
    `<g><path d="M-210,0 Q-155,-96 0,-102 Q155,-96 210,0 Q155,66 0,68 Q-155,66 -210,0Z" fill="#3bb56a"/>` +
    `<path d="M-210,0 Q-155,66 0,68 L-30,-102 Q-155,-96 -210,0Z" fill="#23824c" opacity=".6"/>` +
    `<path d="M-162,0 Q-120,-62 0,-66 Q120,-62 162,0 Q120,38 0,40 Q-120,38 -162,0Z" fill="#f7ebbd"/>` +
    [[-108,-6],[-64,12],[-20,-10],[24,10],[68,-8],[110,6],[-86,16],[46,-14]].map(([x,y]) =>
      `<circle cx="${x}" cy="${y}" r="14" fill="#2a1938"/><circle cx="${x+4}" cy="${y-4}" r="4" fill="#6c5280"/>`
    ).join('') + `</g>`;

  KZ.softBanana = (skin = '#ffd447') =>
    `<g><path d="M-210,0 Q-155,-96 0,-102 Q155,-96 210,0 Q155,66 0,68 Q-155,66 -210,0Z" fill="${skin}"/>` +
    `<path d="M-185,0 Q-136,-72 0,-78 Q136,-72 185,0 Q136,46 0,48 Q-136,46 -185,0Z" fill="#fff7d4"/>` +
    Array.from({ length: 9 }, (_, i) => `<circle cx="${-120 + i * 30}" cy="${i % 2 ? -6 : 6}" r="3.5" fill="#9e7f47" opacity=".7"/>`).join('') + `</g>`;

  KZ.palmTree = (h = 340, fruit = true, c = '#2cc982', cs = '#198f5c') => {
    const k = h / 340;
    const leaf = (rot, len, col) => `<g transform="translate(0 ${-270 * k}) rotate(${rot})"><path d="M0,0 Q${len * .55},${-48 * k} ${len},0 Q${len * .55},${24 * k} 0,10Z" fill="${col}"/></g>`;
    return `<g>` +
      `<path d="M-16,0 L-10,${-275 * k} L10,${-275 * k} L16,0Z" fill="#268757"/>` +
      `<path d="M-16,0 L-10,${-275 * k} L0,${-275 * k} L-2,0Z" fill="#185e3c"/>` +
      [[-158,178,cs],[-122,190,cs],[-82,162,c],[-32,188,c],[12,175,c],[48,145,c]].map(([r,l,col]) => leaf(r, l * k, col)).join('') +
      (fruit ? `<g transform="translate(0 ${-225 * k}) scale(${.85 * k})">${KZ.bananaBunch()}</g>` : '') +
    `</g>`;
  };

  KZ.wiltedPalm = (h = 340) => {
    const k = h / 340;
    const droop = (rot, len, col) => `<g transform="translate(0 ${-270 * k}) rotate(${rot})"><path d="M0,0 Q${len * .55},${-10 * k} ${len},${68 * k} Q${len * .45},${38 * k} 0,10Z" fill="${col}"/></g>`;
    return `<g><path d="M-15,0 L-10,${-275 * k} L10,${-275 * k} L15,0Z" fill="#6b5c42"/>` +
      [[-150,165,'#87723e'],[-115,175,'#9c8549'],[-30,175,'#b09753'],[20,165,'#a18948'],[60,150,'#87723e']].map(([r,l,col]) => droop(r, l * k, col)).join('') + `</g>`;
  };

  KZ.capitol = () =>
    `<g><rect x="-250" y="-12" width="500" height="22" rx="8" fill="#2c3569"/>` +
    `<rect x="-215" y="-165" width="430" height="155" rx="8" fill="#dce6ff"/>` +
    `<rect x="-215" y="-165" width="160" height="155" rx="8" fill="#b4c4eb"/>` +
    `<path d="M-235,-165 L0,-238 L235,-165Z" fill="#8fa3d9"/>` +
    `<path d="M-105,-215 C-105,-325 105,-325 105,-215Z" fill="#eaf0ff"/>` +
    `<path d="M-105,-215 C-105,-325 0,-325 -18,-215Z" fill="#b8c9f0"/>` +
    `<rect x="-6" y="-352" width="12" height="44" rx="4" fill="#ffc93b"/>` +
    [-160,-96,-32,32,96,160].map(x => `<rect x="${x - 13}" y="-152" width="26" height="138" rx="6" fill="${x < 0 ? '#9ab0e0' : '#fff'}"/>`).join('') + `</g>`;

  KZ.train = () =>
    `<g>` +
    // Flatcar loaded with glowing golden bananas
    `<rect x="65" y="-44" width="225" height="26" rx="8" fill="#3a2f6e"/>` +
    `<g transform="translate(120 -132) scale(.75)">${KZ.bananaBunch()}</g>` +
    `<g transform="translate(225 -132) scale(.75)">${KZ.bananaBunch()}</g>` +
    // Sleek geometric locomotive
    `<rect x="-175" y="-110" width="220" height="82" rx="18" fill="#ff3d6e"/>` +
    `<rect x="-175" y="-110" width="80" height="82" rx="18" fill="#c72652"/>` +
    `<rect x="-52" y="-176" width="95" height="92" rx="14" fill="#ff5c85"/>` +
    `<rect x="-34" y="-156" width="58" height="40" rx="8" fill="#82e6ff"/>` +
    `<rect x="-148" y="-162" width="32" height="58" rx="8" fill="#2c2459"/>` +
    `<circle cx="-132" cy="-188" r="22" fill="#e2dbff" opacity=".65"/><circle cx="-106" cy="-214" r="16" fill="#e2dbff" opacity=".45"/>` +
    [-132,-68,0,115,240].map(x => `<circle cx="${x}" cy="-14" r="22" fill="#1b143d"/><circle cx="${x}" cy="-14" r="9" fill="#ffc93b"/>`).join('') + `</g>`;

  KZ.ship = () =>
    `<g><path d="M-210,-16 L210,-16 L172,56 L-172,56Z" fill="#e6f0ff"/>` +
    `<path d="M-210,-16 L0,-16 L-28,56 L-172,56Z" fill="#b8cce8"/>` +
    `<path d="M-194,28 L194,28 L178,56 L-178,56Z" fill="#ff3d6e"/>` +
    `<rect x="-118" y="-96" width="210" height="82" rx="14" fill="#ffffff"/>` +
    `<rect x="-118" y="-96" width="75" height="82" rx="14" fill="#cfdcf2"/>` +
    `<rect x="18" y="-165" width="44" height="72" rx="8" fill="#ff7a3d"/>` +
    `<rect x="18" y="-165" width="44" height="22" rx="6" fill="#1f1645"/>` +
    [-80,-36,8,52].map(x => `<circle cx="${x}" cy="-56" r="11" fill="#2f8cff"/>`).join('') +
    `<g transform="translate(-156 -84) scale(.55)">${KZ.bananaBunch()}</g>` +
    `<g transform="translate(136 -84) scale(.55)">${KZ.bananaBunch()}</g></g>`;

  KZ.crane = () =>
    `<g><rect x="-16" y="-270" width="32" height="270" rx="10" fill="#ff7a3d"/>` +
    `<rect x="-16" y="-270" width="14" height="270" rx="6" fill="#d95826"/>` +
    `<rect x="-38" y="-276" width="235" height="26" rx="10" fill="#ffc93b"/>` +
    `<line x1="158" y1="-250" x2="158" y2="-135" stroke="#fff" stroke-width="5" stroke-dasharray="8 6"/>` +
    `<rect x="122" y="-138" width="72" height="58" rx="10" fill="#2fc6c9"/></g>`;

  KZ.ufFlag = () =>
    `<g><rect x="-4" y="-115" width="8" height="115" rx="4" fill="#e6dcff"/>` +
    `<path d="M4,-112 L84,-92 L4,-68Z" fill="#9b4dff"/>` +
    `<path d="M18,-96 Q36,-92 42,-80 Q28,-84 16,-82Z" fill="#ffc93b"/></g>`;

  KZ.miniPulpo = (sc = 1) =>
    `<g transform="scale(${sc})"><circle r="62" fill="#9b4dff" opacity=".32" filter="url(#kz-glow-sm)"/>` +
    `<circle r="52" fill="#9b4dff"/><path d="M-52,0 A52,52 0 0 1 0,-52 L-12,50 A52,52 0 0 1 -52,0Z" fill="#6825c4"/>` +
    `<circle cx="-18" cy="-4" r="11" fill="#fff"/><circle cx="18" cy="-4" r="11" fill="#fff"/>` +
    `<circle cx="-16" cy="-3" r="5.5" fill="#170f38"/><circle cx="20" cy="-3" r="5.5" fill="#170f38"/>` +
    `<rect x="-26" y="-92" width="52" height="46" rx="6" fill="#241852"/><ellipse cx="0" cy="-46" rx="44" ry="8" fill="#181038"/>` +
    `<rect x="-26" y="-58" width="52" height="10" fill="#ffc93b"/></g>`;

  KZ.spore = (c = '#ff3d6e', core = '#ff8fab') =>
    `<g><circle r="52" fill="${c}" opacity=".32" filter="url(#kz-glow-sm)"/>` +
    [0, 60, 120, 180, 240, 300].map(a => `<g transform="rotate(${a})"><rect x="-5" y="-56" width="10" height="24" rx="5" fill="${c}"/><circle cx="0" cy="-58" r="9" fill="${core}"/></g>`).join('') +
    `<circle r="34" fill="${c}"/><path d="M-34,0 A34,34 0 0 1 0,-34 L-10,32 A34,34 0 0 1 -34,0Z" fill="#a81d45"/>` +
    `<circle cx="10" cy="-10" r="8" fill="${core}" opacity=".75"/></g>`;

  KZ.snowflake = (c = '#52e3ff') =>
    `<g><circle r="76" fill="${c}" opacity=".22" filter="url(#kz-glow-sm)"/>` +
    `<circle r="64" fill="#103659"/>` +
    [0, 60, 120].map(a => `<g transform="rotate(${a})"><path d="M0,-44 L0,44 M-11,-30 L0,-19 L11,-30 M-11,30 L0,19 L11,30" fill="none" stroke="${c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>`).join('') + `</g>`;

  KZ.clock = () =>
    `<g><circle r="78" fill="#2f8cff" opacity=".25" filter="url(#kz-glow-sm)"/>` +
    `<circle r="68" fill="#fff6de"/><path d="M0,-68 A68,68 0 0 0 0,68 L0,0Z" fill="#e6d9ba" opacity=".5"/>` +
    `<circle r="56" fill="none" stroke="#2f8cff" stroke-width="6" stroke-dasharray="10 14"/>` +
    `<path d="M0,0 L0,-38 M0,0 L30,12" stroke="#181242" stroke-width="8" stroke-linecap="round"/><circle r="8" fill="#ff3d6e"/></g>`;

  KZ.document = (title = 'DECREE', sub = '', seal = '#ff3d6e') =>
    `<g filter="url(#kz-shadow)"><rect x="-140" y="-175" width="280" height="350" rx="22" fill="#fff8e8"/>` +
    `<rect x="-140" y="-175" width="52" height="350" rx="22" fill="#ede1c7"/>` +
    `<rect x="-105" y="-138" width="210" height="44" rx="12" fill="#2c3e80"/>` +
    `<text x="0" y="-108" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="26" fill="#fff">${title}</text>` +
    (sub ? `<text x="0" y="-62" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="22" fill="#6b5e85">${sub}</text>` : '') +
    Array.from({ length: 4 }, (_, i) => `<rect x="-92" y="${-26 + i * 32}" width="${i === 3 ? 115 : 184}" height="12" rx="6" fill="#cfc3e0"/>`).join('') +
    `<circle cx="72" cy="116" r="30" fill="${seal}"/><circle cx="72" cy="116" r="18" fill="#ffc93b" opacity=".85"/></g>`;

  KZ.box = (label = 'CAVENDISH') =>
    `<g filter="url(#kz-shadow)"><rect x="-112" y="-108" width="224" height="108" rx="14" fill="#f0b05e"/>` +
    `<rect x="-112" y="-108" width="70" height="108" rx="14" fill="#d48e3b"/>` +
    `<rect x="-120" y="-132" width="240" height="28" rx="10" fill="#ffc878"/>` +
    `<rect x="-32" y="-92" width="64" height="14" rx="7" fill="#5e3714"/>` +
    `<text x="0" y="-32" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="26" fill="#3d210a">${label}</text></g>`;

  KZ.voucher = () =>
    `<g filter="url(#kz-shadow)"><rect x="-175" y="-82" width="350" height="164" rx="20" fill="#2c1d59"/>` +
    `<rect x="-158" y="-66" width="316" height="132" rx="14" fill="none" stroke="#c48cff" stroke-width="4" stroke-dasharray="10 7"/>` +
    `<text x="0" y="-10" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="28" fill="#c48cff" letter-spacing="2">COMPANY</text>` +
    `<text x="0" y="34" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="36" fill="#ffc93b" letter-spacing="3">VOUCHER</text></g>`;

  KZ.openBook = (l1 = 'Cabbages', l2 = '& Kings') =>
    `<g filter="url(#kz-shadow)"><path d="M-230,78 L-212,-125 Q-105,-148 0,-118 Q105,-148 212,-125 L230,78 Q105,54 0,84 Q-105,54 -230,78Z" fill="#fff7e2"/>` +
    `<path d="M-230,78 L-212,-125 Q-105,-148 0,-118 L0,84 Q-105,54 -230,78Z" fill="#ebdfc2"/>` +
    `<text x="-108" y="-52" text-anchor="middle" font-family="PF, serif" font-style="italic" font-weight="700" font-size="34" fill="#23164d">${l1}</text>` +
    `<text x="-108" y="-10" text-anchor="middle" font-family="PF, serif" font-style="italic" font-weight="700" font-size="34" fill="#23164d">${l2}</text>` +
    Array.from({ length: 5 }, (_, i) => `<rect x="32" y="${-78 + i * 28}" width="${i === 4 ? 105 : 152}" height="10" rx="5" fill="#c5b8d9"/>`).join('') + `</g>`;

  KZ.radioTower = () =>
    `<g><path d="M-68,0 L0,-330 L68,0 M-50,-85 L50,-85 M-34,-170 L34,-170 M-18,-255 L18,-255 M-50,-85 L34,-170 M50,-85 L-34,-170" fill="none" stroke="#9ab0e8" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>` +
    `<circle cx="0" cy="-338" r="24" fill="#ff3d6e" opacity=".45" filter="url(#kz-glow-sm)"/>` +
    `<circle cx="0" cy="-338" r="14" fill="#ff3d6e"/></g>`;

  KZ.moneyBag = () =>
    `<g><path d="M-32,-82 L-16,-50 L16,-50 L32,-82 Q0,-72 -32,-82Z" fill="#ffc93b"/>` +
    `<path d="M-24,-50 C-74,-26 -78,44 -48,74 C-24,96 24,96 48,74 C78,44 74,-26 24,-50Z" fill="#ffd95e"/>` +
    `<path d="M-24,-50 C-74,-26 -78,44 -48,74 C-24,96 -4,94 -8,-50Z" fill="#e0a422" opacity=".7"/>` +
    `<rect x="-26" y="-56" width="52" height="14" rx="7" fill="#ff3d6e"/>` +
    `<text x="0" y="38" text-anchor="middle" font-family="BVP, sans-serif" font-weight="800" font-size="64" fill="#2b1752">$</text></g>`;

  KZ.magGlass = () =>
    `<g><path d="M62,62 L148,148" stroke="#ff7a3d" stroke-width="26" stroke-linecap="round"/>` +
    `<circle r="86" fill="#52e3ff" fill-opacity=".22" stroke="#9bb8ff" stroke-width="16"/>` +
    `<path d="M-48,-40 Q-20,-62 18,-54" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity=".7"/></g>`;

  KZ.rhizome = (w = 260) =>
    `<g><path d="M0,0 Q${w * .35},36 ${w * .7},12 Q${w * .9},2 ${w},-24" fill="none" stroke="#e0a458" stroke-width="22" stroke-linecap="round"/>` +
    `<ellipse cx="0" cy="10" rx="40" ry="26" fill="#c7883e"/>` +
    `<path d="M-22,34 L-32,74 M0,38 L-4,82 M18,34 L28,76 M${w * .45},26 L${w * .42},70 M${w * .75},18 L${w * .8},62" stroke="#a86d32" stroke-width="6" stroke-linecap="round"/></g>`;

  KZ.dnaSpark = () =>
    `<g><path d="M-38,-80 C38,-50 -38,0 38,30 C-38,60 38,90 -38,120" fill="none" stroke="#3cf2a0" stroke-width="11" stroke-linecap="round"/>` +
    `<path d="M38,-80 C-38,-50 38,0 -38,30 C38,60 -38,90 38,120" fill="none" stroke="#ff3d6e" stroke-width="11" stroke-linecap="round"/>` +
    [-55,-20,15,50,85].map(y => `<path d="M-22,${y} L22,${y}" stroke="#ffc93b" stroke-width="6" stroke-linecap="round"/>`).join('') + `</g>`;

  KZ.canoe = () =>
    `<g><path d="M-85,0 Q-60,34 0,34 Q60,34 85,0 L65,8 L-65,8Z" fill="#ff7a3d"/>` +
    `<rect x="-3" y="-92" width="6" height="96" rx="3" fill="#fff6de"/>` +
    `<path d="M4,-88 Q64,-52 44,-8 L4,-14Z" fill="#ffc93b"/>` +
    `<g transform="translate(-32 -36) scale(.34)">${KZ.bananaBunch()}</g></g>`;

  KZ.caravel = () =>
    `<g><path d="M-95,-10 L95,-10 L72,34 L-72,34Z" fill="#c75e38"/>` +
    `<rect x="38" y="-36" width="52" height="28" rx="5" fill="#9c4224"/>` +
    `<rect x="-15" y="-115" width="7" height="106" fill="#fff6de"/>` +
    `<path d="M-68,-95 Q-12,-112 30,-95 Q16,-54 28,-22 Q-12,-34 -68,-22 Q-52,-56 -68,-95Z" fill="#fff6de"/>` +
    `<path d="M-24,-74 L-4,-74 M-14,-84 L-14,-64" stroke="#ff3d6e" stroke-width="6" stroke-linecap="round"/></g>`;

  KZ.cookPot = () =>
    `<g><path d="M-34,26 Q-14,-18 0,10 Q18,-24 34,26Z" fill="#ff7a3d"/><path d="M-16,26 Q0,0 16,26Z" fill="#ffc93b"/>` +
    `<path d="M-78,-78 C-92,-18 -68,14 0,14 C68,14 92,-18 78,-78Z" fill="#e05a47"/>` +
    `<path d="M-78,-78 C-92,-18 -68,14 0,14 L-18,-78Z" fill="#b33d2e"/>` +
    `<ellipse cx="0" cy="-78" rx="80" ry="18" fill="#ff7a66"/><ellipse cx="0" cy="-78" rx="60" ry="10" fill="#3cf2a0"/></g>`;

  KZ.shack = () =>
    `<g><rect x="-230" y="-175" width="460" height="175" rx="12" fill="#4f3e6e"/>` +
    `<rect x="-230" y="-175" width="150" height="175" rx="12" fill="#382952"/>` +
    `<path d="M-265,-170 L0,-250 L265,-170Z" fill="#735b9c"/>` +
    `<rect x="-42" y="-118" width="84" height="118" rx="8" fill="#1e1538"/>` +
    `<rect x="-180" y="-122" width="72" height="58" rx="8" fill="#ffc93b" opacity=".55"/>` +
    `<rect x="108" y="-122" width="72" height="58" rx="8" fill="#ffc93b" opacity=".55"/></g>`;

  /* Stylized Kurzgesagt Flat-Vector Maps (deep glowing ocean + bright mint/teal land + highlighted region) */
  KZ.mapCA = () =>
    `<g><rect x="-600" y="-400" width="3120" height="1880" fill="#0b2847"/>` +
    `<path d="M120,-80 L580,-80 L640,140 L760,290 L860,410 L960,520 L1140,650 L1320,760 L1520,860 L1980,860 L1980,1200 L1200,1200 L1020,890 L820,740 L630,580 L470,420 L310,240 L120,120Z" fill="#207d6d"/>` +
    `<path d="M510,280 L670,280 L680,440 L520,440Z" fill="#3cf2a0"/>` + // Guatemala highlight
    `<path d="M680,350 L870,350 L860,480 L680,460Z" fill="#2cc982"/>` + // Honduras
    `<path d="M870,540 L1010,590 L980,710 L850,650Z" fill="#ffc93b"/>` + // Costa Rica
    `<path d="M1160,720 L1540,720 L1660,1080 L1180,1080Z" fill="#26997a"/>` + // Colombia
    `<path d="M1020,180 L1360,210 L1340,260 L1000,235Z M1400,260 L1540,290 L1520,335 L1385,305Z" fill="#2cc982"/>` + // Caribbean
    `<text x="1480" y="500" font-family="BVP, sans-serif" font-weight="800" font-size="34" fill="#3fa3d6" opacity=".65" letter-spacing="4">CARIBBEAN SEA</text>` +
    `<text x="240" y="840" font-family="BVP, sans-serif" font-weight="800" font-size="34" fill="#3fa3d6" opacity=".65" letter-spacing="4">PACIFIC OCEAN</text></g>`;

  KZ.mapSEAsia = () =>
    `<g><rect x="-600" y="-400" width="3120" height="1880" fill="#092642"/>` +
    `<path d="M-200,-100 L1080,-100 L1060,120 L920,260 L820,380 L760,460 L720,420 L660,310 L560,340 L520,510 L570,600 L535,630 L470,540 L440,360 L320,320 L220,460 L140,420 L80,260 L-200,260Z" fill="#228575"/>` +
    `<path d="M430,570 L560,720 L525,755 L395,605Z M580,770 L820,805 L815,840 L575,805Z M720,540 L870,510 L920,620 L850,720 L710,690 L690,590Z M980,290 L1045,320 L1035,440 L975,420Z" fill="#2ca88e"/>` +
    `<path d="M1220,670 L1340,645 L1510,695 L1670,775 L1640,815 L1460,785 L1330,750 L1210,720Z" fill="#3cf2a0"/>` + // New Guinea glowing mint
    `<path d="M980,960 L1220,890 L1420,920 L1580,1040 L1600,1300 L940,1300Z" fill="#1d6e63"/>` +
    `<text x="160" y="790" font-family="BVP, sans-serif" font-weight="800" font-size="32" fill="#3fa3d6" opacity=".6" letter-spacing="4">INDIAN OCEAN</text>` +
    `<text x="1320" y="320" font-family="BVP, sans-serif" font-weight="800" font-size="32" fill="#3fa3d6" opacity=".6" letter-spacing="4">PACIFIC OCEAN</text></g>`;

  KZ.mapWorld = () =>
    `<g><rect x="-600" y="-400" width="3800" height="2000" fill="#092440"/>` +
    `<path d="M-240,-100 L520,-100 L540,180 L430,290 L380,380 L450,480 L535,545 L510,580 L410,510 L320,440 L210,330 L-240,290Z" fill="#238275"/>` +
    `<path d="M510,435 L595,435 L590,460 L505,460Z M610,460 L668,465 L660,490 L605,485Z" fill="#ffc93b"/>` +
    `<path d="M535,545 L670,540 L835,640 L805,820 L690,1030 L615,1030 L575,830 L515,690 L510,580Z" fill="#238275"/>` +
    `<path d="M1070,-100 L1660,-100 L1630,190 L1460,235 L1330,195 L1210,255 L1120,250 L1100,175 L1180,100 L1070,50Z" fill="#238275"/>` +
    `<path d="M1110,315 L1360,295 L1540,350 L1610,485 L1675,545 L1560,760 L1470,940 L1375,935 L1305,740 L1270,595 L1145,565 L1065,455Z" fill="#299c85"/>` +
    `<path d="M1610,120 L2560,120 L2560,410 L2360,470 L2280,560 L2245,635 L2190,625 L2175,510 L2085,480 L1990,610 L1935,585 L1880,455 L1765,470 L1655,445 L1595,335Z" fill="#299c85"/>` +
    `<path d="M2145,650 L2245,735 L2220,760 L2125,675Z M2260,765 L2385,785 L2380,810 L2255,790Z M2300,635 L2395,625 L2415,710 L2315,720Z" fill="#32b89a"/>` +
    `<path d="M2475,710 L2620,735 L2605,775 L2465,750Z" fill="#3cf2a0"/>` +
    `<text x="820" y="385" font-family="BVP, sans-serif" font-weight="800" font-size="30" fill="#3fa3d6" opacity=".55" letter-spacing="4">ATLANTIC</text>` +
    `<text x="1740" y="760" font-family="BVP, sans-serif" font-weight="800" font-size="30" fill="#3fa3d6" opacity=".55" letter-spacing="4">INDIAN OCEAN</text></g>`;

  /* Clean Kurzgesagt captions low in the frame (white text on soft translucent midnight pill) */
  KZ.captions = (opts = {}) => {
    const o = Object.assign({ y: 1034, size: 38, maxChars: 68, skip: [] }, opts);
    const g = T.el('g', {}, T.top);
    const bg = T.el('rect', { rx: 18, fill: 'rgba(10, 6, 36, 0.72)' }, g);
    const tx = T.el('text', { x: 960, y: o.y, 'text-anchor': 'middle', 'font-family': 'BVP, sans-serif', 'font-weight': 600, 'font-size': o.size, fill: '#ffffff' }, g);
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
        const bb = tx.getBBox();
        bg.setAttribute('x', bb.x - 28); bg.setAttribute('y', bb.y - 10);
        bg.setAttribute('width', bb.width + 56); bg.setAttribute('height', bb.height + 20);
      }
    });
  };
})();

/* Recurring character presets for Kurzgesagt-style KZ.person / KZ.narrator / KZ.octopus */
window.CAST_OPTS = {
  george:         {},
  pulpo:          {},
  president:      { skin: '#d99a6c', skinS: '#b5784d', hair: 'short', hairc: '#1d1536', top: '#2b458f', topS: '#1d306b', pants: '#17234f', tie: '#ff3d6e', sash: ['#52c4ff', '#ffffff'] },
  agentL:         { skin: '#edb993', skinS: '#c9936d', hair: 'short', hairc: '#261e40', top: '#4a5578', topS: '#333b59', pants: '#232942', tie: '#16132b', hat: 'fedora', hatc: '#2d3452', shades: true },
  agentR:         { skin: '#e0aa84', skinS: '#bc8660', hair: 'short', hairc: '#261e40', top: '#4a5578', topS: '#333b59', pants: '#232942', tie: '#16132b', hat: 'fedora', hatc: '#2d3452', shades: true },
  ancientFarmer:  { skin: '#b87a52', skinS: '#915a37', hair: 'long',  hairc: '#1c1330', top: '#d97242', topS: '#ad522a', pants: '#4f352e', hat: 'band', hatc: '#ffc93b' },
  ancientFarmer2: { skin: '#ad704a', skinS: '#875130', hair: 'bun',   hairc: '#1c1330', top: '#2cc982', topS: '#1c9660', pants: '#2c4f42', hat: 'band', hatc: '#ffd966' },
  villager:       { skin: '#9e623d', skinS: '#784628', hair: 'bun',   hairc: '#1a112b', top: '#ff7a59', topS: '#d4563b', pants: '#3b2d4d' },
  trader:         { skin: '#d69769', skinS: '#b0754a', hair: 'short', hairc: '#241838', top: '#ffc93b', topS: '#d9a01c', pants: '#2c3d6b', hat: 'band', hatc: '#ff3d6e' },
  entrepreneur:   { skin: '#f0c49e', skinS: '#cc9c76', hair: 'short', hairc: '#3d2840', top: '#3c345e', topS: '#282142', pants: '#1f1936', tie: '#ff3d6e', hat: 'fedora', hatc: '#251e42', mustache: true },
  worker:         { skin: '#c48358', skinS: '#9e623c', hair: 'short', hairc: '#1d1430', top: '#f5ebd6', topS: '#cfc2a7', pants: '#3e365c', hat: 'straw' },
  worker2:        { skin: '#ad6f48', skinS: '#87502f', hair: 'short', hairc: '#1d1430', top: '#52b8ff', topS: '#2f8cd6', pants: '#27355c', hat: 'cap', hatc: '#3b4a73' },
  official:       { skin: '#dea67c', skinS: '#b8825a', hair: 'short', hairc: '#271e3d', top: '#5d6b94', topS: '#424e73', pants: '#2d3654', tie: '#2f8cff' },
  writer:         { skin: '#f2cba8', skinS: '#cfa37e', hair: 'short', hairc: '#4c3454', top: '#805b73', topS: '#5e4054', pants: '#3c2938', tie: '#ffc93b', mustache: true },
  soldier:        { skin: '#c48358', skinS: '#9e623c', hair: 'short', hairc: '#1d1430', top: '#4b7a5e', topS: '#345943', pants: '#274232', hat: 'cap', hatc: '#395e48' },
  scientist:      { skin: '#f0c49e', skinS: '#cc9c76', hair: 'bun',   hairc: '#31234a', top: '#eef4ff', topS: '#c4d4f0', pants: '#2b3b66', tie: '#2cc982' },
};
window.castOpts = (name, state) => Object.assign({}, window.CAST_OPTS[name] || {}, { state });
window.UF = { purple: '#9b4dff', gold: '#ffc93b', pink: '#ff3d6e' };
