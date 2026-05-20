"""AI 学习导师 — FastAPI 主文件"""
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional

from api import analyze_domain, generate_assessment, evaluate_level
from knowledge import DOMAINS, topological_sort, calculate_schedule, get_all_materials

app = FastAPI(title="AI 学习导师")
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

DAILY_HOURS_MAP = {"30分钟以内": 0.5, "1-2小时": 1.5, "3小时以上": 3.0}
STYLE_MAP = {"先看文档理论": "text", "先跑代码示例": "practice", "先看视频演示": "video"}


class AnalyzeRequest(BaseModel):
    problem: str

class AssessmentRequest(BaseModel):
    domain_key: str
    node_ids: List[str]

class EvaluateRequest(BaseModel):
    domain_key: str
    answers: dict
    questions: list

class ScheduleRequest(BaseModel):
    domain_key: str
    gap_node_ids: List[str]
    mastered_node_ids: List[str]
    style: str = "text"
    daily_hours: float = 1.5


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(content=HTML_CONTENT)


@app.post("/api/analyze")
async def api_analyze(req: AnalyzeRequest):
    result = analyze_domain(req.problem)
    domain = DOMAINS.get(result["domain_key"], {})
    return JSONResponse(content={
        **result,
        "domain_name": domain.get("name", ""),
        "domain_icon": domain.get("icon", ""),
        "all_nodes": domain.get("nodes", []),
    })


@app.post("/api/assessment")
async def api_assessment(req: AssessmentRequest):
    result = generate_assessment(req.domain_key, req.node_ids)
    return JSONResponse(content=result)


@app.post("/api/evaluate")
async def api_evaluate(req: EvaluateRequest):
    result = evaluate_level(req.domain_key, req.answers, req.questions)
    return JSONResponse(content=result)


@app.post("/api/schedule")
async def api_schedule(req: ScheduleRequest):
    domain = DOMAINS.get(req.domain_key, {})
    all_nodes = domain.get("nodes", [])
    mastered = set(req.mastered_node_ids)

    # Gap = 全图 - 已掌握
    gap_nodes = [n for n in all_nodes if n["id"] not in mastered]
    sorted_gaps = topological_sort(gap_nodes)
    scheduled = calculate_schedule(sorted_gaps, req.daily_hours)

    total_hours = sum(g["estimated_hours"] for g in scheduled)
    total_days = int(total_hours / req.daily_hours) + 1 if req.daily_hours > 0 else 0

    return JSONResponse(content={
        "scheduled": scheduled,
        "mastered_ids": list(mastered),
        "all_nodes": all_nodes,
        "total_hours": total_hours,
        "total_days": total_days,
        "style": req.style,
    })


HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>AI 学习导师</title>
<script src="https://d3js.org/d3.v7.min.js"></script>
<script src="/static/gap_engine.js"></script>
<script src="/static/graph_renderer.js" defer></script>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{--bg:#0b0e17;--card:#141829;--card2:#1a1f36;--accent:#6366f1;--accent2:#818cf8;--text:#e2e8f0;--text2:#94a3b8;--green:#22c55e;--red:#ef4444;--yellow:#eab308;--orange:#f97316;--border:#252a40;--glow:rgba(99,102,241,0.15)}
body{background:var(--bg);color:var(--text);font-family:'PingFang SC','Microsoft YaHei','Segoe UI',sans-serif;min-height:100vh}
.app{display:flex;flex-direction:column;min-height:100vh}
header{padding:20px 28px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}
header h1{font-size:1.5rem;font-weight:700;background:linear-gradient(135deg,#6366f1,#a78bfa,#c084fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
.header-info{color:var(--text2);font-size:.85rem}
.main{flex:1;display:flex;flex-direction:column}

/* Steps */
.step{display:none;animation:fadeIn .4s ease}.step.active{display:block}
@keyframes fadeIn{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}

/* Buttons */
.btn{display:inline-flex;align-items:center;gap:8px;background:var(--accent);color:#fff;border:none;border-radius:10px;padding:12px 28px;font-size:.95rem;cursor:pointer;font-weight:600;transition:all .2s}
.btn:hover{background:var(--accent2);transform:translateY(-1px)}.btn:active{transform:scale(.97)}.btn:disabled{opacity:.4;cursor:not-allowed;transform:none}
.btn-outline{background:transparent;border:1.5px solid var(--accent);color:var(--accent2)}.btn-outline:hover{background:var(--glow)}
.btn-success{background:var(--green)}.btn-success:hover{background:#16a34a}
.btn-sm{padding:7px 16px;font-size:.82rem;border-radius:8px}

/* Input step */
.input-wrap{max-width:700px;margin:80px auto 0;padding:0 20px;text-align:center}
.input-wrap h2{font-size:1.5rem;margin-bottom:8px}
.input-wrap .sub{color:var(--text2);margin-bottom:24px;font-size:.92rem}
textarea{width:100%;background:var(--card);border:1.5px solid var(--border);color:var(--text);border-radius:12px;padding:16px;font-size:1rem;resize:vertical;min-height:110px;transition:border-color .2s;font-family:inherit}
textarea:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px var(--glow)}
.examples{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:16px 0}
.example-chip{background:var(--card2);border:1px solid var(--border);color:var(--text2);border-radius:20px;padding:6px 16px;font-size:.82rem;cursor:pointer;transition:all .2s}
.example-chip:hover{border-color:var(--accent);color:var(--accent2)}

/* Loading */
.loading{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:250px;gap:16px}
.spinner{width:44px;height:44px;border:3.5px solid var(--border);border-top-color:var(--accent);border-radius:50%;animation:spin .7s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.loading-text{color:var(--text2);font-size:.92rem}

/* Domain badge */
.domain-badge{display:inline-flex;align-items:center;gap:8px;background:var(--card);border:1px solid var(--border);border-radius:12px;padding:10px 20px;font-size:1rem;font-weight:600;margin:16px 0}
.domain-badge .icon{font-size:1.4rem}

/* Assessment */
.assess-wrap{max-width:720px;margin:30px auto;padding:0 20px}
.assess-wrap h2{font-size:1.3rem;margin-bottom:6px}
.assess-sub{color:var(--text2);font-size:.88rem;margin-bottom:20px}
.q-card{background:var(--card);border:1.5px solid var(--border);border-radius:14px;padding:22px;margin-bottom:16px;transition:border-color .3s}
.q-card.answered{border-color:var(--accent)}
.q-num{color:var(--accent2);font-size:.78rem;font-weight:700;margin-bottom:8px}
.q-text{font-size:1rem;margin-bottom:14px;line-height:1.6}
.q-opts{display:flex;flex-direction:column;gap:8px}
.q-opt{background:var(--card2);border:1.5px solid var(--border);color:var(--text);border-radius:10px;padding:10px 16px;cursor:pointer;font-size:.92rem;transition:all .2s;text-align:left}
.q-opt:hover{border-color:var(--accent);background:var(--glow)}
.q-opt.selected{border-color:var(--accent);background:rgba(99,102,241,.18);color:var(--accent2);font-weight:600}
.q-opt.correct{border-color:var(--green);background:rgba(34,197,94,.12);color:var(--green)}
.q-opt.wrong{border-color:var(--red);background:rgba(239,68,68,.1);color:var(--red)}
.level-result{background:var(--card);border-radius:14px;padding:24px;border:1.5px solid var(--border);margin:20px 0;text-align:center}
.level-score{font-size:2.5rem;font-weight:800;background:linear-gradient(135deg,var(--accent),var(--accent2));-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
.level-label{font-size:1.1rem;margin-top:4px;color:var(--text2)}
.level-bar{height:8px;border-radius:99px;background:var(--card2);margin:16px 0;overflow:hidden}
.level-bar-fill{height:100%;border-radius:99px;transition:width .6s ease}

/* Dashboard layout */
.dashboard{display:grid;grid-template-columns:1fr 380px;grid-template-rows:auto 1fr auto;gap:0;min-height:calc(100vh - 70px)}
.dash-graph{grid-column:1;grid-row:1/3;position:relative;border-right:1px solid var(--border)}
.dash-panel{grid-column:2;grid-row:1/3;overflow-y:auto;padding:20px}
.dash-status{grid-column:1/-1;border-top:1px solid var(--border);padding:12px 24px;display:flex;align-items:center;gap:24px;flex-wrap:wrap;font-size:.82rem;color:var(--text2)}
.dash-status .val{color:var(--accent2);font-weight:600}

/* Graph */
#graph-container{width:100%;height:100%;min-height:500px;position:relative}
#graph-svg{width:100%;height:100%}
.node circle{stroke-width:2.5;cursor:pointer;transition:filter .2s}.node circle:hover{filter:brightness(1.3) drop-shadow(0 0 6px rgba(99,102,241,.5))}
.node text{font-size:10px;fill:#fff;pointer-events:none;text-anchor:middle;font-weight:500}
.link{stroke:#2d3452;stroke-width:1.5;stroke-opacity:.6}
.link.path-highlight{stroke:var(--accent);stroke-width:2.5;stroke-opacity:1;stroke-dasharray:8 4;animation:dashFlow 1s linear infinite}
@keyframes dashFlow{to{stroke-dashoffset:-12}}
.graph-tooltip{position:absolute;background:#1e2240;border:1px solid var(--border);border-radius:10px;padding:14px 18px;pointer-events:none;font-size:.83rem;color:var(--text);max-width:240px;line-height:1.5;z-index:100;box-shadow:0 8px 24px rgba(0,0,0,.5)}
.graph-search{position:absolute;top:12px;left:12px;z-index:50;display:flex;gap:8px}
.graph-search input{background:var(--card);border:1px solid var(--border);color:var(--text);border-radius:8px;padding:8px 14px;font-size:.85rem;width:200px}
.graph-search input:focus{outline:none;border-color:var(--accent)}
.graph-legend{position:absolute;bottom:12px;left:12px;display:flex;flex-wrap:wrap;gap:10px;z-index:50}
.legend-item{display:flex;align-items:center;gap:5px;font-size:.75rem;color:var(--text2);background:rgba(11,14,23,.7);padding:4px 10px;border-radius:6px}
.legend-dot{width:10px;height:10px;border-radius:50%}

/* Path cards */
.path-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;flex-wrap:wrap;gap:8px}
.path-header h3{font-size:1.1rem;font-weight:600}
.path-card{background:var(--card);border:1.5px solid var(--border);border-radius:12px;padding:16px;margin-bottom:12px;transition:all .2s}
.path-card:hover{border-color:var(--accent)}
.path-card.mastered{border-color:var(--green);opacity:.7}
.path-card.locked{opacity:.4}
.pc-top{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px}
.pc-name{font-weight:600;font-size:.95rem}
.tag{font-size:.7rem;padding:3px 10px;border-radius:99px;font-weight:600}
.tag-concept{background:rgba(99,102,241,.18);color:#a78bfa}
.tag-arch{background:rgba(234,179,8,.18);color:#fbbf24}
.tag-practice{background:rgba(34,197,94,.18);color:#4ade80}
.tag-framework{background:rgba(239,68,68,.18);color:#f87171}
.tag-tool{background:rgba(14,165,233,.18);color:#38bdf8}
.tag-mastered{background:rgba(34,197,94,.12);color:var(--green)}
.tag-locked{background:rgba(148,163,184,.08);color:var(--text2)}
.mat-tabs{display:flex;gap:6px;margin-bottom:8px;flex-wrap:wrap}
.mat-tab{font-size:.75rem;padding:4px 10px;border-radius:6px;cursor:pointer;background:var(--card2);border:1px solid transparent;color:var(--text2);transition:all .2s}
.mat-tab.active{background:var(--glow);border-color:var(--accent);color:var(--accent2)}
.mat-content{color:var(--text2);font-size:.84rem;line-height:1.5;background:var(--card2);border-radius:8px;padding:10px 14px}
.pc-footer{display:flex;align-items:center;justify-content:space-between;margin-top:12px;flex-wrap:wrap;gap:8px}
.pc-time{font-size:.8rem;color:var(--text2)}.pc-time span{color:var(--accent2);font-weight:600}

/* Progress mini */
.progress-mini{background:var(--card);border-radius:12px;padding:16px;margin-bottom:16px;border:1px solid var(--border)}
.pm-row{display:flex;align-items:center;justify-content:space-between;margin-bottom:6px}
.pm-label{font-size:.85rem;font-weight:600}
.pm-val{font-size:.85rem;color:var(--accent2);font-weight:600}
.pm-bar{height:6px;border-radius:99px;background:var(--card2);overflow:hidden}
.pm-fill{height:100%;border-radius:99px;background:linear-gradient(90deg,var(--accent),var(--green));transition:width .5s ease}

/* responsive */
@media(max-width:900px){
  .dashboard{grid-template-columns:1fr;grid-template-rows:auto auto auto}
  .dash-graph{grid-column:1;grid-row:1;border-right:none;border-bottom:1px solid var(--border);height:400px}
  .dash-panel{grid-column:1;grid-row:2}
  .dash-status{grid-column:1;grid-row:3}
}
</style>
</head>
<body>
<div class="app">
  <header>
    <h1>🎓 AI 学习导师</h1>
    <div class="header-info" id="header-info">输入你的学习目标，发现知识缺口</div>
  </header>
  <div class="main">

    <!-- S1: Input -->
    <div id="step-input" class="step active">
      <div class="input-wrap">
        <h2>你想学什么？</h2>
        <p class="sub">描述你的学习目标或遇到的问题，AI 会帮你找出知识缺口</p>
        <textarea id="input-problem" placeholder="例如：我想学机器学习但数学基础不好..."></textarea>
        <div class="examples">
          <span class="example-chip" onclick="fillExample(this)">我想开发一个 AI Agent</span>
          <span class="example-chip" onclick="fillExample(this)">量子力学入门</span>
          <span class="example-chip" onclick="fillExample(this)">理解宏观经济政策</span>
          <span class="example-chip" onclick="fillExample(this)">从零学 Web 全栈开发</span>
          <span class="example-chip" onclick="fillExample(this)">机器学习数学基础</span>
        </div>
        <button class="btn" onclick="doAnalyze()">开始分析 →</button>
      </div>
    </div>

    <!-- S2: Loading -->
    <div id="step-loading" class="step">
      <div class="loading"><div class="spinner"></div><div class="loading-text" id="loading-text">正在分析知识域...</div></div>
    </div>

    <!-- S3: Assessment -->
    <div id="step-assess" class="step">
      <div class="assess-wrap">
        <div id="domain-badge-wrap"></div>
        <h2>📋 水位评估</h2>
        <p class="assess-sub">回答几个诊断性问题，帮我定位你的当前水平</p>
        <div id="quiz-list"></div>
        <div id="level-result-wrap" style="display:none"></div>
        <div style="text-align:center;margin-top:16px">
          <button class="btn" onclick="submitAssess()" id="btn-assess" disabled>提交评估</button>
          <button class="btn btn-outline" onclick="genPath()" id="btn-gen-path" style="display:none;margin-left:12px">生成学习路径 →</button>
        </div>
      </div>
    </div>

    <!-- S4: Dashboard -->
    <div id="step-dash" class="step">
      <div class="dashboard">
        <div class="dash-graph">
          <div id="graph-container">
            <div class="graph-search"><input id="graph-search-input" placeholder="搜索节点..." oninput="searchNodes(this.value)"></div>
            <svg id="graph-svg"></svg>
            <div class="graph-tooltip" id="graph-tip" style="display:none"></div>
            <div class="graph-legend" id="graph-legend"></div>
          </div>
        </div>
        <div class="dash-panel" id="dash-panel"></div>
        <div class="dash-status" id="dash-status"></div>
      </div>
    </div>

  </div>
</div>

<script>
// ============ State ============
const S = {
  problem: '',
  analysis: null,   // {domain_key, domain_name, domain_icon, all_nodes, relevant_node_ids, problem_keywords}
  questions: [],
  answers: {},       // qid -> selected option letter
  evalResult: null,  // {score, correct, total, level, mastered_node_ids, weak_node_ids}
  schedule: null,    // {scheduled, mastered_ids, all_nodes, total_hours, total_days, style}
  progress: {},      // node_id -> 'done'
};

const CAT_COLORS = {'核心概念':'#6366f1','架构模式':'#eab308','实践技能':'#22c55e','框架':'#ef4444','工具':'#0ea5e9'};
const TAG_CLS = {'核心概念':'tag-concept','架构模式':'tag-arch','实践技能':'tag-practice','框架':'tag-framework','工具':'tag-tool'};
const MAT_LABELS = {text:'📄 文字',practice:'💻 实操',video:'🎬 视频'};

// ============ Navigation ============
function showStep(id){document.querySelectorAll('.step').forEach(s=>s.classList.remove('active'));document.getElementById(id).classList.add('active')}
function fillExample(el){document.getElementById('input-problem').value=el.textContent}

// ============ S1 → Analyze ============
async function doAnalyze(){
  S.problem=document.getElementById('input-problem').value.trim();
  if(!S.problem)return;
  showStep('step-loading');
  document.getElementById('loading-text').textContent='正在识别知识域...';
  try{
    const r=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({problem:S.problem})});
    S.analysis=await r.json();
    document.getElementById('loading-text').textContent='生成诊断问题...';
    const r2=await fetch('/api/assessment',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({domain_key:S.analysis.domain_key,node_ids:S.analysis.relevant_node_ids||[]})});
    const d=await r2.json();
    S.questions=d.questions||[];
    S.answers={};
    S.evalResult=null;
    renderAssess();
    showStep('step-assess');
  }catch(e){alert('分析失败：'+e.message);showStep('step-input')}
}

// ============ S3: Assessment ============
function renderAssess(){
  document.getElementById('domain-badge-wrap').innerHTML=
    `<div class="domain-badge"><span class="icon">${S.analysis.domain_icon}</span>${S.analysis.domain_name}<span style="color:var(--text2);font-weight:400;font-size:.85rem;margin-left:8px">${S.analysis.all_nodes.length} 个知识节点</span></div>`;
  const wrap=document.getElementById('quiz-list');
  wrap.innerHTML='';
  S.questions.forEach((q,i)=>{
    const diff=['','🟢 基础','🟡 进阶','🔴 高级'][q.difficulty]||'';
    wrap.innerHTML+=`<div class="q-card" id="qc-${q.id}"><div class="q-num">Q${i+1} ${diff}</div><div class="q-text">${q.question}</div><div class="q-opts" id="qo-${q.id}">${q.options.map(o=>`<button class="q-opt" onclick="pickOpt('${q.id}','${o[0]}',this)">${o}</button>`).join('')}</div></div>`;
  });
  document.getElementById('level-result-wrap').style.display='none';
  document.getElementById('btn-gen-path').style.display='none';
  document.getElementById('btn-assess').style.display='';
  document.getElementById('btn-assess').disabled=true;
}

function pickOpt(qid,letter,btn){
  S.answers[qid]=letter;
  document.querySelectorAll(`#qo-${qid} .q-opt`).forEach(b=>b.classList.remove('selected'));
  btn.classList.add('selected');
  document.getElementById('qc-'+qid).classList.add('answered');
  document.getElementById('btn-assess').disabled=Object.keys(S.answers).length<S.questions.length;
}

async function submitAssess(){
  showStep('step-loading');
  document.getElementById('loading-text').textContent='评估中...';
  try{
    const r=await fetch('/api/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({domain_key:S.analysis.domain_key,answers:S.answers,questions:S.questions})});
    S.evalResult=await r.json();
    showAssessResult();
    showStep('step-assess');
  }catch(e){alert('评估失败');showStep('step-assess')}
}

function showAssessResult(){
  // Mark correct/wrong
  S.questions.forEach(q=>{
    const opts=document.querySelectorAll(`#qo-${q.id} .q-opt`);
    opts.forEach(b=>{
      const letter=b.textContent.trim()[0];
      if(letter===q.correct)b.classList.add('correct');
      else if(letter===S.answers[q.id])b.classList.add('wrong');
      b.onclick=null;b.style.cursor='default';
    });
  });
  const ev=S.evalResult;
  const barColor=ev.score>=80?'var(--green)':ev.score>=50?'var(--yellow)':'var(--red)';
  document.getElementById('level-result-wrap').style.display='block';
  document.getElementById('level-result-wrap').innerHTML=`<div class="level-result"><div class="level-score">${ev.score}分</div><div class="level-label">当前水位：${ev.level}（${ev.correct}/${ev.total} 题正确）</div><div class="level-bar"><div class="level-bar-fill" style="width:${ev.score}%;background:${barColor}"></div></div></div>`;
  document.getElementById('btn-assess').style.display='none';
  document.getElementById('btn-gen-path').style.display='';
}

// ============ S4: Generate Path ============
async function genPath(){
  showStep('step-loading');
  document.getElementById('loading-text').textContent='生成最优学习路径...';
  const mastered=S.evalResult?S.evalResult.mastered_node_ids:[];
  try{
    const r=await fetch('/api/schedule',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({domain_key:S.analysis.domain_key,gap_node_ids:[],mastered_node_ids:mastered,style:'text',daily_hours:1.5})});
    S.schedule=await r.json();
    loadProgress();
    renderDashboard();
    showStep('step-dash');
  }catch(e){alert('生成失败');showStep('step-assess')}
}

// ============ Dashboard ============
function renderDashboard(){
  document.getElementById('header-info').textContent=`${S.analysis.domain_icon} ${S.analysis.domain_name} · ${S.evalResult?.level||''}`;
  renderGraph();
  renderPanel();
  renderStatus();
}

// Gap 推理 → /static/gap_engine.js
// D3 渲染 → /static/graph_renderer.js

// ---- Panel ----
function renderPanel(){
  const panel=document.getElementById('dash-panel');
  const scheduled=S.schedule.scheduled||[];
  const mastered=new Set(S.schedule.mastered_ids||[]);
  const total=S.schedule.all_nodes.length;
  const done=Object.keys(S.progress).filter(k=>S.progress[k]==='done').length+mastered.size;
  const pct=total>0?Math.round(done/total*100):0;

  let html=`<div class="progress-mini"><div class="pm-row"><span class="pm-label">学习进度</span><span class="pm-val">${done}/${total} · ${pct}%</span></div><div class="pm-bar"><div class="pm-fill" style="width:${pct}%"></div></div></div>`;
  html+=`<div class="path-header"><h3>📍 学习路径（${scheduled.length} 节点）</h3><button class="btn btn-sm btn-outline" onclick="showStep('step-input')">重新分析</button></div>`;

  scheduled.forEach((gap,i)=>{
    const st=getStatus(gap);
    const isDone=st==='mastered';const isLocked=st==='locked';
    const catCls=TAG_CLS[gap.category]||'tag-concept';
    const mats=gap.materials||{};
    const matKeys=Object.keys(mats);
    html+=`<div class="path-card${isDone?' mastered':''}${isLocked?' locked':''}">
      <div class="pc-top"><span class="pc-name">${i+1}. ${gap.name}</span><span class="tag ${catCls}">${gap.category}</span>${isDone?'<span class="tag tag-mastered">✅</span>':''}${isLocked?'<span class="tag tag-locked">🔒</span>':''}</div>
      <div class="mat-tabs" id="mt-${gap.id}">${matKeys.map((k,ti)=>`<button class="mat-tab${ti===0?' active':''}" onclick="swTab('${gap.id}','${k}',this)">${MAT_LABELS[k]||k}</button>`).join('')}</div>
      <div class="mat-content" id="mc-${gap.id}">${mats[matKeys[0]]||'暂无'}</div>
      <div class="pc-footer"><div class="pc-time">约 <span>${gap.estimated_hours}h</span> · 第 <span>${gap.start_day}-${gap.end_day}</span> 天</div>${!isLocked?`<button class="btn btn-sm ${isDone?'btn-outline':'btn-success'}" onclick="toggleDone('${gap.id}')">${isDone?'↩ 撤销':'✓ 完成'}</button>`:'<span style="color:var(--text2);font-size:.78rem">完成前置后解锁</span>'}</div>
    </div>`;
  });
  panel.innerHTML=html;
}

function swTab(gid,key,btn){
  const gap=(S.schedule.scheduled||[]).find(g=>g.id===gid);if(!gap)return;
  document.querySelectorAll(`#mt-${gid} .mat-tab`).forEach(b=>b.classList.remove('active'));btn.classList.add('active');
  document.getElementById('mc-'+gid).textContent=gap.materials[key]||'';
}

// ---- Status bar ----
function renderStatus(){
  const sc=S.schedule;if(!sc)return;
  const mastered=new Set(sc.mastered_ids||[]);
  const done=Object.keys(S.progress).filter(k=>S.progress[k]==='done').length;
  const bar=document.getElementById('dash-status');
  bar.innerHTML=`<span>📚 知识域：<span class="val">${S.analysis.domain_icon} ${S.analysis.domain_name}</span></span>
    <span>节点：<span class="val">${sc.all_nodes.length}</span></span>
    <span>已掌握：<span class="val">${done+mastered.size}</span></span>
    <span>待学习：<span class="val">${sc.scheduled.length-done}</span></span>
    <span>预计总学时：<span class="val">${sc.total_hours}h (${sc.total_days}天)</span></span>
    <span>水位：<span class="val">${S.evalResult?.level||'-'} ${S.evalResult?.score||0}分</span></span>`;
}
</script>
</body>
</html>
"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9721)
