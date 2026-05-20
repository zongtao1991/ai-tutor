# AI 学习导师

智能学习路径规划系统：输入学习目标 → 知识域识别 → 水位评估 → Gap 推理 → 最优路径生成 → 材料推荐。

## 功能

- **知识域识别**：Claude API 或关键词匹配，自动识别 5 大知识域
- **知识图谱**：5 域预设（编程/数学/物理/经济学/机器学习），每域 16-18 个节点
- **水位评估**：5 道诊断题，从基础到高级，定位当前水平
- **Gap 反向推理**：对照完整知识图谱，找出缺失节点（前置知识树遍历）
- **学习路径**：拓扑排序 → 时间规划 → 节点解锁机制
- **材料推荐**：📄文字 / 💻实操 / 🎬视频 三类
- **D3 力导向图**：节点颜色编码（✅已掌握/🔴待学习/🔒未解锁/⚪未评估），路径高亮动画，搜索，拖拽缩放
- **进度持久化**：localStorage 自动保存

## 启动

```bash
pip install -r requirements.txt

# 可选：设置 Claude API（不设也能用，降级为预设数据）
export ANTHROPIC_API_KEY=your_key

# 启动
python app.py
# 或
uvicorn app:app --host 0.0.0.0 --port 9721
```

访问 http://localhost:9721

## 无 API Key 降级

未设置 `ANTHROPIC_API_KEY` 时：
- 域识别：关键词匹配
- 水位评估：预设题库（每域 5 题）
- 所有功能正常可用

## 文件结构

```
ai-tutor/
├── app.py           # FastAPI + 内嵌前端 HTML（D3 力导向图）
├── api.py           # Claude API 调用（域识别/水位评估/评分）
├── knowledge.py     # 5 域知识图谱数据 + 拓扑排序 + 时间规划 + 材料库
├── requirements.txt
└── README.md
```

## API 端点

| 端点 | 方法 | 功能 |
|------|------|------|
| `/` | GET | 主页面 |
| `/api/analyze` | POST | 问题分析 → 域识别 |
| `/api/assessment` | POST | 生成水位评估题 |
| `/api/evaluate` | POST | 评估答题结果 |
| `/api/schedule` | POST | 生成学习路径 |

## 技术栈

- FastAPI + Uvicorn（端口 9721）
- Claude claude-sonnet-4-20250514
- D3.js v7（力导向图）
- 暗色主题，中文 UI
