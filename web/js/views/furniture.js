/* Furniture View — 家具模块 (按建筑分页，注册表驱动，含中文映射和未完成标识) */

function renderFurniture(el) {
  const pf = (App.data.assets.prefabs || {})['家具'] || {};
  const allFurniture = [...(pf.configured || []), ...(pf.unconfigured || [])];
  const furnReg = App.data.furniture_name_registry || {};
  const buildReg = App.data.building_registry || {};

  // 查找 build_key 对应的中文名
  function findBuildCnName(bk) {
    const bkLower = canonicalBuildKey(bk);
    for (const [rk, cn] of Object.entries(buildReg)) {
      if (canonicalBuildKey(rk) === bkLower) return cn;
    }
    return bk;
  }

  function resolveFurnCn(f, reg) {
    if (f.cn_name && !f.cn_name.startsWith('⚠️')) return { name: f.cn_name, configured: true };
    const entry = reg[f.furn_num];
    if (entry) {
      const name = Array.isArray(entry) ? entry[0] : entry;
      return { name, configured: true };
    }
    return { name: f.cn_name || '⚠️ 未完成', configured: false };
  }

  // 按 build_key 分组磁盘上的家具
  const byBuild = {};
  for (const f of allFurniture) {
    const bk = canonicalBuildKey(f.build_key) || '未分类';
    if (!byBuild[bk]) byBuild[bk] = [];
    byBuild[bk].push(f);
  }

  // 以 furniture_name_registry 为全集遍历 + 搜索过滤
  // 合并别名的 key: dormitory_1/dormitory_2 → living_quarters
  const mergedFurnReg = {};
  for (const [bk, rdata] of Object.entries(furnReg)) {
    const targetBk = canonicalBuildKey(bk);
    if (!mergedFurnReg[targetBk]) mergedFurnReg[targetBk] = {};
    Object.assign(mergedFurnReg[targetBk], rdata);
  }
  const allBuildKeys = Object.keys(mergedFurnReg).filter(bk => {
    const cn = findBuildCnName(bk);
    const names = Object.values(mergedFurnReg[bk] || {}).map(v => Array.isArray(v) ? v[0] : v).join(' ');
    return matchSearch(bk) || matchSearch(cn) || matchSearch(names);
  });
  let totalFurnHas = allFurniture.length;
  let totalExpected = 0;
  let totalMissing = 0;
  for (const bk of allBuildKeys) {
    const reg = mergedFurnReg[bk] || {};
    totalExpected += Object.keys(reg).length;
    let diskItems = [...(byBuild[bk] || [])];
    const existingNums = new Set(diskItems.map(f => f.furn_num || '').filter(Boolean));
    for (const num of Object.keys(reg)) {
      if (!existingNums.has(num)) totalMissing++;
    }
  }
  let html = '<div class="stats-row">';
  html += `<div class="stat-card"><div class="label">建筑(有家具注册)</div><div class="value accent">${allBuildKeys.length}</div></div>`;
  html += `<div class="stat-card"><div class="label">✅ 已有家具</div><div class="value green">${totalFurnHas}</div></div>`;
  html += `<div class="stat-card"><div class="label">📋 规划总数</div><div class="value">${totalExpected}</div></div>`;
  html += `<div class="stat-card"><div class="label">⏳ 待制作</div><div class="value ${totalMissing > 0 ? 'yellow' : 'green'}">${totalMissing}</div></div>`;
  html += '</div>';

  for (const buildKey of allBuildKeys) {
    const buildCn = findBuildCnName(buildKey);
    const reg = mergedFurnReg[buildKey] || {};
    let diskItems = [...(byBuild[buildKey] || [])];
    const existingNums = new Set(diskItems.map(f => f.furn_num || '').filter(Boolean));

    const configItems = diskItems.filter(f => resolveFurnCn(f, reg).configured);
    const unconfigItems = diskItems.filter(f => !resolveFurnCn(f, reg).configured);

    // 注册表中该建筑期望但缺失的编号
    const missingNums = [];
    for (const [num, raw] of Object.entries(reg)) {
      if (!existingNums.has(num)) {
        const name = Array.isArray(raw) ? raw[0] : raw;
        const qty = Array.isArray(raw) ? (raw[1] || 1) : 1;
        missingNums.push({ furn_num: num, cn_name: name, qty: qty, status: 'missing' });
      }
    }

    const totalCards = diskItems.length + missingNums.length;

    const hasAny = diskItems.length > 0;
    const sectionIcon = hasAny ? '🏠' : '🏗️';

    html += `<div class="section-title">${sectionIcon} ${buildCn} <span style="font-weight:normal;color:var(--text-muted)">(${buildKey})</span> — ${totalCards}个规划 | ✅${configItems.length} ⚠️${unconfigItems.length + missingNums.length}${diskItems.length === 0 ? ' 🏗️ 暂无预制体文件' : ''}</div>`;
    html += '<div class="card-grid">';

    // 已有家具卡片
    for (const f of diskItems) {
      const resolved = resolveFurnCn(f, reg);
      const isConfig = resolved.configured;
      const cls = isConfig ? 'ok' : 'warn';
      const qtyStr = (f.furn_qty && f.furn_qty > 1) ? ` ×${f.furn_qty}` : '';
      html += `
      <div class="asset-card ${cls}">
        <div class="name">${f.furn_num ? `#${f.furn_num} ` : ''}${isConfig ? resolved.name + qtyStr : resolved.name}</div>
        <div class="category">${f.name}</div>
        <div class="tag-row">
          ${isConfig ? '<span class="tag green">已配置</span>' : '<span class="tag yellow">⚠️ 未完成</span>'}
          <span class="tag">🏠 ${f.parent_dir || buildKey}</span>
        </div>
        <div class="prefab-line"><code onclick="copyPath(this)" title="点击复制">${f.file}</code></div>
      </div>`;
    }

    // 缺失的家具编号卡片
    for (const m of missingNums) {
      const displayCn = typeof m.cn_name === 'string' ? m.cn_name : String(m.cn_name || '');
      const qtyStr = (m.qty && m.qty > 1) ? ` ×${m.qty}` : '';
      html += `
      <div class="asset-card missing">
        <div class="name">#${m.furn_num} ⚠️ 待制作</div>
        <div class="category">${displayCn}${qtyStr}</div>
        <div class="tag-row">
          <span class="tag yellow">⏳ 待制作</span>
          <span class="tag">🏠 ${buildCn}</span>
        </div>
      </div>`;
    }

    html += '</div>'; // close card-grid
  }
  el.innerHTML = html || '<div class="empty-state">无匹配结果</div>';
}
