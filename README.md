# Agentic RAG Studio

一个面向 AI Agent 的 RAG 系统脚手架，包含：

- FastAPI + LangGraph 的 Agentic RAG 后端
- ChromaDB + BM25 的混合检索
- OpenAI API 兼容规范的对话模型与向量模型配置
- Tavily / Python 执行器 / 网页抓取工具
- 层级记忆与长文本摘要压缩
- Next.js 14 实时流式操作台
- PDF 上传、解析、向量化与来源引用

## 目录结构

```text
.
├─ backend
│  ├─ app
│  │  ├─ api
│  │  ├─ core
│  │  ├─ graph
│  │  ├─ schemas
│  │  ├─ services
│  │  └─ utils
│  └─ pyproject.toml
└─ frontend
   ├─ app
   ├─ components
   ├─ lib
   └─ package.json
```

## 后端启动

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload --port 8000
```

## 前端启动

```bash
cd frontend
npm install
npm run dev
```

## 环境变量

后端参考 `backend/.env.example`，前端参考 `frontend/.env.example`。

## 关键特性

- `Planner` 负责意图判断、工具路由和检索策略选择
- `Retriever` 负责混合搜索、低分重写查询、自适应重试
- `Tools` 负责 Tavily 搜索、网页抓取与 Python 执行
- `Synthesizer` 负责上下文压缩、答案生成与来源引用
- 前端通过 SSE 实时展示 Agent 处理进度

## LangGraph State

后端的状态结构定义在 `backend/app/graph/state_schema.py`，核心字段包括：

```python
class AgentState(TypedDict, total=False):
    session_id: str
    query: str
    planner: dict[str, Any]
    current_query: str
    rewritten_queries: Annotated[list[str], operator.add]
    retry_count: int
    needs_retry: bool
    tool_required: bool
    retrievals: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    tool_outputs: list[dict[str, Any]]
    compressed_context: str
    answer: str
    memory_summary: str
    timeline: Annotated[list[dict[str, Any]], operator.add]
```

## 思考链流式推送

核心流式逻辑位于 `backend/app/api/chat_router.py`：

```python
async for chunk in agent_graph.astream(initial_state, stream_mode="updates"):
    for node_name, node_update in chunk.items():
        for event in node_update.get("timeline", []):
            yield format_sse("timeline", event)
        if node_update.get("citations"):
            yield format_sse("sources", {...})
        if node_update.get("answer"):
            yield format_sse("answer", {...})
```

这个模式会把每个节点的状态更新转换为 SSE 事件，前端用时间轴面板实时消费。
