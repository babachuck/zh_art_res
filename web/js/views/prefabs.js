/* Prefabs View — 英雄/怪物/NPC/NPC交互 (内城建筑和家具有独立页面) */
function renderPrefabs(el) {
  const pf = App.data.assets.prefabs || {};
  // 内城建筑和家具有独立页面，这里只展示其他模块
  const HIDDEN_MODULES = ['内城建筑', '家具'];
  const visibleModules = Object.entries(pf).filter(([k]) => !HIDDEN_MODULES.includes(k));

  if (!visibleModules.length) { el.innerHTML = '<div class="empty-state">暂无 Prefab 模块数据</div>'; return; }

  let html = '<div class="stats-row">';
  let totalAll = 0, configAll = 0, unconfigAll = 0;
  for (const [, data] of visibleModules) {
    totalAll += data.total;
    configAll += data.configured.length;
    unconfigAll += data.unconfigured.length;
  }
  html += `<div class="stat-card"><div class="label">Prefab 总数</div><div class="value accent">${totalAll}</div></div>`;
  html += `<div class="stat-card"><div class="label">✅ 已配置</div><div class="value green">${configAll}</div></div>`;
  html += `<div class="stat-card"><div class="label">⚠️ 待配置</div><div class="value ${unconfigAll > 0 ? 'yellow' : 'green'}">${unconfigAll}</div></div>`;
  html += `<div class="stat-card"><div class="label">模块数</div><div class="value">${visibleModules.length}</div></div>`;
  html += '</div>';

  for (const [modName, data] of visibleModules) {
    const all = [...data.configured, ...data.unconfigured];
    if (!all.length) continue;
    html += `<div class="section-title">📦 ${modName} (${data.total} | ✅${data.configured.length} ⚠️${data.unconfigured.length})</div>`;
    html += '<div class="card-grid">';

    for (const e of all) {
      const levelsStr = (e.levels || []).map(l => l.file || '').join(' ');
      const searchText = (e.cn_name || '') + ' ' + (e.key_name || '') + ' ' + (e.name || '') + ' ' + (e.file || '') + ' ' + levelsStr;
      if (!matchSearch(searchText)) continue;
      const isConfig = !!e.cn_name;
      const cls = isConfig ? 'ok' : 'warn';
      // 建筑模块有 levels 结构，显示合并后的卡片
      if (e.levels) {
        html += `
        <div class="asset-card ${cls}">
          <div class="name">${isConfig ? e.cn_name : '⚠️ ' + (e.key_name || e.name)}</div>
          <div class="category">${e.key_name || ''} · ${e.level_count || 1} 级</div>
          <div class="tag-row">
            ${isConfig ? '<span class="tag green">已配置</span>' : '<span class="tag yellow">待配置</span>'}
          </div>
          ${e.levels.map(l => `<div class="prefab-line"><span class="tag green">Lv${l.level}</span><code onclick="copyPath(this)" title="点击复制">${l.file}</code></div>`).join('')}
        </div>`;
      } else {
        html += `
        <div class="asset-card ${cls}">
          <div class="name">${isConfig ? e.cn_name : '⚠️ ' + e.name}</div>
          <div class="category">${isConfig ? e.name : ''}</div>
          <div class="tag-row">
            ${isConfig ? '<span class="tag green">已配置</span>' : '<span class="tag yellow">待配置</span>'}
          </div>
          <div class="prefab-line"><code onclick="copyPath(this)" title="点击复制">${e.file}</code></div>
        </div>`;
      }
    }
    html += '</div>';
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
