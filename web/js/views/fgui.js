/* FGUI View */
function renderFgui(el) {
  const fgui = App.data.assets.fgui || { modules: [], count: 0 };
  const filtered = fgui.modules.filter(m => matchSearch(m.name));
  let html = `<div class="stat-card" style="margin-bottom:12px"><div class="label">FGUI 模块</div><div class="value">${fgui.count}</div></div>`;
  html += '<div class="card-grid">';
  for (const m of filtered) {
    html += `<div class="asset-card ${m.issues.length?'warn':'ok'}">
      <div class="name">${m.issues.length?'⚠️ ':''}${m.name}</div>
      <div class="category">${m.file} · ${m.size_human}</div>
      ${m.issues.length?`<div style="margin-top:4px;font-size:10px;color:var(--bad)">${m.issues.map(i=>i.msg).join('<br>')}</div>`:''}
    </div>`;
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
