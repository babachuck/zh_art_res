/* Spine View — 英雄名称映射 + 可复制资源路径 */
function renderSpine(el) {
  var spine = (App.data.assets.spine || {}).instances || [];
  var heroReg = App.data.hero_registry || {};
  var html = '<div class="card-grid">';
  for (var i = 0; i < spine.length; i++) {
    var s = spine[i];
    if (!matchSearch(s.name) && !matchSearch(s.path)) continue;
    var heroName = heroReg[s.name] || '';
    var pngPath = s.name + '/' + s.name + '.png';
    html += '<div class="asset-card ' + (s.has_texture ? 'ok' : 'warn') + '">';
    html += '<div class="name">🦴 ' + s.name + (heroName ? ' · ' + heroName : '') + '</div>';
    html += '<div class="category">' + s.path + '</div>';
    html += '<div class="tag-row">';
    html += s.has_atlas ? '<span class="tag green">📋 atlas</span>' : '<span class="tag red">缺 atlas</span>';
    html += s.has_texture ? '<span class="tag green">🖼 texture</span>' : '<span class="tag red">缺 texture</span>';
    html += '</div>';
    html += '<div class="prefab-line"><code onclick="event.stopPropagation();copyPath(this)" title="点击复制">' + pngPath + '</code></div>';
    html += '</div>';
  }
  html += '</div>';
  el.innerHTML = html || '<div class="empty-state">暂无 Spine 动画数据</div>';
}
