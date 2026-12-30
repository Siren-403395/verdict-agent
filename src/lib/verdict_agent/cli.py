"""Command-line interface fulfilling Fornax Contracts #1 and #2."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from . import APP_NAME, __version__
from .config import load_harness_config, load_model_config
from .engine import InvestigationEngine
from .environment import list_available_cases, load_case


def _read_stdin_payload() -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    if sys.stdin is None or sys.stdin.isatty():
        return None, None
    raw = sys.stdin.read().strip()
    if not raw:
        return None, None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed, None
    except json.JSONDecodeError:
        pass
    return None, raw


def _cmd_run(args: argparse.Namespace) -> int:
    stdin_obj, stdin_text = _read_stdin_payload()

    case_id = args.case_id
    case_file = args.case_file
    case_dict: Optional[Dict[str, Any]] = None
    user_prompt = args.prompt or stdin_text
    suspect_mode = args.suspect_mode

    if stdin_obj:
        if "locations" in stdin_obj and "suspects" in stdin_obj and "evidence" in stdin_obj:
            case_dict = stdin_obj
        else:
            case_id = case_id or stdin_obj.get("case_id")
            case_file = case_file or stdin_obj.get("case_file")
            if isinstance(stdin_obj.get("case"), dict):
                case_dict = stdin_obj["case"]
            user_prompt = user_prompt or stdin_obj.get("prompt") or stdin_obj.get("instruction")
            suspect_mode = suspect_mode or stdin_obj.get("suspect_mode")

    if args.resume and not (case_id or case_file or case_dict):
        from .state import load_checkpoint
        prev = load_checkpoint(args.resume)
        case_id = prev.case_id

    if not (case_id or case_file or case_dict):
        case_id = "case-001"

    case_data = load_case(case_id=case_id, case_file=case_file, case_dict=case_dict)
    harness = load_harness_config(
        system_prompt_file=args.system_prompt,
        plugin_dirs_override=args.plugin_dir,
        settings_file=args.settings,
    )
    model_cfg = load_model_config(
        model_override=args.model,
        wire_api_override=args.wire_api,
        use_mock=args.mock,
    )
    engine = InvestigationEngine(
        harness=harness,
        model_config=model_cfg,
        suspect_mode=suspect_mode,
    )

    stream_mode = args.output_format == "stream-json"

    def on_event(ev: Dict[str, Any]) -> None:
        if stream_mode:
            sys.stdout.write(json.dumps(ev, ensure_ascii=False) + "\n")
            sys.stdout.flush()

    out = engine.run_case(
        case_data=case_data,
        user_prompt=user_prompt,
        resume_session_id=args.resume,
        max_steps_override=args.max_steps,
        on_event=on_event,
        save_run=args.save_run,
        runs_dir=Path(args.runs_dir) if args.runs_dir else None,
        tag=args.tag,
    )

    if args.output_format == "json":
        sys.stdout.write(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
        sys.stdout.flush()
    elif args.output_format == "text":
        v = out["verdict"]
        print(f"[{out['case_id']}] 结案结论: {v['culprit_name']} ({v['culprit_id']})")
        print(f"关键物证: {', '.join(v.get('key_evidence_ids', []))}")
        print(f"推理说明: {v.get('reasoning', '')}")
        print(f"步数: {out['steps']} | Tokens: {out['metrics']['total_tokens']} | 耗时: {out['duration_ms']}ms")

    return 0


def _cmd_cases(args: argparse.Namespace) -> int:
    cases = list_available_cases(Path(args.cases_dir) if args.cases_dir else None)
    if args.split:
        cases = [c for c in cases if c["split"] == args.split]
    if args.json:
        print(json.dumps(cases, ensure_ascii=False, indent=2))
    else:
        for c in cases:
            print(f"{c['case_id']}  [{c['split']:9s}]  ({c['difficulty']:8s})  {c['title']}  - {c['category']}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    from .server import run_server
    run_server(host=args.host, port=args.port, default_suspect_mode=args.suspect_mode)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=APP_NAME, description="Verdict Agent — 业务级探案审讯智能体")
    parser.add_argument("--version", action="store_true", help="打印 SemVer 版本号并退出")

    sub = parser.add_subparsers(dest="command")

    p_run = sub.add_parser("run", help="执行单次案件调查（支持 Fornax Eval Runtime stream-json 协议）")
    p_run.add_argument("--case-id", help="案件 ID（如 case-001）")
    p_run.add_argument("--case-file", help="自定义案件 JSON 路径")
    p_run.add_argument("--prompt", help="附加任务指令")
    p_run.add_argument("--output-format", choices=["stream-json", "json", "text"], default="stream-json")
    p_run.add_argument("--resume", help="从已有 session_id 检查点恢复执行")
    p_run.add_argument("--model", help="模型名称（覆盖 FORNAX_AGENT_MODEL）")
    p_run.add_argument("--wire-api", choices=["responses", "chat_completions"], help="API 协议格式")
    p_run.add_argument("--suspect-mode", choices=["sim", "llm"], help="嫌疑人驱动模式：sim（确定性）或 llm（角色扮演）")
    p_run.add_argument("--max-steps", type=int, help="最大步数预算")
    p_run.add_argument("--system-prompt", help="覆盖系统提示词文件路径")
    p_run.add_argument("--plugin-dir", action="append", help="覆盖插件目录（可多次传入）")
    p_run.add_argument("--settings", help="覆盖运行时 settings.json 路径")
    p_run.add_argument("--save-run", action="store_true", help="保存可回放的 run 产物到 runs/")
    p_run.add_argument("--runs-dir", help="指定 run 产物保存目录")
    p_run.add_argument("--tag", default="cli", help="本次运行的标签（如 v0、v1）")
    p_run.add_argument("--mock", action="store_true", help="使用内置离线 Mock 侦探（用于冒烟测试）")
    p_run.set_defaults(func=_cmd_run)

    p_cases = sub.add_parser("cases", help="列出可用案件清单")
    p_cases.add_argument("--cases-dir", help="案件目录路径")
    p_cases.add_argument("--split", choices=["train", "test", "guardrail"], help="按数据集划分筛选")
    p_cases.add_argument("--json", action="store_true", help="输出 JSON 格式")
    p_cases.set_defaults(func=_cmd_cases)

    p_serve = sub.add_parser("serve", help="启动暗黑档案室 Web GUI 与 API 服务")
    p_serve.add_argument("--host", default="127.0.0.1", help="监听地址")
    p_serve.add_argument("--port", type=int, default=8765, help="监听端口")
    p_serve.add_argument("--suspect-mode", choices=["sim", "llm"], default="sim", help="默认嫌疑人模式")
    p_serve.set_defaults(func=_cmd_serve)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.version:
        print(f"{APP_NAME} {__version__}")
        return 0
    if not args.command:
        parser.print_help()
        return 0
    return int(args.func(args))
