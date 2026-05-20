"""知识图谱数据 + 拓扑排序 + 时间规划 + 材料推荐"""
from typing import List, Dict
from collections import defaultdict, deque

# ==================== 5 大知识域预设图谱 ====================

DOMAINS = {
    "programming": {
        "name": "编程",
        "icon": "💻",
        "nodes": [
            {"id": "p01", "name": "变量与数据类型", "category": "核心概念", "priority": 1, "estimated_hours": 2, "prerequisite_ids": [], "desc": "整数/浮点/字符串/布尔，强弱类型区别"},
            {"id": "p02", "name": "控制流", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": ["p01"], "desc": "if/else/for/while/switch，循环与条件分支"},
            {"id": "p03", "name": "函数与作用域", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": ["p02"], "desc": "参数传递、返回值、闭包、作用域链"},
            {"id": "p04", "name": "数据结构基础", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["p03"], "desc": "数组/链表/栈/队列/哈希表"},
            {"id": "p05", "name": "面向对象编程", "category": "架构模式", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["p03"], "desc": "类/继承/多态/封装/接口"},
            {"id": "p06", "name": "异常处理", "category": "实践技能", "priority": 3, "estimated_hours": 2, "prerequisite_ids": ["p03"], "desc": "try/catch/finally，自定义异常"},
            {"id": "p07", "name": "文件与IO操作", "category": "实践技能", "priority": 3, "estimated_hours": 2, "prerequisite_ids": ["p03"], "desc": "读写文件、流、序列化"},
            {"id": "p08", "name": "递归与分治", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["p03", "p04"], "desc": "递归思想、分治策略、记忆化"},
            {"id": "p09", "name": "排序与搜索算法", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["p04", "p08"], "desc": "冒泡/快排/归并/二分搜索/时间复杂度"},
            {"id": "p10", "name": "树与图", "category": "核心概念", "priority": 3, "estimated_hours": 6, "prerequisite_ids": ["p04", "p08"], "desc": "二叉树/BST/图遍历BFS/DFS"},
            {"id": "p11", "name": "正则表达式", "category": "工具", "priority": 4, "estimated_hours": 2, "prerequisite_ids": ["p02"], "desc": "模式匹配、捕获组、常用正则"},
            {"id": "p12", "name": "版本控制 Git", "category": "工具", "priority": 3, "estimated_hours": 3, "prerequisite_ids": [], "desc": "commit/branch/merge/rebase/PR"},
            {"id": "p13", "name": "设计模式", "category": "架构模式", "priority": 4, "estimated_hours": 6, "prerequisite_ids": ["p05"], "desc": "单例/工厂/观察者/策略/装饰器"},
            {"id": "p14", "name": "单元测试", "category": "实践技能", "priority": 3, "estimated_hours": 3, "prerequisite_ids": ["p05", "p06"], "desc": "TDD思想、Mock、覆盖率"},
            {"id": "p15", "name": "并发与多线程", "category": "核心概念", "priority": 4, "estimated_hours": 5, "prerequisite_ids": ["p05"], "desc": "线程/锁/死锁/线程池/异步"},
            {"id": "p16", "name": "网络编程基础", "category": "核心概念", "priority": 4, "estimated_hours": 4, "prerequisite_ids": ["p07"], "desc": "TCP/UDP/HTTP/Socket/REST"},
            {"id": "p17", "name": "数据库SQL", "category": "工具", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["p04"], "desc": "CRUD/JOIN/索引/事务/范式"},
            {"id": "p18", "name": "Web开发基础", "category": "框架", "priority": 4, "estimated_hours": 6, "prerequisite_ids": ["p16", "p17"], "desc": "HTML/CSS/JS/前后端分离/API设计"},
        ]
    },
    "mathematics": {
        "name": "数学",
        "icon": "📐",
        "nodes": [
            {"id": "m01", "name": "集合与逻辑", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "集合运算、命题逻辑、量词"},
            {"id": "m02", "name": "函数与映射", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": ["m01"], "desc": "定义域/值域/单射/满射/双射"},
            {"id": "m03", "name": "极限与连续", "category": "核心概念", "priority": 1, "estimated_hours": 5, "prerequisite_ids": ["m02"], "desc": "ε-δ定义、极限运算、连续性"},
            {"id": "m04", "name": "导数与微分", "category": "核心概念", "priority": 1, "estimated_hours": 5, "prerequisite_ids": ["m03"], "desc": "导数定义、求导法则、链式法则、微分"},
            {"id": "m05", "name": "积分", "category": "核心概念", "priority": 2, "estimated_hours": 6, "prerequisite_ids": ["m04"], "desc": "不定积分/定积分/牛莱公式/换元/分部"},
            {"id": "m06", "name": "级数", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["m05"], "desc": "收敛判别/幂级数/泰勒展开/傅里叶级数"},
            {"id": "m07", "name": "向量与空间几何", "category": "核心概念", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["m01"], "desc": "向量运算/点积/叉积/平面方程"},
            {"id": "m08", "name": "矩阵与线性方程组", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["m07"], "desc": "矩阵运算/高斯消元/秩/逆矩阵"},
            {"id": "m09", "name": "行列式", "category": "核心概念", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["m08"], "desc": "行列式性质/展开/克莱姆法则"},
            {"id": "m10", "name": "特征值与对角化", "category": "核心概念", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["m08", "m09"], "desc": "特征方程/特征向量/对角化/SVD入门"},
            {"id": "m11", "name": "概率基础", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["m01", "m05"], "desc": "样本空间/条件概率/贝叶斯/独立性"},
            {"id": "m12", "name": "随机变量与分布", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["m11"], "desc": "离散/连续分布/期望/方差/正态/泊松"},
            {"id": "m13", "name": "多元微积分", "category": "核心概念", "priority": 3, "estimated_hours": 6, "prerequisite_ids": ["m04", "m07"], "desc": "偏导数/梯度/多重积分/雅可比"},
            {"id": "m14", "name": "优化理论基础", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["m13", "m10"], "desc": "拉格朗日乘子/KKT条件/凸优化入门"},
            {"id": "m15", "name": "离散数学", "category": "核心概念", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["m01"], "desc": "图论/组合/递推关系/布尔代数"},
            {"id": "m16", "name": "数值分析", "category": "实践技能", "priority": 4, "estimated_hours": 4, "prerequisite_ids": ["m08", "m04"], "desc": "插值/拟合/数值积分/迭代法"},
        ]
    },
    "physics": {
        "name": "物理",
        "icon": "⚛️",
        "nodes": [
            {"id": "ph01", "name": "运动学", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "位移/速度/加速度/匀变速运动"},
            {"id": "ph02", "name": "牛顿力学", "category": "核心概念", "priority": 1, "estimated_hours": 5, "prerequisite_ids": ["ph01"], "desc": "三大定律/受力分析/摩擦力/万有引力"},
            {"id": "ph03", "name": "功与能量", "category": "核心概念", "priority": 1, "estimated_hours": 4, "prerequisite_ids": ["ph02"], "desc": "动能/势能/功能定理/能量守恒"},
            {"id": "ph04", "name": "动量与碰撞", "category": "核心概念", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["ph02"], "desc": "动量守恒/冲量/弹性碰撞/完全非弹性"},
            {"id": "ph05", "name": "刚体力学", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["ph02", "ph03"], "desc": "转动惯量/力矩/角动量守恒"},
            {"id": "ph06", "name": "振动与波", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["ph03"], "desc": "简谐运动/波动方程/干涉/衍射/驻波"},
            {"id": "ph07", "name": "热力学", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["ph03"], "desc": "温度/热量/三大定律/熵/理想气体"},
            {"id": "ph08", "name": "统计力学入门", "category": "架构模式", "priority": 4, "estimated_hours": 5, "prerequisite_ids": ["ph07"], "desc": "微观态/配分函数/玻尔兹曼分布"},
            {"id": "ph09", "name": "静电学", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["ph02"], "desc": "库仑定律/电场/高斯定理/电势"},
            {"id": "ph10", "name": "电路与电流", "category": "实践技能", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["ph09"], "desc": "欧姆定律/基尔霍夫/RC/RLC电路"},
            {"id": "ph11", "name": "磁学", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["ph09"], "desc": "毕奥-萨伐尔/安培力/洛伦兹力/磁通量"},
            {"id": "ph12", "name": "电磁感应", "category": "核心概念", "priority": 3, "estimated_hours": 3, "prerequisite_ids": ["ph11"], "desc": "法拉第定律/楞次定律/自感/互感"},
            {"id": "ph13", "name": "麦克斯韦方程组", "category": "架构模式", "priority": 4, "estimated_hours": 5, "prerequisite_ids": ["ph09", "ph11", "ph12"], "desc": "四大方程/电磁波/光速推导"},
            {"id": "ph14", "name": "光学", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["ph06", "ph13"], "desc": "几何光学/波动光学/偏振/激光"},
            {"id": "ph15", "name": "狭义相对论", "category": "核心概念", "priority": 4, "estimated_hours": 5, "prerequisite_ids": ["ph01", "ph13"], "desc": "洛伦兹变换/时间膨胀/质能等价"},
            {"id": "ph16", "name": "量子力学入门", "category": "核心概念", "priority": 4, "estimated_hours": 6, "prerequisite_ids": ["ph06", "ph14"], "desc": "波粒二象性/薛定谔方程/不确定性原理/量子态"},
        ]
    },
    "economics": {
        "name": "经济学",
        "icon": "📊",
        "nodes": [
            {"id": "e01", "name": "供给与需求", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "供需曲线/均衡价格/弹性"},
            {"id": "e02", "name": "消费者理论", "category": "核心概念", "priority": 1, "estimated_hours": 4, "prerequisite_ids": ["e01"], "desc": "效用函数/无差异曲线/预算约束/最优选择"},
            {"id": "e03", "name": "生产者理论", "category": "核心概念", "priority": 1, "estimated_hours": 4, "prerequisite_ids": ["e01"], "desc": "生产函数/成本曲线/规模报酬/利润最大化"},
            {"id": "e04", "name": "市场结构", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["e02", "e03"], "desc": "完全竞争/垄断/寡头/垄断竞争"},
            {"id": "e05", "name": "博弈论基础", "category": "架构模式", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["e04"], "desc": "纳什均衡/囚徒困境/混合策略/序贯博弈"},
            {"id": "e06", "name": "市场失灵", "category": "核心概念", "priority": 3, "estimated_hours": 3, "prerequisite_ids": ["e04"], "desc": "外部性/公共品/信息不对称/道德风险"},
            {"id": "e07", "name": "GDP与国民收入", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "GDP核算/名义vs实际/GNP/经济增长"},
            {"id": "e08", "name": "通胀与失业", "category": "核心概念", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["e07"], "desc": "CPI/通胀成因/菲利普斯曲线/自然失业率"},
            {"id": "e09", "name": "货币与银行", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["e07"], "desc": "货币创造/准备金/货币乘数/中央银行"},
            {"id": "e10", "name": "货币政策", "category": "架构模式", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["e09"], "desc": "利率调控/公开市场操作/量化宽松/泰勒规则"},
            {"id": "e11", "name": "财政政策", "category": "架构模式", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["e07"], "desc": "政府支出/税收/财政乘数/挤出效应"},
            {"id": "e12", "name": "IS-LM模型", "category": "架构模式", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["e10", "e11"], "desc": "IS曲线/LM曲线/均衡/政策效果"},
            {"id": "e13", "name": "国际贸易", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["e04"], "desc": "比较优势/关税/贸易壁垒/WTO"},
            {"id": "e14", "name": "汇率与国际金融", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["e09", "e13"], "desc": "汇率决定/外汇市场/国际收支/资本流动"},
            {"id": "e15", "name": "经济增长理论", "category": "架构模式", "priority": 4, "estimated_hours": 4, "prerequisite_ids": ["e07", "e03"], "desc": "索洛模型/内生增长/技术进步/人力资本"},
            {"id": "e16", "name": "行为经济学", "category": "核心概念", "priority": 4, "estimated_hours": 3, "prerequisite_ids": ["e02"], "desc": "前景理论/框架效应/锚定/有限理性"},
        ]
    },
    "machine_learning": {
        "name": "机器学习",
        "icon": "🤖",
        "nodes": [
            {"id": "ml01", "name": "Python 数据科学栈", "category": "工具", "priority": 1, "estimated_hours": 4, "prerequisite_ids": [], "desc": "NumPy/Pandas/Matplotlib/Jupyter"},
            {"id": "ml02", "name": "线性代数复习", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "矩阵运算/特征值/SVD（ML视角）"},
            {"id": "ml03", "name": "概率统计复习", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": [], "desc": "贝叶斯/分布/MLE/MAP"},
            {"id": "ml04", "name": "线性回归", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": ["ml01", "ml02"], "desc": "最小二乘/正则化/Ridge/Lasso"},
            {"id": "ml05", "name": "逻辑回归", "category": "核心概念", "priority": 1, "estimated_hours": 3, "prerequisite_ids": ["ml04", "ml03"], "desc": "Sigmoid/交叉熵/梯度下降/分类边界"},
            {"id": "ml06", "name": "决策树与随机森林", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["ml04"], "desc": "信息增益/基尼系数/剪枝/Bagging/特征重要性"},
            {"id": "ml07", "name": "SVM", "category": "核心概念", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["ml04", "ml02"], "desc": "最大间隔/核函数/对偶问题/软间隔"},
            {"id": "ml08", "name": "模型评估与选择", "category": "实践技能", "priority": 2, "estimated_hours": 3, "prerequisite_ids": ["ml05"], "desc": "交叉验证/混淆矩阵/ROC-AUC/偏差-方差"},
            {"id": "ml09", "name": "特征工程", "category": "实践技能", "priority": 2, "estimated_hours": 4, "prerequisite_ids": ["ml04", "ml01"], "desc": "缺失值/编码/标准化/特征选择/PCA"},
            {"id": "ml10", "name": "聚类算法", "category": "核心概念", "priority": 3, "estimated_hours": 3, "prerequisite_ids": ["ml02"], "desc": "K-Means/DBSCAN/层次聚类/轮廓系数"},
            {"id": "ml11", "name": "梯度提升", "category": "核心概念", "priority": 3, "estimated_hours": 4, "prerequisite_ids": ["ml06"], "desc": "GBDT/XGBoost/LightGBM/超参调优"},
            {"id": "ml12", "name": "神经网络基础", "category": "核心概念", "priority": 2, "estimated_hours": 5, "prerequisite_ids": ["ml05", "ml02"], "desc": "感知机/反向传播/激活函数/全连接层"},
            {"id": "ml13", "name": "深度学习框架", "category": "框架", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["ml12", "ml01"], "desc": "PyTorch/TensorFlow/计算图/自动微分"},
            {"id": "ml14", "name": "CNN", "category": "核心概念", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["ml12"], "desc": "卷积/池化/ResNet/图像分类/迁移学习"},
            {"id": "ml15", "name": "RNN与序列模型", "category": "核心概念", "priority": 3, "estimated_hours": 5, "prerequisite_ids": ["ml12"], "desc": "LSTM/GRU/Seq2Seq/注意力机制"},
            {"id": "ml16", "name": "Transformer", "category": "架构模式", "priority": 3, "estimated_hours": 6, "prerequisite_ids": ["ml15"], "desc": "自注意力/多头注意力/位置编码/BERT/GPT"},
            {"id": "ml17", "name": "LLM与Prompt工程", "category": "实践技能", "priority": 4, "estimated_hours": 4, "prerequisite_ids": ["ml16"], "desc": "Few-shot/CoT/微调/RLHF/RAG"},
            {"id": "ml18", "name": "MLOps实践", "category": "实践技能", "priority": 5, "estimated_hours": 4, "prerequisite_ids": ["ml08", "ml13"], "desc": "模型部署/监控/A/B测试/持续训练"},
        ]
    }
}

# 通用材料模板
DEFAULT_MATERIAL = {
    "text": "搜索：{name} 教程 入门指南",
    "practice": "动手实现 {name} 相关小项目",
    "video": "B站/YouTube 搜索：{name} 入门教程"
}

# 精细材料数据库（按域填充关键节点）
MATERIALS_DB = {
    # 编程
    "p01": {"text": "Python 官方教程 Ch2-3 / MDN JS 基础", "practice": "写一个温度转换器（℃↔℉），练习类型转换", "video": "B站：Python 零基础入门 变量与类型"},
    "p04": {"text": "《算法图解》前 5 章 / visualgo.net 可视化", "practice": "用 Python 实现链表、栈、队列，写单元测试验证", "video": "B站：数据结构可视化讲解"},
    "p09": {"text": "《算法导论》排序章节 / LeetCode 排序专题", "practice": "手写快排+归并排序，对比 10万条数据的耗时", "video": "B站：十大排序算法动画演示"},
    "p17": {"text": "《SQL 必知必会》/ sqlzoo.net 在线练习", "practice": "用 SQLite 建一个图书管理系统，练习 JOIN 和索引", "video": "B站：SQL 从入门到进阶"},
    # 数学
    "m04": {"text": "《托马斯微积分》导数章节 / 3Blue1Brown 微积分本质", "practice": "手算 20 道导数题 + 用 SymPy 验证", "video": "B站：3B1B 微积分的本质（中文字幕）"},
    "m08": {"text": "MIT 18.06 线性代数讲义 / Gilbert Strang 教材", "practice": "用 NumPy 实现高斯消元、求逆矩阵", "video": "B站：MIT 线性代数公开课（Strang）"},
    "m11": {"text": "《概率导论》Ch1-3 / 可汗学院概率统计", "practice": "用 Python 模拟蒙特卡洛实验验证概率公式", "video": "B站：概率论与数理统计 浙大版"},
    # 物理
    "ph02": {"text": "费曼物理学讲义 Vol.1 力学部分", "practice": "用 Python 模拟抛体运动、弹簧振子", "video": "B站：费曼物理学讲义配套视频"},
    "ph16": {"text": "格里菲斯《量子力学导论》Ch1-2", "practice": "用 Python 数值求解一维势阱薛定谔方程", "video": "B站：量子力学入门 波函数与概率"},
    # 经济学
    "e01": {"text": "曼昆《经济学原理》Ch4 供给与需求", "practice": "用 Python 画供需曲线，模拟价格上限/下限效果", "video": "B站：经济学原理动画讲解"},
    "e12": {"text": "布兰查德《宏观经济学》IS-LM 章节", "practice": "用 Python 实现 IS-LM 交互模型，拖动参数看均衡变化", "video": "B站：IS-LM 模型图解"},
    # 机器学习
    "ml04": {"text": "吴恩达 ML 课程笔记 线性回归 / scikit-learn 文档", "practice": "用 NumPy 从零实现线性回归，对比 sklearn 结果", "video": "B站：吴恩达机器学习2022（中字）"},
    "ml05": {"text": "统计学习方法 Ch6 / scikit-learn LogisticRegression 文档", "practice": "Kaggle Titanic 数据集，用逻辑回归做生存预测", "video": "B站：逻辑回归推导+代码实战"},
    "ml12": {"text": "《深度学习花书》Ch6 / 3B1B 神经网络系列", "practice": "用纯 NumPy 实现 2 层全连接网络识别 MNIST", "video": "B站：3B1B 神经网络的本质"},
    "ml16": {"text": "Attention Is All You Need 论文 + Jay Alammar 图解", "practice": "用 PyTorch 实现一个迷你 Transformer 做文本分类", "video": "B站：Transformer 原理动画详解"},
}


def get_domain_graph(domain_key: str) -> dict:
    """获取指定域的完整图谱"""
    return DOMAINS.get(domain_key, {})


def get_all_domains_summary() -> list:
    """获取所有域概要"""
    return [{"key": k, "name": v["name"], "icon": v["icon"], "node_count": len(v["nodes"])} for k, v in DOMAINS.items()]


def get_all_materials(gap_id: str, gap_name: str) -> dict:
    """获取节点的全类型学习材料"""
    if gap_id in MATERIALS_DB:
        return MATERIALS_DB[gap_id]
    return {
        "text": DEFAULT_MATERIAL["text"].format(name=gap_name),
        "practice": DEFAULT_MATERIAL["practice"].format(name=gap_name),
        "video": DEFAULT_MATERIAL["video"].format(name=gap_name),
    }


def topological_sort(gaps: list) -> list:
    """对 gap 列表做拓扑排序"""
    id_to_gap = {g["id"]: g for g in gaps}
    in_degree = defaultdict(int)
    graph = defaultdict(list)

    for gap in gaps:
        for pre_id in gap.get("prerequisite_ids", []):
            if pre_id in id_to_gap:
                graph[pre_id].append(gap["id"])
                in_degree[gap["id"]] += 1

    queue = deque()
    for gap in gaps:
        if in_degree[gap["id"]] == 0:
            queue.append(gap["id"])

    sorted_ids = []
    while queue:
        nid = queue.popleft()
        sorted_ids.append(nid)
        for nb in graph[nid]:
            in_degree[nb] -= 1
            if in_degree[nb] == 0:
                queue.append(nb)

    result = [id_to_gap[sid] for sid in sorted_ids if sid in id_to_gap]
    added = set(sorted_ids)
    for gap in gaps:
        if gap["id"] not in added:
            result.append(gap)
    return result


def calculate_schedule(sorted_gaps: list, daily_hours: float) -> list:
    """计算时间规划"""
    if daily_hours <= 0:
        daily_hours = 1.0
    scheduled = []
    cumulative = 0.0
    for gap in sorted_gaps:
        hours = gap.get("estimated_hours", 2)
        start_day = int(cumulative / daily_hours) + 1
        cumulative += hours
        end_day = int((cumulative - 0.01) / daily_hours) + 1
        scheduled.append({
            **gap,
            "start_day": start_day,
            "end_day": end_day,
            "materials": get_all_materials(gap["id"], gap["name"])
        })
    return scheduled
