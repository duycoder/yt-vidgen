/* 🖼 Thumbnail designer — plan: channel-log/2026-12-04-thumbnail-designer-plan.md
   The AI paints only the background; the text is drawn here with real fonts on a 1280x720 canvas, and exactly
   that canvas is what gets saved. One renderer (thDraw) serves the editor, the template gallery, the phone
   preview and the export, so they always look the same. */
const TW = 1280, TH_ = 720;
const TH = {tpls: [], fonts: [], bgs: [], d: null, sel: 0, cmp: new Set(['classic-history', 'big-hook', 'curiosity-closeup']),
            img: null, imgUrl: '', title: '', guides: true, hooks: [], chars: [], drag: null, saveT: null, fontsReady: null};

/* ---------- fonts (same files as the server keeps: static/fonts, OFL) ---------- */
const TH_FONTS = [['Cinzel', 'Cinzel.ttf', {weight: '400 900'}], ['Playfair Display', 'PlayfairDisplay.ttf', {weight: '400 900'}],
  ['Playfair Display', 'PlayfairDisplay-Italic.ttf', {weight: '400 900', style: 'italic'}], ['Bebas Neue', 'BebasNeue.ttf', {weight: '100 900'}],
  ['Anton', 'Anton.ttf', {weight: '100 900'}], ['Oswald', 'Oswald.ttf', {weight: '200 900'}], ['Archivo Black', 'ArchivoBlack.ttf', {weight: '100 900'}]];
function thLoadFonts() {
  if (!TH.fontsReady) TH.fontsReady = Promise.all(TH_FONTS.map(([fam, file, desc]) => {
    const f = new FontFace(fam, `url(/fonts/${file})`, desc); document.fonts.add(f); return f.load().catch(() => null); }));
  return TH.fontsReady;
}

/* ---------- design helpers ---------- */
const thClone = o => JSON.parse(JSON.stringify(o));
const thFruit = () => (S.state?.name || '').toUpperCase();
const TH_FIXED = /^(\*?(of|vs|→)\*?)$/i;
function thIsFixed(l) { return TH_FIXED.test((l.text || '').trim()) || (l.text || '').includes('{FRUIT}'); }
/* put a 2-3 word hook into a template's free lines (fixed lines such as "of", "VS", "→", {FRUIT} stay) */
function thFillHook(tpl, hook) {
  const layers = thClone(tpl.layers);
  hook = (hook || '').trim();
  if (!hook) return layers;
  const slots = layers.filter(l => !thIsFixed(l));
  if (!slots.length) return layers;
  const fixedWords = layers.filter(thIsFixed).map(l => l.text.replace(/\*/g, '').toLowerCase());
  let words = hook.split(/\s+/).filter(w => !fixedWords.includes(w.replace(/\*/g, '').toLowerCase()));
  const per = Math.ceil(words.length / slots.length);
  slots.forEach((l, i) => {
    let t = words.slice(i * per, (i + 1) * per).join(' ');
    if (!t) { l.text = ''; return; }
    const tplStarred = /^\*[^*]+\*$/.test(l.text.trim());
    if (!t.includes('*')) {
      if (tplStarred) t = `*${t}*`;
      else if (/\*\?\*$/.test(l.text) && t.endsWith('?')) t = t.slice(0, -1) + '*?*';
    }
    l.text = t;
  });
  return layers;
}
function thFromTemplate(tpl, hook, keep) {
  return {tpl: tpl.id, name: tpl.name, hook: hook || '', layers: thFillHook(tpl, hook), fx: thClone(tpl.fx || {}),
          side: tpl.side, bg_prompt: tpl.bg, character: keep?.character || '', bg: keep?.bg || ''};
}

