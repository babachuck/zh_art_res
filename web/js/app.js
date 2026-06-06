/* ═════════════════════════════════════
   Data — 加载 assets_snapshot.json
   ═════════════════════════════════════ */

const App = {
  data: null,
  currentView: 'characters',
  contentEl: null,
  searchInput: null,
  titleEl: null,
  scanTimeEl: null,
  statInstances: null,
  statIssues: null,
  badgeIssues: null,
};

async function loadData() {
  try {
    const resp = await fetch('data/assets_snapshot.json');
    App.data = await resp.json();
    initApp();
  } catch (e) {
    App.contentEl.innerHTML = `<div class="empty-state">
      <p>❌ 无法加载数据</p>
      <p style="font-size:11px;color:#999;margin-top:6px">请先运行: ./scripts/scan.sh</p>
    </div>`;
  }
}

function initApp() {
  App.scanTimeEl.textContent = '快照: ' + (App.data.scan_time_human || '--');
  App.contentEl.innerHTML = '<div class="empty-state">加载中...</div>';

  const chars = App.data.assets.character || {};
  const totalChars = Object.values(chars).reduce((s, c) => s + (c.instances || []).length, 0);
  const buildCount = (App.data.assets.builds || {}).count || 0;
  const issueCount = (App.data.naming_issues || []).length;

  App.statInstances.textContent = totalChars + buildCount;
  App.statIssues.textContent = issueCount;
  App.badgeIssues.textContent = issueCount;

  switchView('characters');
}

// View routing
const VIEWS = {
  characters:  { title: '角色资产',    render: renderCharacters },
  builds:      { title: '城市建筑',    render: renderBuildings },
  scenes:      { title: '场景关卡',    render: renderScenes },
  atlases:     { title: 'UI 图集',     render: renderAtlases },
  fgui:        { title: 'FGUI 模块',   render: renderFgui },
  effects:     { title: '特效模块',    render: renderEffects },
  other:       { title: '其他资产',    render: renderOther },
  completeness:{ title: '完整度排行',  render: renderCompleteness },
  issues:      { title: '合规问题',    render: renderIssues },
};

function switchView(view) {
  App.currentView = view;
  App.searchInput.value = '';
  document.querySelectorAll('nav a').forEach(a => a.classList.toggle('active', a.dataset.view === view));
  App.titleEl.textContent = (VIEWS[view] || {}).title || view;
  const render = (VIEWS[view] || {}).render;
  if (render) render(App.contentEl);
}

function filterAssets() {
  const render = (VIEWS[App.currentView] || {}).render;
  if (render) render(App.contentEl);
}

// Bootstrap
document.addEventListener('DOMContentLoaded', () => {
  App.contentEl = document.getElementById('content');
  App.searchInput = document.getElementById('search');
  App.titleEl = document.getElementById('view-title');
  App.scanTimeEl = document.getElementById('scan-time');
  App.statInstances = document.getElementById('stat-instances');
  App.statIssues = document.getElementById('stat-issues');
  App.badgeIssues = document.getElementById('badge-issues');

  document.querySelectorAll('nav a').forEach(a => {
    a.addEventListener('click', e => { e.preventDefault(); switchView(a.dataset.view); });
  });

  loadData();
});
