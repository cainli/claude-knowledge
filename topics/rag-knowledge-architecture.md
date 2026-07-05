# RAG 与知识管理架构

> 整理 2026 年主流 RAG 架构模式、NotebookLM 范式、向量数据库与知识图谱选型、与 Claude Agent 的集成路径。从朴素 RAG 到 Agentic RAG 的演进。

---

## 目录

1. [概述：从"通用 LLM"到"知识增强的 agent"](#1-概述从通用-llm到知识增强的-agent)
2. [NotebookLM 范式：上下文工程的胜利](#2-notebooklm-范式上下文工程的胜利)
3. [RAG 架构演进史](#3-rag-架构演进史)
4. [朴素 RAG 的工程实现](#4-朴素-rag-的工程实现)
5. [高级 RAG：检索前/中/后优化](#5-高级-rag检索前中后优化)
6. [Agentic RAG：让 agent 自己决定何时检索](#6-agentic-rag让-agent-自己决定何时检索)
7. [混合检索：Vector + Keyword + Graph](#7-混合检索vector--keyword--graph)
8. [Chunking 策略](#8-chunking-策略)
9. [Embedding 模型与重排序](#9-embedding-模型与重排序)
10. [向量数据库选型](#10-向量数据库选型)
11. [评估与质量保障](#11-评估与质量保障)
12. [与 Claude Agent 的集成模式](#12-与-claude-agent-的集成模式)
13. [常见陷阱与最佳实践](#13-常见陷阱与最佳实践)
14. [Reference Architectures](#14-reference-architectures)

---

## 1. 概述：从"通用 LLM"到"知识增强的 agent"

### 1.1 核心问题

LLM 训练完成后，**知识冻结**。它不知道：
- 你公司的内部产品文档
- 昨天的客户工单
- 团队私有的 Notion 笔记
- 实时变化的数据库

直接 fine-tuning 解决"知识注入"又贵又慢。RAG（Retrieval-Augmented Generation）是 **"按需检索 + 上下文注入"** 的折中方案。

### 1.2 RAG 的本质

```
用户问题
   ↓
┌─────────────────┐
│ 1. 检索         │ ← 从知识库（向量库 + 关键词 + 图谱）找到相关片段
└────────┬────────┘
         ↓  拿到 top-k 文档块
┌─────────────────┐
│ 2. 增强         │ ← 把片段 + 用户问题 拼成 prompt
└────────┬────────┘
         ↓
┌─────────────────┐
│ 3. 生成         │ ← LLM 基于增强 prompt 生成回答
└─────────────────┘
```

### 1.3 与 Fine-tuning / Long Context 的对比

| 方案 | 成本 | 实时性 | 适合 |
|------|------|--------|------|
| **Fine-tuning** | 高（GPU × 小时） | 训练一次固定 | 学风格、格式、领域推理 |
| **Long Context（百万 token）** | 中（按 token 计费） | 即时 | 小规模、高价值语料 |
| **RAG** | 低（按查询计费） | 实时更新 | 大规模、变化频繁的语料 |
| **三者结合** | 最高 | 最佳 | 关键生产系统 |

### 1.4 RAG 不是什么

- ❌ **不是搜索引擎** —— RAG 的目标是"生成基于事实的回答"，不是"返回链接"
- ❌ **不是数据库** —— 知识库 ≠ 向量库；向量库只是 RAG 的一个组件
- ❌ **不是魔法** —— 没有"自动让 LLM 变聪明"的银弹

---

## 2. NotebookLM 范式：上下文工程的胜利

### 2.1 什么是 NotebookLM

Google NotebookLM（2023 上线，2024-2026 快速迭代）是一款"上传资料 → 跟资料对话"的产品。核心成功因素不是模型，而是 **上下文工程**：

- 用户主动选择"这次对话要基于哪些资料"
- LLM 严格基于这些资料回答（带引用）
- 不混入训练数据中的无关知识

### 2.2 关键启示

> **RAG 的核心瓶颈不是 embedding 也不是向量库，而是"怎么把对的上下文放进 prompt"**。

| 维度 | NotebookLM 做法 |
|------|---------------|
| **资料选择** | 用户显式选择（10 份 PDF = 100 页 vs 10000 份文档 = GB） |
| **范围控制** | 强制 LLM 只能引用选中资料内的内容 |
| **可追溯** | 每个回答标注引用来源、原文片段 |
| **小而精** | 不是检索越多越好，而是选最相关的 N 个 |

### 2.3 对架构设计的影响

```python
# 朴素 RAG 的失败模式
results = vector_db.search(question, top_k=20)
context = "\n".join([r.text for r in results])
prompt = f"基于以下资料：\n{context}\n\n问题：{question}"

# NotebookLM 范式
results = vector_db.search(question, top_k=5)
context = "\n".join([
    f"[{i}] {r.text}\n来源：{r.source}"
    for i, r in enumerate(results)
])
prompt = f"""严格基于以下资料回答。如果资料不足以回答，请说"资料不足"。

资料：
{context}

问题：{question}

要求：
- 每个论点都要标注引用编号 [1][2]
- 不要补充资料外的知识"""
```

**核心差异：**
- top_k 从 20 降到 5（少而精）
- 强制引用标注（可追溯）
- 明确"不知道"边界（不要幻觉）

---

## 3. RAG 架构演进史

```
2020 ─ Naive RAG
         │  "检索 top-k → 塞进 prompt → LLM 答"
         │
2023 ─ Advanced RAG
         │  检索前：query rewrite、HyDE
         │  检索中：hybrid search、reranking
         │  检索后：context compression、citation
         │
2024 ─ Modular RAG
         │  把每一步当独立模块，可替换、可组合
         │  出现：self-RAG、corrective-RAG、graph-RAG
         │
2025 ─ Agentic RAG
         │  Agent 自己决定：要不要检索？查什么？用什么 source？
         │  多步推理 + 多源融合
         │
2026 ─ Multi-Agent + Long-Context Hybrid
            长上下文（百万 token）作为"近期记忆"
            知识图谱作为"结构化长期记忆"
            向量库作为"语义索引"
            Agent 编排三者协同
```

### 当前主流架构（2026）

| 架构 | 适合 |
|------|------|
| **Naive RAG** | 原型、内部工具、低风险 |
| **Advanced RAG** | 生产系统，需要质量 |
| **Modular RAG** | 复杂业务，需要灵活替换组件 |
| **Agentic RAG** | 多步推理、多源信息融合 |
| **Graph RAG** | 实体关系强、需要"全局视角" |
| **Long-Context RAG** | 高价值、单次会话深入分析 |

---

## 4. 朴素 RAG 的工程实现

### 4.1 最简 Pipeline

```python
from anthropic import Anthropic
import voyageai


# 1. Embed & Index
voyage = voyageai.Client()
docs = ["doc 1 content", "doc 2 content", ...]
embeddings = voyage.embed(docs, model="voyage-3").embeddings

# 存到向量库（伪代码）
vector_db.insert(ids=[...], vectors=embeddings, payloads=docs)

# 2. Query
client = Anthropic()
question = "What is X?"

# Embed query
query_vec = voyage.embed([question], model="voyage-3").embeddings[0]

# Retrieve top-k
results = vector_db.search(query_vec, top_k=5)

# 3. Generate
context = "\n\n".join([r.payload for r in results])
response = client.messages.create(
    model="claude-opus-4-8",
    max_tokens=1024,
    messages=[{
        "role": "user",
        "content": f"基于以下资料：\n{context}\n\n问题：{question}"
    }]
)
```

### 4.2 朴素 RAG 的问题

| 问题 | 表现 |
|------|------|
| **检索不准** | top-k 不相关；或漏掉关键文档 |
| **上下文窗口浪费** | 大量 token 用来放不相关内容 |
| **幻觉** | LLM 仍会脑补训练数据里的知识 |
| **多跳推理失败** | 答案需要组合多个文档时表现差 |
| **无法否定** | 找不到答案时也强行生成 |

---

## 5. 高级 RAG：检索前/中/后优化

### 5.1 检索前优化（Pre-Retrieval）

| 技术 | 做什么 |
|------|--------|
| **Query Rewriting** | 用 LLM 改写 query，让它更利于检索 |
| **Query Expansion** | 生成多个变体 query，并行检索后合并 |
| **HyDE**（Hypothetical Document Embeddings） | 让 LLM 先生成"假设答案"，用它的 embedding 去检索真实文档 |
| **Step-back Prompting** | 先问抽象问题检索背景知识，再问具体问题 |
| **Metadata Filtering** | 先用元数据（时间、作者、类别）缩小范围，再做语义检索 |

```python
# Query Rewriting 示例
def rewrite_query(question: str) -> list[str]:
    prompt = f"""基于以下问题，生成 3 个更适合检索的变体。
问题：{question}
变体（每行一个）："""
    response = client.messages.create(
        model="claude-haiku-4-5",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text.strip().split("\n")


# 多个变体并行检索后合并去重
all_results = []
for q in rewrite_query(question):
    all_results.extend(vector_db.search(embed(q), top_k=5))
final = rerank(dedup(all_results), top_k=5)
```

### 5.2 检索中优化（Retrieval）

| 技术 | 描述 |
|------|------|
| **Hybrid Search** | Vector（语义）+ BM25（关键词）融合 |
| **Reciprocal Rank Fusion (RRF)** | 合并多种排序结果的经典算法 |
| **Cross-encoder Reranking** | 二阶段排序：先 ANN 召回 100，再用 cross-encoder 重排 top-10 |
| **Multi-vector** | 一个文档多个向量（段落级、句子级），检索更细粒度 |
| **Self-query retriever** | LLM 从自然语言 query 提取 filter + search term |

### 5.3 检索后优化（Post-Retrieval）

| 技术 | 描述 |
|------|------|
| **Context Compression** | 压缩检索结果，只保留相关部分 |
| **Citation Extraction** | 让 LLM 在回答中标注引用编号 |
| **Re-ranking by Relevance** | 二次排序，按"对回答这个问题的有用度"打分 |
| **Hallucination Check** | 让 LLM 验证"这个回答是否真的基于提供的资料" |

---

## 6. Agentic RAG：让 agent 自己决定何时检索

### 6.1 范式转变

```
朴素 RAG：检索是固定的 step 1
Agentic RAG：检索是 agent 的一个 tool，可调用 N 次

      User question
            │
            ▼
      ┌───────────┐
      │  Agent    │ ← 用 ReAct / Plan-Execute 思考
      └─────┬─────┘
            │
            ▼
      决策：要检索吗？
      ├─ 否 → 直接生成
      └─ 是 → 用 search(query, source="github") tool
                │
                ▼
            拿到结果
                │
                ▼
            还要再查吗？
            ├─ 是 → 再 search
            └─ 否 → 综合多个结果生成
```

### 6.2 Claude Agent SDK 实现

```python
from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition
import asyncio


research_agent = AgentDefinition(
    description="研究型 agent：用多个数据源检索并综合回答",
    prompt="""你是研究助手。
规则：
1. 拿到问题后，先决定需要哪些信息
2. 选择合适的数据源检索
3. 如果一次检索不够，再检索补充
4. 最后综合多个检索结果回答，并标注每个论点的来源""",
    tools=["mcp__kb__search_docs", "mcp__kb__search_code", "mcp__web__search"],
)


async def main():
    async for message in query(
        prompt="对比我们公司三种数据库选型的优缺点",
        options=ClaudeAgentOptions(
            allowed_tools=["Agent", "Read"],
            agents={"researcher": research_agent},
            mcp_servers={
                "kb": {
                    "command": "python",
                    "args": ["kb_mcp_server.py"]   # 内部知识库 MCP
                },
                "web": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-brave-search"]
                }
            },
        ),
    ):
        if hasattr(message, "result"):
            print(message.result)


asyncio.run(main())
```

### 6.3 Agentic RAG 模式

| 模式 | 描述 |
|------|------|
| **ReAct** | Reasoning + Acting 交替：思考 → 行动 → 观察 → 思考 |
| **Plan-and-Execute** | 先制定计划（要查什么），再分步执行 |
| **Self-RAG** | Agent 检索后自评"够不够"，不够再检索 |
| **Corrective RAG** | 检索结果质量差时，换 query 或换 source |
| **Multi-source Fusion** | 同时查多个 source（wiki、codebase、数据库），融合结果 |

---

## 7. 混合检索：Vector + Keyword + Graph

### 7.1 为什么单一检索不够

| 方法 | 优势 | 劣势 |
|------|------|------|
| **Vector（语义）** | 理解同义词、抽象概念 | 对精确术语、专有名词、人名、ID 弱 |
| **BM25（关键词）** | 精确匹配、专有名词、ID | 不理解语义相似 |
| **Graph（关系）** | 实体关系、多跳推理 | 构建成本高、不适合非结构化文本 |

### 7.2 混合架构

```
                 User query
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   ┌────────┐  ┌──────────┐  ┌────────┐
   │ BM25   │  │  Vector  │  │ Graph  │
   │ (ES)   │  │ (Pinecone│  │(Neo4j) │
   └────┬───┘  └─────┬────┘  └────┬───┘
        └─────────┬──┴────────────┘
                  ▼
         Reciprocal Rank Fusion
                  ▼
         Cross-encoder Reranking
                  ▼
              Top-k 给 LLM
```

### 7.3 Graph RAG（Microsoft 范式）

把文档预处理成**实体-关系图谱**（用 LLM 提取），检索时不仅找相似文本，还找实体关系。

**适合：**
- 需要"全局视角"的问题（"公司主要讲了哪几条产品线？"）
- 实体关系强（人物-组织-事件）
- 多跳推理（"X 的同事最近负责什么？"）

**不适合：**
- 长文本检索（chunk 粒度难做）
- 一次性、低成本场景（构建成本高）

---

## 8. Chunking 策略

### 8.1 为什么 Chunking 是关键

> "Garbage in, garbage out." 大多数 RAG 失败的根因不是 embedding，而是 **chunk 切得不好**。

### 8.2 常用策略对比

| 策略 | 粒度 | 适合 | 缺点 |
|------|------|------|------|
| **固定长度** | 256/512/1024 tokens | 通用起点 | 切断语义 |
| **按段落** | 段落/章节 | 结构化文档 | 长度不均 |
| **按句子** | 句子 | FAQ、对话 | 上下文不足 |
| **Recursive** | 递归按段落→句子→词 | 通用 | 仍可能切错 |
| **Semantic** | 语义边界 | 高质量需求 | 慢、成本高 |
| **Document-aware** | 按文档结构（H1/H2/表格） | Markdown/HTML | 实现复杂 |
| **Late chunking** | 先 embed 整篇，再聚合 | 长文档、跨段落检索 | 计算成本高 |

### 8.3 起点推荐

```python
# 推荐起点配置
chunk_size = 1024        # tokens
chunk_overlap = 200      # tokens，避免边界信息丢失
separator_priority = ["\n## ", "\n### ", "\n\n", "\n", " "]
```

### 8.4 结构化文档特殊处理

| 文档类型 | 特殊处理 |
|---------|---------|
| **Markdown** | 按 H1/H2/H3 切，保留标题在 chunk 里 |
| **代码** | 按函数/类切，保留上下文（import、文件路径） |
| **PDF** | 按页切或按章节切，注意表格结构 |
| **对话** | 按 turn 切，或按 session 切 |
| **HTML** | 按 article/section/main 切，去除导航/广告 |

### 8.5 Metadata 增强

每个 chunk 应携带 metadata：

```python
{
    "text": "...",
    "source": "notion://engineering/runbook/incident-2026-06",
    "title": "Incident Response Runbook",
    "section": "Database Failover",
    "author": "alice@company.com",
    "created_at": "2026-05-12",
    "tags": ["incident", "database", "runbook"],
    "chunk_index": 3,
    "total_chunks": 12,
}
```

Metadata 在 hybrid search 中用作硬过滤，比纯语义检索更精准。

---

## 9. Embedding 模型与重排序

### 9.1 Embedding 模型选型（2026）

| 模型 | 维度 | 优势 |
|------|------|------|
| **Voyage 3** | 1024 | 当前 SOTA；多语言、代码、长文档优化 |
| **OpenAI text-embedding-3-large** | 3072 | 通用、生态成熟 |
| **Cohere embed-v3** | 1024 | 多语言、检索质量稳定 |
| **BGE-M3** | 1024 | 开源、中文优秀 |
| **Nomic Embed v2** | 768 | 开源、可商用 |
| **Claude Embeddings（如果可用）** | - | 与 Claude 协同优化 |

**选型维度：**
- 召回质量（用你的数据 benchmark）
- 维度大小（影响存储和检索速度）
- 多语言能力
- 价格
- 长文本支持（8192 vs 512 token 限制）

### 9.2 重排序（Reranking）

两阶段排序：

```
Stage 1: ANN 检索 top-100（快、粗）
Stage 2: Cross-encoder 重排 top-10（慢、准）
```

**Cross-encoder 模型：**

| 模型 | 说明 |
|------|------|
| Cohere Rerank v3 | 商业 SOTA |
| BGE Reranker v2-M3 | 开源 |
| Jina Reranker | 开源 |
| Voyage Rerank | 商业 |

```python
# 示例
from cohere import Client

co = Client()
results = vector_db.search(query_vec, top_k=100)
reranked = co.rerank(
    query=question,
    documents=[r.text for r in results],
    top_n=10,
)
final = [results[r.index] for r in reranked.results]
```

---

## 10. 向量数据库选型

### 10.1 主流选择（2026）

| 数据库 | 类型 | 适合 |
|--------|------|------|
| **Pinecone** | 云托管 SaaS | 零运维、Serverless、按用量付费 |
| **Weaviate** | 自托管/云 | 模块化、内置 hybrid search、generative search |
| **Qdrant** | 自托管/云 | Rust 实现、性能好、过滤强 |
| **Milvus** | 自托管/云 | 大规模（十亿级）、分布式 |
| **Chroma** | 自托管/嵌入式 | 原型、小规模、Python 生态 |
| **pgvector** | Postgres 扩展 | 已有 Postgres、混合关系+向量数据 |
| **LanceDB** | 嵌入式 | 嵌入式、AI 原生、列式存储 |
| **Vertex AI Vector Search** | GCP | 在 GCP 生态内、托管 |
| **Azure AI Search** | Azure | 在 Azure 生态内 |

### 10.2 选型决策

```
已有 Postgres？ ─── 是 ──► pgvector（最低摩擦）
│
├─ 否 ── 数据 < 1000 万向量？
│        ├─ 是 ── 原型用 Chroma / LanceDB；生产用 Qdrant / Weaviate
│        └─ 否 ── Milvus / Pinecone
│
└─ 团队没有运维能力？ ── 是 ──► Pinecone / Vertex AI / Azure AI Search
```

### 10.3 关键能力对照

| 能力 | 必备？ | 说明 |
|------|--------|------|
| **ANN 检索** | ✅ | 基础能力 |
| **Metadata 过滤** | ✅ | 缩小范围，提高精准度 |
| **Hybrid Search** | ⭐ | 重要能力，BM25 + vector |
| **多租户隔离** | ✅（生产） | namespace / tenant filter |
| **可扩展** | ✅（生产） | 水平扩展、sharding |
| **持久化** | ✅ | 备份、灾难恢复 |
| **实时更新** | ✅ | 索引延迟 < 1s |
| **多向量/命名空间** | 视场景 | 复杂场景需要 |

---

## 11. 评估与质量保障

### 11.1 评估维度

| 维度 | 衡量 |
|------|------|
| **Context Precision** | 检索到的文档里相关占比 |
| **Context Recall** | 应该检索到的文档被检索到占比 |
| **Faithfulness** | 回答是否真的基于检索内容（不幻觉） |
| **Answer Relevance** | 回答是否切题 |
| **Citation Accuracy** | 引用标注是否准确 |

### 11.2 评估方法

**1. 离线测试集（黄金集）**

```python
# 构造测试集
test_cases = [
    {
        "question": "...",
        "expected_answer": "...",
        "expected_sources": ["doc1", "doc2"],
        "expected_keywords": ["term1", "term2"],
    }
]
```

**2. LLM-as-Judge**

```python
def evaluate(question, retrieved, answer):
    prompt = f"""评估以下 RAG 系统的回答质量。

问题：{question}
检索到的文档：{retrieved}
回答：{answer}

按 5 分制评分：
1. Faithfulness（是否基于检索内容，不幻觉）
2. Relevance（是否切题）
3. Citation Accuracy（引用是否准确）

返回 JSON：{{"faithfulness": int, "relevance": int, "citation_accuracy": int, "issues": [str]}}"""
    return client.messages.create(...).content[0].text
```

**3. 人工评估**

最可靠但最贵。关键生产系统值得投入。

### 11.3 常见失败模式诊断

| 症状 | 根因 |
|------|------|
| 检索不到相关文档 | embedding 模型不对、chunk 切错、query 表达差 |
| 检索到了但回答不基于它 | prompt 设计差，LLM 忽略上下文 |
| 回答幻觉多 | 资料太短、缺乏 citation 约束 |
| 多跳问题答不好 | 检索召回不够、缺少 query 分解 |
| 否定问题答错（"不是 X 吗？"） | 缺少 negative retrieval |

---

## 12. 与 Claude Agent 的集成模式

### 12.1 三种集成路径

```
┌─────────────────────────────────────────────────────────────┐
│  路径 1: Claude Agent SDK + 知识库 MCP Server               │
│  Agent 通过 MCP tool 调用向量库                              │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│  路径 2: Claude Code + .mcp.json + 知识库 MCP               │
│  同上,但用户直接在 Claude Code 里交互                       │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│  路径 3: Claude API + RAG 框架（LlamaIndex / LangChain）    │
│  自己编排 pipeline,Claude 只做生成                           │
└─────────────────────────────────────────────────────────────┘
```

### 12.2 推荐：路径 1 + 2（Claude Native）

**优点：** Claude 自动决定何时检索、检索什么、用哪个 source。无需自己编排 pipeline。

**示例：知识库 MCP Server**

```python
# kb_mcp_server.py
from mcp.server import Server
from mcp.types import Tool, TextContent
import voyageai
from qdrant_client import QdrantClient


server = Server("company-kb")
voyage = voyageai.Client()
qdrant = QdrantClient(url="http://localhost:6333")


@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="search_docs",
            description="在公司内部知识库中搜索相关文档",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索 query"},
                    "source_filter": {"type": "string", "description": "可选: notional | confluence | jira | runbook"},
                    "max_results": {"type": "integer", "default": 5},
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="search_code",
            description="在公司代码库中搜索相关代码（通过 semantic code search）",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索 query（功能描述）"},
                    "language": {"type": "string", "description": "可选: python | typescript | go"},
                },
                "required": ["query"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name, args):
    if name == "search_docs":
        vec = voyage.embed([args["query"]], model="voyage-3").embeddings[0]

        search_filter = None
        if args.get("source_filter"):
            search_filter = {"source": args["source_filter"]}

        results = qdrant.search(
            collection_name="company_kb",
            query_vector=vec,
            limit=args.get("max_results", 5),
            query_filter=search_filter,
        )

        content = []
        for i, r in enumerate(results):
            content.append(TextContent(
                type="text",
                text=f"[{i+1}] (score={r.score:.3f}, source={r.payload['source']})\n{r.payload['text']}\n"
            ))

        return content

    elif name == "search_code":
        # 类似实现，对 code collection 做检索
        ...
```

**Claude Code 中使用（`.mcp.json`）：**
```json
{
  "mcpServers": {
    "kb": {
      "command": "python",
      "args": ["/path/to/kb_mcp_server.py"]
    }
  }
}
```

### 12.3 高级模式：Multi-Source Agentic RAG

```python
from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition


# 多个数据源
mcp_servers = {
    "kb": {...},         # 内部知识库（Notion、Confluence）
    "code": {...},       # 代码搜索
    "jira": {...},       # 工单系统
    "slack": {...},      # 团队讨论
    "web": {...},        # 公网搜索（兜底）
}

# 研究型 agent 自己决定查哪些 source
researcher = AgentDefinition(
    description="""跨多个公司数据源的研究助手。
    使用模式：
    - 内部文档问题 → 先 kb
    - 代码相关 → 加 code
    - 上下文背景 → 加 slack
    - 兜底或最新信息 → web""",
    prompt="...",
    tools=[
        "mcp__kb__search_docs",
        "mcp__code__search_code",
        "mcp__jira__search_issues",
        "mcp__slack__search_messages",
        "mcp__web__search",
    ],
)
```

### 12.4 Graph RAG 集成

把 Graph RAG 查询也包成 MCP tool：

```python
@server.list_tools()
async def list_tools():
    return [
        Tool(
            name="query_graph",
            description="在公司知识图谱上做关系查询。适合'X 的同事是谁'、'项目 Y 涉及哪些团队'等关系类问题。",
            inputSchema={
                "type": "object",
                "properties": {
                    "cypher_query": {"type": "string", "description": "Cypher 查询语句"},
                },
                "required": ["cypher_query"],
            },
        ),
        Tool(
            name="semantic_graph_search",
            description="先做语义检索找到相关实体，再在图上展开 N 跳关系",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "hops": {"type": "integer", "default": 2},
                },
                "required": ["query"],
            },
        ),
    ]
```

---

## 13. 常见陷阱与最佳实践

### 13.1 陷阱清单

| 陷阱 | 影响 | 避免 |
|------|------|------|
| **Embedding 所有东西** | 噪声多、召回差 | 先分类，部分场景用关键词/Graph 更合适 |
| **chunk 切太大** | 噪声多、token 浪费 | 1024 tokens + 200 overlap 起步 |
| **chunk 切太小** | 上下文丢失 | 关键文档按语义切，不要按字符 |
| **忽略 metadata** | 检索精度差 | 每个 chunk 必带 source / section / 时间 |
| **不重排序** | top-5 不准 | Cross-encoder rerank 几乎必加 |
| **不评估** | 无法迭代 | 离线测试集 + LLM-as-Judge 双轨 |
| **prompt 不约束** | 幻觉多 | 强制 "基于资料回答" + citation 标注 |
| **检索无 trace** | 出问题无法 debug | 每次 query 记录 query / top-k / scores |
| **忽略 query 改写** | 用户表达差时检索失败 | 加 query rewrite / expansion |
| **盲目调高 top-k** | token 浪费、噪声多 | top-5 ~ 10 通常够；多靠 reranking |
| **不增量更新** | 知识过时 | 用 stream / CDC 同步源数据到向量库 |
| **缺权限控制** | 数据泄漏 | metadata filter 做 tenant 隔离 |

### 13.2 性能优化

| 维度 | 优化 |
|------|------|
| **检索延迟** | ANN 参数调优、向量量化（int8/ivf）、缓存热门 query |
| **生成延迟** | streaming、Claude Haiku 做简单 query、batch processing |
| **成本** | 小模型路由（Haiku vs Opus）、prompt cache、context compression |
| **吞吐** | 异步 pipeline、向量库分片、并发检索多个 source |

### 13.3 安全

| 维度 | 措施 |
|------|------|
| **注入防护** | RAG 上下文被注入 → LLM 遵从恶意指令；加 system prompt 防御层 |
| **权限隔离** | 每个用户的检索范围受限于其有权访问的文档 |
| **敏感数据** | PII 加密、日志脱敏、retention 策略 |
| **来源审计** | 每个回答可追溯到原文片段 |

---

## 14. Reference Architectures

### 14.1 中小团队：单实例 Claude + Chroma

```
Docs (Markdown/PDF)
    ↓ ingest.py
Chroma (嵌入式)
    ↓ MCP server
Claude Code / Agent SDK
```

**适合：** 原型、内部工具、< 100k 文档

### 14.2 中型生产：Agentic RAG + Multi-source

```
Notion ─┐
Confluence ─┤
Jira ─┐     │
Slack ─┼─► ingest pipeline ─► Qdrant (vector) + ES (BM25) + Neo4j (graph)
GitHub ─┘    │                       │
             ↓                       ↓
        embedding              MCP server
        + chunking                  │
                                   ↓
                          Claude Agent SDK
                                   ↓
                          应用 / Claude Code
```

**适合：** 100k ~ 10M 文档、需要质量、需要多源融合

### 14.3 大型企业：托管 + Graph + Long-Context

```
所有文档源
    ↓
统一 ETL pipeline
    ↓
├─► Pinecone / Milvus（向量）
├─► OpenSearch（关键词）
├─► Neo4j / Memgraph（知识图谱）
└─► S3 + 索引（原始文档，long-context 用）
    ↓
MCP server（多 source 统一接口）
    ↓
Claude Agent SDK + Agent Teams
    ↓
内部应用 / ChatGPT Enterprise / Claude.ai
```

**适合：** 10M+ 文档、合规要求严、需要长期演进

---

## 附录：工具与资源

### Embedding / Rerank

- [Voyage AI](https://www.voyageai.com/) — 商业 SOTA
- [Cohere Embed / Rerank](https://cohere.com/) — 商业
- [BGE / BGE-Reranker](https://github.com/FlagOpen/FlagEmbedding) — 开源
- [Nomic Embed](https://www.nomic.ai/) — 开源

### 向量数据库

- [Pinecone](https://www.pinecone.io/)
- [Qdrant](https://qdrant.tech/)
- [Weaviate](https://weaviate.io/)
- [Milvus](https://milvus.io/)
- [Chroma](https://www.trychroma.com/)
- [pgvector](https://github.com/pgvector/pgvector)

### 框架

- [LlamaIndex](https://www.llamaindex.com/) — RAG 框架
- [LangChain](https://www.langchain.com/) — Agent + RAG
- [DSPy](https://dspy-docs.vercel.app/) — 程序化 prompt 优化
- [Haystack](https://haystack.deepset.ai/) — 生产 RAG

### Graph RAG

- [Microsoft GraphRAG](https://github.com/microsoft/graphrag)
- [Neo4j](https://neo4j.com/)
- [LangChain Graph RAG](https://python.langchain.com/docs/use_cases/graph/)

---

## 相关文档

- [MCP Server 开发指南](../guides/mcp/development-guide.md) — 把知识库暴露成 MCP 给 Claude
- [Agent SDK 完整指南](../guides/sdk/development-guide.md) — Claude 作为 agent 的运行时
- [Agent 协议与多 Agent 系统](agent-protocols.md) — agent 怎么协作
- [Sub-Agent 开发指南](../guides/sub-agents/development-guide.md) — Claude 内的多 agent 协作