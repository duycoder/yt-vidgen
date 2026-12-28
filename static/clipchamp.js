function initClipchampPicker() {
  const field = $('#cc_voice'), picker = $('#ccPicker'), menu = $('#ccMenu');
  const search = $('#ccSearch'), list = $('#cc_voices'), refresh = $('#ccRefresh'), count = $('#ccCount');
  let voices = [], active = -1, choices = [];
  function close() {
    menu.hidden = true;
    field.setAttribute('aria-expanded', 'false');
  }
  function select(name) {
    if (!name) return;
    field.value = name;
    localStorage.setItem('vg_ccvoice', name);
    close();
    field.focus({preventScroll:true});
  }
  function highlight(i) {
    list.children[active]?.classList.remove('active');
    active = i;
    const row = list.children[i];
    if (!row) return;
    row.classList.add('active');
    search.setAttribute('aria-activedescendant', row.id);
    row.scrollIntoView({block:'nearest'});
  }
  function render() {
    const term = search.value.trim(), query = term.toLowerCase();
    choices = voices.filter(name => name.toLowerCase().includes(query));
    const exact = choices.findIndex(name => name.toLowerCase() === query);
    const custom = term && exact < 0;
    if (custom) choices.push(term);
    active = -1;
    search.removeAttribute('aria-activedescendant');
    list.replaceChildren(...choices.map((name, index) => {
      const row = document.createElement('div');
      row.id = 'ccOption' + index;
      row.setAttribute('role', 'option');
      row.setAttribute('aria-selected', String(name === field.value));
      row.textContent = custom && index === choices.length - 1 ? 'Dùng tên đã nhập “' + name + '”' :
                        (name === field.value ? '✓ ' : '') + name;
      row.onmousedown = e => e.preventDefault();
      row.onclick = () => select(name);
      return row;
    }));
    list.scrollTop = 0;
    if (query && choices.length) highlight(Math.max(0, exact));
  }
  function open() {
    search.value = '';
    const rect = field.getBoundingClientRect();
    menu.classList.toggle('above', innerHeight - rect.bottom < 310 && rect.top > innerHeight - rect.bottom);
    menu.hidden = false;
    field.setAttribute('aria-expanded', 'true');
    search.focus({preventScroll:true});
    render();
  }
  field.onclick = () => menu.hidden ? open() : close();
  field.onkeydown = e => {
    if (['Enter',' ','ArrowDown','ArrowUp'].includes(e.key)) {
      e.preventDefault();
      open();
      highlight(e.key === 'ArrowUp' ? choices.length - 1 : 0);
    }
  };
  search.oninput = render;
  search.onkeydown = e => {
    if (!['Escape','Enter','ArrowDown','ArrowUp'].includes(e.key)) return;
    e.preventDefault();
    if (e.key === 'Escape') { close(); field.focus({preventScroll:true}); }
    else if (e.key === 'Enter') select(choices[active]);
    else if (choices.length) highlight(active < 0 ? (e.key === 'ArrowUp' ? choices.length - 1 : 0) :
      (active + (e.key === 'ArrowUp' ? -1 : 1) + choices.length) % choices.length);
  };
  picker.onfocusout = e => {
    if (!picker.contains(e.relatedTarget)) close();
  };
  function update(data) {
    voices = data.voices;
    count.textContent = voices.length + (data.synced ? ' giọng · ' : ' giọng có sẵn · ') + (data.language || 'Clipchamp');
    if (!menu.hidden) render();
  }
  refresh.onclick = async () => {
    refresh.disabled = true;
    try {
      const job = await api('/api/clipchamp/refresh', {method:'POST'});
      watchJob(job, '#ccJob', j => {
        update(j.result);
        refresh.disabled = false;
        toast('Đã đồng bộ ' + voices.length + ' giọng Clipchamp');
      }, () => { refresh.disabled = false; });
    } catch (e) { refresh.disabled = false; toast(e.message); }
  };
  api('/api/clipchamp').then(update).catch(() => { count.textContent = 'Chưa tải được danh sách'; });
}
