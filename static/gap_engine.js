/**
 * Gap 推理算法模块
 * 负责知识缺口状态推理、进度持久化
 *
 * 依赖全局: S (状态), renderGraph, renderPanel, renderStatus
 */

/**
 * 推断节点状态: mastered / locked / available
 * 逻辑: 已完成或评估已掌握 → mastered
 *       任一前置未完成 → locked
 *       否则 → available
 */
function getStatus(node) {
  const mastered = new Set(S.schedule?.mastered_ids || []);
  if (S.progress[node.id] === 'done' || mastered.has(node.id)) return 'mastered';
  for (const pid of (node.prerequisite_ids || [])) {
    if (S.progress[pid] !== 'done' && !mastered.has(pid)) return 'locked';
  }
  return 'available';
}

/** 切换节点完成状态并刷新视图 */
function toggleDone(id) {
  if (S.progress[id] === 'done') delete S.progress[id];
  else S.progress[id] = 'done';
  saveProgress();
  renderGraph();
  renderPanel();
  renderStatus();
}

/** 从 localStorage 加载进度 */
function loadProgress() {
  try {
    const s = localStorage.getItem('ai-tutor-prog-' + S.analysis.domain_key);
    if (s) S.progress = JSON.parse(s);
  } catch (e) { /* ignore */ }
}

/** 持久化进度到 localStorage */
function saveProgress() {
  try {
    localStorage.setItem('ai-tutor-prog-' + S.analysis.domain_key, JSON.stringify(S.progress));
  } catch (e) { /* ignore */ }
}
