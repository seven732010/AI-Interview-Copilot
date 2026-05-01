# AI Interview Copilot

`AI Interview Copilot` 是一个面向招聘人员和用人经理的 AI 面试辅助系统。它把候选人简历、岗位 JD、招聘知识库和 recruiter 追问流程整合到一个系统里，帮助招聘方完成候选人建档、结构化分析、知识检索和面试决策。

这个项目不是泛泛的聊天机器人，而是一个`场景明确、流程完整、具备 RAG 检索和持久化能力`的 AI 应用，更适合作为求职项目展示。

## 核心功能

- 上传或粘贴简历文本与岗位 JD 文本
- 创建候选人档案并持久化到 SQLite
- 为候选人自动生成结构化面试分析包
- 输出匹配总结、亮点、风险点、追问策略、问题清单、评分卡
- 支持 recruiter 基于候选人资料继续追问
- 支持录入招聘题库、能力模型、面试规范、历史面评等知识库文档
- 基于知识库做 RAG 检索，增强候选人分析和 recruiter 问答
- 支持重新生成分析包

## 技术栈

- 后端框架：`FastAPI`
- 向量检索：`LangChain FAISS`
- 文档建模：`LangChain Document`
- 模型调用：`OpenAI API`
- 持久化：`SQLite`
- 校验与建模：`Pydantic`
- 测试：`Pytest`
- 静态检查：`Ruff`
- 前端：`HTML / CSS / JavaScript`

## 为什么没有模型 Key 也能运行

项目默认开启 `demo mode`。

- 如果配置了 `OPENAI_API_KEY` 且模型请求成功，就走真实模型分析
- 如果没有配置 Key，或者模型请求失败、网络异常，就自动回退到本地演示模式
- `demo mode` 下向量检索默认使用本地 fake embeddings，保证 RAG 链路也能运行

这样做的好处是，你在没有模型权限、网络不稳定、或者面试现场环境受限时，依然可以把完整流程跑起来。

## 快速启动

```bash
cd ai_interview_copilot
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
copy .env.example .env
python -m uvicorn app.main:app --reload --port 9910
```

启动后访问：`http://localhost:9910`

## 示例数据

可以直接使用 [samples](./samples) 目录下的示例文件：

- [sample_resume.md](./samples/sample_resume.md)
- [sample_jd.md](./samples/sample_jd.md)

你也可以把这些内容直接录入“招聘知识库”，例如：
- 某岗位能力模型
- 面试题库模板
- 历史优秀面评
- 招聘流程规范

## 环境变量说明

- `OPENAI_API_KEY`：可选，开启真实模型时使用
- `OPENAI_BASE_URL`：可选，用于兼容 OpenAI 的代理网关
- `OPENAI_MODEL`：默认 `gpt-4o-mini`
- `EMBEDDING_MODEL`：默认 `text-embedding-3-small`
- `DEMO_MODE`：默认 `true`

## 项目结构

```text
ai_interview_copilot/
├── app/
│   ├── main.py                    # FastAPI 入口
│   ├── config.py                  # 配置项
│   ├── database.py                # SQLite 初始化
│   ├── repositories.py            # 数据访问层
│   ├── models.py                  # 请求与响应模型
│   └── services/
│       ├── interview_service.py   # 业务编排
│       ├── llm_service.py         # LLM 与 demo 模式逻辑
│       └── vector_service.py      # LangChain FAISS 检索服务
├── static/
│   ├── index.html                 # 前端页面
│   ├── app.js                     # 前端交互逻辑
│   └── styles.css                 # 页面样式
├── docs/
│   └── interview_qa.md            # 面试问答文档
├── samples/
│   ├── sample_resume.md           # 示例简历
│   └── sample_jd.md               # 示例 JD
└── tests/
    └── test_app.py                # 基础接口测试
```

## 测试方式

```bash
pytest -q
ruff check app tests
```

## 当前版本说明

- 当前版本支持 UTF-8 编码的 `.txt` 和 `.md` 文件上传
- 候选人档案、分析包、聊天记录、知识库元数据已写入 SQLite
- RAG 检索基于 LangChain FAISS 实现
- 默认更偏向可运行、可演示、可讲解的作品集版本

## 已验证内容

- `pytest -q`
- `ruff check app tests`
- 健康检查、候选人建档、知识库录入、知识检索、recruiter 对话主链路

## 后续可扩展方向

- 支持 PDF / DOCX 简历解析
- 给知识库文档增加删除和重建索引能力
- 增加登录鉴权和权限控制
- 支持流式输出
- 增加评测集和更系统的自动化测试