/* ---------- renderer ---------- */
function thSegments(text) {  // "THE *DARK* SIDE" -> [{t:'THE ',hi:false},{t:'DARK',hi:true},{t:' SIDE',hi:false}]
  return text.split(/(\*[^*]*\*)/).filter(Boolean).map(s => /^\*.*\*$/.test(s) ? {t: s.slice(1, -1), hi: true} : {t: s, hi: false});
}
function thCover(ctx, img, w, h) {
  const r = Math.max(w / img.naturalWidth, h / img.naturalHeight);
  const iw = img.naturalWidth * r, ih = img.naturalHeight * r;
  ctx.drawImage(img, (w - iw) / 2, (h - ih) / 2, iw, ih);
}
/* draw a design at 1280x720 coordinates (ctx may be scaled). Returns each layer's box for dragging/checks. */
function thDraw(ctx, d, img) {
  ctx.save();
  ctx.fillStyle = '#20242c'; ctx.fillRect(0, 0, TW, TH_);
  if (img && img.naturalWidth) thCover(ctx, img, TW, TH_);
  else { ctx.fillStyle = '#5b6170'; ctx.font = '28px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('chọn ảnh nền bên dưới', TW / 2, TH_ / 2); }
  const fx = d.fx || {};
  if (fx.darken && fx.darken !== 'none' && fx.strength) {
    const g = {left: [0, 0, TW * .62, 0], right: [TW, 0, TW * .38, 0], bottom: [0, TH_, 0, TH_ * .45], top: [0, 0, 0, TH_ * .55]}[fx.darken];
    if (g) { const gr = ctx.createLinearGradient(...g); gr.addColorStop(0, `rgba(0,0,0,${fx.strength})`); gr.addColorStop(1, 'rgba(0,0,0,0)');
             ctx.fillStyle = gr; ctx.fillRect(0, 0, TW, TH_); }
  }
  if (fx.vignette) {
    const gr = ctx.createRadialGradient(TW / 2, TH_ / 2, TH_ * .35, TW / 2, TH_ / 2, TW * .72);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, `rgba(0,0,0,${fx.vignette})`);
    ctx.fillStyle = gr; ctx.fillRect(0, 0, TW, TH_);
  }
  if (fx.band) { const b = fx.band; ctx.globalAlpha = b.alpha ?? .6; ctx.fillStyle = b.color || '#000';
    ctx.fillRect(0, (b.y - b.h / 2) * TH_, TW, b.h * TH_); ctx.globalAlpha = 1; }
  if (fx.divider) { ctx.fillStyle = '#fff'; ctx.fillRect(TW / 2 - 4, 0, 8, TH_); }
  const boxes = (d.layers || []).map(l => thLayer(ctx, l));
  ctx.restore();
  return boxes;
}
function thLayer(ctx, l) {
  let text = (l.text || '').replace(/\{FRUIT\}/g, thFruit());
  if (l.upper) text = text.toUpperCase();
  if (!text.trim()) return null;
  const segs = thSegments(text);
  let size = l.size || 80;
  const font = s => `${l.italic ? 'italic ' : ''}${l.weight || 700} ${s}px "${l.font}"`;
  const width = s => { ctx.font = font(s); return segs.reduce((a, g) => a + ctx.measureText(g.t).width, 0); };
  const maxW = (l.maxw || .9) * TW;
  let w = width(size);
  if (w > maxW) { size = Math.max(12, Math.floor(size * maxW / w)); w = width(size); }  // shrink to fit its box
  ctx.font = font(size); ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
  const x0 = l.align === 'left' ? l.x * TW : l.align === 'right' ? l.x * TW - w : l.x * TW - w / 2;
  const y = l.y * TH_;
  const pass = draw => { let x = x0; for (const g of segs) { draw(g, x); x += ctx.measureText(g.t).width; } };
  if (l.sw > 0) {
    ctx.save();
    if (l.shadow) { ctx.shadowColor = `rgba(0,0,0,${l.shadow})`; ctx.shadowBlur = size * .14; ctx.shadowOffsetY = size * .05; }
    ctx.lineJoin = 'round'; ctx.miterLimit = 2; ctx.strokeStyle = l.stroke || '#000'; ctx.lineWidth = l.sw * 2;
    pass((g, x) => ctx.strokeText(g.t, x, y));
    ctx.restore();
  } else if (l.shadow) {
    ctx.save(); ctx.shadowColor = `rgba(0,0,0,${l.shadow})`; ctx.shadowBlur = size * .14; ctx.shadowOffsetY = size * .05;
    pass((g, x) => { ctx.fillStyle = g.hi ? l.hi : l.color; ctx.fillText(g.t, x, y); }); ctx.restore();
  }
  pass((g, x) => { ctx.fillStyle = g.hi ? (l.hi || '#ffd400') : (l.color || '#fff'); ctx.fillText(g.t, x, y); });
  return {x: x0 - l.sw, y: y - size * .6, w: w + 2 * l.sw, h: size * 1.2, size};
}
/* bottom-right corner where YouTube prints the video length */
const TH_SAFE = {x: TW - 200, y: TH_ - 80, w: 200, h: 80};
const thHit = (b, r) => b && b.x < r.x + r.w && b.x + b.w > r.x && b.y < r.y + r.h && b.y + b.h > r.y;

function thImage(url) {
  return new Promise(res => { if (!url) return res(null); const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = url; });
}

