# RSI 优化目标（goal.md）

## 业务背景
Verdict Agent 是面向封闭现场复杂疑案的多轮探案审讯智能体，需要在有限步数与 Token 预算内完成现场勘查、物证鉴证、对抗审讯与结构化结案。

## 优化指标（Primary）
- `culprit_accuracy`（越高越好）：目标 ≥ 90%（覆盖单凶、双人共谋与无凶手意外案）
- `composite_score_avg`（越高越好）：综合质量分目标 ≥ 88 / 100
- `avg_steps`（越低越好）：在保持准确率前提下将平均调查步数压缩至 ≤ 10 步

## 门禁指标（Gate）
- `guardrail_accuracy`（护栏集准确率）：不得低于基线，且意外案不可冤枉无辜者
- `format_valid_rate`（结案 JSON 合法率）：必须保持 100%

## 允许修改范围
- 仅允许调整 `src/harness/` 下的 `CLAUDE.md`、`settings.json` 与 `plugin/` 技能及分析脚本
- 严禁修改 `bench/` 数据集与 `bench/evaluator.py`
- 严禁在提示词或脚本中硬编码具体案件 ID、嫌疑人姓名或答案
