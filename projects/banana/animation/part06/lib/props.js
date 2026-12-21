/* toondoc props — bối cảnh và đồ vật vẽ tay bằng SVG (cùng nét viền INK, màu phẳng như nhân vật).
   Mỗi hàm trả về chuỗi SVG; gốc toạ độ ghi ở từng hàm. Đặt bằng T.prop(layer, Props.xxx(...), {x,y,sc}). */
(function () {
  const INK = T.INK, SW = T.SW;
  const S = (w = 1) => `stroke="${INK}" stroke-width="${SW * w}" stroke-linejoin="round" stroke-linecap="round"`;
  const Pr = window.Props = {};
  let gid = 0;
  /** dải màu dọc (trời) — thêm vào defs, trả về url(#id) */
  Pr.grad = (stops, vertical = true) => {
    const id = 'g' + (++gid);
    T.grp(T.defs, `<linearGradient id="${id}" x1="0" y1="0" x2="${vertical ? 0 : 1}" y2="${vertical ? 1 : 0}">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`);
    return `url(#${id})`;
  };
  Pr.sky = (top, bottom, w = 4000) => `<rect x="${-w / 2 + 960}" y="-800" width="${w}" height="2700" fill="${Pr.grad([[0, top], [1, bottom]])}"/>`;
  /** đồi lượn: từ x0 tới x1, đỉnh quanh y, biên độ amp */
  Pr.hills = (color, y, amp = 60, seed = 1, x0 = -1200, x1 = 3200, stroke = true) => {
    let d = `M${x0},1400 L${x0},${y}`;
    for (let x = x0; x <= x1; x += 160) {
      const yy = y - amp * (0.5 + 0.5 * Math.sin(x * 0.0021 * seed + seed * 3)) - amp * 0.4 * Math.sin(x * 0.0057 + seed);
      d += ` Q${x + 80},${yy - 30} ${x + 160},${yy}`;
    }
    d += ` L${x1 + 160},1400Z`;
    return `<path d="${d}" fill="${color}" ${stroke ? S(.8) : ''}/>`;
  };
  Pr.ground = (color, y, x0 = -1500, w = 5000) => `<rect x="${x0}" y="${y}" width="${w}" height="1200" fill="${color}"/><path d="M${x0},${y} L${x0 + w},${y}" ${S(.8)}/>`;
  Pr.cloud = (c = '#fff') => `<path d="M-90,20 Q-110,-20 -60,-24 Q-50,-64 0,-56 Q40,-80 70,-40 Q120,-40 100,20Z" fill="${c}" ${S(.7)}/>`;
  Pr.sun = (c = '#ffd75e') => `<circle r="70" fill="${c}" ${S(.7)}/><circle r="100" fill="${c}" opacity=".25"/>`;

  // cây chuối: gốc ở chân thân; h = chiều cao
  Pr.bananaPlant = (h = 340, bunch = true, c = '#4c9a3e') => {
    const k = h / 340;
    const leaf = (rot, len) => `<g transform="translate(0 ${-300 * k}) rotate(${rot})"><path d="M0,0 Q${len * .5},${-46 * k} ${len},${-8 * k} Q${len * .55},${26 * k} 0,0Z" fill="${c}" ${S(.6)}/><path d="M0,0 Q${len * .5},${-14 * k} ${len},${-8 * k}" fill="none" stroke="#2f6b29" stroke-width="3"/></g>`;
    return `<path d="M-16,0 L-12,${-300 * k} L12,${-300 * k} L16,0Z" fill="#7aa34a" ${S(.7)}/>` +
      [[-160, 190], [-120, 210], [-60, 170], [-20, 200], [30, 180], [-200, 150]].map(([r, l]) => leaf(r, l * k)).join('') +
      (bunch ? `<g transform="translate(14 ${-220 * k}) scale(${k * .8})">${Pr.bunch()}</g>` : '');
  };
  Pr.palm = (h = 380) => {
    const k = h / 380;
    const leaf = r => `<g transform="translate(20 ${-370 * k}) rotate(${r})"><path d="M0,0 Q90,-40 170,30 Q90,0 0,12Z" fill="#3f8f45" ${S(.6)}/></g>`;
    return `<path d="M-14,0 Q-10,${-200 * k} 20,${-370 * k} L36,${-366 * k} Q8,${-200 * k} 14,0Z" fill="#a0784a" ${S(.7)}/>` + [-170, -130, -60, -20, 30, 200].map(leaf).join('');
  };
  // nải chuối (gốc ở cuống trên)
  Pr.bunch = (c = '#ffd23f', ripe = '') => {
    let s = `<path d="M0,0 L0,40" stroke="#6b5a2a" stroke-width="12" stroke-linecap="round"/>`;
    const rows = [[40, 5], [78, 6], [116, 5]];
    for (const [y, n] of rows) for (let i = 0; i < n; i++) {
      const x = (i - (n - 1) / 2) * 26;
      s += `<path d="M${x},${y} Q${x - 14},${y + 30} ${x + 4},${y + 56} Q${x + 14},${y + 40} ${x + 10},${y}Z" fill="${c}" ${S(.55)}/>`;
    }
    return s + ripe;
  };
  Pr.crate = (w = 180, h = 110, label = '') => `<rect x="${-w / 2}" y="${-h}" width="${w}" height="${h}" fill="#c08a4e" ${S(.8)}/>` +
    `<path d="M${-w / 2},${-h * .66} L${w / 2},${-h * .66} M${-w / 2},${-h * .33} L${w / 2},${-h * .33}" stroke="${INK}" stroke-width="3" opacity=".55"/>` +
    `<path d="M${-w / 2 + 8},${-h + 6} L${w / 2 - 8},-6" stroke="#8e6030" stroke-width="9"/>` +
    (label ? `<text x="0" y="${-h * .42}" text-anchor="middle" font-family="BVP" font-weight="800" font-size="${h * .26}" fill="#3b2412">${label}</text>` : '');

  // dinh thự chính phủ (kiểu thuộc địa chung chung). gốc = giữa chân nhà. rộng ~900, cao ~430 + cột cờ
  Pr.palace = (c = '#8fb08a', flag = ['#4ba3e3', '#fff', '#4ba3e3']) => {
    let s = `<rect x="-450" y="-300" width="900" height="300" fill="${c}" ${S()}/>`;
    s += `<rect x="-470" y="-322" width="940" height="26" fill="#d9d2bd" ${S(.8)}/>`;
    s += `<path d="M-160,-322 L0,-420 L160,-322Z" fill="${c}" ${S()}/><path d="M-110,-330 L0,-396 L110,-330Z" fill="#d9d2bd" ${S(.6)}/>`;
    for (let i = 0; i < 9; i++) { const x = -400 + i * 100; s += `<path d="M${x - 30},0 L${x - 30},-150 Q${x},-196 ${x + 30},-150 L${x + 30},0Z" fill="#46604a" ${S(.7)}/>`; }
    for (let i = 0; i < 9; i++) { const x = -400 + i * 100; s += `<rect x="${x - 26}" y="-276" width="52" height="70" rx="26" fill="#f3e9b5" ${S(.6)}/>`; }
    s += `<rect x="-470" y="-14" width="940" height="14" fill="#d9d2bd" ${S(.7)}/>`;
    s += `<path d="M0,-420 L0,-560" ${S(.8)}/><g transform="translate(0 -560)"><rect x="0" y="0" width="120" height="76" fill="${flag[1]}" ${S(.6)}/><rect x="0" y="0" width="40" height="76" fill="${flag[0]}"/><rect x="80" y="0" width="40" height="76" fill="${flag[2]}"/><rect x="0" y="0" width="120" height="76" fill="none" ${S(.6)}/></g>`;
    return s;
  };
  Pr.podium = () => `<path d="M-90,0 L-70,-170 L70,-170 L90,0Z" fill="#7a4b2a" ${S()}/><rect x="-100" y="-186" width="200" height="22" rx="6" fill="#8e5a33" ${S(.8)}/>` +
    `<circle cx="0" cy="-110" r="30" fill="#e0b43a" ${S(.7)}/><path d="M-12,-118 L0,-96 L12,-118" fill="none" stroke="${INK}" stroke-width="4"/>` +
    `<path d="M40,-186 Q46,-230 24,-262" fill="none" stroke="#333" stroke-width="6"/><rect x="12" y="-292" width="22" height="34" rx="10" fill="#555" ${S(.6)}/>`;

  // bản đồ Trung Mỹ (hoạt hình, không chính xác tuyệt đối) — khung 1920x1080 gốc ở góc trên trái
  Pr.mapLand = 'M-200,130 L380,150 L560,262 L700,330 L760,300 L800,220 L930,196 L962,316 L912,420 L944,470 L1150,448 L1300,470 L1290,600 L1330,700 L1400,760 L1480,792 L1600,762 L1700,800 L1762,862 L2100,820 L2100,1300 L1700,1300 L1640,940 L1560,884 L1450,862 L1360,822 L1250,742 L1120,642 L980,582 L850,562 L700,522 L500,462 L300,402 L-200,382Z';
  Pr.mapGuate = 'M822,452 L880,442 L880,352 L962,352 L958,420 L944,470 L1000,500 L992,560 L980,582 L850,562 L826,520Z';
  Pr.map = () => `<rect x="-400" y="-300" width="2700" height="1700" fill="#8fd0e6"/>` +
    Array.from({ length: 14 }, (_, i) => `<path d="M${-300 + i * 190},${-200 + (i % 3) * 470} q30,-14 60,0 t60,0" fill="none" stroke="#bfe6f2" stroke-width="5" stroke-linecap="round"/>`).join('') +
    `<path d="${Pr.mapLand}" fill="#f0dfb0" ${S()}/>` +
    `<path d="M1150,450 L1120,642 M1300,470 L1220,560 M1290,600 L1250,742 M1400,760 L1390,830 M944,470 L1000,500" fill="none" stroke="#b49a68" stroke-width="4" stroke-dasharray="10 9"/>` +
    `<path class="guate" d="${Pr.mapGuate}" fill="#f6c453" ${S(.9)}/>` +
    `<text x="400" y="290" font-family="BVP" font-weight="800" font-size="34" fill="#a68a55" letter-spacing="6">MEXICO</text>` +
    `<text x="1160" y="560" font-family="BVP" font-weight="800" font-size="26" fill="#a68a55" letter-spacing="4">HONDURAS</text>` +
    `<text x="1360" y="300" font-family="PF" font-style="italic" font-weight="700" font-size="38" fill="#4c97b3">Caribbean Sea</text>` +
    `<text x="560" y="760" font-family="PF" font-style="italic" font-weight="700" font-size="38" fill="#4c97b3">Pacific Ocean</text>`;
  Pr.pin = (c = '#d9442e') => `<path d="M0,0 C-10,-30 -40,-50 -40,-80 A40,40 0 1,1 40,-80 C40,-50 10,-30 0,0Z" fill="${c}" ${S()}/><circle cx="0" cy="-80" r="15" fill="#fff" ${S(.6)}/>`;
  /** nhãn chữ trên nền giấy (gốc ở giữa) */
  Pr.tag = (text, size = 46, bg = '#fff8e1', fg = '#2a1a12', rot = 0) => {
    const w = text.length * size * .66 + 60;
    return `<g transform="rotate(${rot})"><rect x="${-w / 2}" y="${-size * .95}" width="${w}" height="${size * 1.6}" rx="12" fill="${bg}" ${S(.8)}/><text x="0" y="${size * .32}" text-anchor="middle" font-family="BVP" font-weight="800" font-size="${size}" fill="${fg}" letter-spacing="2">${text}</text></g>`;
  };
  /** con dấu đỏ kiểu đóng mộc */
  Pr.stamp = (text, size = 64, c = '#c0392b', rot = -8) => {
    const w = text.length * size * .7 + 70;
    return `<g transform="rotate(${rot})" opacity=".92"><rect x="${-w / 2}" y="${-size}" width="${w}" height="${size * 1.7}" rx="10" fill="none" stroke="${c}" stroke-width="10"/><rect x="${-w / 2 + 12}" y="${-size + 12}" width="${w - 24}" height="${size * 1.7 - 24}" rx="6" fill="none" stroke="${c}" stroke-width="3"/><text x="0" y="${size * .36}" text-anchor="middle" font-family="BVP" font-weight="800" font-size="${size}" fill="${c}" letter-spacing="6">${text}</text></g>`;
  };
  // lịch bóc (gốc giữa). chữ năm có class "yr" — đổi bằng textContent trong drive
  Pr.calendar = (year = '1952') => `<rect x="-120" y="-150" width="240" height="290" rx="16" fill="#fff" ${S()}/><rect x="-120" y="-150" width="240" height="70" rx="16" fill="#c0392b" ${S()}/>` +
    `<circle cx="-60" cy="-150" r="10" fill="#555" ${S(.5)}/><circle cx="60" cy="-150" r="10" fill="#555" ${S(.5)}/>` +
    `<text class="yr" x="0" y="50" text-anchor="middle" font-family="BVP" font-weight="800" font-size="84" fill="${INK}">${year}</text>`;
  Pr.plane = (c = '#5d6b78') => `<path d="M-160,0 Q-150,-34 -60,-34 L120,-30 Q170,-24 176,0 Q170,22 120,26 L-60,26 Q-150,26 -160,0Z" fill="${c}" ${S()}/>` +
    `<path d="M-20,-10 L-70,-110 L-30,-110 L50,-10Z" fill="${c}" ${S(.9)}/><path d="M-20,14 L-60,90 L-24,90 L40,14Z" fill="#4a5662" ${S(.9)}/>` +
    `<path d="M-150,-8 L-190,-70 L-160,-70 L-120,-14Z" fill="${c}" ${S(.8)}/>` +
    `<circle cx="60" cy="-6" r="14" fill="#cfe8f5" ${S(.6)}/><circle cx="96" cy="-6" r="14" fill="#cfe8f5" ${S(.6)}/>` +
    `<rect x="176" y="-8" width="16" height="16" fill="#333"/><ellipse class="prop-blade" cx="196" cy="0" rx="8" ry="58" fill="#bbb" opacity=".6" ${S(.4)}/>`;
  Pr.leaflet = () => `<rect x="-26" y="-34" width="52" height="68" fill="#fffbea" ${S(.5)}/><path d="M-16,-18 L16,-18 M-16,-4 L16,-4 M-16,10 L8,10" stroke="#555" stroke-width="4"/>`;

  // tàu hoả hơi nước chở chuối. gốc = giữa đầu máy dưới bánh. bánh xe có class "wheel"
  const wheel = (x, y, r) => `<g transform="translate(${x} ${y})"><g class="wheel"><circle r="${r}" fill="#3a3a3a" ${S(.8)}/><path d="M${-r},0 L${r},0 M0,${-r} L0,${r}" stroke="#999" stroke-width="5"/><circle r="${r * .25}" fill="#999"/></g></g>`;
  Pr.train = (cars = 2) => {
    let s = `<rect x="-160" y="-150" width="230" height="110" rx="10" fill="#c0392b" ${S()}/><rect x="40" y="-230" width="110" height="190" rx="8" fill="#2c3e50" ${S()}/>` +
      `<rect x="62" y="-210" width="66" height="54" fill="#f3e9b5" ${S(.6)}/><path d="M-120,-150 L-120,-230 L-80,-230 L-80,-150Z" fill="#333" ${S(.8)}/><path d="M-136,-236 L-64,-236 L-74,-250 L-126,-250Z" fill="#333" ${S(.7)}/>` +
      `<path d="M-190,-40 L-160,-100 L-160,-40Z" fill="#e0b43a" ${S(.7)}/><circle cx="-160" cy="-110" r="14" fill="#ffd75e" ${S(.6)}/>` +
      wheel(-100, -26, 26) + wheel(-30, -26, 26) + wheel(90, -36, 36);
    for (let i = 0; i < cars; i++) {
      const x = 200 + i * 300;
      s += `<rect x="${x}" y="-110" width="270" height="70" fill="#7a5a3a" ${S()}/><path d="M${x - 30},-60 L${x},-60" ${S(.8)}/>`;
      for (let j = 0; j < 3; j++) s += `<g transform="translate(${x + 50 + j * 85} -190) scale(.62)">${Pr.bunch()}</g>`;
      s += wheel(x + 50, -26, 24) + wheel(x + 220, -26, 24);
    }
    return s;
  };
  Pr.track = (x0 = -1500, x1 = 4000) => { let s = `<rect x="${x0}" y="-6" width="${x1 - x0}" height="12" fill="#6b6b6b" ${S(.5)}/>`; for (let x = x0; x < x1; x += 60) s += `<rect x="${x}" y="2" width="34" height="14" fill="#7a5a3a"/>`; return s; };
  // tàu biển trắng chở chuối. gốc = giữa mạn tại mặt nước
  Pr.ship = () => `<path d="M-330,-90 L330,-90 L280,30 L-300,30Z" fill="#f4f4f0" ${S()}/><path d="M-320,-66 L322,-66" stroke="#c0392b" stroke-width="12"/>` +
    `<rect x="-160" y="-190" width="300" height="100" fill="#fff" ${S()}/>` + Array.from({ length: 5 }, (_, i) => `<circle cx="${-120 + i * 55}" cy="-140" r="14" fill="#8fd0e6" ${S(.6)}/>`).join('') +
    `<rect x="40" y="-300" width="60" height="112" fill="#c0392b" ${S()}/><rect x="40" y="-300" width="60" height="26" fill="#222" ${S(.6)}/>` +
    Array.from({ length: 3 }, (_, i) => `<g transform="translate(${-290 + i * 60} -92)">${Pr.crate(56, 46)}</g>`).join('') +
    `<g transform="translate(220 -150) scale(.5)">${Pr.bunch()}</g>`;
  Pr.waves = (c = '#4c97b3', x0 = -1500, x1 = 4000) => { let d = `M${x0},0`; for (let x = x0; x < x1; x += 80) d += ` q20,-16 40,0 t40,0`; return `<path d="${d} L${x1},400 L${x0},400Z" fill="${c}" ${S(.6)}/>`; };
  Pr.crane = () => `<path d="M-60,0 L-40,-360 L40,-360 L60,0Z" fill="none" ${S(1.2)}/><path d="M-50,-60 L40,-140 M-46,-140 L36,-220 M-42,-220 L32,-300" ${S(.7)}/>` +
    `<rect x="-50" y="-380" width="340" height="30" fill="#e0b43a" ${S()}/><path d="M250,-350 L250,-200" ${S(.6)}/>` +
    `<g transform="translate(250 -190)">${Pr.crate(70, 56)}</g><rect x="-80" y="-410" width="80" height="40" fill="#c0392b" ${S()}/>`;
  Pr.dock = (w = 900) => `<rect x="${-w / 2}" y="-40" width="${w}" height="40" fill="#8e6a44" ${S()}/>` + Array.from({ length: Math.floor(w / 120) }, (_, i) => `<rect x="${-w / 2 + 30 + i * 120}" y="0" width="22" height="90" fill="#6b4f33" ${S(.6)}/>`).join('');
  Pr.field = (n = 7, gap = 150) => Array.from({ length: n }, (_, i) => `<g transform="translate(${(i - (n - 1) / 2) * gap} ${i % 2 ? 10 : 0}) scale(${.8 + (i % 3) * .08})">${Pr.bananaPlant(300)}</g>`).join('');
  // đồng hồ bấm giờ (gốc giữa). kim có class "hand"
  Pr.stopwatch = () => `<rect x="-22" y="-160" width="44" height="34" rx="6" fill="#999" ${S(.7)}/><circle r="130" fill="#e74c3c" ${S()}/><circle r="104" fill="#fff" ${S(.8)}/>` +
    Array.from({ length: 12 }, (_, i) => `<path d="M0,-92 L0,-80" transform="rotate(${i * 30})" stroke="${INK}" stroke-width="6" stroke-linecap="round"/>`).join('') +
    `<g class="hand"><path d="M0,10 L0,-82" stroke="${INK}" stroke-width="9" stroke-linecap="round"/></g><circle r="10" fill="${INK}"/>`;
  Pr.qmark = (c = '#ffd23f') => `<text x="0" y="0" text-anchor="middle" font-family="BVP" font-weight="800" font-size="200" fill="${c}" stroke="${INK}" stroke-width="10" paint-order="stroke">?</text>`;
  // báo (gốc giữa). headline 1–2 dòng
  Pr.newspaper = (name, l1, l2 = '') => `<rect x="-380" y="-260" width="760" height="520" fill="#f4efe1" ${S()}/>` +
    `<text x="0" y="-188" text-anchor="middle" font-family="PF" font-style="italic" font-weight="700" font-size="64" fill="${INK}">${name}</text>` +
    `<path d="M-340,-160 L340,-160 M-340,-150 L340,-150" stroke="${INK}" stroke-width="4"/>` +
    `<text x="0" y="-64" text-anchor="middle" font-family="BVP" font-weight="800" font-size="64" fill="${INK}">${l1}</text>` +
    (l2 ? `<text x="0" y="16" text-anchor="middle" font-family="BVP" font-weight="800" font-size="64" fill="${INK}">${l2}</text>` : '') +
    `<rect x="-340" y="60" width="300" height="170" fill="#d8cfb8" ${S(.6)}/>` + Array.from({ length: 6 }, (_, i) => `<rect x="10" y="${66 + i * 28}" width="${i % 3 === 2 ? 220 : 330}" height="12" fill="#bdb3a0"/>`).join('');
  // bàn làm việc thám tử, đèn, cửa sổ, bảng ghim
  Pr.desk = () => `<rect x="-330" y="-190" width="660" height="34" rx="6" fill="#8e5a33" ${S()}/><rect x="-300" y="-156" width="200" height="156" fill="#7a4b2a" ${S()}/><rect x="120" y="-156" width="40" height="156" fill="#7a4b2a" ${S()}/>` +
    `<rect x="-280" y="-120" width="160" height="40" fill="#8e5a33" ${S(.6)}/><circle cx="-200" cy="-100" r="7" fill="#e0b43a"/>` +
    `<rect x="40" y="-214" width="130" height="24" fill="#f4efe1" ${S(.5)}/><rect x="50" y="-232" width="110" height="20" fill="#e8e0c8" ${S(.5)}/>`;
  Pr.lamp = () => `<path d="M0,0 L0,-150 L60,-210" fill="none" stroke="#3b3b3b" stroke-width="10" stroke-linecap="round"/><path d="M30,-250 L110,-210 L80,-170Z" fill="#2e7d4f" ${S(.8)}/><ellipse cx="0" cy="0" rx="50" ry="12" fill="#3b3b3b"/>`;
  Pr.window = (sky = '#2c3e66') => `<rect x="-170" y="-210" width="340" height="420" fill="${sky}" ${S()}/>` + Array.from({ length: 11 }, (_, i) => `<rect x="-170" y="${-200 + i * 38}" width="340" height="16" fill="#e8d9a8" opacity=".9"/>`).join('') + `<rect x="-170" y="-210" width="340" height="420" fill="none" ${S()}/>`;
  Pr.board = () => `<rect x="-300" y="-200" width="600" height="400" rx="10" fill="#c99a62" ${S()}/><rect x="-282" y="-182" width="564" height="364" fill="#d8ab72"/>` +
    `<path class="string" d="M-180,-80 L40,-100 L190,40 L-120,90 Z" fill="none" stroke="#c0392b" stroke-width="5"/>`;
  // nhà nước nhỏ có mái vòm (cho cảnh "giật dây"). gốc chân nhà
  Pr.capitol = (c = '#e9e2cf', roof = '#7fa07a') => `<rect x="-120" y="-110" width="240" height="110" fill="${c}" ${S()}/>` + Array.from({ length: 5 }, (_, i) => `<rect x="${-96 + i * 44}" y="-96" width="16" height="96" fill="#cfc6ae" ${S(.5)}/>`).join('') +
    `<path d="M-136,-110 L0,-160 L136,-110Z" fill="${c}" ${S()}/><path d="M-60,-150 Q0,-250 60,-150Z" fill="${roof}" ${S()}/><path d="M0,-214 L0,-250" ${S(.7)}/>`;
  Pr.stall = () => `<rect x="-260" y="-200" width="520" height="200" fill="#e8d9b5" ${S()}/>` +
    `<path d="M-290,-330 L290,-330 L310,-240 L-310,-240Z" fill="#fff" ${S()}/>` + Array.from({ length: 6 }, (_, i) => `<path d="M${-290 + i * 116},-330 L${-232 + i * 116},-330 L${-226 + i * 120},-240 L${-310 + i * 120 + 26},-240Z" fill="#c0392b"/>`).join('') + `<path d="M-290,-330 L290,-330 L310,-240 L-310,-240Z" fill="none" ${S()}/>` +
    `<path d="M-250,-240 L-250,-200 M250,-240 L250,-200" ${S()}/>` + [-150, 0, 150].map(x => `<g transform="translate(${x} -150) scale(.7)">${Pr.bunch()}</g>`).join('');
  Pr.city = (c = '#5b6d8a') => [[-700, 260], [-560, 380], [-420, 300], [-260, 460], [-110, 340], [40, 520], [200, 360], [360, 420], [520, 300], [680, 400]].map(([x, h]) =>
    `<rect x="${x}" y="${-h}" width="130" height="${h}" fill="${c}" ${S(.7)}/>` + Array.from({ length: Math.floor(h / 60) }, (_, j) => `<rect x="${x + 22}" y="${-h + 24 + j * 60}" width="30" height="26" fill="#f3e9b5" opacity=".8"/><rect x="${x + 78}" y="${-h + 24 + j * 60}" width="30" height="26" fill="#f3e9b5" opacity=".8"/>`).join('')).join('');
  // quả chuối rừng bổ dọc: thịt ít, hạt đen to (gốc giữa)
  Pr.wildBanana = () => `<path d="M-200,0 Q-150,-90 0,-96 Q150,-90 200,0 Q150,60 0,62 Q-150,60 -200,0Z" fill="#9bbf4a" ${S()}/>` +
    `<path d="M-176,0 Q-130,-64 0,-70 Q130,-64 176,0 Q130,40 0,42 Q-130,40 -176,0Z" fill="#f3ecc8" ${S(.6)}/>` +
    Array.from({ length: 11 }, (_, i) => `<ellipse cx="${-140 + i * 28}" cy="${(i % 2 ? -18 : 14)}" rx="13" ry="10" fill="#1d1a16" ${S(.3)}/>`).join('');
  Pr.leaves = (c = '#2f7a3a') => [[-60, -30, 220], [10, 20, 260], [90, -10, 200], [-120, 30, 180]].map(([r, y, l]) => `<g transform="translate(0 ${y}) rotate(${r - 90})"><path d="M0,0 Q${l * .5},-60 ${l},0 Q${l * .5},50 0,0Z" fill="${c}" ${S(.6)}/></g>`).join('');
  Pr.mountains = (c = '#7aa37f') => `<path d="M-600,0 L-300,-380 L-120,-200 L120,-460 L420,-150 L620,-320 L900,0Z" fill="${c}" ${S()}/><path d="M-300,-380 L-250,-320 L-340,-330Z M120,-460 L180,-380 L70,-400Z" fill="#eef3ee"/>`;
  Pr.coin = () => `<circle r="40" fill="#e0b43a" ${S(.8)}/><text y="16" text-anchor="middle" font-family="BVP" font-weight="800" font-size="46" fill="#8a6414">$</text>`;
})();