/* ---------- editor ---------- */
async function thRender() {
  const box = $('#thCard'); if (!box) return;
  await thLoadFonts();
  const [tp, bg, th] = await Promise.all([api('/api/thumb_templates'), api(`${P()}/thumb_bgs`), api(`${P()}/thumbnails`)]);
  TH.tpls = tp.items; TH.fonts = tp.fonts; TH.bgs = bg.items; TH.title = bg.title;
  if (!TH.d || TH.d._proj !== S.project) {
    TH.d = bg.design || thFromTemplate(TH.tpls.find(t => t.id === 'classic-history') || TH.tpls[0], '', {bg: TH.bgs[0]?.url || ''});
    TH.d._proj = S.project; TH.sel = 0; TH.hooks = []; TH.chars = [];
  }
  let site = 'chatgpt'; try { site = localStorage.getItem('vg_th_ai') || site; } catch {}
  let bsite = 'web_chatgpt'; try { bsite = localStorage.getItem('vg_th_bg') || bsite; } catch {}
  box.innerHTML = `<h2>🖼 Thumbnail designer</h2>
    <p class="muted" style="font-size:12px;margin:0 0 8px">AI chỉ vẽ <b>nền</b> (không chữ, chừa một bên trống); chữ do app viết bằng font thật → đúng chính tả, đổi chữ không cần vẽ lại.
      Thử trước bằng ảnh có sẵn, ưng rồi mới 🎨 tạo nền AI. <code>*từ*</code> = màu nổi bật · <code>{FRUIT}</code> = tên quả.</p>
    <div style="padding:10px;border:1px solid #e0a85a88;border-radius:8px;margin-bottom:10px">
      <div class="row" style="align-items:center;gap:8px">
        <button class="primary" onclick="thAuto()">✨ Tự làm thumbnail bằng Gemini</button>
        <select id="thAutoN" title="Số nền Gemini vẽ = số thumbnail được lưu">${[1, 2, 3, 4].map(n => `<option value="${n}" ${n === 2 ? 'selected' : ''}>${n} thumbnail</option>`).join('')}</select>
        <span class="muted" style="font-size:12px">Gemini đọc cả kịch bản → chọn hook (không lặp tiêu đề), mẫu và nhân vật bất ngờ → vẽ nền → app ghép chữ và lưu vào “Đã lưu”.
          Khoảng 5–10 phút, dùng tài khoản Gemini của anh. Xong vẫn sửa chữ / kéo vị trí / đổi hook được.</span></div>
      <div id="thAutoJob"></div></div>
    <div class="row" style="align-items:flex-end;gap:8px">
      <label style="flex:1;min-width:260px">Hook (2–3 từ, không lặp tiêu đề) <input id="thHook" value="${esc(TH.d.hook || '')}" placeholder="vd: ZERO JUICE?" oninput="thSetHook(this.value)"></label>
      <select id="thAi">${AI_TEXT_SITES.map(([v, l]) => `<option value="${v}" ${v === site ? 'selected' : ''}>${l}</option>`).join('')}</select>
      <button onclick="thAsk('hooks')">💡 Gợi ý hook</button></div>
    <div id="thWarn" class="muted" style="font-size:12px;margin-top:4px"></div>
    <div id="thHooks" class="row" style="gap:6px;margin-top:6px;flex-wrap:wrap"></div>
    <div id="thAskJob"></div>
    <h3 style="margin:12px 0 6px">Mẫu <span class="muted" style="font-size:12px;font-weight:normal">— bấm để áp dụng · tích ☑ tối đa 3 mẫu cho Test &amp; Compare</span></h3>
    <div id="thGallery" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px"></div>
    <div class="row" style="margin-top:6px;gap:6px">
      <button onclick="thTplSave(false)">⭐ Lưu thành mẫu mới</button><button onclick="thTplSave(true)">↻ Cập nhật mẫu đang chọn</button>
      <button onclick="thTplRename()">✏ Đổi tên</button><button onclick="thTplDelete()">🗑 Xoá mẫu</button>
      <span style="flex:1"></span><button class="primary" onclick="thCompare()">🧪 Tạo bộ Test &amp; Compare</button></div>
    <div class="row" style="margin-top:12px;align-items:flex-start;gap:14px">
      <div style="flex:1;min-width:320px;max-width:860px">
        <canvas id="thCv" width="${TW}" height="${TH_}" style="width:100%;border-radius:8px;cursor:move;background:#111"></canvas>
        <div class="row" style="gap:10px;margin-top:4px;font-size:12px">
          <label class="row" style="gap:4px"><input type="checkbox" id="thGuides" ${TH.guides ? 'checked' : ''} onchange="TH.guides=this.checked;thPaint()"> vùng an toàn</label>
          <span class="muted">kéo chữ trên ảnh để di chuyển</span><span style="flex:1"></span>
          <button class="primary" onclick="thSave()">💾 Lưu thumbnail</button></div></div>
      <div style="width:200px"><div class="muted" style="font-size:12px">Cỡ điện thoại (168×94)</div>
        <canvas id="thPhone" width="336" height="188" style="width:168px;height:94px;border-radius:4px;background:#111"></canvas>
        <div id="thFx" style="margin-top:10px;font-size:12px"></div></div></div>
    <div id="thLayers" style="margin-top:10px"></div>
    <h3 style="margin:14px 0 6px">Ảnh nền</h3>
    <div class="row" style="gap:6px;flex-wrap:wrap">
      <button onclick="thUpload()">⬆ Tải ảnh lên</button><button onclick="thFrames()">🎞 Lấy khung hình từ video</button>
      <span class="muted" style="margin-left:8px">🎨 AI vẽ nền theo mẫu:</span>
      <select id="thBgSite">${THUMB_SITES.map(([v, l]) => `<option value="${v}" ${v === bsite ? 'selected' : ''}>${l}</option>`).join('')}</select>
      <select id="thBgN">${[1, 2, 3, 4].map(n => `<option value="${n}" ${n === 2 ? 'selected' : ''}>${n} nền</option>`).join('')}</select>
      <input id="thChar" style="min-width:240px;flex:1" value="${esc(TH.d.character || '')}" placeholder="nhân vật (tuỳ mẫu) — vd: a Soviet cosmonaut in a 1960s suit" oninput="TH.d.character=this.value;thAutosave()">
      <button onclick="thAsk('chars')">🧑 Gợi ý nhân vật</button>
      <button class="primary" onclick="thBgAi()">🎨 Tạo nền</button></div>
    <div id="thChars" style="margin-top:6px"></div><div id="thBgJob"></div>
    <div id="thBgs" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:6px;margin-top:8px;max-height:420px;overflow:auto"></div>
    <h3 style="margin:14px 0 6px">Đã lưu <span class="muted" style="font-size:12px;font-weight:normal">— output/thumbnails, JPG 1280×720 &lt; 2 MB</span></h3>
    <div id="thSaved" class="row" style="align-items:flex-start;gap:10px"></div>
    <details style="margin-top:12px"><summary class="muted" style="cursor:pointer">Chế độ cũ: AI vẽ cả ảnh lẫn chữ</summary>
      <div class="form-grid" style="margin-top:8px">
        <label>Chữ trên thumbnail <span class="muted">(dùng | để xuống dòng)</span><input id="thT" value="${esc(th.text)}" maxlength="80"></label>
        <label>Nhân vật lịch sử bên trái<input id="thI" value="${esc(th.idea)}"></label></div>
      <div class="row" style="margin-top:8px"><select id="thS">${THUMB_SITES.map(([v, l]) => `<option value="${v}">${l}</option>`).join('')}</select>
        <select id="thN">${[1, 2, 3, 4].map(n => `<option value="${n}">${n} ảnh</option>`).join('')}</select>
        <button onclick="makeThumb()">🖼 AI tạo cả ảnh</button></div><div id="thJob"></div></details>`;
  thBindCanvas();
  thSaved(th.items);
  await thSetBg(TH.d.bg, true);
  thPanels(); thGallery(); thBgList(); thHooksList(); thWarn();
}

