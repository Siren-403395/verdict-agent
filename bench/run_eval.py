#!/usr/bin/env python3
"""Batch evaluation runner for Verdict Agent (train / test / guardrail / all) & Fornax RSI local eval."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "lib"))
sys.path.insert(0, str(ROOT / "bench"))

from evaluator import aggregate_scores, load_ground_truth, score_verdict
from verdict_agent.config import load_harness_config, load_model_config
from verdict_agent.engine import InvestigationEngine
from verdict_agent.environment import list_available_cases, load_case


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Verdict Agent benchmark evaluation")
    parser.add_argument("--split", choices=["train", "test", "guardrail", "all"], default="train")
    parser.add_argument("--cases", help="Comma-separated case IDs, e.g. case-001,case-008")
    parser.add_argument("--reps", type=int, default=1, help="Repetitions per case")
    parser.add_argument("--tag", default="eval", help="Tag for saved run artifacts")
    parser.add_argument("--suspect-mode", choices=["sim", "llm"], default="sim")
    parser.add_argument("--model", help="Override model name")
    parser.add_argument("--system-prompt", help="Override CLAUDE.md path")
    parser.add_argument("--plugin-dir", action="append", help="Override plugin dir")
    parser.add_argument("--settings", help="Override settings.json path")
    parser.add_argument("--mock", action="store_true", help="Use offline mock detective")
    parser.add_argument("--no-save-runs", action="store_true", help="Do not persist individual run JSON files")
    parser.add_argument("--output", help="Optional path to write summary JSON report")
    args = parser.parse_args()

    gt_map = load_ground_truth()
    all_cases = list_available_cases(ROOT / "bench" / "cases")
    if args.cases:
        wanted = {c.strip() for c in args.cases.split(",") if c.strip()}
        selected = [c for c in all_cases if c["case_id"] in wanted]
    elif args.split == "all":
        selected = all_cases
    else:
        selected = [c for c in all_cases if c["split"] == args.split]

    harness = load_harness_config(
        system_prompt_file=args.system_prompt,
        plugin_dirs_override=args.plugin_dir,
        settings_file=args.settings,
    )
    model_cfg = load_model_config(model_override=args.model, use_mock=args.mock)
    engine = InvestigationEngine(harness=harness, model_config=model_cfg, suspect_mode=args.suspect_mode)

    case_scores: List[Dict[str, Any]] = []
    run_paths: List[str] = []

    for cmeta in selected:
        cid = cmeta["case_id"]
        cdata = load_case(case_id=cid)
        for rep in range(1, args.reps + 1):
            run_tag = f"{args.tag}" if args.reps == 1 else f"{args.tag}-r{rep}"
            out = engine.run_case(
                case_data=cdata,
                save_run=not args.no_save_runs,
                runs_dir=ROOT / "runs",
                tag=run_tag,
            )
            sc = score_verdict(
                verdict=out["verdict"],
                gt=gt_map[cid],
                metrics=out["metrics"],
                steps=out["steps"],
                duration_ms=out["duration_ms"],
            )
            sc["rep"] = rep
            sc["run_path"] = out.get("run_path")
            # Attach score directly into saved run artifact for GUI display & PK diff
            if out.get("run_path"):
                rp = Path(out["run_path"])
                if rp.exists():
                    art = json.loads(rp.read_text(encoding="utf-8"))
                    art["evaluation"] = sc
                    rp.write_text(json.dumps(art, ensure_ascii=False, indent=2), encoding="utf-8")
                run_paths.append(out["run_path"])
            case_scores.append(sc)
            mark = "PASS" if sc["culprit_exact"] else "MISS"
            print(
                f"[{mark}] {cid} (r{rep}) | score={sc['composite_score']:5.1f} | "
                f"pred={sc['predicted_culprit']} vs gt={sc['expected_culprit']} | "
                f"evF1={sc['evidence_f1']:.2f} | steps={sc['steps']} | tok={sc['total_tokens']}",
                flush=True,
            )

    summary = aggregate_scores(case_scores)
    report: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "tag": args.tag,
        "split": args.split,
        "model": model_cfg.model,
        "suspect_mode": args.suspect_mode,
        "harness_sources": harness.override_sources,
        "summary": summary,
        "cases": case_scores,
        "run_paths": run_paths,
    }

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== AGGREGATE SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
