from pathlib import Path
import os
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, JSON, event
from sqlalchemy.orm import declarative_base, Session
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
db = Path(os.environ.get("WORKSPACE_DB", ROOT / "data/workspace.db"))
db.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine("sqlite:///" + str(db))
@event.listens_for(engine, "connect")
def foreign_keys(conn, _):
    conn.execute("PRAGMA foreign_keys=ON")
Base = declarative_base()
class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    goal = Column(String, nullable=False)
class Stage(Base):
    __tablename__ = "stages"
    id = Column(Integer, primary_key=True)
    project = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String, nullable=False)
    goal = Column(String, nullable=False)
    status = Column(String, nullable=False)
class Entry(Base):
    __tablename__ = "entries"
    id = Column(Integer, primary_key=True)
    stage = Column(Integer, ForeignKey("stages.id"), nullable=False, index=True)
    kind = Column(String, nullable=False)
    title = Column(String, nullable=False)
    fields = Column(JSON, nullable=False)
Base.metadata.create_all(engine)
STAGES = [
 ("需求分析","明确用户、使用场景与验收条件","ChatGPT","需求拆解"),
 ("产品与架构设计","确定页面流程、数据关系和接口边界","Mermaid","数据建模"),
 ("环境搭建","记录启动命令与依赖版本","Vite","环境配置"),
 ("功能开发","拆分任务，记录 AI 建议与人工取舍","Codex","Vue 3"),
 ("测试调试","复现问题并记录修复与回归结果","DevTools","回归测试"),
 ("部署交付","整理源码、运行说明和演示材料","GitHub","版本管理"),
 ("复盘迭代","提取有效的提示词并整理下一轮任务","Markdown","迭代规划")]
LABEL = {"task":"任务","resource":"配套资源","ai":"AI 协作","bug":"Bug","doc":"文档与链接"}
class ProjectInput(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    goal: str = ""
    @field_validator("name")
    @classmethod
    def name_ok(cls,v):
        if not v.strip(): raise ValueError("请输入项目名")
        return v.strip()
class StageInput(BaseModel):
    status: Literal["未开始","进行中","已完成"]
class EntryInput(BaseModel):
    kind: Literal["task","resource","ai","bug","doc"]
    title: str = Field(min_length=1,max_length=240)
    fields: dict[str,str]
    @field_validator("title")
    @classmethod
    def title_ok(cls,v):
        if not v.strip(): raise ValueError("请输入标题")
        return v.strip()
app = FastAPI(title="AI Dev Workspace")
def create_project(s, name, goal, demo=False):
    p = Project(name=name,goal=goal)
    s.add(p)
    s.flush()
    for i,(name,goal,tool,skill) in enumerate(STAGES):
        st = Stage(project=p.id,name=name,goal=goal,status=("已完成" if i<3 else "进行中" if i==3 else "未开始") if demo else "未开始")
        s.add(st)
        s.flush()
        def add(kind,title,**fields):
            s.add(Entry(stage=st.id,kind=kind,title=title,fields=fields))
        add("resource",tool,类别="工具",用途=goal)
        add("resource",skill,类别="技术栈" if skill=="Vue 3" else "技能",用途=goal)
        if demo:
            add("task",["定义收藏与回访场景","设计书签卡片与筛选流程","跑通本地开发环境","实现按标签筛选","验证空标签边界","整理演示与运行说明","复盘收藏后的回访率"][i],状态=st.status)
            if i==3:
                add("ai","标签筛选的交互取舍",Prompt="如何让用户找到还没读过的设计文章？",AI回复="使用分类树和多级筛选器。",人工调整="首版只保留标签和未读筛选，减少操作层级。",最终结果="卡片列表支持单标签筛选。")
            if i==4: add("bug","空标签时列表消失",状态="待验证",复现步骤="清空选中的标签，再查看列表。",解决方案="未选择标签时返回全部书签。",验证结果="")
            if i==0: add("doc","首版验收条件",正文="创建书签后可按标签查找，并可标记为已读。",链接="")
    return p.id
with Session(engine) as s:
    if not s.query(Project).count():
        create_project(s,"灵感书签","为独立开发者收藏设计参考，并按标签快速找回。",True)
        s.commit()
def get(s,model,id):
    row=s.get(model,id)
    if row is None: raise HTTPException(404,"记录不存在")
    return row
def overview(s,pid):
    p=get(s,Project,pid)
    stages=[]
    for st in s.query(Stage).filter_by(project=pid).order_by(Stage.id):
        rows=s.query(Entry).filter_by(stage=st.id).order_by(Entry.id)
        stages.append(dict(id=st.id,name=st.name,goal=st.goal,status=st.status,entries=[dict(id=r.id,kind=r.kind,title=r.title,fields=r.fields) for r in rows]))
    return dict(id=p.id,name=p.name,goal=p.goal,stages=stages)
@app.get("/api/projects")
def projects():
    with Session(engine) as s: return [dict(id=p.id,name=p.name) for p in s.query(Project).order_by(Project.id)]
@app.post("/api/projects")
def new_project(data:ProjectInput):
    with Session(engine) as s:
        pid=create_project(s,data.name,data.goal)
        s.commit()
        return {"id":pid}
@app.get("/api/projects/{pid}")
def detail(pid:int):
    with Session(engine) as s: return overview(s,pid)
@app.patch("/api/stages/{sid}")
def stage_status(sid:int,data:StageInput):
    with Session(engine) as s:
        get(s,Stage,sid).status=data.status
        s.commit()
def save(s,row,data):
    link=data.fields.get("链接","").strip()
    if link and (urlsplit(link).scheme not in ("http","https") or not urlsplit(link).netloc): raise HTTPException(422,"请输入完整的 HTTP(S) 链接")
    row.kind,row.title,row.fields=data.kind,data.title,data.fields
    s.add(row)
    s.commit()
@app.post("/api/stages/{sid}/entries")
def add(sid:int,data:EntryInput):
    with Session(engine) as s:
        get(s,Stage,sid)
        save(s,Entry(stage=sid),data)
@app.put("/api/entries/{eid}")
def edit(eid:int,data:EntryInput):
    with Session(engine) as s: save(s,get(s,Entry,eid),data)
@app.delete("/api/entries/{eid}")
def delete(eid:int):
    with Session(engine) as s:
        s.delete(get(s,Entry,eid))
        s.commit()
@app.get("/api/projects/{pid}/markdown",response_class=PlainTextResponse)
def markdown(pid:int):
    with Session(engine) as s: p=overview(s,pid)
    lines=["# "+p["name"],p["goal"]]
    for st in p["stages"]:
        lines.extend(["## "+st["name"]+" · "+st["status"],st["goal"]])
        for r in st["entries"]:
            lines.append("### "+LABEL[r["kind"]]+" · "+r["title"])
            lines.extend("**"+k+"**　"+v for k,v in r["fields"].items() if v)
    return "\n\n".join(lines)+"\n"
if (ROOT/"dist").exists(): app.mount("/",StaticFiles(directory=ROOT/"dist",html=True))
