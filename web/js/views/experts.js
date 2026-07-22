/* ═════════════════════════════════════
   专家资源 — 按职业检查 Prefab 完成度
   ═════════════════════════════════════ */

function _expertEscape(value) {
  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function renderExperts(el) {
  var data = (App.data.assets || {}).experts || {};
  var types = data.types || [];
  var query = (App.searchInput.value || '').trim().toLowerCase();
  var filtered = types.filter(function(item) {
    if (!query) return true;
    return [
      item.cn_name,
      item.profession,
      item.building_name,
      item.building_prefab,
    ].some(function(value) {
      return String(value || '').toLowerCase().indexOf(query) !== -1;
    });
  });

  var expectedTotal = Number(data.expected_total || 0);
  var foundTotal = Number(data.found_total || 0);
  var missingTotal = Math.max(0, expectedTotal - foundTotal);
  var totalPercent = expectedTotal
    ? Math.round(foundTotal * 100 / expectedTotal)
    : 0;

  var html = '<div class="stats-row">';
  html += '<div class="stat-card"><div class="label">专家类型</div><div class="value accent">' + Number(data.type_count || 0) + '</div></div>';
  html += '<div class="stat-card"><div class="label">资源完成</div><div class="value green">' + foundTotal + '/' + expectedTotal + '</div></div>';
  html += '<div class="stat-card"><div class="label">完成职业</div><div class="value">' + Number(data.complete_type_count || 0) + '/' + Number(data.type_count || 0) + '</div></div>';
  html += '<div class="stat-card"><div class="label">缺失资源</div><div class="value ' + (missingTotal ? 'red' : 'green') + '">' + missingTotal + '</div></div>';
  html += '<div class="stat-card"><div class="label">整体进度</div><div class="value ' + (totalPercent === 100 ? 'green' : 'yellow') + '">' + totalPercent + '%</div></div>';
  html += '</div>';

  var unregistered = data.unregistered_files || [];
  var unexpected = data.unexpected_files || [];
  if (unregistered.length || unexpected.length) {
    html += '<div class="expert-scan-warning">';
    if (unregistered.length) {
      html += '<div><strong>未登记职业：</strong>' + unregistered.map(_expertEscape).join('、') + '</div>';
    }
    if (unexpected.length) {
      html += '<div><strong>命名不符合规则：</strong>' + unexpected.map(_expertEscape).join('、') + '</div>';
    }
    html += '</div>';
  }

  html += '<div class="section-title">🧑‍🔧 专家资源检查 <span style="font-weight:400;color:var(--text-muted)">每种职业一张卡片 · 绿色表示对应 Prefab 已完成</span></div>';
  html += '<div class="card-grid expert-grid">';
  for (var i = 0; i < filtered.length; i++) {
    var item = filtered[i];
    var complete = Boolean(item.complete);
    html += '<div class="asset-card expert-card ' + (complete ? 'ok' : 'warn') + '">';
    html += '<div class="expert-card-heading">';
    html += '<div><div class="name">' + _expertEscape(item.cn_name) + '</div>';
    html += '<div class="category">' + _expertEscape(item.profession) + '</div></div>';
    html += '<div class="expert-count ' + (complete ? 'complete' : '') + '">' + Number(item.found_count || 0) + '/' + Number(item.expected_count || 0) + '</div>';
    html += '</div>';
    html += '<div class="expert-building"><span>🏢 驻守建筑</span><strong>' + _expertEscape(item.building_name || '未配置') + '</strong></div>';
    if (item.building_prefab) {
      html += '<div class="prefab-line"><code onclick="copyPath(this)" title="点击复制">' + _expertEscape(item.building_prefab) + '</code></div>';
    }
    html += '<div class="expert-slots">';
    var slots = item.slots || [];
    for (var s = 0; s < slots.length; s++) {
      var slot = slots[s];
      html += '<div class="expert-slot ' + (slot.found ? 'found' : 'missing') + '">';
      html += '<span class="expert-slot-index">' + (slot.found ? '✓' : '○') + ' ' + String(slot.index).padStart(2, '0') + '</span>';
      html += '<code onclick="copyPath(this)" title="' + (slot.found ? '已找到，点击复制路径' : '尚未找到，点击复制期望文件名') + '">' + _expertEscape(slot.file || slot.file_name) + '</code>';
      html += '</div>';
    }
    html += '</div>';
    var extraFiles = item.extra_files || [];
    if (extraFiles.length) {
      html += '<div class="expert-extra-warning"><strong>⚠ 额外资源</strong>';
      for (var e = 0; e < extraFiles.length; e++) {
        html += '<code onclick="copyPath(this)" title="点击复制路径">' + _expertEscape(extraFiles[e]) + '</code>';
      }
      html += '</div>';
    }
    html += '<div class="completeness-bar"><div class="fill" style="width:' + Number(item.completion_percent || 0) + '%;background:' + (complete ? 'var(--good)' : 'var(--warn)') + '"></div></div>';
    html += '</div>';
  }
  html += '</div>';

  if (!filtered.length) {
    html += '<div class="empty-state">无匹配专家</div>';
  }
  el.innerHTML = html;
}
