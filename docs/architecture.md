# Verdict Agent Architecture

Verdict Agent is structured into **three isolated layers** aligned with modern production Agent engineering (Anthropic Harness Engineering, LangGraph/OpenAI Agents SDK state & checkpointing, MCP-style tool gateways) and **Fornax Eval Runtime / RSI** self-evolution requirements.

```text
verdict-agent/
├── src/                         # Layer 1: Shippable Business Agent Software (zero bench/GT leakage)
│   ├── agent.yaml               # Machine-readable package & contract manifest
│   ├── install.sh               # Standalone installer (VERDICT_AGENT_HOME / BIN_DIR)
│   ├── bin/verdict-agent        # CLI entrypoint (--version | run | serve | cases)
│   ├── lib/verdict_agent/
│   │   ├── config.py            # FORNAX_AGENT_* hot-swap + model/trace header resolution
│   │   ├── llm.py               # Stdlib HTTP client (/responses & /chat/completions) + mock mode
│   │   ├── state.py             # Explicit CaseState, JSON checkpoints (--resume), context compaction
│   │   ├── environment.py       # Interactive mystery world + deterministic sim / LLM suspect engine
│   │   ├── tools.py             # Typed Tool Gateway + Harness analyzer script bridge
│   │   ├── engine.py            # Think-Act-Observe engine emitting line-flushed stream-json
│   │   ├── server.py            # Stdlib ThreadingHTTPServer (SSE stream, Human API, PK replay)
│   │   └── cli.py               # CLI command dispatcher
│   ├── harness/                 # Evolvable Harness assets (ONLY directory RSI is allowed to mutate)
│   │   ├── CLAUDE.md            # Baseline v0 detective system prompt
│   │   ├── settings.json        # Runtime-safe step/compaction settings
│   │   └── plugin/skills/verdict-investigation/
│   │       ├── SKILL.md         # Investigation workflow skill
│   │       ├── references/methodology.md
│   │       └── scripts/case_analyzer.py
│   └── web/index.html           # Dark Noir Web GUI (zero-build single page)
├── bench/                       # Layer 2: Independent Evaluation Assets (never packaged into src/)
│   ├── cases/case-001..012.json # Sanitized runtime cases (train=6, test=3, guardrail=3)
│   ├── ground_truth.json        # Isolated answers & core contradiction rubrics
│   ├── evaluator.py             # Deterministic scorer (single / collusion / NONE accident)
│   └── run_eval.py              # Split evaluation runner with replay artifact saving
├── rsi-adapter/                 # Layer 3: Fornax Eval Runtime & RSI Contract Assets
│   ├── application_input_schema.json
│   ├── backflow_config.json
│   └── fornax-rsi-adapter-verdict-agent/
│       ├── SKILL.md
│       ├── goal.template.md
│       └── harness.template.md
├── tools/package_agent.py       # Content-addressed SHA-256 packager enforcing src/-only isolation
└── tests/test_contracts.py      # Unit tests for all 4 Fornax contracts & evaluator edge cases
```

## Four Fornax Eval Runtime / RSI Contracts

1. **Installable Package**: `bash src/install.sh` installs a self-contained runtime; `verdict-agent --version` outputs a single SemVer line (`verdict-agent 0.1.0`).
2. **Stream-JSON Eval Protocol**: `verdict-agent run --output-format stream-json` reads task JSON/prompt from `stdin` (or `--case-id` / `--case-file`), flushes newline-delimited JSON events (`init` with `session_id`, `assistant`, `tool_use`, `tool_result`, `state_update`, `result`), and resumes checkpoints via `--resume <session_id>`.
3. **Hot-Swappable Harness**: Reads `FORNAX_AGENT_SYSTEM_PROMPT_FILE`, `FORNAX_AGENT_PLUGIN_DIRS`, `FORNAX_AGENT_SETTINGS_FILE`, and `FORNAX_AGENT_MODEL` at runtime without reinstalling, while stripping forbidden runtime keys (`permissions`, `env`, `model`, `apiKeyHelper`, etc.).
4. **Trace Propagation**: Parses `FORNAX_TRACE_HEADERS` and injects every header into outgoing LLM HTTP requests.
