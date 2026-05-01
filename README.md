# AI Interview Copilot

`AI Interview Copilot` 是一个面向招聘人员和用人经理的 AI 面试辅助系统。它可以把候选人简历和岗位 JD 转换成结构化面试分析包，帮助招聘方更快完成筛选、准备追问和面试评估。

这个项目不是泛泛的聊天机器人，而是一个`场景明确、流程完整、输出结构化`的 AI 应用，更适合作为求职项目展示。

## 项目功能

- 上传或粘贴简历文本与岗位 JD 文本
- 自动生成候选人匹配总结
- 提取候选人亮点和风险点
- 生成面试官追问策略
- 生成结构化面试问题
- 生成简易评分卡
- 支持基于当前分析结果继续提问

## 为什么没有模型 Key 也能运行

项目默认开启 `demo mode`。

- 如果配置了 `OPENAI_API_KEY` 且模型请求成功，就走真实模型分析
- 如果没有配置 Key，或者模型请求失败、网络异常，就自动回退到本地演示模式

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

## 环境变量说明

- `OPENAI_API_KEY`：可选，开启真实模型时使用
- `OPENAI_BASE_URL`：可选，用于兼容 OpenAI 的代理网关
- `OPENAI_MODEL`：默认 `gpt-4o-mini`
- `DEMO_MODE`：默认 `true`

## 项目结构

```text
ai_interview_copilot/
├── app/
│   ├── main.py                    # FastAPI 入口
│   ├── config.py                  # 配置项
│   ├── models.py                  # 请求与响应模型
│   └── services/
│       ├── interview_service.py   # 业务编排
│       └── llm_service.py         # LLM 与 demo 模式逻辑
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
- 生成的分析包暂存在内存中，进程重启后会丢失
- 当前版本更适合演示、面试和作品集展示

## 后续可扩展方向

- 支持 PDF / DOCX 简历解析
- 接入数据库做持久化
- 增加登录鉴权和权限控制
- 支持流式输出
- 增加评测集和更系统的自动化测试
