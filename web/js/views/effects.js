/* Effects View */
function renderEffects(el) {
  const effects = App.data.assets.effect || {};
  let totalP = 0, totalM = 0, totalT = 0;
  for (const [, d] of Object.entries(effects)) { totalP += d.prefab||0; totalM += d.material||0; totalT += d.png||0; }
  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">Prefab</div><div class="value green">${totalP}</div></div>`;
  html += `<div class="stat-card"><div class="label">Material</div><div class="value">${totalM}</div></div>`;
  html += `<div class="stat-card"><div class="label">Texture</div><div class="value">${totalT}</div></div>`;
  html += `<div class="stat-card"><div class="label">模块数</div><div class="value accent">${Object.keys(effects).length}</div></div>`;
  html += '</div><div class="card-grid">';
  for (const [modName, modData] of Object.entries(effects)) {
    if (!matchSearch(modName) && !matchSearch((modData.prefabs||[]).join(' '))) continue;
    html += `<div class="asset-card ok">
      <div class="name">📁 ${modName}</div><div class="category">特效模块</div>
      <div class="tag-row">
        <span class="tag green">📦 ${modData.prefab} prefab</span>
        <span class="tag">🎨 ${modData.material} mat</span>
        <span class="tag">🖼 ${modData.png} tex</span>
        ${modData.fbx?`<span class="tag">📐 ${modData.fbx} FBX</span>`:''}
      </div></div>`;
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