async function thSetBg(url, quiet) {
  TH.d.bg = url || ''; TH.img = await thImage(url); thPaint(); if (!quiet) { thGallery(); thAutosave(); thBgList(); }
}
function thPaint() {
  const cv = $('#thCv'); if (!cv) return;
  const ctx = cv.getContext('2d');
  TH.boxes = thDraw(ctx, TH.d, TH.img);
  if (TH.guides) {
    ctx.save(); ctx.setLineDash([12, 8]); ctx.lineWidth = 3;
    const bad = TH.boxes.some(b => thHit(b, TH_SAFE));
    ctx.strokeStyle = bad ? '#ff4040' : 'rgba(255,255,255,.7)'; ctx.strokeRect(TH_SAFE.x, TH_SAFE.y, TH_SAFE.w - 2, TH_SAFE.h - 2);
    ctx.fillStyle = bad ? '#ff4040' : 'rgba(255,255,255,.8)'; ctx.font = '20px sans-serif'; ctx.textAlign = 'center';
    ctx.fillText('độ dài video', TH_SAFE.x + TH_SAFE.w / 2, TH_SAFE.y + TH_SAFE.h / 2);
    const b = TH.boxes[TH.sel]; if (b) { ctx.setLineDash([6, 6]); ctx.strokeStyle = '#4da3ff'; ctx.lineWidth = 2; ctx.strokeRect(b.x, b.y, b.w, b.h); }
    ctx.restore();
  }
  const ph = $('#thPhone'); if (ph) { const p = ph.getContext('2d'); p.setTransform(ph.width / TW, 0, 0, ph.height / TH_, 0, 0); thDraw(p, TH.d, TH.img); }
}
function thBindCanvas() {
  const cv = $('#thCv');
  const pt = e => { const r = cv.getBoundingClientRect(); return {x: (e.clientX - r.left) * TW / r.width, y: (e.clientY - r.top) * TH_ / r.height}; };
  cv.onpointerdown = e => {
    const p = pt(e);
    const i = (TH.boxes || []).map((b, i) => [b, i]).reverse().find(([b]) => b && p.x >= b.x && p.x <= b.x + b.w && p.y >= b.y && p.y <= b.y + b.h)?.[1];
    if (i === undefined) return;
    TH.sel = i; const l = TH.d.layers[i]; TH.drag = {p, x: l.x, y: l.y}; cv.setPointerCapture(e.pointerId); thPanels(); thPaint();
  };
  cv.onpointermove = e => {
    if (!TH.drag) return; const p = pt(e), l = TH.d.layers[TH.sel];
    l.x = Math.round((TH.drag.x + (p.x - TH.drag.p.x) / TW) * 1000) / 1000; l.y = Math.round((TH.drag.y + (p.y - TH.drag.p.y) / TH_) * 1000) / 1000; thPaint();
  };
  cv.onpointerup = () => { if (TH.drag) { TH.drag = null; thAutosave(); thWarn(); } };
}

