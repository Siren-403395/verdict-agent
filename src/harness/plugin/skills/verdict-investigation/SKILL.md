---
name: verdict-investigation
description: 结构化探案审讯与证据链核验工作流，支持调用 case_analyzer.py 做确定性交叉比对。
---

# 探案审讯调查流程（Baseline v0）

1. **现场摸排**：结合初始卷宗，优先勘查与案发现场或监控日志相关的地点，补齐物证。
2. **物证鉴证**：对存在疑点的物证执行 `forensic_check`，注意区分表面记录与鉴证揭示的深层事实。
3. **带证质询**：审讯嫌疑人时使用 `present_evidence_ids` 出示相关证物，观察心理压力与供词变化。
4. **案情复盘**：在结案前可调用 `analyze_case_board` 检查是否遗漏未勘查地点或未鉴证物证。
5. **严谨结案**：调用 `submit_verdict`，确保 `culprit_id`、`key_evidence_ids`、`contradictions` 和 `reasoning` 一致且无幻觉。
