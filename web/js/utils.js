/* ═════════════════════════════════════
   Utils — 搜索匹配 & 路径复制
   ═════════════════════════════════════ */

function matchSearch(text) {
  const q = App.searchInput.value.toLowerCase().trim();
  return !q || text.toLowerCase().includes(q);
}

function copyPath(el) {
  const text = el.textContent;
  navigator.clipboard.writeText(text).then(() => {
    el.classList.add('copied');
    el.title = '已复制!';
    setTimeout(() => { el.classList.remove('copied'); el.title = '点击复制'; }, 1200);
  }).catch(() => {
    const ta = Object.assign(document.createElement('textarea'), { value: text, style: 'position:fixed;opacity:0' });
    document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); document.body.removeChild(ta);
    el.title = '已复制!';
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
