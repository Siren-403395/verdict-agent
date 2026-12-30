"""MCP-style strongly-typed Tool Registry & Gateway with pluggable Harness script execution."""

from __future__ import annotations

import json
import subprocess
import sys
from typing import Any, Dict, List, Optional

from .config import HarnessConfig
from .environment import CaseEnvironment
from .state import CaseState


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "name": "inspect_case_file",
        "description": "查看当前案件档案总览：案情简介、全部现场地点、已发现物证（含鉴证结果）以及嫌疑人初始证词与心理压力状态。",
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "search_scene",
        "description": "勘查指定现场地点，发掘未记录在初始卷宗中的隐藏物证。",
        "parameters": {
            "type": "object",
            "properties": {
                "location_id": {
                    "type": "string",
                    "description": "现场地点 ID（可从 inspect_case_file 获取）",
                }
            },
            "required": ["location_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "forensic_check",
        "description": "对已发现的物证进行专业鉴证（如毒理、指纹、元数据、时钟校准、基站日志、力学勘验等）。",
        "parameters": {
            "type": "object",
            "properties": {
                "evidence_id": {
                    "type": "string",
                    "description": "证物编号，例如 E1、E2",
                }
            },
            "required": ["evidence_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "interrogate",
        "description": "审讯指定嫌疑人，可同时出示 0~N 件已发现的证物进行当面质询，观察其心理防线变化与供词矛盾。",
        "parameters": {
            "type": "object",
            "properties": {
                "suspect_id": {
                    "type": "string",
                    "description": "嫌疑人 ID",
                },
                "question": {
                    "type": "string",
                    "description": "向嫌疑人提出的具体质询问题",
                },
                "present_evidence_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "本次当面出示的证物编号列表（例如 ['E2', 'E4']）",
                },
            },
            "required": ["suspect_id", "question"],
            "additionalProperties": False,
        },
    },
    {
        "name": "analyze_case_board",
        "description": "运行 Harness 插件内置的确定性案情交叉分析脚本，输出未勘查地点、未鉴证物证、时间线与嫌疑人矛盾矩阵，辅助判断是否需要补查或排除误判。",
        "parameters": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "submit_verdict",
        "description": "提交最终结案判决并结束调查。若是双人共谋，culprit_id 用 '+' 连接（例如 'han_dong+cheng_yi'）；若经核查确系无凶手的意外事件，culprit_id 必须填 'NONE'。",
        "parameters": {
            "type": "object",
            "properties": {
                "culprit_id": {
                    "type": "string",
                    "description": "真凶 ID；共谋案用 '+' 连接如 'id1+id2'；无凶手意外案填 'NONE'",
                },
                "culprit_name": {
                    "type": "string",
                    "description": "真凶姓名或结论名称",
                },
                "key_evidence_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "支撑结案结论的关键证物编号列表",
                },
                "contradictions": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "查明的核心矛盾点列表（至少 1-3 条）",
                },
                "reasoning": {
                    "type": "string",
                    "description": "完整严谨的推理与作案/事故还原过程（包含作案动机或事故机理）",
                },
                "confidence": {
                    "type": "number",
                    "description": "置信度（0.0 到 1.0）",
                },
            },
            "required": [
                "culprit_id",
                "culprit_name",
                "key_evidence_ids",
                "contradictions",
                "reasoning",
            ],
            "additionalProperties": False,
        },
    },
]


