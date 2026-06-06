/* Scenes View */
function renderScenes(el) {
  const scenes = App.data.assets.scenes || { levels: [], environments: {} };
  let html = '<div class="section-title">🎯 游戏关卡</div><div class="card-grid">';
  for (const l of (scenes.levels || [])) {
    if (!matchSearch(l.name)) continue;
    html += `<div class="asset-card ok"><div class="name">${l.name}</div><div class="category">📦 ${l.prefab} prefab · 🎨 ${l.mat} mat</div></div>`;
  }
  html += '</div><div class="section-title">🌳 环境模型</div><div class="card-grid">';
  for (const [env, d] of Object.entries(scenes.environments || {})) {
    if (!matchSearch(env)) continue;
    html += `<div class="asset-card ok"><div class="name">${env}</div><div class="category">📐 ${d.fbx} FBX · 🎨 ${d.mat} mat · 📦 ${d.prefab} prefab</div></div>`;
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
