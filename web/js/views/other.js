/* Other Assets View */
function renderOther(el) {
  const sections = [
    { key: 'spine', title: 'Spine 骨骼动画', icon: '🦴', detail: d => `${(d.instances||[]).length} 个` },
    { key: 'fonts', title: '字体', icon: '🔤', detail: d => `${(d.ttf||[]).join(', ')} (SDF: ${(d.sdf_assets||[]).length})` },
    { key: 'localization', title: '本地化', icon: '🌐', detail: d => `${d.count} 种语言: ${(d.languages||[]).join(', ')}` },
    { key: 'config', title: 'Config 配置', icon: '⚙️', detail: d => `${d.total} 文件` },
    { key: 'guide', title: 'Guide 新手引导', icon: '👆', detail: d => `${d.total} 文件` },
    { key: 'devicesetting', title: 'DeviceSetting 画质', icon: '📱', detail: d => `${d.total} 配置` },
    { key: 'pipelineassets', title: 'PipelineAssets 渲染', icon: '🔧', detail: d => `${d.total} 管线配置` },
    { key: 'debug', title: 'Debug 调试', icon: '🐛', detail: d => `${d.total} 文件` },
  ];
  let html = '';
  for (const sec of sections) {
    const data = (App.data.assets || {})[sec.key];
    if (!data) continue;
    const detail = sec.detail(data);
    if (!matchSearch(sec.title) && !matchSearch(detail)) continue;
    html += `<div class="asset-card ok" style="margin-bottom:7px">
      <div class="name">${sec.icon} ${sec.title}</div><div class="category">${detail}</div>
    </div>`;
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
