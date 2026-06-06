/* Issues View */
function renderIssues(el) {
  const issues = App.data.naming_issues || [];
  const filtered = issues.filter(i => matchSearch(i.msg) || matchSearch(i.file) || matchSearch(i.section));
  const byType = {};
  for (const i of filtered) { (byType[i.type||'other'] = byType[i.type||'other'] || []).push(i); }

  const labels = { typo: '拼写/命名', texture_format: '纹理格式 TGA/PSD', missing: '缺少组件', texture_size: '纹理过大' };

  let html = '<div class="stats-row">';
  for (const [t, items] of Object.entries(byType)) {
    html += `<div class="stat-card"><div class="label">${labels[t]||t}</div><div class="value red">${items.length}</div></div>`;
  }
  html += '</div>';
  for (const [t, items] of Object.entries(byType)) {
    html += `<div class="section-title">${labels[t]||t} (${items.length})</div><div class="issue-list">`;
    for (const i of items.slice(0, 60)) {
      html += `<div class="issue-item"><span class="icon">⚠️</span><div><div>${i.msg}</div><div class="file">[${i.section}] ${i.file}</div></div></div>`;
    }
    if (items.length > 60) html += `<div class="issue-item"><span class="icon">📋</span><div>... 还有 ${items.length-60} 项</div></div>`;
    html += '</div>';
  }
  el.innerHTML = html || '<div class="empty-state">🎉 暂无合规问题</div>';
}
