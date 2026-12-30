"""Core Think-Act-Observe Detective Engine emitting Fornax-compatible stream-json events."""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from . import __version__
from .config import HarnessConfig, ModelConfig, get_workspace_root, load_harness_config, load_model_config
from .environment import CaseEnvironment, load_case
from .llm import LLMClient, ToolCall
from .state import CaseState, load_checkpoint, save_checkpoint
from .tools import ToolGateway


EventCallback = Callable[[Dict[str, Any]], None]


def build_system_instructions(harness: HarnessConfig) -> str:
    blocks = [harness.system_prompt.strip()]
    if harness.skills:
        skill_lines = ["\n## 已加载调查技能（Progressive Disclosure Skills）"]
        for sk in harness.skills:
            skill_lines.append(f"### Skill: {sk['name']}")
            skill_lines.append(sk["content"].strip())
            for ref in sk.get("references", []):
                skill_lines.append(ref.strip())
        blocks.append("\n\n".join(skill_lines))
    return "\n\n".join(b for b in blocks if b)


def _extract_json_verdict_from_text(text: str, case_id: str) -> Optional[Dict[str, Any]]:
    if not text:
        return None
    m = re.search(r'\{[\s\S]*?"culprit_id"[\s\S]*?\}', text)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        if isinstance(obj, dict) and obj.get("culprit_id"):
            obj.setdefault("case_id", case_id)
            obj.setdefault("culprit_name", obj["culprit_id"])
            obj.setdefault("key_evidence_ids", [])
            obj.setdefault("contradictions", [])
            obj.setdefault("reasoning", text[:600])
            obj.setdefault("confidence", 0.7)
            return obj
    except json.JSONDecodeError:
        return None
    return None


def save_run_artifact(
    state: CaseState,
    case_data: Dict[str, Any],
    model_cfg: ModelConfig,
    harness: HarnessConfig,
    duration_ms: int,
    runs_dir: Optional[Path] = None,
    tag: str = "manual",
) -> Path:
    rdir = runs_dir or (get_workspace_root() / "runs")
    rdir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    run_id = f"{ts}_{state.case_id}_{tag}_{state.session_id[:8]}"
    artifact = {
        "run_id": run_id,
        "tag": tag,
        "agent_version": __version__,
        "session_id": state.session_id,
        "case_id": state.case_id,
        "case_title": state.case_title,
        "case_split": case_data.get("split", "unknown"),
        "model": model_cfg.model,
        "wire_api": model_cfg.wire_api,
        "harness_sources": harness.override_sources,
        "created_at": state.created_at,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "duration_ms": duration_ms,
        "metrics": state.metrics,
        "final_state": state.snapshot_summary(),
        "verdict": state.verdict,
        "interrogation_log": state.interrogation_log,
        "events": state.events,
    }
    path = rdir / f"{run_id}.json"
    path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


