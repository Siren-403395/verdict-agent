# Changelog

All notable changes to **Verdict Agent** are documented in this file.

## [0.1.0] - 2026-12-30

### Added
- **Core Business Agent (`src/`)**: Zero-dependency Python 3.9+ runtime (`verdict-agent`) implementing Think-Act-Observe investigation loop, explicit `CaseState` state machine, per-turn JSON checkpointing (`--resume`), context compaction, and step budget guardrails.
- **Harness Engineering Layer (`src/harness/`)**: Cleanly separated baseline v0 `CLAUDE.md`, runtime-safe `settings.json`, and progressive-disclosure plugin (`verdict-investigation` skill + deterministic `case_analyzer.py` board cross-checker).
- **MCP-Style Tool Gateway**: Strongly-typed schema validation for `inspect_case_file`, `search_scene`, `forensic_check`, `interrogate`, `analyze_case_board`, and `submit_verdict`.
- **Dark Noir Web GUI (`src/web/index.html`)**: Three interactive modes — **AI Live Watch** (SSE streaming), **Human Detective Play** (interactive interrogation + instant grading), and **Dual-Screen PK Replay** (synchronized step scrubber & metric delta strip).
- **Anti-Overfitting Mystery Benchmark (`bench/`)**: 12 original detective cases split into `train` (6), `test` (3, including dual collusion `case-008`), and `guardrail` (3, including no-culprit accident `case-010` and red-herring trap `case-011`), with isolated `ground_truth.json` and deterministic multi-dimensional evaluator.
- **Fornax Eval Runtime & RSI Contracts (`rsi-adapter/`, `tools/package_agent.py`)**: Full compliance with all 4 platform contracts (`--version`, `run --output-format stream-json` + `--resume`, `FORNAX_AGENT_*` Harness hot-swap, `FORNAX_TRACE_HEADERS` propagation) plus content-addressed packaging that strictly excludes `bench/` and `ground_truth`.
