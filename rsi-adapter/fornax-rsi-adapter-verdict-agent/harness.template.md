# Harness 映射清单（harness.md）

| 资产类型 | 默认路径 | Fornax 热替换环境变量 |
| --- | --- | --- |
| System Prompt | `src/harness/CLAUDE.md` | `FORNAX_AGENT_SYSTEM_PROMPT_FILE` |
| Plugin / Skills | `src/harness/plugin` | `FORNAX_AGENT_PLUGIN_DIRS` |
| Runtime Settings | `src/harness/settings.json` | `FORNAX_AGENT_SETTINGS_FILE` |
| Model Override | CLI / Runtime default | `FORNAX_AGENT_MODEL` |
| Trace Propagation | HTTP Headers | `FORNAX_TRACE_HEADERS` |
