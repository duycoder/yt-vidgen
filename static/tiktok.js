/* 🎬 TikTok story episodes (about 60 s animated mini-movies; not YouTube Shorts).
   💡 story ideas -> ✍ AI writes the episode (beats: shot, speaker, line) -> 🎙 one voice per speaker
   -> ▶ Codex / Claude Code animate tiktok.mp4, or 📋 one line to paste into Antigravity.
   Each episode: projects/<fruit>/tiktok/NN-slug/; the fruit's hero: projects/<fruit>/character/. */
const TK_AGENTS = {codex: 'Codex (chạy nền)', claude: 'Claude Code (chạy nền)', antigravity: 'Antigravity (dán prompt)'};

async function renderTiktok() {
  const box = $('#tiktokCard'); if (!box || !S.project) return;
  let r; try { r = await api(`${P()}/tiktok`); } catch (e) { box.innerHTML = `<p>${esc(e.message)}</p>`; return; }
  S.tiktok = r;
  const [lo, hi, d] = r.seconds, site0 = localStorage.getItem('vg_tk_site') || 'chatgpt';
  const ch = r.character;
  box.innerHTML = `<h2>🎬 TikTok — phim kể chuyện ~60s</h2>
    <p class="muted" style="font-size:12px;margin:4px 0 8px">Khác Shorts: mỗi tập là 1 câu chuyện hoạt hình 2D (mở đầu → rắc rối → bất ngờ → kết),
      người dẫn chuyện + nhân vật trái cây + tối đa 2 vai phụ, mỗi vai 1 giọng. Câu chuyện chở 1–3 fact thật rồi kéo người xem về video dài trên YouTube @TheBoiFruit.
      Luật: skill <code>the-boi-fruit-animation</code>. Mỗi tập 1 thư mục <code>tiktok/NN-…/</code>.</p>
    <div class="row" style="gap:8px;align-items:center">
      <label style="flex:1;min-width:260px">Link video YouTube dài của quả này <input id="tkUrl" value="${esc(r.destination?.matched ? r.destination.url : '')}" placeholder="https://youtu.be/… (trống = dùng link kênh, sẽ bị đánh dấu cần bổ sung)"></label>
      <label class="row" style="gap:4px" title="Chỉ tích khi link trong bio TikTok đã bấm được: CTA mới được nói 'link in bio'"><input type="checkbox" id="tkBio" ${r.destination?.bio_link ? 'checked' : ''}> bio TikTok có link bấm được</label>
      <button onclick="tkDest()">💾 Lưu</button></div>
    <div class="muted" style="font-size:12px;margin-top:4px">${ch ? `Nhân vật chính: <b>${esc(ch.name)}</b> — ${esc(ch.personality || '')} · ${r.character_art.length ? r.character_art.length + ' hình vẽ trong character/ (mọi tập dùng lại)' : 'chưa có hình: tập đầu tiên agent sẽ vẽ và lưu vào character/'}` : 'Chưa có nhân vật: tập đầu tiên sẽ tạo nhân vật chính và lưu ở character/ để mọi tập sau dùng lại.'}</div>
    <div class="form-grid" style="margin-top:8px">
      <label>AI viết<select id="tkSite" onchange="localStorage.setItem('vg_tk_site',this.value)">${AI_TEXT_SITES.map(([v, l]) => `<option value="${v}" ${v === site0 ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
      <label>Độ dài (giây)<input id="tkSecs" type="number" min="${lo}" max="${hi}" value="${d}"></label></div>
    <div class="row" style="gap:8px;margin-top:8px"><button onclick="tkIdeas()">💡 Gợi ý 3 câu chuyện</button>
      <button onclick="tkBatch()">📦 Viết cả 3 tập (batch tuần)</button></div>
    <div id="tkIdeaJob"></div>
    <div id="tkIdeas" style="margin-top:6px">${tkIdeasHtml(r.ideas)}</div>
    <label style="display:block;margin-top:8px">Câu chuyện (chọn ở trên hoặc tự viết)<textarea id="tkIdea" rows="2" placeholder="vd: Yuzu Boi gets lost on the way to a winter bath in Japan and finds out why people float yuzu in hot water"></textarea></label>
    <div class="row" style="margin-top:8px;gap:8px"><button class="primary" onclick="tkCreate()">✍ Viết tập TikTok</button></div>
    <div id="tkNewJob"></div>
    <div id="tkList">${r.items.map(tkItemHtml).join('') || '<p class="muted" style="margin-top:10px">Chưa có tập nào.</p>'}</div>`;
}
function tkIdeaText(x) { return `${x.title} — ${x.logline || ''} Facts: ${x.fact || ''}. Hook: ${x.hook || ''}`; }
function tkIdeasHtml(ideas) {
  return (ideas || []).map(x => `<label style="display:block;padding:6px 8px;margin:4px 0;border:1px solid #8884;border-radius:6px;cursor:pointer;font-size:13px">
      <input type="radio" name="tkIdeaPick" onchange="$('#tkIdea').value=${esc(JSON.stringify(tkIdeaText(x)))}">
      <b>${esc(x.title)}</b> · <i>"${esc(x.hook)}"</i><br>${esc(x.logline || '')}<br>
      <span class="muted">🧠 ${esc(x.fact)}${x.why ? ' — ' + esc(x.why) : ''}</span></label>`).join('');
}
const tkOpts = () => ({site: $('#tkSite').value, seconds: +$('#tkSecs').value});
async function tkDest() {
  try { await api(`${P()}/tiktok/settings`, {method: 'PUT', json: {video_url: $('#tkUrl').value.trim(), bio_link: $('#tkBio').checked}});
        toast('✓ Đã lưu link YouTube cho TikTok'); } catch (e) { toast(e.message); }
}
async function tkIdeas() {
  try {
    const r = await api(`${P()}/tiktok/ideas`, {method: 'POST', json: tkOpts()});
    watchJob(r, '#tkIdeaJob', j => { $('#tkIdeas').innerHTML = tkIdeasHtml(j?.result?.ideas); toast('✓ Có ý tưởng — chọn 1 cái'); });
  } catch (e) { toast(e.message); }
}
async function tkBatch() {
  try {
    const r = await api(`${P()}/tiktok/batch`, {method: 'POST', json: tkOpts()});
    watchJob(r, '#tkIdeaJob', () => { toast('✓ Đã viết 3 tập — đọc, sửa, rồi 🎙 thu giọng từng tập'); renderTiktok(); });
  } catch (e) { toast(e.message); }
}
async function tkCreate() {
  const idea = $('#tkIdea').value.trim();
  if (!idea) return toast('Chọn 1 câu chuyện hoặc tự viết');
  try {
    const r = await api(`${P()}/tiktok`, {method: 'POST', json: {...tkOpts(), idea}});
    watchJob(r, '#tkNewJob', () => { toast('✓ Đã viết tập — đọc, sửa, rồi 🎙 thu giọng'); renderTiktok(); });
  } catch (e) { toast(e.message); }
}

function tkFile(x, k) { return `/files/${encodeURIComponent(S.project)}/${x.files[k].split('/').map(encodeURIComponent).join('/')}?v=${x.mtime[k]}`; }
function tkSpeakers(x) {
  const out = [S.tiktok.narrator, ...(x.cast || []).map(c => c.name)];
  (x.beats || []).forEach(b => { if (b.speaker && !out.includes(b.speaker)) out.push(b.speaker); });
  return out;
}
function tkBeatRow(b, i, sp) {
  return `<tr class="tkBeat"><td>${i + 1}</td>
    <td><input class="tkShot" type="number" min="1" value="${b.shot || 1}" style="width:52px"></td>
    <td><select class="tkSp">${sp.map(s => `<option ${s === b.speaker ? 'selected' : ''}>${esc(s)}</option>`).join('')}</select></td>
    <td><textarea class="tkL" rows="2">${esc(b.line || '')}</textarea></td>
    <td><textarea class="tkT" rows="2">${esc(b.text || '')}</textarea></td>
    <td><textarea class="tkV" rows="2">${esc(b.visual || '')}</textarea></td></tr>`;
}
function tkItemHtml(x) {
  const id = x.id, sp = tkSpeakers(x), ag0 = localStorage.getItem('vg_tk_agent') || 'codex';
  const voices = S.tiktok.voices;
  return `<div class="tk-item" data-id="${esc(id)}" data-voice="${x.files.voice ? 1 : ''}" style="margin-top:12px;padding:10px;border:1px solid #8886;border-radius:8px">
    <div class="row" style="gap:8px;align-items:baseline"><b style="font-size:14px">${esc(x.title || id)}</b>
      <span class="muted" style="font-size:12px">${esc(id)} · ${esc(x.created || '')} · ${(x.beats || []).length} câu, ${new Set((x.beats || []).map(b => b.shot)).size} cảnh${x.voice_seconds ? ` · giọng ${x.voice_seconds}s` : ''}</span></div>
    ${x.files.video ? `<div class="row" style="gap:12px;align-items:flex-start;margin-top:8px"><video controls src="${tkFile(x, 'video')}" style="width:240px;max-height:430px;background:#000;border-radius:6px"></video>
       <div style="font-size:12px">${x.files.cover ? `<a href="${tkFile(x, 'cover')}" target="_blank">cover.png</a><br>` : ''}
       ${x.files.caption ? `<a href="${tkFile(x, 'caption')}" target="_blank">caption.txt</a><br>` : ''}
       ${x.files.notes ? `<a href="${tkFile(x, 'notes')}" target="_blank">notes.md</a> (đọc trước khi đăng)` : ''}</div></div>` : ''}
    <div style="font-size:12px;margin-top:4px">📖 ${esc(x.logline || '')}
      ${(x.facts || []).length ? `<br>🧠 <b>Fact:</b> ${esc(x.facts.join(' · '))}` : ''}
      ${x.destination?.url ? `<br>▶ <a href="${esc(x.destination.url)}" target="_blank">${esc(x.destination.url)}</a>` : ''}
      ${(x.cast || []).length ? `<br>🎭 ${x.cast.map(c => `<b>${esc(c.name)}</b> (${esc(c.role || '')})`).join(', ')}` : ''}
      ${(x.verify || []).length ? `<br><span style="color:#e8a33d">⚠ Cần kiểm tra: ${esc(x.verify.join(' · '))}</span>` : ''}</div>
    <details ${x.files.video ? '' : 'open'} style="margin-top:6px"><summary>Kịch bản — sửa trực tiếp</summary>
      <label style="display:block;margin-top:6px">Tiêu đề<input class="tkTitle" value="${esc(x.title || '')}"></label>
      <table style="width:100%;font-size:12px;margin-top:6px;border-collapse:collapse"><tr><th>#</th><th>Cảnh</th><th>Ai nói</th><th>Lời</th><th>Chữ trên màn hình</th><th>Hình</th></tr>
        ${(x.beats || []).map((b, i) => tkBeatRow(b, i, sp)).join('')}</table>
      <button style="margin-top:4px" onclick="tkAddBeat('${esc(id)}')">+ Thêm câu</button>
      <label style="display:block;margin-top:6px">End card<input class="tkEnd" value="${esc(x.end_card || '')}"></label>
      <label style="display:block;margin-top:6px">Caption<textarea class="tkCap" rows="2">${esc(x.caption || '')}</textarea></label>
      <div class="row" style="margin-top:6px;gap:8px"><button onclick="tkSave('${esc(id)}')">💾 Lưu kịch bản</button>
        <span class="muted" style="font-size:12px">Xoá lời của 1 câu = bỏ câu đó. Sửa xong nhớ 🎙 thu lại giọng.</span></div></details>
    <div style="margin-top:8px;font-size:13px">Giọng từng vai:
      ${sp.map(s => `<label style="display:inline-flex;gap:4px;align-items:center;margin:2px 8px 2px 0">${esc(s)}
        <select class="tkVoice" data-sp="${esc(s)}">${Object.entries(voices).map(([v, l]) => `<option value="${v}" ${v === (x.voices || {})[s] ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select></label>`).join('')}</div>
    <div class="row" style="margin-top:6px;gap:8px;align-items:center">
      <button onclick="tkVoice('${esc(id)}')">🎙 ${x.files.voice ? 'Thu lại giọng' : 'Thu giọng'}</button>
      ${x.files.voice ? `<audio controls src="${tkFile(x, 'voice')}" style="height:32px"></audio>` : ''}</div>
    <div class="row" style="margin-top:8px;gap:8px;align-items:center">Agent
      <select class="tkAgent" onchange="localStorage.setItem('vg_tk_agent',this.value)">${Object.keys(TK_AGENTS).map(a => `<option value="${a}" ${a === ag0 ? 'selected' : ''}>${TK_AGENTS[a]}</option>`).join('')}</select>
      <button class="primary" onclick="tkAgent('${esc(id)}', false)">▶ Dựng phim</button>
      <button onclick="tkAgent('${esc(id)}', true)">📋 Xem prompt</button>
      ${x.files.voice ? '' : '<span class="muted" style="font-size:12px">chưa có giọng → bấm ▶ sẽ tự thu giọng trước rồi mới gửi agent</span>'}</div>
    <div class="tkJob" id="tkj_${esc(id)}"></div></div>`;
}
const tkEl = id => document.querySelector(`.tk-item[data-id="${CSS.escape(id)}"]`);
function tkAddBeat(id) {
  const el = tkEl(id), rows = el.querySelectorAll('.tkBeat'), last = rows[rows.length - 1];
  const x = S.tiktok.items.find(i => i.id === id);
  const b = {shot: last ? +last.querySelector('.tkShot').value : 1, speaker: S.tiktok.narrator};
  last.insertAdjacentHTML('afterend', tkBeatRow(b, rows.length, tkSpeakers(x)));
}
function tkVoices(el) { return Object.fromEntries([...el.querySelectorAll('.tkVoice')].map(s => [s.dataset.sp, s.value])); }
async function tkSave(id, quiet) {
  const el = tkEl(id);
  const beats = [...el.querySelectorAll('.tkBeat')].map(tr => ({shot: +tr.querySelector('.tkShot').value || 1,
    speaker: tr.querySelector('.tkSp').value, line: tr.querySelector('.tkL').value.trim(),
    text: tr.querySelector('.tkT').value.trim(), visual: tr.querySelector('.tkV').value.trim()}));
  try {
    await api(`${P()}/tiktok/${encodeURIComponent(id)}`, {method: 'PUT', json: {title: el.querySelector('.tkTitle').value,
      caption: el.querySelector('.tkCap').value, end_card: el.querySelector('.tkEnd').value, beats, voices: tkVoices(el)}});
    if (!quiet) toast('✓ Đã lưu kịch bản');
    return true;
  } catch (e) { toast(e.message); return false; }
}
async function tkVoice(id, then) {
  if (!await tkSave(id, true)) return;
  try {
    const r = await api(`${P()}/tiktok/${encodeURIComponent(id)}/voice`, {method: 'POST', json: {voices: tkVoices(tkEl(id))}});
    watchJob(r, '#tkj_' + id, async () => { toast('✓ Đã thu giọng'); await renderTiktok(); if (then) then(); });
  } catch (e) { toast(e.message); }
}
async function tkAgent(id, promptOnly) {
  const el = tkEl(id), agent = el.querySelector('.tkAgent').value, box = el.querySelector('.tkJob');
  if (!el.dataset.voice) { toast('Thu giọng trước, xong sẽ tự gửi agent…'); return tkVoice(id, () => tkAgent(id, promptOnly)); }
  try {
    const r = await api(`${P()}/tiktok/${encodeURIComponent(id)}/agent`, {method: 'POST', json: {agent, prompt_only: promptOnly}});
    if (r.prompt_only) {
      const cp = `onclick="navigator.clipboard.writeText(this.previousElementSibling.value).then(()=>toast('Đã copy'))"`;
      box.innerHTML = `<div style="margin-top:8px;font-size:13px"><b>✓ Đã viết ${esc(r.brief)}</b> vào <code>${esc(r.folder)}</code>.
        ${r.opened === 'Antigravity' ? 'Đã mở Antigravity ở thư mục project. ' : r.opened ? esc(r.opened) + ' ' : ''}
        Trong agent bấm <b>+ New Conversation</b>, dán dòng dưới (agent tự đọc file prompt). Xong thì tải lại trang để xem tiktok.mp4.
        <div class="row" style="flex-wrap:nowrap;gap:6px;margin-top:6px"><input readonly style="flex:1" value="${esc(r.short)}"><button ${cp}>📋 Copy</button></div>
        <details style="margin-top:6px"><summary>Prompt đầy đủ (nếu agent không đọc được file)</summary>
        <div class="row" style="flex-wrap:nowrap;gap:6px;margin-top:6px;align-items:flex-start"><textarea rows="12" readonly style="flex:1">${esc(r.full)}</textarea>
          <button ${cp}>📋 Copy</button></div></details></div>`;
      return;
    }
    watchJob(r, '#tkj_' + id, () => { toast(`${TK_AGENTS[agent].split(' (')[0]} dựng xong phim TikTok!`); renderTiktok(); });
  } catch (e) { toast(e.message); }
}
