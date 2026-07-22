/* Buildings View — 内城建筑模块 (注册表驱动 27建筑全量卡片, 分模拟经营/SLG两区) */

function renderBuildings(el) {
  const buildsData = App.data.assets.builds || {};
  const all = buildsData.builds || [];
  const furnPf = (App.data.assets.prefabs || {})['家具'] || {};

  if (!all.length) { el.innerHTML = '<div class="empty-state">暂无内城建筑数据</div>'; return; }

  // 构建家具索引: build_key (lower) → [furniture entries]
  const furnitureByBuildKey = {};
  for (const f of [...(furnPf.configured || []), ...(furnPf.unconfigured || [])]) {
    const bk = canonicalBuildKey(f.build_key);
    if (!bk) continue;
    if (!furnitureByBuildKey[bk]) furnitureByBuildKey[bk] = [];
    furnitureByBuildKey[bk].push(f);
  }

  // 构建交互动作索引: build_key (lower) → [interaction entries]
  const interactionsByBuildKey = {};
  const npcInt = (App.data.assets.npc_interactions || {}).interactions || [];
  for (const inter of npcInt) {
    const bk = canonicalBuildKey(inter.build_key);
    if (!bk) continue;
    if (!interactionsByBuildKey[bk]) interactionsByBuildKey[bk] = [];
    interactionsByBuildKey[bk].push(inter);
  }

  // 按分类分组 + 搜索过滤
  const simBuilds = all.filter(b => {
    if (b.category !== 'simulation') return false;
    const levelsStr = (b.levels || []).map(l => typeof l === 'object' ? (l.file || '') : l).join(' ');
    const pfPaths = (b.prefab_paths || []).join(' ');
    return matchSearch(b.cn_name) || matchSearch(b.key_name) || matchSearch(levelsStr) || matchSearch(pfPaths);
  });
  const slgBuilds = all.filter(b => {
    if (b.category !== 'slg') return false;
    const levelsStr = (b.levels || []).map(l => typeof l === 'object' ? (l.file || '') : l).join(' ');
    const pfPaths = (b.prefab_paths || []).join(' ');
    return matchSearch(b.cn_name) || matchSearch(b.key_name) || matchSearch(levelsStr) || matchSearch(pfPaths);
  });

  // 统计
  const simHasRes = simBuilds.filter(b => b.has_prefab_resource).length;
  const slgHasRes = slgBuilds.filter(b => b.has_prefab_resource).length;
  const totalFurniture = Object.values(furnitureByBuildKey).reduce((s, arr) => s + arr.length, 0);
  const totalInteractions = Object.values(interactionsByBuildKey).reduce((s, arr) => s + arr.reduce((s2, inter) => s2 + (inter.prefabs || []).length, 0), 0);

  // 合并 prefab 等级数据
  const prefabBuildings = (App.data.assets.prefabs || {})['内城建筑'] || {};
  const prefabAll = [...(prefabBuildings.configured || []), ...(prefabBuildings.unconfigured || [])];
  const prefabByKey = {};
  for (const pb of prefabAll) {
    const k = canonicalBuildKey(pb.key_name);
    prefabByKey[k] = pb;
  }

  // ── 顶部统计 ──
  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">建筑总数</div><div class="value accent">${all.length}</div></div>`;
  html += `<div class="stat-card"><div class="label">🏙️ 模拟经营</div><div class="value green">${simHasRes}/${simBuilds.length}</div></div>`;
  html += `<div class="stat-card"><div class="label">⚔️ SLG</div><div class="value" style="color:#c0392b">${slgHasRes}/${slgBuilds.length}</div></div>`;
  html += `<div class="stat-card"><div class="label">🪑 关联家具</div><div class="value">${totalFurniture}</div></div>`;
  html += `<div class="stat-card"><div class="label">🎭 交互动作</div><div class="value">${totalInteractions}</div></div>`;
  html += '</div>';

  const furnNameReg = App.data.furniture_name_registry || {};

  function resolveFurnDisplayCn(f) {
    if (f.cn_name && !f.cn_name.startsWith('⚠️')) return f.cn_name;
    const bk = canonicalBuildKey(f.build_key);
    const entry = (furnNameReg[bk] || {})[f.furn_num];
    if (entry) return Array.isArray(entry) ? entry[0] : entry;
    return f.cn_name || '';
  }

  // ── 渲染函数 ──
  function renderBuildingCards(buildings, categoryColor) {
    let cards = '<div class="card-grid">';
    for (const b of buildings) {
      const hasRes = b.has_prefab_resource;
      const keyLower = canonicalBuildKey(b.key_name);
      const cnName = b.cn_name || b.key_name || '';
      const levels = b.levels || [];
      const relatedFurniture = furnitureByBuildKey[keyLower] || [];
      const relatedInteractions = interactionsByBuildKey[keyLower] || [];

      const pbData = prefabByKey[keyLower] || {};
      const prefabLevels = pbData.levels || [];
      const allLevels = prefabLevels.length > 0 ? prefabLevels : levels;
      const hasLevelDetail = allLevels.length > 0 && typeof allLevels[0] === 'object';

      const hasDetail = hasLevelDetail || relatedFurniture.length > 0 || relatedInteractions.length > 0;
      const cls = hasRes ? (hasLevelDetail ? 'ok' : 'warn') : 'empty';

      const tags = [];
      if (hasRes) {
        tags.push(`<span class="tag green">🔧 有预制体</span>`);
        if (hasLevelDetail) {
          tags.push(`<span class="tag">🏗️ ${allLevels.length}级</span>`);
        } else {
          tags.push(`<span class="tag yellow">⚠️ 缺等级细节</span>`);
        }
      } else {
        tags.push(`<span class="tag yellow">⚠️ 缺失预制体</span>`);
      }
      if (b.fbx > 0) tags.push(`<span class="tag">📦 ${b.fbx}模型</span>`);
      if (relatedFurniture.length) tags.push(`<span class="tag">🪑 ${relatedFurniture.length}家具</span>`);
      if (relatedInteractions.length) tags.push(`<span class="tag">🎭 ${relatedInteractions.reduce((s, i) => s + (i.prefabs || []).length, 0)}动作</span>`);

      if (hasLevelDetail) {
        for (const l of allLevels) {
          tags.push(`<span class="tag ${l.level && l.level !== '?' ? 'green' : ''}">Lv${l.level || l}</span>`);
        }
      }

      cards += `
      <div class="asset-card ${cls}" ${hasDetail ? `onclick="toggleBuildCard(this)" style="cursor:pointer"` : ''}>
        <div style="padding-right:90px">
        <div class="name">${cnName}</div>
        <div class="category">${b.key_name} · ${b.category === 'simulation' ? '🏙️ 模拟经营' : '⚔️ SLG'}${!hasRes ? ' · 🏗️ 缺预制体' : (!hasLevelDetail ? ' · ⚠️ 等级待确认' : '')}</div>
        <div class="tag-row">${tags.join('')}</div>
        ${hasDetail ? '<div style="font-size:10px;color:var(--accent);margin-top:5px;text-align:right">点击展开详情 ▾</div>' : ''}
        </div>
        ${_renderBuildPreview(b)}
      </div>
      <div class="build-detail" style="display:none">
        ${b.prefab_paths && b.prefab_paths.length ? `
        <div class="detail-section">
          <div class="detail-title">🔗 Prefab 路径</div>
          ${b.prefab_paths.map(p => `<div class="prefab-line"><code onclick="event.stopPropagation();copyPath(this)" title="点击复制">${p}</code></div>`).join('')}
        </div>` : ''}
        ${hasLevelDetail ? `
        <div class="detail-section">
          <div class="detail-title">📦 预制体 (${allLevels.length})</div>
          ${allLevels.map(l => `<div class="prefab-line"><span class="tag green">Lv${l.level || l}</span><code onclick="event.stopPropagation();copyPath(this)" title="点击复制">${l.file || l}</code></div>`).join('')}
        </div>` : (hasRes ? '<div class="detail-section" style="color:var(--text-muted);font-size:11px">⚠️ 预制体存在，但 Scenes/Prefab/build/ 下暂无等级细节预制体 (如 build_city_' + b.key_name + '_lv001.prefab)，等级信息待确认</div>' : '')}
        ${!hasRes ? '<div class="detail-section" style="color:var(--text-muted);font-size:11px">⚠️ 缺少预制体: Scenes/Model/build/prefabs/build_city_' + b.key_name + '_lv01.prefab</div>' : ''}
        ${relatedFurniture.length ? `
        <div class="detail-section">
          <div class="detail-title">🪑 关联家具 (${relatedFurniture.length})</div>
          ${relatedFurniture.map(f => {
            const furnCn = resolveFurnDisplayCn(f);
            return `
            <div class="prefab-line">
              ${f.furn_num ? `<span class="tag">#${f.furn_num}</span>` : ''}
              ${furnCn ? `<span class="tag green">${furnCn}</span>` : '<span class="tag yellow">⚠️ 未完成</span>'}
              <code onclick="event.stopPropagation();copyPath(this)" title="点击复制">${f.file}</code>
            </div>
          `;
          }).join('')}
        </div>
        ` : ''}
        ${relatedInteractions.length ? `
        <div class="detail-section">
          <div class="detail-title">🎭 关联交互预制体 (${relatedInteractions.reduce((s, i) => s + (i.prefabs || []).length, 0)})</div>
          ${relatedInteractions.map(inter => `
            <div class="interaction-group">
              <div class="interaction-header">
                ${inter.cn_name ? `<span class="tag green">${inter.cn_name}</span>` : ''}
              </div>
              ${(inter.prefabs || []).map(p => `
                <div class="prefab-line">
                  <span class="tag">${p.action_type}</span>
                  ${p.has_animator ? '<span class="tag green">有动画</span>' : '<span class="tag yellow">无动画</span>'}
                  <code onclick="event.stopPropagation();copyPath(this)" title="点击复制">${p.path}</code>
                </div>
              `).join('')}
            </div>
          `).join('')}
        </div>
        ` : ''}
        ${_renderNpcActions(b.key_name)}
      </div>`;
    }
    cards += '</div>';
    return cards;
  }

  // ── 模拟经营建筑 ──
  if (simBuilds.length) {
    html += `<div class="section-title">🏙️ 模拟经营建筑 (${simHasRes}/${simBuilds.length} 有资源)</div>`;
    html += renderBuildingCards(simBuilds);
  }

  // ── SLG 建筑 ──
  if (slgBuilds.length) {
    html += `<div class="section-title">⚔️ SLG 建筑 (${slgHasRes}/${slgBuilds.length} 有资源)</div>`;
    html += renderBuildingCards(slgBuilds);
  }

  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}

function toggleBuildCard(card) {
  const detail = card.nextElementSibling;
  if (!detail || !detail.classList.contains('build-detail')) return;
  const isOpen = detail.style.display !== 'none';
  document.querySelectorAll('.build-detail').forEach(d => d.style.display = 'none');
  document.querySelectorAll('.asset-card .name + .category + .tag-row + div').forEach(h => {
    if (h.textContent.includes('收起')) h.textContent = h.textContent.replace('收起 ▴', '点击展开详情 ▾');
  });
  if (!isOpen) {
    detail.style.display = 'block';
    const hint = card.querySelector('div[style*=\"accent\"]');
    if (hint) hint.textContent = hint.textContent.replace('点击展开详情 ▾', '收起 ▴');
  }
}

function _renderBuildPreview(b) {
  var hasPreview = b.preview_image;
  var imgTag = '';
  if (hasPreview) {
    imgTag = '<img src="assets/' + hasPreview + '" style="width:76px;height:76px;object-fit:cover;border-radius:8px" onerror="this.style.display=\'none\'" loading="lazy">';
  }
  return '<div style="position:absolute;top:12px;right:12px;width:76px;height:76px;border-radius:8px;overflow:hidden;background:#eae6e0;border:1px dashed var(--border);display:flex;align-items:center;justify-content:center;z-index:1">' + (hasPreview ? imgTag : '<span style="font-size:9px;color:var(--text-muted)">⏳<br>PNG</span>') + '</div>';
}

function _renderNpcActions(buildKey) {
  var actions = (App.data.npc_actions || {})[canonicalBuildKey(buildKey)];
  if (!actions || !actions.length) return '';
  // 提取所有唯一动作名
  var uniqueAnis = {};
  for (var i = 0; i < actions.length; i++) {
    var steps = actions[i].steps || [];
    for (var j = 0; j < steps.length; j++) {
      var a = steps[j].aniName;
      if (a) uniqueAnis[a] = true;
    }
  }
  var keys = Object.keys(uniqueAnis);
  var hasWork = false;
  for (var k = 0; k < actions.length; k++) { if (actions[k].isWork) { hasWork = true; break; } }
  var html = '<div class="detail-section"><div class="detail-title">🎭 NPC 动作 (<span style="color:var(--accent)">' + keys.length + '</span> 种)</div>';
  html += '<div class="tag-row">';
  for (var a = 0; a < keys.length; a++) {
    html += '<span class="tag green">' + keys[a] + '</span>';
  }
  html += '</div>';
  if (hasWork) html += '<div style="font-size:10px;color:var(--text-muted);margin-top:4px">💼 包含工作序列</div>';
  html += '<div style="margin-top:8px">';
  for (var sourceIndex = 0; sourceIndex < actions.length; sourceIndex++) {
    var sequence = actions[sourceIndex];
    var sourceName = sequence.source_prefab || '来源未记录';
    var sourceId = sequence.build_id || '--';
    var sourceActions = {};
    var sourceSteps = sequence.steps || [];
    for (var stepIndex = 0; stepIndex < sourceSteps.length; stepIndex++) {
      var sourceAni = sourceSteps[stepIndex].aniName;
      if (sourceAni) sourceActions[sourceAni] = true;
    }
    html += '<div class="interaction-group">';
    html += '<div class="interaction-header"><span class="tag">ID ' + sourceId + '</span>';
    html += '<code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + sourceName + '</code></div>';
    html += '<div class="tag-row">';
    var sourceKeys = Object.keys(sourceActions);
    for (var sourceActionIndex = 0; sourceActionIndex < sourceKeys.length; sourceActionIndex++) {
      html += '<span class="tag green">' + sourceKeys[sourceActionIndex] + '</span>';
    }
    html += '</div></div>';
  }
  html += '</div>';
  html += '</div>';
  return html;
}
