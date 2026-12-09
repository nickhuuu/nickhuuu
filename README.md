<img src="assets/portfolio/hero.png" width="100%" alt="NICKHUUU · Coding SPACE · Agent &amp; LLM Engineering" />

# Agent & LLM Engineering

**构建可执行、可验证、可演进的 Agent 系统。** 围绕智能体运行时、评测反馈、模型后训练与长上下文管理，探索复杂任务的可靠执行和持续演进。

**Agent Harness** · **Evaluation** · **Agentic RL** · **Context Engineering**

## 01 / Featured Projects · 代表作品

<table>
<tr>
<td width="43%" valign="middle"><a href="https://nickhuuu.github.io/PyHarness-Code-Studio/"><img src="https://raw.githubusercontent.com/nickhuuu/PyHarness-Code-Studio/main/docs/screenshots/workbench-approval-diff.png" width="100%" alt="ORION Coder 实际工作台截图" /></a></td>
<td width="57%" valign="top">
<h3>ORION Coder</h3>
<strong>面向代码任务的 Agent Harness 与执行工作台</strong><br/><br/>
流式事件、工作区级 Skills、Subagent 委派、工具审批、Git Diff 审查与回滚。<br/><br/>
<code>Agent Harness</code> <code>Pydantic AI</code> <code>HITL</code><br/><br/>
<strong><a href="https://nickhuuu.github.io/PyHarness-Code-Studio/">体验项目</a></strong> · <a href="https://github.com/nickhuuu/PyHarness-Code-Studio">查看源码</a>
</td>
</tr>
<tr>
<td width="43%" valign="middle"><a href="https://nickhuuu.github.io/OfferBuddy/"><img src="https://raw.githubusercontent.com/nickhuuu/OfferBuddy/main/assets/readme/screenshots/homepage.jpg" width="100%" alt="OfferBuddy 官网首页截图" /></a></td>
<td width="57%" valign="top">
<h3>OfferBuddy</h3>
<strong>AI 技术面试与实战复盘平台</strong><br/><br/>
知识图谱双路召回、多角色 Agent 协作，支持动态追问、在线判题及面试复盘。<br/><br/>
<code>Multi-Agent</code> <code>GraphRAG</code> <code>MCP</code><br/><br/>
<strong><a href="https://nickhuuu.github.io/OfferBuddy/">体验项目</a></strong> · <a href="https://github.com/nickhuuu/OfferBuddy">查看源码</a>
</td>
</tr>
</table>

## 02 / Open Source Contributions · 开源贡献

**向上游开源项目贡献代码、测试与训练数据，聚焦 Agent Infra、LLM Post-training 和智能体可靠性。**

