/**
 * D3 知识图谱渲染模块
 * 负责力导向图绘制、节点交互、搜索高亮
 *
 * 依赖全局: S (状态), d3, CAT_COLORS, getStatus, toggleDone
 */

let sim;

/** 渲染/重绘力导向知识图谱 */
function renderGraph() {
  const svg = d3.select('#graph-svg');
  svg.selectAll('*').remove();
  const ctn = document.getElementById('graph-container');
  const W = ctn.clientWidth, H = ctn.clientHeight;
  const allNodes = S.schedule.all_nodes;
  const mastered = new Set(S.schedule.mastered_ids || []);
  const gapIds = new Set((S.schedule.scheduled || []).map(n => n.id));

  // 构建节点与边
  const nodes = allNodes.map(n => ({ ...n }));
  const idSet = new Set(nodes.map(n => n.id));
  const links = [];
  allNodes.forEach(n => {
    (n.prerequisite_ids || []).forEach(pid => {
      if (idSet.has(pid)) links.push({ source: pid, target: n.id });
    });
  });

  // 学习路径高亮边集合
  const pathEdgeSet = new Set();
  const scheduled = S.schedule.scheduled || [];
  scheduled.forEach(n => {
    (n.prerequisite_ids || []).forEach(pid => {
      if (gapIds.has(pid)) pathEdgeSet.add(pid + '->' + n.id);
    });
  });

  // 箭头 marker
  svg.append('defs').append('marker')
    .attr('id', 'arr').attr('viewBox', '0 -5 10 10')
    .attr('refX', 22).attr('refY', 0)
    .attr('markerWidth', 5).attr('markerHeight', 5)
    .attr('orient', 'auto')
    .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', '#3d4468');

  const g = svg.append('g');
  svg.call(d3.zoom().scaleExtent([.3, 3]).on('zoom', e => g.attr('transform', e.transform)));

  // 边
  const link = g.append('g').selectAll('line').data(links).join('line')
    .attr('class', d => {
      const src = d.source.id ? d.source.id : d.source;
      const tgt = d.target.id ? d.target.id : d.target;
      return pathEdgeSet.has(src + '->' + tgt) ? 'link path-highlight' : 'link';
    })
    .attr('marker-end', 'url(#arr)');

  // 节点
  const node = g.append('g').selectAll('g').data(nodes).join('g').attr('class', 'node')
    .call(d3.drag()
      .on('start', (e, d) => { if (!e.active) sim.alphaTarget(.3).restart(); d.fx = d.x; d.fy = d.y; })
      .on('drag', (e, d) => { d.fx = e.x; d.fy = e.y; })
      .on('end', (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; }))
    .on('click', (e, d) => toggleDone(d.id));

  node.append('circle')
    .attr('r', d => {
      const st = getStatus(d);
      return st === 'mastered' ? 14 : 16 + (5 - Math.min(d.priority || 3, 5)) * 3;
    })
    .attr('fill', d => {
      const st = getStatus(d);
      if (st === 'mastered') return 'var(--green)';
      if (st === 'locked') return '#3d4468';
      if (gapIds.has(d.id)) return 'var(--red)';
      return CAT_COLORS[d.category] || 'var(--accent)';
    })
    .attr('stroke', d => {
      const st = getStatus(d);
      return st === 'mastered' ? '#16a34a' : st === 'locked' ? '#555' : 'rgba(255,255,255,.5)';
    })
    .attr('stroke-width', 2)
    .attr('opacity', d => getStatus(d) === 'locked' ? .45 : 1);

  node.append('text')
    .text(d => d.name.length > 7 ? d.name.slice(0, 7) + '…' : d.name)
    .attr('dy', '.35em').attr('font-size', '10px');

  // Tooltip
  const tip = document.getElementById('graph-tip');
  node.on('mouseover', (e, d) => {
    const st = getStatus(d);
    const stTxt = st === 'mastered' ? '✅ 已掌握' : st === 'locked' ? '🔒 未解锁' : gapIds.has(d.id) ? '🔴 待学习' : '⚪ 未评估';
    tip.style.display = 'block';
    tip.innerHTML = `<strong>${d.name}</strong><br>${d.desc || ''}<br><span style="color:var(--text2)">类别：${d.category} · 约${d.estimated_hours}h · P${d.priority}</span><br>${stTxt}`;
  }).on('mousemove', e => {
    const r = ctn.getBoundingClientRect();
    let x = e.clientX - r.left + 14, y = e.clientY - r.top + 14;
    if (x + 250 > W) x -= 264;
    tip.style.left = x + 'px';
    tip.style.top = y + 'px';
  }).on('mouseout', () => { tip.style.display = 'none'; });

  // 力仿真
  sim = d3.forceSimulation(nodes)
    .force('link', d3.forceLink(links).id(d => d.id).distance(100))
    .force('charge', d3.forceManyBody().strength(-280))
    .force('center', d3.forceCenter(W / 2, H / 2))
    .force('collision', d3.forceCollide(35))
    .on('tick', () => {
      link.attr('x1', d => d.source.x).attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x).attr('y2', d => d.target.y);
      node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

  // 图例
  const leg = document.getElementById('graph-legend');
  const cats = [...new Set(allNodes.map(n => n.category))];
  leg.innerHTML = cats.map(c =>
    `<div class="legend-item"><div class="legend-dot" style="background:${CAT_COLORS[c] || '#6366f1'}"></div>${c}</div>`
  ).join('') +
    `<div class="legend-item"><div class="legend-dot" style="background:var(--green)"></div>已掌握</div>` +
    `<div class="legend-item"><div class="legend-dot" style="background:var(--red)"></div>待学习</div>` +
    `<div class="legend-item"><div class="legend-dot" style="background:#3d4468"></div>未解锁</div>`;
}

/** 搜索高亮: 匹配节点全亮，其余半透 */
function searchNodes(q) {
  q = q.toLowerCase();
  d3.selectAll('.node').attr('opacity', d => (!q || d.name.toLowerCase().includes(q)) ? 1 : .15);
}
