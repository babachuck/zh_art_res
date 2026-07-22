/* Other Assets View — 包含 场景关卡 / 特效 / 其他 */
function renderOther(el) {
  // 场景关卡（从 scenes data 提取）
  const scenes = App.data.assets.scenes || {};
  let html = '';

  // 场景关卡
  if (scenes.levels && scenes.levels.length) {
    html += '<div class="section-title">🌍 场景关卡</div><div class="card-grid">';
    for (const l of scenes.levels) {
      if (!matchSearch(l.name)) continue;
      html += `<div class="asset-card ok"><div class="name">${l.name}</div><div class="category">📦 ${l.prefab} prefab · 🎨 ${l.mat} mat</div></div>`;
    }
    html += '</div>';
  }

  // 特效
  const effects = App.data.assets.effect || {};
  if (Object.keys(effects).length) {
    let totalP = 0, totalM = 0, totalT = 0;
    for (const [, d] of Object.entries(effects)) { totalP += d.prefab||0; totalM += d.material||0; totalT += d.png||0; }
    html += '<div class="section-title">✨ 特效模块</div><div class="stats-row">';
    html += `<div class="stat-card"><div class="label">Prefab</div><div class="value green">${totalP}</div></div>`;
    html += `<div class="stat-card"><div class="label">Material</div><div class="value">${totalM}</div></div>`;
    html += `<div class="stat-card"><div class="label">Texture</div><div class="value">${totalT}</div></div>`;
    html += `<div class="stat-card"><div class="label">模块数</div><div class="value accent">${Object.keys(effects).length}</div></div>`;
    html += '</div><div class="card-grid">';
    for (const [modName, modData] of Object.entries(effects)) {
      if (!matchSearch(modName)) continue;
      html += `<div class="asset-card ok">
        <div class="name">📁 ${modName}</div><div class="category">特效</div>
        <div class="tag-row">
          <span class="tag green">📦 ${modData.prefab} prefab</span>
          <span class="tag">🎨 ${modData.material} mat</span>
          <span class="tag">🖼 ${modData.png} tex</span>
          ${modData.fbx?`<span class="tag">📐 ${modData.fbx} FBX</span>`:''}
        </div></div>`;
    }
    html += '</div>';
  }

  // 其他资产
  const sections = [
    { key: 'fonts', title: '字体', icon: '🔤', detail: d => `${(d.ttf||[]).join(', ')} (SDF: ${(d.sdf_assets||[]).length})` },
    { key: 'localization', title: '本地化', icon: '🌐', detail: d => `${d.count} 种语言: ${(d.languages||[]).join(', ')}` },
    { key: 'config', title: 'Config 配置', icon: '⚙️', detail: d => `${d.total} 文件` },
    { key: 'guide', title: 'Guide 新手引导', icon: '👆', detail: d => `${d.total} 文件` },
    { key: 'devicesetting', title: 'DeviceSetting 画质', icon: '📱', detail: d => `${d.total} 配置` },
    { key: 'pipelineassets', title: 'PipelineAssets 渲染', icon: '🔧', detail: d => `${d.total} 管线配置` },
    { key: 'debug', title: 'Debug 调试', icon: '🐛', detail: d => `${d.total} 文件` },
  ];

  html += '<div class="section-title">📦 其他资产</div>';
  for (const sec of sections) {
    const data = (App.data.assets || {})[sec.key];
    if (!data || !matchSearch(sec.title)) continue;
    const detail = sec.detail(data);
    html += `<div class="asset-card ok" style="margin-bottom:7px">
      <div class="name">${sec.icon} ${sec.title}</div><div class="category">${detail}</div>
    </div>`;
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