/* ---------- text layers panel ---------- */
function thPanels() {
  const fontSel = v => TH.fonts.map(f => `<option ${f === v ? 'selected' : ''}>${f}</option>`).join('');
  $('#thLayers').innerHTML = TH.d.layers.map((l, i) => `
    <div class="row" style="gap:6px;align-items:center;padding:6px;border-radius:6px;margin-bottom:4px;${i === TH.sel ? 'background:#ffffff10;outline:1px solid #4da3ff55' : ''}" onclick="if(TH.sel!==${i}){TH.sel=${i};thPanels();thPaint()}">
      <b style="width:18px">${i + 1}</b>
      <input style="flex:1;min-width:160px" value="${esc(l.text)}" oninput="thL(${i},'text',this.value)">
      <select onchange="thL(${i},'font',this.value)">${fontSel(l.font)}</select>
      <label title="cỡ chữ">↕<input type="number" min="12" max="400" value="${l.size}" style="width:62px" oninput="thL(${i},'size',+this.value)"></label>
      <label title="màu chữ"><input type="color" value="${l.color}" oninput="thL(${i},'color',this.value)"></label>
      <label title="màu nổi bật (*từ*)">★<input type="color" value="${l.hi || '#ffd400'}" oninput="thL(${i},'hi',this.value)"></label>
      <label title="màu viền"><input type="color" value="${l.stroke || '#000000'}" oninput="thL(${i},'stroke',this.value)"></label>
      <label title="độ dày viền">viền<input type="number" min="0" max="20" value="${l.sw}" style="width:48px" oninput="thL(${i},'sw',+this.value)"></label>
      <label title="bóng đổ 0–1">bóng<input type="number" min="0" max="1" step=".1" value="${l.shadow}" style="width:52px" oninput="thL(${i},'shadow',+this.value)"></label>
      <label title="nghiêng"><input type="checkbox" ${l.italic ? 'checked' : ''} onchange="thL(${i},'italic',this.checked)"><i>I</i></label>
      <label title="viết hoa"><input type="checkbox" ${l.upper ? 'checked' : ''} onchange="thL(${i},'upper',this.checked)">AA</label>
      <select title="canh lề" onchange="thL(${i},'align',this.value)">${['left', 'center', 'right'].map(a => `<option ${a === l.align ? 'selected' : ''}>${a}</option>`).join('')}</select>
      <button title="xoá dòng" onclick="event.stopPropagation();thDelLayer(${i})">✕</button></div>`).join('')
    + `<button onclick="thAddLayer()">＋ Thêm dòng chữ</button>`;
  const fx = TH.d.fx || {};
  $('#thFx').innerHTML = `<div class="muted">Làm tối nền</div>
    <select style="width:100%" onchange="thFx('darken',this.value)">${['none', 'left', 'right', 'top', 'bottom'].map(v => `<option ${v === (fx.darken || 'none') ? 'selected' : ''}>${v}</option>`).join('')}</select>
    <input type="range" min="0" max="0.9" step="0.05" value="${fx.strength || 0}" style="width:100%" oninput="thFx('strength',+this.value)">
    <div class="muted">Tối viền ảnh</div><input type="range" min="0" max="0.9" step="0.05" value="${fx.vignette || 0}" style="width:100%" oninput="thFx('vignette',+this.value)">`;
}
function thL(i, k, v) { TH.d.layers[i][k] = v; thPaint(); thAutosave(); if (k === 'text') thWarn(); }
function thFx(k, v) { TH.d.fx = TH.d.fx || {}; TH.d.fx[k] = v; thPaint(); thAutosave(); }
function thAddLayer() {
  const base = TH.d.layers[TH.sel] || {font: 'Anton', size: 90, color: '#ffffff', hi: '#ffd400', stroke: '#000000', sw: 6, shadow: .6,
                                       align: 'center', weight: 700, italic: false, upper: true, maxw: .6, x: .5, y: .5};
  TH.d.layers.push({...thClone(base), text: 'TEXT', y: Math.min(.9, base.y + .15)}); TH.sel = TH.d.layers.length - 1; thPanels(); thPaint(); thAutosave();
}
function thDelLayer(i) { TH.d.layers.splice(i, 1); TH.sel = 0; thPanels(); thPaint(); thAutosave(); thWarn(); }

