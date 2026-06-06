/* Completeness View */
function renderCompleteness(el) {
  const summary = App.data.completeness_summary || [];
  const filtered = summary.filter(s => matchSearch(s.name) || matchSearch(s.cn_name || ''));
  const ok = filtered.filter(s => s.completeness >= 80).length;
  const warn = filtered.filter(s => s.completeness >= 50 && s.completeness < 80).length;
  const err = filtered.filter(s => s.completeness < 50).length;

  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">✅ 完整</div><div class="value green">${ok}</div></div>`;
  html += `<div class="stat-card"><div class="label">⚠️ 不完整</div><div class="value yellow">${warn}</div></div>`;
  html += `<div class="stat-card"><div class="label">❌ 缺失</div><div class="value red">${err}</div></div>`;
  html += '</div><div class="compact-list">';

  for (const s of filtered) {
    const color = s.completeness >= 80 ? 'var(--good)' : (s.completeness >= 50 ? 'var(--warn)' : 'var(--bad)');
    const displayName = s.cn_name ? `${s.cn_name} (${s.name})` : s.name;
    html += `<div class="compact-item">
      <span>${s.status}</span><span class="cname">${displayName}</span>
      <span style="font-size:10px;color:var(--text-muted)">${s.category}</span>
      <div style="width:80px;height:4px;background:var(--bg);border-radius:2px;overflow:hidden">
        <div style="width:${s.completeness}%;height:100%;background:${color};border-radius:2px"></div>
      </div>
      <span class="cscore" style="color:${color}">${s.completeness}%</span>
    </div>`;
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
