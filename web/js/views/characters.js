/* Characters View */

function renderCharacters(el) {
  const chars = App.data.assets.character || {};
  if (!Object.keys(chars).length) { el.innerHTML = '<div class="empty-state">暂无角色数据</div>'; return; }

  let html = '';
  for (const [catName, catData] of Object.entries(chars)) {
    const instances = (catData.instances || []).filter(i => matchSearch(i.name) || matchSearch(i.cn_name || ''));
    if (!instances.length && App.searchInput.value) continue;

    html += `<div class="section-title">📁 ${catName} (${instances.length})</div><div class="card-grid">`;
    for (const inst of instances) {
      const cls = inst.completeness >= 80 ? 'ok' : (inst.completeness >= 50 ? 'warn' : 'err');
      const barColor = inst.completeness >= 80 ? 'var(--good)' : (inst.completeness >= 50 ? 'var(--warn)' : 'var(--bad)');
      const fc = inst.file_counts;
      const tags = [];
      if (fc.fbx) tags.push(`<span class="tag">📐 ${fc.fbx} FBX</span>`);
      if (fc.anim) tags.push(`<span class="tag">🎬 ${fc.anim} anim</span>`);
      if (fc.tga) tags.push(`<span class="tag red">⚠ ${fc.tga} TGA</span>`);
      if (fc.png) tags.push(`<span class="tag">🖼 ${fc.png} PNG</span>`);

      html += `
      <div class="asset-card ${cls}">
        <div class="name">${inst.status} ${inst.cn_name || inst.name}</div>
        <div class="category">${inst.cn_name ? inst.name + ' · ' : ''}${catName}</div>
        <div class="tag-row">${tags.join('')}</div>
        ${renderPrefabPaths(inst.prefab_paths)}
        <div class="completeness-bar"><div class="fill" style="width:${inst.completeness}%;background:${barColor}"></div></div>
        <div style="font-size:10px;color:var(--text-muted);margin-top:3px">完整度 ${inst.completeness}%</div>
        ${inst.issues.length ? `<div style="margin-top:5px;font-size:10px;color:var(--bad)">⚠ ${inst.issues.length} 个问题</div>` : ''}
      </div>`;
    }
    html += '</div>';
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