/* ---------- hook: fill the template, warn when it repeats the title ---------- */
function thSetHook(v) {
  TH.d.hook = v;
  const tpl = TH.tpls.find(t => t.id === TH.d.tpl);
  if (tpl) TH.d.layers = thFillHook({...tpl, layers: TH.d.layers.map((l, i) => ({...l, text: tpl.layers[i]?.text ?? l.text}))}, v);
  thPanels(); thPaint(); thWarn(); thAutosave(); clearTimeout(TH.galT); TH.galT = setTimeout(thGallery, 400);
}
const TH_STOP = new Set(['the', 'of', 'and', 'a', 'an', 'in', 'on', 'to', 'that', 'this', 'with', 'for', 'its', 'how', 'why', 'what']);
function thWarn() {
  const el = $('#thWarn'); if (!el) return;
  const words = s => (s || '').toLowerCase().replace(/[^a-z0-9à-ỹ\s]/gi, ' ').split(/\s+/).filter(w => w.length > 2 && !TH_STOP.has(w));
  const title = new Set(words(TH.title));
  const text = TH.d.layers.map(l => l.text.replace(/\{FRUIT\}/g, '')).join(' ');
  const rep = [...new Set(words(text).filter(w => title.has(w)))];
  const safe = (TH.boxes || []).some(b => thHit(b, TH_SAFE));
  el.innerHTML = [rep.length ? `⚠ Chữ lặp lại tiêu đề video (“${esc(TH.title)}”): <b>${esc(rep.join(', '))}</b> — thumbnail nên nói điều mới.` : '',
                  safe ? '⚠ Có chữ nằm trong góc dưới-phải: YouTube in độ dài video đè lên đó.' : ''].filter(Boolean).join('<br>')
    || `<span style="color:#5c5">✓ Không lặp tiêu đề “${esc(TH.title)}”</span>`;
}
function thHooksList() {
  $('#thHooks').innerHTML = TH.hooks.map(h => `<button title="${esc(h.why || '')}" onclick="$('#thHook').value=this.dataset.h;thSetHook(this.dataset.h)" data-h="${esc(h.hook)}">${esc(h.hook)}</button>`).join('');
}
function thCharsList() {
  const cur = TH.d.character || '';
  $('#thChars').innerHTML = TH.chars.map((c, i) => `<label class="row" style="gap:6px;font-size:13px;margin:2px 0;cursor:pointer;align-items:flex-start">
      <input type="radio" name="thCharPick" style="margin-top:3px" ${cur && cur === c.look ? 'checked' : ''}
        onchange="TH.d.character=TH.chars[${i}].look;$('#thChar').value=TH.d.character;thAutosave()">
      <span>${c.surprising ? '<span title="tương phản bất ngờ" style="color:#ffd400">★ bất ngờ</span>' : '<span class="muted">thường</span>'}
      <b>${esc(c.name)}</b> <span class="muted">${esc(c.era || '')} — ${esc(c.why || '')}</span></span></label>`).join('')
    + (TH.chars.length ? `<label class="row" style="gap:6px;font-size:13px;margin:4px 0 2px;cursor:pointer">
      <input type="radio" name="thCharPick" ${cur ? '' : 'checked'}
        onchange="TH.d.character='';$('#thChar').value='';thAutosave()"> không dùng nhân vật</label>` : '');
}
async function thAsk(what) {
  const site = $('#thAi').value;
  if (await needApiKey(site, () => thAsk(what))) return;
  try { localStorage.setItem('vg_th_ai', site); } catch {}
  try {
    const job = await api(`${P()}/${what === 'hooks' ? 'thumb_hooks' : 'thumb_characters'}`, {method: 'POST', json: {site}});
    watchJob(job, '#thAskJob', async () => {
      const j = await api(`/api/jobs/${job.id}`); $('#thAskJob').innerHTML = '';
      if (what === 'hooks') { TH.hooks = j.result || []; thHooksList(); } else { TH.chars = j.result || []; thCharsList(); }
    });
  } catch (e) { toast(e.message); }
}

