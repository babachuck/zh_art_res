/* ═════════════════════════════════════
   Utils — 搜索匹配 & 路径复制
   ═════════════════════════════════════ */

function matchSearch(text) {
  const q = App.searchInput.value.toLowerCase().trim();
  return !q || text.toLowerCase().includes(q);
}

// 仅用于读取 schema_version 缺失的历史快照；新快照必须使用后端发布的映射。
const LEGACY_SNAPSHOT_BUILD_KEY_ALIASES = {
  kitchen_room: 'dining_hall',
  hunter_house: 'fishery',
  oil_factory: 'refinery',
  recreation_square: 'town_square',
  dormitory_1: 'living_quarters',
  dormitory_2: 'living_quarters',
  city_clinic: 'clinic',
};

function canonicalBuildKey(rawKey) {
  const key = String(rawKey || '').trim().toLowerCase();
  const data = App.data || {};
  const aliases = data.building_key_aliases
    || (!data.schema_version ? LEGACY_SNAPSHOT_BUILD_KEY_ALIASES : {});
  return aliases[key] || key;
}

function getSnapshotFreshness(data, nowMs = Date.now()) {
  const metadata = data.metadata || {};
  if (metadata.stale_at_creation) {
    return { status: 'stale', label: '⚠️ 扫描期间资源发生变化' };
  }

  const scanMs = Date.parse(data.scan_time || '');
  if (!Number.isFinite(scanMs)) {
    return { status: 'unknown', label: '新鲜度未知' };
  }

  const ageHours = Math.max(0, Math.floor((nowMs - scanMs) / 3600000));
  const maxAgeHours = Number(metadata.max_age_hours || 24);
  if (ageHours >= maxAgeHours) {
    return { status: 'stale', label: `⚠️ ${ageHours} 小时未扫描` };
  }
  if (ageHours === 0) {
    return { status: 'fresh', label: '✅ 1 小时内' };
  }
  return { status: 'fresh', label: `✅ ${ageHours} 小时前` };
}

function formatSnapshotStatus(data, nowMs = Date.now()) {
  const freshness = getSnapshotFreshness(data, nowMs);
  return `快照: ${data.scan_time_human || '--'} · ${freshness.label}`;
}

function copyPath(el) {
  var text = el.textContent;
  var copied = false;
  var done = function() {
    if (copied) return;
    copied = true;
    el.classList.add('copied');
    el.title = '已复制!';
    showCopyToast();
    setTimeout(function() { el.classList.remove('copied'); el.title = '点击复制'; }, 1500);
  };
  navigator.clipboard.writeText(text).then(done).catch(function() {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.cssText = 'position:fixed;opacity:0';
    document.body.appendChild(ta);
    ta.select();
    document.execCommand('copy');
    document.body.removeChild(ta);
    done();
  });
}

function renderPrefabPaths(paths, filterSpine = true) {
  if (!paths || !paths.length) return '';
  const filtered = filterSpine ? paths.filter(p => !p.includes('Spine/')) : paths;
  if (!filtered.length) return '';
  return filtered.map(p => {
    let label = '';
    if (p.includes('_show.')) label = '<span class="tag green">展示</span>';
    else if (p.includes('_low_battle.')) label = '<span class="tag accent">战斗</span>';
    else if (p.includes('_low_vat.')) label = '<span class="tag">场景</span>';
    return `<div class="prefab-line">
      ${label}<code onclick="copyPath(this)" title="点击复制">${p}</code>
    </div>`;
  }).join('');
}
