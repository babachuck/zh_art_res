/* Characters View — 可点击展开详情，英雄注册表占位 */

const CAT_ORDER = { 'Hero': 1, 'Npc': 2, 'Boss': 3, 'Monster': 4 };

function npcInstanceSort(a, b) {
  const isExpertA = a.name.includes('_expert') ? 0 : 1;
  const isExpertB = b.name.includes('_expert') ? 0 : 1;
  if (isExpertA !== isExpertB) return isExpertA - isExpertB;
  return (a.cn_name || a.name).localeCompare(b.cn_name || b.name);
}

// 英雄 bust 映射，用于占位英雄也能显示头像
var BUST_MAP = {
  'hero_charlie_01': 'bust/hero_bust_001.png',
  'hero_ayla_01': 'bust/hero_bust_002.png',
  'hero_phoenix_01': 'bust/hero_bust_003.png',
  'hero_yas_01': 'bust/hero_bust_004.png',
  'hero_lena_01': 'bust/hero_bust_005.png',
  'hero_aoleiliya_01': 'bust/hero_bust_006.png',
  'hero_barock_01': 'bust/hero_bust_007.png',
};

function renderCharacters(el) {
  var chars = App.data.assets.character || {};
  var heroReg = App.data.hero_registry || {};

  // 合并英雄注册表占位
  var heroCat = chars['Hero'] || { count: 0, instances: [] };
  var existingHeroKeys = {};
  for (var i = 0; i < heroCat.instances.length; i++) {
    existingHeroKeys[heroCat.instances[i].name] = true;
  }
  var regKeys = Object.keys(heroReg);
  for (var j = 0; j < regKeys.length; j++) {
    var code = regKeys[j];
    if (!existingHeroKeys[code]) {
      heroCat.instances.push({
        name: code,
        cn_name: heroReg[code],
        category: 'Hero',
        completeness: 0,
        status: '❌',
        file_counts: { fbx: 0, anim: 0, tga: 0, png: 0 },
        issues: [{ type: 'missing', msg: '英雄资源尚未制作' }],
        preview_image: BUST_MAP[code] || null,
      });
    }
  }
  heroCat.count = heroCat.instances.length;
  chars['Hero'] = heroCat;

  var keys = Object.keys(chars);
  if (!keys.length) { el.innerHTML = '<div class="empty-state">暂无角色数据</div>'; return; }

  var sortedEntries = Object.entries(chars).sort(function(a, b) {
    var oa = CAT_ORDER[a[0]] || 999;
    var ob = CAT_ORDER[b[0]] || 999;
    if (oa !== ob) return oa - ob;
    return a[0].localeCompare(b[0]);
  });

  var html = '';
  for (var ei = 0; ei < sortedEntries.length; ei++) {
    var entry = sortedEntries[ei];
    var catName = entry[0];
    var catData = entry[1];
    var instances = (catData.instances || []).filter(function(i) {
      return matchSearch(i.name) || matchSearch(i.cn_name || '') || matchSearch((i.prefab_paths || []).join(' '));
    });
    if (!instances.length && App.searchInput.value) continue;

    if (catName === 'Npc') instances = instances.slice().sort(npcInstanceSort);

    html += '<div class="section-title">📁 ' + catName + ' (' + instances.length + ')</div><div class="card-grid">';

    for (var ii = 0; ii < instances.length; ii++) {
      var inst = instances[ii];
      var pk = inst.preview_image || BUST_MAP[inst.name] || null;
      var fc = inst.file_counts;
      var hasData = inst.completeness > 0;
      var isHero = inst.category === 'Hero';
      var cls = hasData ? (inst.completeness >= 80 ? 'ok' : (inst.completeness >= 50 ? 'warn' : 'err')) : 'empty';
      var barColor = inst.completeness >= 80 ? 'var(--good)' : (inst.completeness >= 50 ? 'var(--warn)' : 'var(--bad)');
      var hasDetail = hasData && (fc.fbx > 0 || fc.anim > 0 || fc.tga > 0 || fc.png > 0 || inst.issues.length > 0 || (inst.prefab_paths && inst.prefab_paths.length));

      var tags = [];
      if (hasData) {
        tags.push('<span class="tag green">完整度 ' + inst.completeness + '%</span>');
        if (inst.cn_name && inst.name.indexOf(inst.cn_name) === -1) {
          tags.push('<span class="tag">' + inst.name + '</span>');
        }
      } else {
        tags.push('<span class="tag yellow">⏳ 未完成</span>');
      }

      // 预览图
      var previewHtml = '';
      if (isHero) {
        previewHtml = '<div style="flex-shrink:0;width:76px;height:142px;border-radius:8px;overflow:hidden;background:#eae6e0;border:1px dashed var(--border);display:flex;align-items:center;justify-content:center"><img src="assets/' + (pk || '') + '" style="width:76px;height:142px;object-fit:cover" onerror="this.style.display=\'none\'" loading="lazy"><span style="position:absolute;font-size:9px;color:var(--text-muted);pointer-events:none">' + (pk ? '' : '⏳') + '</span></div>';
      } else if (pk) {
        previewHtml = '<div style="position:absolute;top:12px;right:12px;width:76px;height:76px;border-radius:8px;overflow:hidden;background:#eae6e0;border:1px dashed var(--border);z-index:1"><img src="assets/' + pk + '" style="width:76px;height:76px;object-fit:cover" onerror="this.style.display=\'none\'" loading="lazy"></div>';
      }

      // 英雄卡片: flex 布局，左侧文字 + 右侧头像
      if (isHero) {
        html += '<div class="asset-card ' + cls + '" style="display:flex;gap:14px;padding-right:18px;min-height:170px"' + (hasDetail ? ' onclick="toggleCharCard(this)" style="cursor:pointer"' : '') + '>';
        html += '<div style="flex:1;min-width:0">';
        html += '<div class="name">' + inst.status + ' ' + (inst.cn_name || inst.name) + '</div>';
        html += '<div class="category">' + (inst.cn_name ? inst.name + ' · ' : '') + catName + '</div>';
        html += '<div class="tag-row">' + tags.join('') + '</div>';
        if (isHero) html += _renderSpineCount(inst.name);
        if (inst.cn_name && inst.prefab_paths) html += renderPrefabPaths(inst.prefab_paths);
        if (hasData) html += '<div class="completeness-bar"><div class="fill" style="width:' + inst.completeness + '%;background:' + barColor + '"></div></div>';
        if (hasDetail) html += '<div style="font-size:10px;color:var(--accent);margin-top:4px;text-align:right">点击展开详情 ▾</div>';
        html += '</div>';
        html += previewHtml;
        html += '</div>';
      } else {
        html += '<div class="asset-card ' + cls + '"' + (hasDetail ? ' onclick="toggleCharCard(this)" style="cursor:pointer"' : '') + '>';
        html += '<div class="name">' + inst.status + ' ' + (inst.cn_name || inst.name) + '</div>';
        html += '<div class="category">' + (inst.cn_name ? inst.name + ' · ' : '') + catName + '</div>';
        html += '<div class="tag-row">' + tags.join('') + '</div>';
        if (inst.cn_name && inst.prefab_paths) html += renderPrefabPaths(inst.prefab_paths);
        if (catName === 'Npc') html += _renderNpcAnimCount(inst.name);
        if (catName === 'Monster') html += _renderCreatureAnimCount(inst.name, 'monster');
        if (catName === 'Boss') html += _renderCreatureAnimCount(inst.name, 'boss');
        if (hasData) html += '<div class="completeness-bar"><div class="fill" style="width:' + inst.completeness + '%;background:' + barColor + '"></div></div>';
        if (hasDetail) html += '<div style="font-size:10px;color:var(--accent);margin-top:4px;text-align:right">点击展开详情 ▾</div>';
        html += previewHtml;
        html += '</div>';
      }

      // 展开详情
      if (hasDetail) {
        html += '<div class="build-detail" style="display:none">';
        // 1. Prefab 路径
        if (inst.cn_name && inst.prefab_paths) {
          html += '<div class="detail-section"><div class="detail-title">🔗 Prefab 路径</div>';
          for (var pi = 0; pi < inst.prefab_paths.length; pi++) {
            if (inst.prefab_paths[pi].startsWith('Spine/')) continue;
            html += '<div class="prefab-line"><code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + inst.prefab_paths[pi] + '</code></div>';
          }
          html += '</div>';
        }
        // 2. Spine / NPC 动作
        if (isHero) html += _renderSpineDetail(inst.name);
        if (catName === 'Npc') html += _renderNpcAnimExpand(inst.name, hasDetail);
        if (catName === 'Monster') html += _renderCreatureAnimExpand(inst.name, 'monster');
        if (catName === 'Boss') html += _renderCreatureAnimExpand(inst.name, 'boss');
        // 3. 文件统计
        html += '<div class="detail-section"><div class="detail-title">📊 文件统计</div><div class="tag-row">';
        html += fc.fbx ? '<span class="tag">📐 ' + fc.fbx + ' FBX</span>' : '<span class="tag yellow">📐 0 FBX</span>';
        html += fc.anim ? '<span class="tag">🎬 ' + fc.anim + ' anim</span>' : '<span class="tag yellow">🎬 0 anim</span>';
        if (fc.tga) html += '<span class="tag red">⚠ ' + fc.tga + ' TGA</span>';
        html += fc.png ? '<span class="tag">🖼 ' + fc.png + ' PNG</span>' : '<span class="tag yellow">🖼 0 PNG</span>';
        html += '</div></div>';
        // 4. 问题
        if (inst.issues.length) {
          html += '<div class="detail-section"><div class="detail-title">⚠️ 问题 (' + inst.issues.length + ')</div>';
          for (var issi = 0; issi < inst.issues.length; issi++) {
            html += '<div class="prefab-line"><span class="tag red">' + inst.issues[issi].type + '</span> ' + inst.issues[issi].msg + '</div>';
          }
          html += '</div>';
        }
        html += '</div>';
      }
    }
    html += '</div>';
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}

function _resolveNpcType(npcName) {
  if (npcName.indexOf('femaleresident') !== -1) return 'female_resident';
  if (npcName.indexOf('maleresident') !== -1) return 'male_resident';
  if (npcName.indexOf('female_expert') !== -1) return 'female_expert';
  if (npcName.indexOf('male_expert') !== -1) return 'male_expert';
  return '';
}

function _renderNpcAnimCount(npcName) {
  var npcType = _resolveNpcType(npcName);
  if (!npcType) return '';
  var data = (App.data.npc_animations || {})[npcType];
  if (!data || !data.anims || !data.anims.length) return '';
  return '<div style="margin-top:4px;font-size:11px;color:var(--accent)">🎬 动作资源 ' + data.anims.length + ' 个</div>';
}

function _renderNpcAnimExpand(npcName, hasDetail) {
  var npcType = _resolveNpcType(npcName);
  if (!npcType) return '';
  var data = (App.data.npc_animations || {})[npcType];
  if (!data || !data.anims || !data.anims.length) return '';
  var anims = data.anims;
  var html = '<div class="detail-section"><div class="detail-title">🎬 动作资源 (' + anims.length + ' 个) · ' + data.label + '</div>';
  for (var i = 0; i < anims.length; i++) {
    var a = anims[i];
    html += '<div class="prefab-line"><span class="tag green">' + a.cn_name + '</span> <code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + a.file + '</code></div>';
  }
  html += '</div>';
  return html;
}

function _resolveCreatureKey(instName, dataMap) {
  for (var k in dataMap) {
    if (k.indexOf(instName) === 0 || instName.indexOf(k) === 0) return k;
  }
  return null;
}

function _renderCreatureAnimCount(instName, creatureType) {
  var dataMap = creatureType === 'monster' ? (App.data.monster_animations || {}) : (App.data.boss_animations || {});
  var k = _resolveCreatureKey(instName, dataMap);
  if (!k) return '';
  var anims = dataMap[k].anims || [];
  if (!anims.length) return '';
  return '<div style="margin-top:4px;font-size:11px;color:var(--accent)">🎬 动作资源 ' + anims.length + ' 个</div>';
}

function _renderCreatureAnimExpand(instName, creatureType) {
  var dataMap = creatureType === 'monster' ? (App.data.monster_animations || {}) : (App.data.boss_animations || {});
  var k = _resolveCreatureKey(instName, dataMap);
  if (!k) return '';
  var data = dataMap[k];
  var anims = data.anims || [];
  if (!anims.length) return '';
  var html = '<div class="detail-section"><div class="detail-title">🎬 动作资源 (' + anims.length + ' 个) · ' + data.label + '</div>';
  for (var i = 0; i < anims.length; i++) {
    var a = anims[i];
    html += '<div class="prefab-line"><span class="tag green">' + a.cn_name + '</span> <code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + a.file + '</code></div>';
  }
  html += '</div>';
  return html;
}

function _renderSpineCount(heroName) {
  var spines = (App.data.assets.spine || {}).instances || [];
  var found = [];
  for (var i = 0; i < spines.length; i++) {
    if (spines[i].name === heroName) found.push(spines[i]);
  }
  if (!found.length) return '';
  return '<div style="margin-top:3px;font-size:11px;color:var(--accent)">🦴 Spine 动画 ' + found.length + ' 个</div>';
}

function _renderSpineDetail(heroName) {
  var spines = (App.data.assets.spine || {}).instances || [];
  var found = [];
  for (var i = 0; i < spines.length; i++) {
    if (spines[i].name === heroName) found.push(spines[i]);
  }
  if (!found.length) return '';
  var html = '<div class="detail-section"><div class="detail-title">🦴 Spine 动画 (' + found.length + ')</div>';
  for (var j = 0; j < found.length; j++) {
    var s = found[j];
    var pngPath = s.name + '/' + s.name + '.png';
    html += '<div class="prefab-line">';
    html += s.has_atlas ? '<span class="tag green">📋 atlas</span>' : '<span class="tag red">缺 atlas</span>';
    html += s.has_texture ? '<span class="tag green">🖼 texture</span>' : '<span class="tag red">缺 texture</span>';
    html += '<span class="tag" style="font-size:9px;color:var(--text-muted)">' + s.path + '</span>';
    html += '</div>';
    html += '<div class="prefab-line"><code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + pngPath + '</code></div>';
  }
  html += '</div>';
  return html;
}

function toggleCharCard(card) {
  var detail = card.nextElementSibling;
  if (!detail || !detail.classList.contains('build-detail')) return;
  var isOpen = detail.style.display !== 'none';
  document.querySelectorAll('.build-detail').forEach(function(d) { d.style.display = 'none'; });
  document.querySelectorAll('.asset-card div[style*=\"accent\"]').forEach(function(h) {
    if (h.textContent.indexOf('收起') !== -1) h.textContent = h.textContent.replace('收起 ▴', '点击展开详情 ▾');
  });
  if (!isOpen) {
    detail.style.display = 'block';
    var hint = card.querySelector('div[style*=\"accent\"]');
    if (hint) hint.textContent = hint.textContent.replace('点击展开详情 ▾', '收起 ▴');
  }
}
