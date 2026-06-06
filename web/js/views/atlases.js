/* Atlases View */
function renderAtlases(el) {
  const atlas = App.data.assets.atlas || { atlases: [], count: 0, total_size_mb: 0 };
  const filtered = atlas.atlases.filter(a => matchSearch(a.name));
  const maxSize = filtered.length ? filtered[0].size_mb : 1;

  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">图集总数</div><div class="value">${atlas.count}</div></div>`;
  html += `<div class="stat-card"><div class="label">总大小</div><div class="value accent">${atlas.total_size_mb} MB</div></div>`;
  const bigCount = filtered.filter(a => a.severity !== 'normal').length;
  html += `<div class="stat-card"><div class="label">⚠️ &gt;2MB</div><div class="value yellow">${bigCount}</div></div>`;
  html += '</div><table class="atlas-table"><thead><tr><th>#</th><th>图集</th><th>大小</th><th>占比</th><th>状态</th></tr></thead><tbody>';

  for (let i = 0; i < filtered.length; i++) {
    const a = filtered[i];
    const pct = (a.size_mb / maxSize) * 100;
    const barCls = a.severity === 'critical' ? 'crit' : (a.severity === 'warn' ? 'warn' : '');
    const status = a.severity === 'critical' ? '🔴 过大' : (a.severity === 'warn' ? '🟡 偏大' : '🟢 正常');
    html += `<tr>
      <td>${i+1}</td><td><strong>${a.name}</strong>${a.issues.length?' <span style="color:var(--warn);font-size:10px">⚠</span>':''}</td>
      <td>${a.size_human}</td><td><span class="size-bar ${barCls}" style="width:${Math.max(pct/2,4)}px"></span>${Math.round(pct)}%</td>
      <td>${status}</td></tr>`;
  }
  html += '</tbody></table>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
