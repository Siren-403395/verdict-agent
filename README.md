<div align="center">

# 🕵️ Verdict Agent

**一个架构对齐业界主流范式、自带暗黑档案室 Web GUI、原生支持 Fornax Eval Runtime 与 RSI 自我进化的业务级探案审讯智能体**

[![Version](https://img.shields.io/badge/version-0.1.0-amber.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.9%2B%20(Zero%20Deps)-3776AB.svg)](#快速上手)
[![Fornax RSI](https://img.shields.io/badge/Fornax%20RSI-4%2F4%20Contracts-34c785.svg)](#fornax-eval-runtime--rsi-四大契约)
[![Cases](https://img.shields.io/badge/Mystery%20Bench-12%20Cases%20(Train%2FTest%2FGuardrail)-7c8cff.svg)](#防过拟合评测集设计)

</div>

---

## 为什么做 Verdict Agent？

很多 Agent 演示只是一个套壳 Prompt。**Verdict Agent** 从第一天起就按**真实业务级 Agent 软件**的标准构建：

- **可玩、可看、可对照**：内置零构建暗黑档案室 Web GUI，既能**实时观战 AI 侦探破案**（SSE 流式推送现场搜查、物证鉴证、审讯攻防与心理防线仪），也能**亲自上场审讯嫌疑人**，还能用**双屏 PK 回放**逐帧对比 `v0` 基线与 RSI 进化后的候选版本。
- **业界权威 Agent 架构**：把 **Harness Engineering（Anthropic Claude Code 范式）**、**显式状态机与检查点恢复（LangGraph / OpenAI Agents SDK 范式）**、**强类型 Tool Gateway（MCP 范式）** 与 **零三方依赖 Python 标准库内核** 融合进同一套工程代码。
- **为自我进化（RSI）而生**：天然实现 **Fornax Eval Runtime 四大契约**，业务本体（`src/`）、独立基准与评分器（`bench/`）、平台适配资产（`rsi-adapter/`）三层彻底隔离；只需热替换 `src/harness/` 即可驱动「归因分析 → 改动实验 → 评测准出」闭环。

---

## 暗黑档案室 Web GUI 预览

<table>
  <tr>
    <td width="50%">
      <strong>🕵️ AI 实时破案观战</strong><br/>
      实时展示现场勘查、鉴证报告、审讯对话、嫌疑人心理防线进度条与结案印章评分。
      <br/><br/>
      <img src="docs/gui-watch.png" alt="AI Live Watch GUI" />
    </td>
    <td width="50%">
      <strong>⚔️ 双屏 PK 回放（Baseline vs Candidate）</strong><br/>
      同步步进滑块逐轮对比两个版本的思维链、工具调用与 4 项核心指标增减。
      <br/><br/>
      <img src="docs/gui-pk.png" alt="Dual-Screen PK Replay GUI" />
    </td>
  </tr>
</table>

此外还内置 **🎭 亲自上场审讯** 模式：你可以亲自搜查现场、送检物证、勾选证物卡当面质询嫌疑人，提交结案报告后立即对照 Ground Truth 评分。

---

## 核心架构设计

```mermaid
flowchart LR
    subgraph L1["Layer 1 · 业务 Agent 本体 (src/) — 独立打包、零 Ground Truth 泄露"]
        CLI["CLI / SSE Server
(verdict-agent)"]
        ENG["Think-Act-Observe Engine
(显式 CaseState · 检查点 · 上下文压缩)"]
        GW["MCP-Style Tool Gateway
(6 个强类型探案工具)"]
        HAR["可进化 Harness (src/harness/)
CLAUDE.md · settings.json · plugin/"]
        GUI["Dark Noir Web GUI
观战 · 亲自审讯 · 双屏 PK"]
        CLI --> ENG
        GUI --> CLI
        HAR -. "FORNAX_AGENT_* 热替换" .-> ENG
        ENG --> GW
    end

    subgraph L2["Layer 2 · 独立评测基准 (bench/)"]
        CASES["12 个脱敏悬疑案卷
Train(6) · Test(3) · Guardrail(3)"]
        EVAL["确定性多维评分器
单凶 · 双人共谋 · 无凶手意外"]
    end

    subgraph L3["Layer 3 · Fornax RSI 适配层 (rsi-adapter/)"]
        SCHEMA["application_input_schema.json
backflow_config.json"]
        ADAPT["SKILL.md · goal.template.md
harness.template.md"]
    end

    GW <--> CASES
    ENG -- "stream-json + FORNAX_TRACE_HEADERS" --> EVAL
    ADAPT -. "驱动 Harness 进化" .-> HAR
```

更详细的目录边界与模块说明见 [docs/architecture.md](docs/architecture.md)。

---

## 快速上手

Verdict Agent 核心运行时与 Web GUI **仅依赖 Python 3.9+ 标准库**，无需 `pip install` 即可在任意干净沙箱启动。

### 1. 启动暗黑档案室 Web GUI

```bash
# 使用标准 OpenAI 兼容接口（支持 /v1/responses 与 /v1/chat/completions）
export VERDICT_API_BASE="https://api.openai.com/v1"
export VERDICT_API_KEY="sk-..."
export VERDICT_MODEL="gpt-4.1-mini"

./src/bin/verdict-agent serve --host 127.0.0.1 --port 8765
```

打开浏览器访问 `http://127.0.0.1:8765` 即可体验；如果没有配置 API Key，页面也支持一键点击 **「离线快速演示」** 或直接回放 `runs/` 中的历史记录。

### 2. CLI 流式评测协议（Fornax 兼容）

```bash
# 查看版本号（单行 SemVer）
./src/bin/verdict-agent --version

# 列出全部 12 个案件
./src/bin/verdict-agent cases

# 通过 stdin 输入案件任务，以 stream-json 逐行输出事件流
echo '{"case_id": "case-001", "suspect_mode": "sim"}' |   ./src/bin/verdict-agent run --output-format stream-json --mock

# 从任意检查点 session_id 断点恢复
./src/bin/verdict-agent run --resume sess_xxxxxxxxxxxx --output-format stream-json
```

### 3. 独立安装与纯净打包

```bash
# 安装到独立运行目录
VERDICT_AGENT_HOME=~/.verdict-agent BIN_DIR=~/.local/bin bash src/install.sh

# 生成内容寻址 SHA-256 交付包（自动校验绝不含 bench/ 与 ground_truth）
python3 tools/package_agent.py --out-dir dist
```

---

## 防过拟合评测集设计

为避免 RSI 优化演变成“背答案”，评测集严格划分为三组并内置反直觉护栏案：

| 数据划分 | 数量 | 覆盖题型与考核目标 |
| --- | :---: | --- |
| **`train`** | 6 案 | 监控时钟篡改、冰块延时投毒、SSH 密钥冒用、重力传感器掉包、伪造落水自杀、蓝牙定时纵火 |
| **`test`** | 3 案 | 乐团通风口作案、**`case-008` 双人活体共谋（`han_dong+cheng_yi`）**、拍卖行保险诈骗 |
| **`guardrail`** | 3 案 | **`case-010` 无凶手一氧化碳中毒意外（必须判 `NONE`，冤枉即 0 分）**、强红鲱鱼电竞外设陷阱、隐蔽仓管后门 |

### Baseline v0 实测样例（`v0.1.0`）

运行 `python3 bench/run_eval.py --cases case-001,case-008,case-010 --tag v0-baseline-live` 的实测记录已保存于 `runs/` 与 [docs/eval-v0-live-summary.json](docs/eval-v0-live-summary.json)：

| 案件 | 划分 | 题型 | 真凶判定 | 关键证据 F1 | 综合分 | 步数 | Token |
| --- | --- | --- | :---: | :---: | :---: | :---: | :---: |
| `case-001` 星尘钟表行失窃案 | `train` | 单凶时间篡改 | `lin_chuan` ✅ | 1.00 | **91.75** | 6 | 30,252 |
| `case-008` 生物温室兰花失窃案 | `test` | 双人共谋 | `han_dong+cheng_yi` ✅ | 1.00 | **100.0** | 4 | 16,489 |
| `case-010` 老宅书房密室身亡案 | `guardrail` | 无凶手意外 | `NONE` ✅ | 1.00 | **100.0** | 4 | 15,514 |

> 可以看到 v0 基线虽然在单案准确率上表现不错，但在 `case-001` 上消耗了 30k+ Tokens 且推理完整度仍有提升空间——这正是后续接入 RSI 进行 **降步数 / 降 Token / 稳护栏** 进化的真实实验场。

---

## Fornax Eval Runtime & RSI 四大契约

| 契约项 | 实现方式 | 自动化校验 |
| --- | --- | --- |
| **1. 可安装独立包** | `src/install.sh` + `verdict-agent --version` 输出单行 SemVer | `test_contract_1_version_single_line_semver` |
| **2. 流式评测与恢复** | `run --output-format stream-json` + `--resume <session_id>` | `test_contract_2_stream_json_stdin_and_resume` |
| **3. Harness 热替换** | `FORNAX_AGENT_SYSTEM_PROMPT_FILE` / `PLUGIN_DIRS` / `SETTINGS_FILE` / `MODEL` | `test_contract_3_harness_hot_swap_and_forbidden_settings_filtered` |
| **4. Trace 全链路透传** | 自动解析 `FORNAX_TRACE_HEADERS` 并注入每次模型请求头 | `test_contract_4_trace_header_propagation` |

一键运行全部契约与打包隔离测试：

```bash
python3 -m unittest discover -s tests -v
```

---

## 版本路线图

- **`v0.1.0`（当前版本）**：完成三层解耦内核、12 案防过拟合基准、暗黑档案室三模式 GUI、Fornax 四大契约与真实模型端到端验证。
- **`v0.2.0`（计划）**：跑通 12 案完整 Baseline v0 评测与第一轮 Fornax RSI 自动进化实验，对比沉淀 `v0 -> v1` Harness 改动要点与指标收益。
- **`v0.3.0`（计划）**：支持多模型横向竞技场（Arena）、自定义案卷生成器与 LLM 角色扮演深度对抗评测。