<!-- contributions:start -->
| 开源项目 / Project | 我的贡献 / Contributions |
| :--- | :--- |
| **[OpenSandbox](https://github.com/opensandbox-group/OpenSandbox)**<br>**阿里巴巴发起 · AAIF**<br>Agent Infra / Sandbox<br>面向 AI Agent 的安全隔离执行环境，支持代码执行、工具运行及 Docker/Kubernetes 沙箱。 | ![Merged](assets/merged.svg) **1 merged PR**<br><br>**[#3487](https://github.com/opensandbox-group/OpenSandbox/pull/3487)** — 跨语言 SDK 可靠性修复：统一 Python / Kotlin 重试退避倍率校验，拒绝 NaN/Infinity；补充边界回归测试与兼容性文档（PR 报告：本地 201 项相关测试通过）。 |
| **[AgenticArXiv-RL](https://github.com/Algorineko/AgenticArXiv-RL)**<br>**开源社区项目**<br>Agentic RL / Post-training<br>面向 arXiv 检索工具智能体的训练项目，涵盖 SFT、DPO、GRPO/OPD 与可复现环境。 | ![Merged](assets/merged.svg) **4 merged PRs**<br><br>**[#86](https://github.com/Algorineko/AgenticArXiv-RL/pull/86)** — 修复多步 T5 轨迹平均奖励掩盖空答案的问题。<br><br>**[#85](https://github.com/Algorineko/AgenticArXiv-RL/pull/85)** — 修复图表分析空答案仍获得结果奖励的问题。<br><br>**[#84](https://github.com/Algorineko/AgenticArXiv-RL/pull/84)** — 为 v3 训练集增加可选的 T5 SFT 派生数据生成。<br><br>**[#83](https://github.com/Algorineko/AgenticArXiv-RL/pull/83)** — 基于 T4 快照离线补录抽取式 T5 图表分析数据。 |
<!-- contributions:end -->

<sub>仅展示选定上游项目的已合并 PR，点击编号查看具体贡献。</sub>

## 03 / Engineering Focus · 技术能力

### Agent Harness & Runtime
**长程任务执行与智能体系统架构。** 任务规划（Planning）、Tool Calling / MCP、多 Agent 协作、Skills / Subagent、流式事件、沙箱隔离、HITL 审批与异常恢复。

### Evaluation & Agent Evolution
**评测驱动的质量优化与 LLMOps。** 金标数据集、自动化 Evals、Badcase 归因、全链路 Tracing、回归评测与回放；基于 GEPA 的反思式 Skill 优化和 Pareto 多目标筛选。

### Agentic RL & LLM Post-training
**面向工具调用、长程决策与任务成功率的模型优化。** 已有 Qwen / LoRA SFT 实践及上游训练数据、奖励判定代码贡献；持续探索 Agent 交互轨迹（Rollout）、Reward Design、可验证奖励（RLVR）、GRPO 与训练环境构建。

### Context Engineering & Memory
**面向复杂任务的上下文管理与知识增强。** Token Budget、Context Compaction、上下文隔离、渐进式加载、结构化 Memory、Agentic Search、GraphRAG、混合召回与证据溯源。

## 04 / Engineering Stack · 技术栈

**Agent Runtime & Tooling**  
![Python](assets/portfolio/python.svg) ![Pydantic AI](assets/portfolio/pydantic-ai.svg) ![LangGraph](assets/portfolio/langgraph.svg) ![PiAgent](assets/portfolio/piagent.svg) ![MCP](assets/portfolio/mcp.svg) ![Skills](assets/portfolio/skills.svg) ![Multi-Agent](assets/portfolio/multi-agent.svg) ![Sandbox](assets/portfolio/sandbox.svg)

**Evaluation & Optimization**  
![Langfuse](assets/portfolio/langfuse.svg) ![GEPA](assets/portfolio/gepa.svg) ![pytest](assets/portfolio/pytest.svg) ![Regression Testing](assets/portfolio/regression-testing.svg)

**Context & Retrieval**  
![GraphRAG](assets/portfolio/graphrag.svg) ![RAG](assets/portfolio/rag.svg) ![Agentic Search](assets/portfolio/agentic-search.svg) ![Milvus](assets/portfolio/milvus.svg) ![Reranking](assets/portfolio/reranking.svg)

**Model Fine-tuning**  
![Qwen](assets/portfolio/qwen.svg) ![LoRA](assets/portfolio/lora.svg) ![SFT](assets/portfolio/sft.svg)

**Engineering Infrastructure**  
![FastAPI](assets/portfolio/fastapi.svg) ![TypeScript](assets/portfolio/typescript.svg) ![Docker](assets/portfolio/docker.svg) ![PostgreSQL](assets/portfolio/postgresql.svg) ![Redis](assets/portfolio/redis.svg) ![GitHub Actions](assets/portfolio/github-actions.svg)

**Training & RL Exploration** — Agentic RL · Rollout · Reward Design · RLVR · GRPO · DPO · Agent Environment

**Additional Engineering** — ReAct · HITL · Token Budget · RRF · BM25 · Ontology · MinerU · OCR · VLM · SSE · Git

<sub>Training & RL Exploration 为持续研究方向；不将上游代码贡献等同于完整 RL 训练系统落地。</sub>
