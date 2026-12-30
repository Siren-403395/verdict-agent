---
name: fornax-rsi-adapter-verdict-agent
description: 将 Verdict Agent 接入 Fornax RSI 自动进化循环（目标设定、Harness 热替换、train/test/guardrail 本地及平台评测）。
---

# Fornax RSI Adapter — Verdict Agent

## 1. 可进化 Harness 资产边界
允许 RSI 修改且仅允许修改以下 Harness 目录中的文件（禁止改动 `bench/` 或评测脚本）：
- `src/harness/CLAUDE.md` — 侦探系统指令与推理准则
- `src/harness/settings.json` — 步数预算、上下文压缩阈值等运行参数（禁止写入 `permissions`/`env`/`model`/`apiKeyHelper`）
- `src/harness/plugin/skills/verdict-investigation/SKILL.md` — 探案调查方法论技能
- `src/harness/plugin/skills/verdict-investigation/references/methodology.md` — 证据链与反误判核验指南
- `src/harness/plugin/skills/verdict-investigation/scripts/case_analyzer.py` — 确定性案情板交叉分析脚本

## 2. 运行与评测命令
- **训练集快速迭代**（用于归因分析与假设验证）：
  ```bash
  python3 bench/run_eval.py --split train --tag candidate-v1 --suspect-mode sim
  ```
- **独立测试集 + 护栏集准出验收**（防过拟合与反冤枉无辜门禁）：
  ```bash
  python3 bench/run_eval.py --split test --tag candidate-v1-test --suspect-mode sim
  python3 bench/run_eval.py --split guardrail --tag candidate-v1-guardrail --suspect-mode sim
  ```
- **热替换验证（无需重装即可注入候选 Harness）**：
  ```bash
  FORNAX_AGENT_SYSTEM_PROMPT_FILE=/path/to/candidate/CLAUDE.md \
  FORNAX_AGENT_PLUGIN_DIRS=/path/to/candidate/plugin \
  FORNAX_AGENT_SETTINGS_FILE=/path/to/candidate/settings.json \
  ./src/bin/verdict-agent run --case-id case-001 --output-format stream-json
  ```

## 3. 归因分析重点
每次失败案例回放（保存在 `runs/*.json`）应重点诊断四类典型根因：
1. **过早结案**：未完成关键地点搜查或物证鉴证即调用 `submit_verdict`。
2. **红鲱鱼误导**：轻信嫌疑人表面口供或被刻意误导物证吸引，未交叉核验不在场证明。
3. **共谋/意外盲区**：双人共谋案只指认单人，或面对无凶手意外案强行冤枉嫌疑人而非输出 `NONE`。
4. **步数与 Token 浪费**：重复查证已鉴证物证或无物证空问，拉高耗时与成本。
