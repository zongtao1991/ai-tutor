"""Claude API 集成：域识别 + Gap 推理 + 水位评估"""
import os
import json
import re
from knowledge import DOMAINS

try:
    import anthropic
    CLIENT = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY", ""))
    HAS_CLIENT = bool(os.environ.get("ANTHROPIC_API_KEY"))
except Exception:
    CLIENT = None
    HAS_CLIENT = False

SYSTEM_PROMPT = """你是一位专业的学习路径规划师和知识图谱专家。
用户描述学习目标后，你需要：
1. 识别所属知识域
2. 从预设图谱中找出相关知识缺口节点
3. 生成诊断问题评估水位
严格输出 JSON，不加 markdown 代码块或额外文字。"""


def _call_claude(user_msg: str, max_tokens: int = 2048) -> str | None:
    """调用 Claude API，失败返回 None"""
    if not HAS_CLIENT:
        return None
    try:
        msg = CLIENT.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}]
        )
        raw = msg.content[0].text.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
        return raw
    except Exception as e:
        print(f"Claude API error: {e}")
        return None


def _parse_json(raw: str | None) -> dict | None:
    if not raw:
        return None
    try:
        return json.loads(raw)
    except:
        return None


# ==================== 域识别 + Gap 分析 ====================

DOMAIN_KEYWORDS = {
    "programming": ["编程", "代码", "程序", "开发", "python", "java", "javascript", "算法", "数据结构", "web", "前端", "后端", "api", "git", "sql", "数据库"],
    "mathematics": ["数学", "微积分", "线性代数", "概率", "统计", "矩阵", "函数", "导数", "积分", "级数", "方程"],
    "physics": ["物理", "力学", "电磁", "量子", "相对论", "热力学", "光学", "波动", "牛顿", "电路"],
    "economics": ["经济", "金融", "货币", "财政", "gdp", "通胀", "利率", "供给", "需求", "博弈", "贸易", "市场"],
    "machine_learning": ["机器学习", "深度学习", "神经网络", "ai", "ml", "模型", "训练", "分类", "回归", "聚类", "nlp", "cv", "transformer", "llm", "gpt", "agent"],
}

ANALYZE_PROMPT = """用户的学习目标：
{problem}

可用知识域（key -> 名称）：
- programming -> 编程
- mathematics -> 数学
- physics -> 物理
- economics -> 经济学
- machine_learning -> 机器学习

请分析用户目标，输出 JSON：
{{
  "domain_key": "最相关的域key",
  "problem_keywords": ["关键词1", "关键词2", ...],
  "relevant_node_ids": ["该域中与目标相关的节点id列表，4-10个"],
  "explanation": "一句话解释为什么选这个域"
}}
"""


def analyze_domain(problem: str) -> dict:
    """识别域 + 找相关节点"""
    # 先试 Claude
    raw = _call_claude(ANALYZE_PROMPT.format(problem=problem))
    result = _parse_json(raw)
    if result and result.get("domain_key") in DOMAINS:
        return result

    # 降级：关键词匹配
    problem_lower = problem.lower()
    scores = {}
    for dk, keywords in DOMAIN_KEYWORDS.items():
        scores[dk] = sum(1 for kw in keywords if kw in problem_lower)

    best = max(scores, key=scores.get)
    if scores[best] == 0:
        best = "machine_learning"  # 默认 ML

    domain = DOMAINS[best]
    return {
        "domain_key": best,
        "problem_keywords": [w for w in DOMAIN_KEYWORDS[best] if w in problem_lower][:5] or [domain["name"]],
        "relevant_node_ids": [n["id"] for n in domain["nodes"]],
        "explanation": f"根据关键词匹配到「{domain['name']}」领域"
    }


# ==================== 水位评估 ====================

ASSESSMENT_PROMPT = """知识域：{domain_name}
节点列表：
{node_list}

为以下学习目标生成 5 个诊断性问题，用于评估用户当前水平。
每题对应 1-2 个节点，从易到难排列。

输出 JSON：
{{
  "questions": [
    {{
      "id": "q1",
      "question": "题目内容",
      "options": ["A. 选项1", "B. 选项2", "C. 选项3", "D. 选项4"],
      "correct": "A",
      "related_node_ids": ["节点id"],
      "difficulty": 1
    }}
  ]
}}

difficulty: 1=基础 2=进阶 3=高级
问题要具体，能真正测出水平，不要太泛。
"""