class InvestigationEngine:
    def __init__(
        self,
        harness: Optional[HarnessConfig] = None,
        model_config: Optional[ModelConfig] = None,
        suspect_mode: Optional[str] = None,
        llm_client: Optional[LLMClient] = None,
        sessions_dir: Optional[Path] = None,
    ):
        self.harness = harness or load_harness_config()
        self.model_config = model_config or load_model_config()
        self.llm = llm_client or LLMClient(self.model_config)
        self.suspect_mode = suspect_mode or str(self.harness.settings.get("suspect_mode_default", "sim"))
        self.sessions_dir = sessions_dir

    def run_case(
        self,
        case_data: Dict[str, Any],
        user_prompt: Optional[str] = None,
        resume_session_id: Optional[str] = None,
        max_steps_override: Optional[int] = None,
        on_event: Optional[EventCallback] = None,
        save_run: bool = False,
        runs_dir: Optional[Path] = None,
        tag: str = "run",
    ) -> Dict[str, Any]:
        t_start = time.monotonic()
        env = CaseEnvironment(case_data, suspect_mode=self.suspect_mode, llm_client=self.llm)
        gateway = ToolGateway(env, self.harness)
        instructions = build_system_instructions(self.harness)

        default_max_steps = int(self.harness.settings.get("max_steps", 16))
        compaction_trigger = int(self.harness.settings.get("compaction_trigger_messages", 26))

        if resume_session_id:
            state = load_checkpoint(resume_session_id, self.sessions_dir)
            if max_steps_override:
                state.max_steps = max_steps_override
            if user_prompt:
                state.messages.append({"role": "user", "content": user_prompt})
        else:
            session_id = f"sess_{uuid.uuid4().hex[:12]}"
            state = CaseState(
                session_id=session_id,
                case_id=case_data["case_id"],
                case_title=case_data["title"],
                max_steps=max_steps_override or default_max_steps,
                harness_meta={
                    "system_prompt_path": str(self.harness.system_prompt_path),
                    "override_sources": self.harness.override_sources,
                    "skills": [s["name"] for s in self.harness.skills],
                    "settings": self.harness.settings,
                },
            )
            env.bootstrap_state(state)
            dossier = env.get_public_dossier(state)
            opening = (
                f"你现在接手案件「{case_data['title']}」（ID: {case_data['case_id']}）。\n"
                f"事发地点：{case_data['setting']}｜事发时间：{case_data['incident_time']}\n"
                f"案情简报：{case_data['brief']}\n\n"
                f"初始卷宗摘要（JSON）：\n{json.dumps(dossier, ensure_ascii=False, indent=2)}\n\n"
            )
            if user_prompt:
                opening += f"补充任务指令：{user_prompt}\n\n"
            opening += "请按探案流程自主调用工具展开调查，查明真相后务必调用 submit_verdict 提交结构化结案报告。"
            state.messages.append({"role": "user", "content": opening})

        def emit(event: Dict[str, Any]) -> None:
            event.setdefault("timestamp", datetime.now(timezone.utc).isoformat())
            event.setdefault("session_id", state.session_id)
            state.events.append(event)
            if on_event:
                on_event(event)

        emit(
            {
                "type": "init",
                "agent": "verdict-agent",
                "version": __version__,
                "session_id": state.session_id,
                "case_id": state.case_id,
                "case_title": state.case_title,
                "model": self.model_config.model,
                "suspect_mode": self.suspect_mode,
                "resumed": bool(resume_session_id),
                "harness_sources": self.harness.override_sources,
                "dossier": env.get_public_dossier(state),
            }
        )

        # Save initial checkpoint immediately so --resume always works even if interrupted early
        save_checkpoint(state, self.sessions_dir)

        while state.step < state.max_steps and state.verdict is None:
            state.step += 1

            # Context compaction guardrail
            if state.compact_messages_if_needed(trigger_messages=compaction_trigger):
                emit(
                    {
                        "type": "system",
                        "subtype": "context_compaction",
                        "step": state.step,
                        "message": "对话上下文已触发结构化压缩，保留核心案情板与最近交互。",
                    }
                )

            # Budget warning near final step
            if state.step == state.max_steps - 1 and state.verdict is None:
                state.messages.append(
                    {
                        "role": "user",
                        "content": "【预算提醒】你只剩最后 2 步调查预算，请尽快综合现有证物与口供，调用 submit_verdict 提交最终结案结论。",
                    }
                )

            mock_state = {
                "step": state.step,
                "case": case_data,
                "searched_locations": state.searched_locations,
                "discovered_evidence": state.discovered_evidence,
                "forensic_done": list(state.forensic_checked.keys()),
                "interrogated_suspects": [x["suspect_id"] for x in state.interrogation_log],
                "suspect_pressure": state.suspect_pressure,
                "suspect_cracked": state.suspect_cracked,
                "suspect_contradictions": state.suspect_contradictions,
                "analyzed": len(state.board_analyses) > 0,
            }

            resp = self.llm.complete(
                instructions=instructions,
                messages=state.messages,
                tools=gateway.get_schemas(),
                mock_state=mock_state,
            )

            state.metrics["llm_calls"] += 1
            state.metrics["input_tokens"] += resp.input_tokens
            state.metrics["output_tokens"] += resp.output_tokens
            state.metrics["total_tokens"] += resp.total_tokens
            state.metrics["latency_ms_total"] += resp.latency_ms

            assistant_msg: Dict[str, Any] = {
                "role": "assistant",
                "content": resp.text,
            }
            if resp.tool_calls:
                assistant_msg["tool_calls"] = [
                    {"call_id": tc.call_id, "name": tc.name, "arguments": tc.arguments}
                    for tc in resp.tool_calls
                ]
            state.messages.append(assistant_msg)

            if resp.text:
                emit(
                    {
                        "type": "assistant",
                        "step": state.step,
                        "text": resp.text,
                        "usage": {
                            "input_tokens": resp.input_tokens,
                            "output_tokens": resp.output_tokens,
                            "total_tokens": resp.total_tokens,
                            "latency_ms": resp.latency_ms,
                        },
                    }
                )

            if not resp.tool_calls:
                # Try recovering JSON verdict if model wrote it as plain text
                recovered = _extract_json_verdict_from_text(resp.text, state.case_id)
                if recovered:
                    state.verdict = recovered
                    state.phase = "verdict"
                else:
                    state.messages.append(
                        {
                            "role": "user",
                            "content": "请不要仅停留在文字分析，继续调用调查工具，或如果证据已充分，请立即调用 submit_verdict 工具提交结构化结案判决。",
                        }
                    )
                save_checkpoint(state, self.sessions_dir)
                continue

            for tc in resp.tool_calls:
                state.metrics["tool_calls"] += 1
                emit(
                    {
                        "type": "tool_use",
                        "step": state.step,
                        "call_id": tc.call_id,
                        "name": tc.name,
                        "arguments": tc.arguments,
                    }
                )
                tool_out = gateway.execute(state, tc.name, tc.arguments)
                emit(
                    {
                        "type": "tool_result",
                        "step": state.step,
                        "call_id": tc.call_id,
                        "name": tc.name,
                        "output": tool_out,
                    }
                )
                state.messages.append(
                    {
                        "role": "tool",
                        "call_id": tc.call_id,
                        "name": tc.name,
                        "content": json.dumps(tool_out, ensure_ascii=False),
                    }
                )

            emit(
                {
                    "type": "state_update",
                    "step": state.step,
                    "state": state.snapshot_summary(),
                }
            )
            save_checkpoint(state, self.sessions_dir)

        # Fallback if step budget exhausted without verdict
        if state.verdict is None:
            state.verdict = {
                "case_id": state.case_id,
                "culprit_id": "UNRESOLVED",
                "culprit_name": "未能在步数预算内结案",
                "key_evidence_ids": list(state.discovered_evidence),
                "contradictions": [],
                "reasoning": "达到最大步数上限仍未调用 submit_verdict。",
                "confidence": 0.0,
            }
            state.phase = "verdict"
            save_checkpoint(state, self.sessions_dir)

        duration_ms = int((time.monotonic() - t_start) * 1000)
        result_json_str = json.dumps(state.verdict, ensure_ascii=False)
        final_event = {
            "type": "result",
            "session_id": state.session_id,
            "case_id": state.case_id,
            "result": result_json_str,
            "verdict": state.verdict,
            "metrics": state.metrics,
            "duration_ms": duration_ms,
            "steps": state.step,
        }
        emit(final_event)

        run_path: Optional[Path] = None
        if save_run:
            run_path = save_run_artifact(
                state=state,
                case_data=case_data,
                model_cfg=self.model_config,
                harness=self.harness,
                duration_ms=duration_ms,
                runs_dir=runs_dir,
                tag=tag,
            )

        return {
            "session_id": state.session_id,
            "case_id": state.case_id,
            "verdict": state.verdict,
            "result_text": result_json_str,
            "metrics": state.metrics,
            "duration_ms": duration_ms,
            "steps": state.step,
            "run_path": str(run_path) if run_path else None,
            "state": state.snapshot_summary(),
        }
