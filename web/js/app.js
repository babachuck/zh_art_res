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
  refreshBanner: null,
  _refreshTimer: null,
};

function loadData() {
  if (window.__ASSET_DATA__) {
    App.data = window.__ASSET_DATA__;
    initApp();
  } else {
    // fallback: try fetch (works on http://, not file://)
    fetch('data/assets_snapshot.json')
      .then(r => r.json())
      .then(d => { App.data = d; initApp(); })
      .catch(() => {
        App.contentEl.innerHTML = `<div class="empty-state">
          <p>❌ 无法加载数据</p>
          <p style="font-size:11px;color:#999;margin-top:6px">请先运行: ./scripts/scan.sh</p>
        </div>`;
      });
  }
}

function initApp() {
  const freshness = getSnapshotFreshness(App.data);
  App.scanTimeEl.textContent = formatSnapshotStatus(App.data);
  App.scanTimeEl.dataset.status = freshness.status;
  App.contentEl.innerHTML = '<div class="empty-state">加载中...</div>';

  updateSidebarStats(App.data);

  switchView('characters');

  // 启动自动刷新检测（仅 http 环境）
  startRefreshPoll();
}

// ── 自动刷新检测 ──
function startRefreshPoll() {
  // 清除旧定时器
  if (App._refreshTimer) clearInterval(App._refreshTimer);
  // 仅在 http 环境下轮询（file:// 无法 fetch）
  if (location.protocol === 'file:') return;

  App._refreshTimer = setInterval(() => {
    fetch('data/assets_snapshot.json', { cache: 'no-store' })
      .then(r => r.json())
      .then(newData => {
        if (newData.scan_time !== App.data.scan_time) {
          showRefreshBanner(newData.scan_time_human);
        }
      })
      .catch(() => {}); // 忽略网络错误
  }, 60000); // 每60秒检查一次
}

function showRefreshBanner(newTime) {
  if (!App.refreshBanner) return;
  App.refreshBanner.style.display = 'flex';
  App.refreshBanner.querySelector('.refresh-time').textContent = newTime || '更新';
}

function dismissRefresh() {
  if (App.refreshBanner) App.refreshBanner.style.display = 'none';
}

function applyRefresh() {
  fetch('data/assets_snapshot.json', { cache: 'no-store' })
    .then(r => r.json())
    .then(newData => {
      App.data = newData;
      const freshness = getSnapshotFreshness(newData);
      App.scanTimeEl.textContent = formatSnapshotStatus(newData);
      App.scanTimeEl.dataset.status = freshness.status;
      updateSidebarStats(newData);
      switchView(App.currentView);
      dismissRefresh();
    });
}

function updateSidebarStats(data) {
  const assets = data.assets || {};
  const chars = assets.character || {};
  const totalChars = Object.values(chars).reduce((sum, category) => {
    return sum + (category.instances || []).length;
  }, 0);
  const expertFound = (assets.experts || {}).found_total || 0;
  const buildCount = (assets.builds || {}).count || 0;
  const issueCount = (data.naming_issues || []).length;
  App.statInstances.textContent = totalChars + expertFound + buildCount;
  App.statIssues.textContent = issueCount;
  App.badgeIssues.textContent = issueCount;
}

// View routing
const VIEWS = {
  characters:  { title: '角色资产',      render: renderCharacters },
  experts:     { title: '专家资源',      render: renderExperts },
  builds:      { title: '内城建筑模块',  render: renderBuildings },
  furniture:    { title: '家具模块',      render: renderFurniture },
  prefabs:     { title: 'Prefab 模块',   render: renderPrefabs },
  atlases:     { title: 'UI 图集',       render: renderAtlases },
  fgui:        { title: 'FGUI 模块',     render: renderFgui },
  other:       { title: '其他资产',      render: renderOther },
  completeness:{ title: '完整度排行',     render: renderCompleteness },
  trend:       { title: '趋势',           render: renderTrend },
  issues:      { title: '合规问题',      render: renderIssues },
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
  App.refreshBanner = document.getElementById('refresh-banner');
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