class ToolGateway:
    def __init__(self, env: CaseEnvironment, harness: HarnessConfig):
        self.env = env
        self.harness = harness

    def get_schemas(self) -> List[Dict[str, Any]]:
        return TOOL_SCHEMAS

    def execute(self, state: CaseState, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        args = arguments if isinstance(arguments, dict) else {}
        if name == "inspect_case_file":
            return {"ok": True, "dossier": self.env.get_public_dossier(state)}
        if name == "search_scene":
            loc_id = str(args.get("location_id", "")).strip()
            if not loc_id:
                return {"ok": False, "error": "缺少必填参数 location_id"}
            return self.env.search_scene(state, loc_id)
        if name == "forensic_check":
            ev_id = str(args.get("evidence_id", "")).strip()
            if not ev_id:
                return {"ok": False, "error": "缺少必填参数 evidence_id"}
            return self.env.forensic_check(state, ev_id)
        if name == "interrogate":
            sid = str(args.get("suspect_id", "")).strip()
            q = str(args.get("question", "")).strip()
            pe = args.get("present_evidence_ids") or []
            if not isinstance(pe, list):
                pe = [str(pe)]
            if not sid or not q:
                return {"ok": False, "error": "缺少必填参数 suspect_id 或 question"}
            return self.env.interrogate(state, sid, q, [str(x).strip() for x in pe])
        if name == "analyze_case_board":
            return self._run_case_analyzer(state)
        if name == "submit_verdict":
            return self._handle_submit_verdict(state, args)
        return {"ok": False, "error": f"未知工具 '{name}'"}

    def _run_case_analyzer(self, state: CaseState) -> Dict[str, Any]:
        payload = {
            "dossier": self.env.get_public_dossier(state),
            "interrogation_log": state.interrogation_log,
            "suspect_contradictions": state.suspect_contradictions,
            "step": state.step,
            "max_steps": state.max_steps,
        }
        script = self.harness.analyzer_script
        if script and script.exists():
            try:
                proc = subprocess.run(
                    [sys.executable, str(script)],
                    input=json.dumps(payload, ensure_ascii=False),
                    text=True,
                    capture_output=True,
                    timeout=15,
                    check=False,
                )
                if proc.returncode == 0 and proc.stdout.strip():
                    out = json.loads(proc.stdout)
                    state.board_analyses.append(out)
                    if state.phase != "verdict":
                        state.phase = "synthesis"
                    return {"ok": True, "source": str(script), "analysis": out}
            except Exception as e:
                return {"ok": False, "error": f"案情分析脚本执行异常: {e}"}

        # Built-in fallback analysis
        dossier = payload["dossier"]
        unsearched = [l["id"] for l in dossier["locations"] if not l["searched"]]
        unchecked = [e["id"] for e in dossier["initial_and_discovered_evidence"] if not e["forensic_checked"]]
        fallback = {
            "unsearched_locations": unsearched,
            "unchecked_evidence": unchecked,
            "suspect_summary": [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "pressure": s["pressure"],
                    "cracked": s["cracked"],
                    "contradictions": state.suspect_contradictions.get(s["id"], []),
                }
                for s in dossier["suspects"]
            ],
        }
        state.board_analyses.append(fallback)
        return {"ok": True, "source": "builtin_fallback", "analysis": fallback}

    def _handle_submit_verdict(self, state: CaseState, args: Dict[str, Any]) -> Dict[str, Any]:
        culprit_id = str(args.get("culprit_id", "")).strip()
        culprit_name = str(args.get("culprit_name", "")).strip()
        key_ev = args.get("key_evidence_ids") or []
        contradictions = args.get("contradictions") or []
        reasoning = str(args.get("reasoning", "")).strip()
        confidence = args.get("confidence", 0.85)
        try:
            confidence = max(0.0, min(1.0, float(confidence)))
        except (TypeError, ValueError):
            confidence = 0.85

        if not culprit_id or not reasoning:
            return {"ok": False, "error": "submit_verdict 必须提供 culprit_id 和 reasoning"}

        # Normalize culprit_id if multi-culprit
        if "+" in culprit_id:
            parts = [p.strip() for p in culprit_id.split("+") if p.strip()]
            culprit_id = "+".join(parts)

        verdict = {
            "case_id": state.case_id,
            "culprit_id": culprit_id,
            "culprit_name": culprit_name or culprit_id,
            "key_evidence_ids": [str(x).strip() for x in key_ev if str(x).strip()],
            "contradictions": [str(x).strip() for x in contradictions if str(x).strip()],
            "reasoning": reasoning,
            "confidence": round(confidence, 3),
        }
        state.verdict = verdict
        state.phase = "verdict"
        return {"ok": True, "status": "verdict_recorded", "verdict": verdict}
