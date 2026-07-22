function renderTrend(container) {
    container.innerHTML = '<div id="trend-chart" style="padding:20px;min-height:400px;"><p>加载趋势数据...</p></div>';
    
    fetch('data/trend_history.json')
        .then(r => r.json())
        .then(data => {
            const records = data.records || [];
            const el = document.getElementById('trend-chart');
            if (!el) return;
            
            if (records.length < 2) {
                el.innerHTML = '<div class="empty-state"><p>📈 需要至少 2 次扫描记录才能生成趋势图</p><p style="color:#888;font-size:13px;">当前记录数：' + records.length + '</p></div>';
                return;
            }
            
            // 提取数据
            const labels = records.map(r => r.scan_time_human.substring(5, 10)); // MM-DD
            const files = records.map(r => r.total.files);
            const sizes = records.map(r => r.total.size_mb);
            const issues = records.map(r => r.total.issues);
            
            // 计算 Y 轴最大值
            const maxFiles = Math.max(...files);
            const maxSize = Math.max(...sizes);
            const maxIssues = Math.max(...issues);
            
            const W = 680, H = 340, PAD_L = 50, PAD_R = 20, PAD_T = 20, PAD_B = 35;
            const plotW = H - PAD_T - PAD_B; // unused but kept for reference
            const plotH = H - PAD_T - PAD_B;
            
            // 三条线的颜色和 Y 轴
            const lines = [
                { name: '文件数', color: '#4a9eff', data: files, max: maxFiles, axis: 'left' },
                { name: '大小(MB)', color: '#d4a843', data: sizes, max: maxSize, axis: 'right' },
                { name: '问题数', color: '#e74c3c', data: issues, max: maxIssues, axis: 'left' },
            ];
            
            const maxLeft = Math.max(maxFiles, maxIssues);
            const maxRight = maxSize;
            
            function scaleY(v, max) { return PAD_T + plotH - (v / max) * plotH; }
            function scaleX(i) { return PAD_L + (i / Math.max(records.length-1, 1)) * plotW; }
            
            function makePolyline(dataSet, maxY, color) {
                const pts = dataSet.map((v, i) => `${scaleX(i).toFixed(1)},${scaleY(v, maxY).toFixed(1)}`).join(' ');
                return `<polyline points="${pts}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round"/>`;
            }
            
            function makeDots(dataSet, maxY, color) {
                return dataSet.map((v, i) => {
                    const cx = scaleX(i).toFixed(1);
                    const cy = scaleY(v, maxY).toFixed(1);
                    const label = labels[i];
                    return `<circle cx="${cx}" cy="${cy}" r="4" fill="${color}" stroke="#1a1a2e" stroke-width="1.5">
                        <title>${label}: ${v}</title>
                    </circle>`;
                }).join('');
            }
            
            // Y 轴刻度
            function yTicks(max, offsetX) {
                const ticks = [];
                for (let i = 0; i <= 4; i++) {
                    const v = Math.round((max / 4) * i);
                    const y = scaleY(v, max);
                    ticks.push(`<line x1="${offsetX - 5}" y1="${y.toFixed(1)}" x2="${offsetX}" y2="${y.toFixed(1)}" stroke="#555" stroke-width="1"/>`);
                    ticks.push(`<text x="${offsetX - 8}" y="${(y + 4).toFixed(1)}" fill="#888" font-size="11" text-anchor="end">${v}</text>`);
                }
                return ticks.join('');
            }
            
            // 网格线
            function gridLines(max, isRight) {
                const x = isRight ? W - PAD_R : PAD_L;
                const x2 = isRight ? PAD_L : W - PAD_R;
                const lines = [];
                for (let i = 0; i <= 4; i++) {
                    const v = Math.round((max / 4) * i);
                    const y = scaleY(v, max);
                    lines.push(`<line x1="${x - (isRight?0:0)}" y1="${y.toFixed(1)}" x2="${x2}" y2="${y.toFixed(1)}" stroke="#333" stroke-width="0.5" stroke-dasharray="3,4"/>`);
                }
                return lines.join('');
            }
            
            // X 轴标签
            function xLabels() {
                const step = records.length > 10 ? Math.floor(records.length / 8) : 1;
                return labels.map((l, i) => {
                    if (i % step !== 0 && i !== records.length - 1) return '';
                    return `<text x="${scaleX(i).toFixed(1)}" y="${H - 8}" fill="#888" font-size="10" text-anchor="middle">${l}</text>`;
                }).join('');
            }
            
            // 大小用右边 Y 轴
            const svg = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;max-width:700px;background:#1a1a2e;border-radius:8px;">
                ${gridLines(maxLeft, false)}
                ${yTicks(maxLeft, PAD_L)}
                ${yTicks(maxRight, W - PAD_R)}
                <line x1="${PAD_L}" y1="${PAD_T + plotH}" x2="${W - PAD_R}" y2="${PAD_T + plotH}" stroke="#555" stroke-width="1"/>
                ${xLabels()}
                ${makePolyline(files, maxLeft, lines[0].color)}
                ${makePolyline(sizes, maxRight, lines[1].color)}
                ${makePolyline(issues, maxLeft, lines[2].color)}
                ${makeDots(files, maxLeft, lines[0].color)}
                ${makeDots(sizes, maxRight, lines[1].color)}
                ${makeDots(issues, maxLeft, lines[2].color)}
                <!-- 图例 -->
                <g transform="translate(${W - PAD_R - 220}, 12)">
                    ${lines.map((l, i) => `<rect x="${i*75}" y="0" width="14" height="14" rx="2" fill="${l.color}"/><text x="${i*75 + 18}" y="11" fill="#ccc" font-size="11">${l.name}</text>`).join('')}
                </g>
            </svg>`;
            
            el.innerHTML = svg;
            console.log(`趋势图渲染完成: ${records.length} 条记录`);
        })
        .catch(err => {
            const el = document.getElementById('trend-chart');
            if (el) el.innerHTML = `<div class="empty-state"><p>⚠️ 加载趋势数据失败</p><p style="color:#888;font-size:13px;">${err.message}</p></div>`;
        });
}

// Also expose globally for non-module usage
if (typeof window !== 'undefined') {
    window.renderTrend = renderTrend;
}