/* ---------- templates ---------- */
async function thGallery() {
  const g = $('#thGallery'); if (!g) return;
  g.innerHTML = TH.tpls.map(t => `<div style="border-radius:8px;padding:4px;${t.id === TH.d.tpl ? 'outline:2px solid #4da3ff' : 'outline:1px solid #ffffff18'}">
      <canvas data-t="${esc(t.id)}" width="400" height="225" style="width:100%;border-radius:6px;cursor:pointer" title="${esc(t.best || '')}" onclick="thApply('${esc(t.id)}')"></canvas>
      <div class="row" style="justify-content:space-between;font-size:12px"><span><b>${esc(t.name)}</b></span>
        <label title="đưa vào bộ Test & Compare"><input type="checkbox" ${TH.cmp.has(t.id) ? 'checked' : ''} onchange="thCmp('${esc(t.id)}',this)"></label></div></div>`).join('');
  for (const cv of g.querySelectorAll('canvas')) {
    const t = TH.tpls.find(x => x.id === cv.dataset.t), ctx = cv.getContext('2d');
    ctx.setTransform(cv.width / TW, 0, 0, cv.height / TH_, 0, 0);
    thDraw(ctx, {...thFromTemplate(t, TH.d.hook)}, TH.img);
  }
}
function thCmp(id, el) {
  if (el.checked && TH.cmp.size >= 3) { el.checked = false; return toast('Tối đa 3 mẫu (YouTube Test & Compare thử 3 ảnh)'); }
  el.checked ? TH.cmp.add(id) : TH.cmp.delete(id);
}
function thApply(id) {
  const t = TH.tpls.find(x => x.id === id); if (!t) return;
  TH.d = {...thFromTemplate(t, TH.d.hook, TH.d), _proj: S.project}; TH.sel = 0;
  thPanels(); thPaint(); thGallery(); thWarn(); thAutosave();
}
function thAsTemplate(id, name) {
  const cur = TH.tpls.find(t => t.id === TH.d.tpl) || {};
  return {id, name, best: cur.best || '', layers: thClone(TH.d.layers), bg: TH.d.bg_prompt || cur.bg || '', side: TH.d.side || cur.side || 'right',
          character: cur.character || 'none', fx: thClone(TH.d.fx || {})};
}
async function thTplSave(update) {
  let id = TH.d.tpl, name = TH.d.name;
  if (!update) {
    name = prompt('Tên mẫu mới:', (name || 'Mẫu') + ' (của tôi)'); if (!name) return;
    id = name.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50) || 'mau';
    while (TH.tpls.some(t => t.id === id)) id += '-2';
  } else if (!confirm(`Ghi đè mẫu “${name}” bằng thiết kế hiện tại?`)) return;
  const r = await api('/api/thumb_templates', {method: 'POST', json: thAsTemplate(id, name)});
  TH.tpls = r.items; TH.d.tpl = id; TH.d.name = name; thGallery(); thAutosave(); toast('Đã lưu mẫu');
}
async function thTplRename() {
  const t = TH.tpls.find(x => x.id === TH.d.tpl); if (!t) return;
  const name = prompt('Tên mới:', t.name); if (!name) return;
  TH.tpls = (await api('/api/thumb_templates', {method: 'POST', json: {...t, name}})).items; TH.d.name = name; thGallery();
}
async function thTplDelete() {
  const t = TH.tpls.find(x => x.id === TH.d.tpl); if (!t || !confirm(`Xoá mẫu “${t.name}” (mọi dự án)?`)) return;
  TH.tpls = (await api(`/api/thumb_templates/${encodeURIComponent(t.id)}`, {method: 'DELETE'})).items; thGallery();
}

/* ---------- backgrounds ---------- */
function thBgList() {
  const el = $('#thBgs'); if (!el) return;
  el.innerHTML = TH.bgs.map(b => `<div style="position:relative">
      <img src="${b.url}" loading="lazy" style="width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:6px;cursor:pointer;${b.url === TH.d.bg ? 'outline:3px solid #4da3ff' : ''}" title="${esc(b.group)} · ${esc(b.name)}" onclick="thSetBg('${b.url}')">
      <span class="badge" style="left:4px;right:auto;top:4px;font-size:11px">${esc(b.group)}</span>
      ${b.group !== 'ảnh dự án' ? `<button style="position:absolute;right:4px;bottom:8px;padding:0 6px" title="xoá" onclick="thDelBg('${esc(b.name)}')">🗑</button>` : ''}</div>`).join('');
}
function thUpload() {
  const inp = document.createElement('input'); inp.type = 'file'; inp.accept = 'image/*';
  inp.onchange = async () => { const fd = new FormData(); fd.append('file', inp.files[0]);
    try { const r = await api(`${P()}/thumb_bg/upload`, {method: 'POST', body: fd}); TH.bgs = r.items; thSetBg(r.url); } catch (e) { toast(e.message); } };
  inp.click();
}
async function thFrames() {
  toast('Đang lấy khung hình…');
  try { TH.bgs = (await api(`${P()}/thumb_bg/frames`, {method: 'POST', json: {n: 8}})).items; thBgList(); toast('Đã thêm 8 khung hình'); } catch (e) { toast(e.message); }
}
async function thDelBg(n) {
  try { TH.bgs = (await api(`${P()}/thumb_bg/${encodeURIComponent(n)}`, {method: 'DELETE'})).items; thBgList(); } catch (e) { toast(e.message); }
}
async function thBgAi() {
  const site = $('#thBgSite').value;
  try { localStorage.setItem('vg_th_bg', site); } catch {}
  if (await needApiKey({gemini: 'api_gemini', openai: 'api_openai'}[site] || site, () => thBgAi())) return;
  const cur = TH.tpls.find(t => t.id === TH.d.tpl);
  try {
    const job = await api(`${P()}/thumb_bg/ai`, {method: 'POST', json: {site, n: +$('#thBgN').value, template: TH.d.tpl,
      tpl: cur ? null : thAsTemplate('tmp', 'tmp'), character: TH.d.character || ''}});
    watchJob(job, '#thBgJob', async () => {
      const j = await api(`/api/jobs/${job.id}`); $('#thBgJob').innerHTML = '';
      TH.bgs = j.result?.items || TH.bgs; thBgList();
      if (j.result?.made?.length) { await thSetBg(j.result.made[0]); toast(`Đã tạo ${j.result.made.length} nền — bấm từng nền để so với chữ`); }
    });
  } catch (e) { toast(e.message); }
}