def generate_assessment(domain_key: str, node_ids: list) -> dict:
    """生成水位评估题"""
    domain = DOMAINS.get(domain_key)
    if not domain:
        return _fallback_assessment(domain_key)

    nodes = [n for n in domain["nodes"] if n["id"] in node_ids]
    if not nodes:
        nodes = domain["nodes"]

    node_list = "\n".join([f"- {n['id']}: {n['name']} ({n['desc']})" for n in nodes[:15]])

    raw = _call_claude(ASSESSMENT_PROMPT.format(
        domain_name=domain["name"],
        node_list=node_list
    ))
    result = _parse_json(raw)
    if result and "questions" in result:
        return result

    return _fallback_assessment(domain_key)


def _fallback_assessment(domain_key: str) -> dict:
    """降级：预设评估题"""
    presets = {
        "programming": [
            {"id": "q1", "question": "以下哪个不是 Python 的内置数据类型？", "options": ["A. list", "B. dict", "C. array", "D. tuple"], "correct": "C", "related_node_ids": ["p01"], "difficulty": 1},
            {"id": "q2", "question": "for 循环中 break 和 continue 的区别是？", "options": ["A. break退出循环，continue跳过本次", "B. 两者相同", "C. break跳过本次，continue退出", "D. 都是退出循环"], "correct": "A", "related_node_ids": ["p02"], "difficulty": 1},
            {"id": "q3", "question": "哈希表的平均查找时间复杂度是？", "options": ["A. O(n)", "B. O(log n)", "C. O(1)", "D. O(n²)"], "correct": "C", "related_node_ids": ["p04"], "difficulty": 2},
            {"id": "q4", "question": "快速排序的最坏时间复杂度是？", "options": ["A. O(n log n)", "B. O(n²)", "C. O(n)", "D. O(log n)"], "correct": "B", "related_node_ids": ["p09"], "difficulty": 2},
            {"id": "q5", "question": "死锁产生的四个必要条件中不包括？", "options": ["A. 互斥", "B. 占有且等待", "C. 优先级反转", "D. 循环等待"], "correct": "C", "related_node_ids": ["p15"], "difficulty": 3},
        ],
        "mathematics": [
            {"id": "q1", "question": "函数 f(x)=x² 在 x=2 处的导数是？", "options": ["A. 2", "B. 4", "C. 8", "D. 1"], "correct": "B", "related_node_ids": ["m04"], "difficulty": 1},
            {"id": "q2", "question": "∫(0到1) 2x dx = ?", "options": ["A. 0", "B. 1", "C. 2", "D. 0.5"], "correct": "B", "related_node_ids": ["m05"], "difficulty": 1},
            {"id": "q3", "question": "3×3 单位矩阵的行列式值是？", "options": ["A. 0", "B. 1", "C. 3", "D. 9"], "correct": "B", "related_node_ids": ["m09"], "difficulty": 1},
            {"id": "q4", "question": "P(A|B) = P(B|A)P(A)/P(B) 叫什么定理？", "options": ["A. 全概率", "B. 大数定律", "C. 贝叶斯", "D. 中心极限"], "correct": "C", "related_node_ids": ["m11"], "difficulty": 2},
            {"id": "q5", "question": "梯度的方向是？", "options": ["A. 函数值下降最快", "B. 函数值不变", "C. 函数值上升最快", "D. 随机方向"], "correct": "C", "related_node_ids": ["m13"], "difficulty": 2},
        ],
        "physics": [
            {"id": "q1", "question": "自由落体运动中，物体的加速度约为？", "options": ["A. 9.8 m/s", "B. 9.8 m/s²", "C. 10 m/s", "D. 1 m/s²"], "correct": "B", "related_node_ids": ["ph01"], "difficulty": 1},
            {"id": "q2", "question": "牛顿第三定律说的是？", "options": ["A. F=ma", "B. 惯性", "C. 作用力与反作用力", "D. 万有引力"], "correct": "C", "related_node_ids": ["ph02"], "difficulty": 1},
            {"id": "q3", "question": "能量守恒定律适用于？", "options": ["A. 只有保守力系统", "B. 只有摩擦系统", "C. 所有封闭系统", "D. 只有弹性碰撞"], "correct": "C", "related_node_ids": ["ph03"], "difficulty": 2},
            {"id": "q4", "question": "库仑定律中力与距离的关系是？", "options": ["A. 反比", "B. 正比", "C. 平方反比", "D. 平方正比"], "correct": "C", "related_node_ids": ["ph09"], "difficulty": 2},
            {"id": "q5", "question": "海森堡不确定性原理限制的是？", "options": ["A. 测量精度", "B. 位置和动量同时确定", "C. 能量守恒", "D. 光速"], "correct": "B", "related_node_ids": ["ph16"], "difficulty": 3},
        ],
        "economics": [
            {"id": "q1", "question": "需求曲线通常是什么形状？", "options": ["A. 向右上方倾斜", "B. 向右下方倾斜", "C. 水平的", "D. 垂直的"], "correct": "B", "related_node_ids": ["e01"], "difficulty": 1},
            {"id": "q2", "question": "GDP 是指？", "options": ["A. 国内生产总值", "B. 国民生产总值", "C. 人均收入", "D. 贸易差额"], "correct": "A", "related_node_ids": ["e07"], "difficulty": 1},
            {"id": "q3", "question": "垄断市场的特征不包括？", "options": ["A. 只有一个卖家", "B. 价格歧视可能", "C. 自由进出市场", "D. 无替代品"], "correct": "C", "related_node_ids": ["e04"], "difficulty": 2},
            {"id": "q4", "question": "纳什均衡是指？", "options": ["A. 社会最优", "B. 各方无动机单方面改变策略", "C. 合作博弈结果", "D. 帕累托最优"], "correct": "B", "related_node_ids": ["e05"], "difficulty": 2},
            {"id": "q5", "question": "IS-LM 模型中，LM 曲线代表？", "options": ["A. 商品市场均衡", "B. 劳动市场均衡", "C. 货币市场均衡", "D. 外汇市场均衡"], "correct": "C", "related_node_ids": ["e12"], "difficulty": 3},
        ],
        "machine_learning": [
            {"id": "q1", "question": "监督学习和无监督学习的区别是？", "options": ["A. 数据量不同", "B. 是否有标签", "C. 模型复杂度", "D. 训练速度"], "correct": "B", "related_node_ids": ["ml04"], "difficulty": 1},
            {"id": "q2", "question": "逻辑回归的输出范围是？", "options": ["A. (-∞, +∞)", "B. [0, 1]", "C. [-1, 1]", "D. [0, +∞)"], "correct": "B", "related_node_ids": ["ml05"], "difficulty": 1},
            {"id": "q3", "question": "过拟合的表现是？", "options": ["A. 训练误差高", "B. 训练误差低但测试误差高", "C. 两者都高", "D. 两者都低"], "correct": "B", "related_node_ids": ["ml08"], "difficulty": 2},
            {"id": "q4", "question": "反向传播的核心是？", "options": ["A. 梯度下降", "B. 链式法则", "C. 随机初始化", "D. 正则化"], "correct": "B", "related_node_ids": ["ml12"], "difficulty": 2},
            {"id": "q5", "question": "Transformer 中 Self-Attention 的时间复杂度是？", "options": ["A. O(n)", "B. O(n log n)", "C. O(n²)", "D. O(n³)"], "correct": "C", "related_node_ids": ["ml16"], "difficulty": 3},
        ],
    }
    return {"questions": presets.get(domain_key, presets["machine_learning"])}


# ==================== 水位评分 ====================

def evaluate_level(domain_key: str, answers: dict, questions: list) -> dict:
    """评估水位：answers = {q_id: selected_option}"""
    total = len(questions)
    correct = 0
    mastered_nodes = set()
    weak_nodes = set()

    for q in questions:
        qid = q["id"]
        user_ans = answers.get(qid, "")
        is_correct = user_ans.startswith(q["correct"])
        if is_correct:
            correct += 1
            mastered_nodes.update(q.get("related_node_ids", []))
        else:
            weak_nodes.update(q.get("related_node_ids", []))

    score = correct / total if total > 0 else 0
    if score >= 0.8:
        level = "高级"
        level_num = 3
    elif score >= 0.5:
        level = "中级"
        level_num = 2
    else:
        level = "初级"
        level_num = 1

    return {
        "score": round(score * 100),
        "correct": correct,
        "total": total,
        "level": level,
        "level_num": level_num,
        "mastered_node_ids": list(mastered_nodes),
        "weak_node_ids": list(weak_nodes),
    }
