/* Buildings View */

function renderBuildings(el) {
  const builds = App.data.assets.builds || { builds: [] };
  const filtered = builds.builds.filter(b => matchSearch(b.name) || matchSearch(b.cn_name || ''));

  const ok = filtered.filter(b => b.completeness >= 100).length;
  const warn = filtered.filter(b => b.completeness >= 50 && b.completeness < 100).length;
  const err = filtered.filter(b => b.completeness < 50).length;

  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">建筑总数</div><div class="value">${builds.count}</div></div>`;
  html += `<div class="stat-card"><div class="label">✅ 完整</div><div class="value green">${ok}</div></div>`;
  html += `<div class="stat-card"><div class="label">⚠️ 缺资源</div><div class="value yellow">${warn}</div></div>`;
  html += `<div class="stat-card"><div class="label">❌ 缺失</div><div class="value red">${err}</div></div>`;
  html += '</div><div class="build-grid">';

  for (const b of filtered) {
    const cls = b.completeness >= 100 ? 'ok' : (b.completeness >= 50 ? 'warn' : 'err');
    html += `
    <div class="build-card ${cls}">
      <div class="bname">${b.completeness < 100 ? '⚠️ ' : ''}${b.cn_name || b.name}</div>
      <div class="bmeta">${b.cn_name ? b.name + ' · ' : ''}📐 ${b.fbx} FBX · 🎨 ${b.mat} mat · 🖼 ${b.texture} tex · 📦 ${b.prefab} prefab</div>
      <div class="blevels">🏷 等级: ${(b.levels||[]).join(', ')}</div>
      ${renderPrefabPaths(b.prefab_paths, false)}
      ${b.issues.length ? `<div style="font-size:10px;color:var(--bad);margin-top:3px">${b.issues.map(i=>i.msg).join('<br>')}</div>` : ''}
    </div>`;
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