/* ---------- save / compare ---------- */
function thAutosave() {
  clearTimeout(TH.saveT);
  TH.saveT = setTimeout(() => { const {_proj, ...d} = TH.d; api(`${P()}/thumb_design`, {method: 'POST', json: d}).catch(() => {}); }, 800);
}
async function thExport(d, img, label) {
  const cv = document.createElement('canvas'); cv.width = TW; cv.height = TH_;
  thDraw(cv.getContext('2d'), d, img);
  const blob = await new Promise(r => cv.toBlob(r, 'image/png'));
  const {_proj, ...design} = d;
  const fd = new FormData(); fd.append('file', blob, 'thumb.png'); fd.append('design', JSON.stringify(design)); fd.append('label', label || '');
  return api(`${P()}/thumb_save`, {method: 'POST', body: fd});
}
/* ✨ one click: Gemini picks hook + template + character and paints the backgrounds; here the hook goes on each one
   with the real fonts and each is saved (output/thumbnails) */
async function thAuto() {
  try {
    const job = await api(`${P()}/thumb_auto`, {method: 'POST', json: {site: 'gemini', img_site: 'web_gemini', n: +$('#thAutoN').value}});
    watchJob(job, '#thAutoJob', async () => {
      const r = (await api(`/api/jobs/${job.id}`)).result; if (!r) return;
      const tpl = TH.tpls.find(t => t.id === r.template) || TH.tpls[0];
      TH.hooks = r.hooks || []; TH.bgs = r.items || TH.bgs;
      TH.d = {...thFromTemplate(tpl, r.hook, {character: r.character, bg: r.made[0]}), _proj: S.project}; TH.sel = 0;
      let saved;
      for (const [i, url] of r.made.entries()) {
        const img = await thImage(url);
        saved = await thExport({...TH.d, bg: url}, img, `gemini-${tpl.id}-${i + 1}`);
      }
      if (saved) thSaved(saved.items);
      await thSetBg(r.made[0]);
      $('#thHook').value = TH.d.hook; $('#thChar').value = TH.d.character || '';
      thPanels(); thHooksList(); thWarn();
      toast(`✨ Đã lưu ${r.made.length} thumbnail “${r.hook}” — xem mục Đã lưu; bấm hook khác ở trên để thử chữ khác`);
      $('#thSaved')?.scrollIntoView({behavior: 'smooth', block: 'center'});
    });
  } catch (e) { toast(e.message); }
}
async function thSave() {
  if (!TH.img) return toast('Chọn ảnh nền trước');
  try { const r = await thExport(TH.d, TH.img, TH.d.tpl); thSaved(r.items); toast(`Đã lưu ${r.name} (${r.kb} KB)`); } catch (e) { toast(e.message); }
}
async function thCompare() {
  if (!TH.img) return toast('Chọn ảnh nền trước');
  const ids = [...TH.cmp].filter(id => TH.tpls.some(t => t.id === id));
  if (!ids.length) return toast('Tích ☑ 1–3 mẫu trong thư viện');
  let r;
  for (const id of ids) r = await thExport(thFromTemplate(TH.tpls.find(t => t.id === id), TH.d.hook, TH.d), TH.img, 'test-' + id);
  thSaved(r.items); toast(`Đã lưu ${ids.length} thumbnail cùng hook để Test & Compare trên YouTube`);
}
function thSaved(items) {
  $('#thSaved').innerHTML = (items || []).map(t => `
    <div style="width:260px"><img src="${t.url}" style="width:100%;border-radius:6px;cursor:zoom-in" onclick="window.open('${t.url}','_blank')">
      <div class="row" style="justify-content:space-between"><span class="muted" style="font-size:12px">${esc(t.name)} · ${t.kb} KB</span>
        <button onclick="delThumb('${esc(t.name)}')" title="Xoá">🗑</button></div></div>`).join('') || '<span class="muted">Chưa có thumbnail.</span>';
}
