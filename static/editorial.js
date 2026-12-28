// Source proposals are never checked on behalf of the editor.
function addFact(row = {}) {
  const host = $('#factRows');
  const item = document.createElement('div');
  item.className = 'factRow';
  item.innerHTML = `<textarea rows="2" placeholder="Dẫn chứng tiếng Anh, gồm thời gian và bối cảnh nếu có">${esc(row.claim)}</textarea>
    <div class="row" style="gap:8px;margin:4px 0 12px">
    <input type="url" placeholder="https://…" style="flex:1;min-width:130px" value="${esc(row.url)}">
    <a target="_blank" rel="noopener noreferrer">Mở nguồn ↗</a>
    <label><input type="checkbox" ${row.approved ? 'checked' : ''}> Đã đối chiếu</label>
    <button type="button">Bỏ</button></div>`;
  const url = item.querySelector('[type=url]'), link = item.querySelector('a');
  function updateLink() {
    link.hidden = !/^https?:\/\//i.test(url.value.trim());
    link.href = link.hidden ? '#' : url.value.trim();
  }
  item.oninput = e => {
    if (e.target.type !== 'checkbox') item.querySelector('[type=checkbox]').checked = false;
    updateLink();
  };
  item.querySelector('button').onclick = () => item.remove();
  updateLink();
  host.append(item);
}

function factValues() {
  return [...document.querySelectorAll('#factRows .factRow')].map(el => ({
    claim: el.querySelector('textarea').value.trim(), url: el.querySelector('[type=url]').value.trim(),
    approved: el.querySelector('[type=checkbox]').checked
  })).filter(x => x.claim || x.url);
}

async function showResearch(topic, saved) {
  const host = $('#factRows');
  if (!host) return;
  const key = topic.trim().toLowerCase();
  host.dataset.topic = key;
  host.dataset.ready = '';
  host.replaceChildren();
  if (!key) return;
  try {
    const doc = saved || (await api('/api/projects/' + encodeURIComponent(topic.trim()) + '/script')).dossier || {};
    if (host.dataset.topic !== key || host !== $('#factRows') || host.dataset.ready) return;
    if (doc.minutes) $('#iMin').value = doc.minutes;
    const proposal = S.ideas.find(x => x.fruit.toLowerCase() === key && x.researched);
    const rows = [...(doc.facts || [])];
    for (const f of (proposal?.facts || [])) {
      if (!rows.some(x => x.claim === f.claim && x.url === f.url)) rows.push({...f, approved:false});
    }
    rows.forEach(addFact);
    host.dataset.ready = '1';
    $('#factBox').open = !!rows.length;
    $('#factTitle').textContent = 'Nguồn cho ' + topic.trim();
  } catch (e) { toast(e.message); }
}

async function persistResearch() {
  const host = $('#factRows');
  if (!S.project || host.dataset.topic !== S.project.toLowerCase() || !host.dataset.ready) {
    throw Error('Chọn đúng chủ đề của project và chờ tải nguồn trước khi lưu.');
  }
  await api(P() + '/research', {method:'PUT', json:{minutes:+$('#iMin').value, facts:factValues()}});
}

async function saveFacts() {
  try {
    await persistResearch();
    toast('Đã lưu nguồn và thời lượng mục tiêu.');
    await loadScriptBox(false);
  } catch (e) { toast(e.message); }
}

function showReview(r) {
  const host = $('#editorial');
  if (!host) return;
  if (!r) { host.innerHTML = ''; return; }
  const s = r.stats;
  host.innerHTML = `<div style="margin:12px 0;padding:12px;border:1px solid #8886;border-radius:10px">
    <b>Biên tập</b> · ${s.words} từ · ~${fmt(s.seconds)} / ${r.target} phút · ${s.measured}/${s.parts} part có thời lượng giọng đã đo
    <div class="muted">Ước tính với ${s.wpm} từ/phút, gồm nhịp nghỉ. Chưa tính thẻ chương và chuyển đoạn.</div>
    <ul>${r.issues.map(x => '<li>'+esc(x)+'</li>').join('')}</ul>
    <button onclick="reviewStory()">${r.reviewed ? 'Đánh giá lại' : 'Đánh giá nội dung bằng AI'}</button>
    <span class="muted"> Gửi bản đã lưu và nguồn đã đối chiếu cho AI đang chọn. Không sửa lời.</span>
    ${r.reviewed && !r.review.length ? '<p>AI chưa đề xuất thay đổi.</p>' : ''}
    ${r.review.map(x => `<p><label><input type="checkbox" class="reviewPick" value="${x.part}">
      <b>Part ${x.part}</b> · ${esc(x.issue)}</label><br>${esc(x.fix)}
      ${x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">Nguồn ↗</a>` : ''}</p>`).join('')}
    ${r.review.length ? '<button onclick="polishSelected()">Sửa các part đã chọn</button>' : ''}
    </div>`;
  host.dataset.key = r.key;
}

async function reviewStory() {
  const site = $('#iSite2').value;
  if (!AI_TEXT_SITES.some(([v]) => v === site)) return toast('Chọn AI chat trong ô AI viết.');
  if (await needApiKey(site, reviewStory)) return;
  try {
    const endpoint = P();
    await persistResearch();
    if (!await saveScriptText(true)) return;
    const job = await api(endpoint + '/script/review', {method:'POST', json:{site, force:true}});
    watchJob(job, '#reviewJob', () => { if (P() === endpoint) loadScriptBox(false); });
  } catch(e) { toast(e.message); }
}

function polishSelected() {
  const parts = [...new Set([...document.querySelectorAll('.reviewPick:checked')].map(el => +el.value))];
  if (!parts.length) return toast('Chọn part cần sửa.');
  polishScript(parts, $('#editorial').dataset.key);
}

function storyboardReport(r) {
  const protectedIds = r.protected || [];
  toast(`${r.ok} cảnh · ${r.calls} yêu cầu chia ý · dùng lại ${r.reused} · căn lại ${r.retimed} · ${r.bad} lỗi` +
    (protectedIds.length ? ' · Kiểm tra thủ công: '+protectedIds.join(', ') : ''), 12000);
}
