"""Explicit CaseState state machine, checkpoint persistence (--resume), and context compaction."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_sessions_dir() -> Path:
    candidates = []
    if os.environ.get("VERDICT_SESSIONS_DIR"):
        candidates.append(Path(os.environ["VERDICT_SESSIONS_DIR"]).expanduser().resolve())
    if os.environ.get("VERDICT_AGENT_HOME"):
        candidates.append(Path(os.environ["VERDICT_AGENT_HOME"]).expanduser().resolve() / "sessions")
    candidates.append(Path.home() / ".verdict-agent" / "sessions")
    candidates.append(Path("/tmp/verdict-agent-sessions"))
    for p in candidates:
        try:
            p.mkdir(parents=True, exist_ok=True)
            probe = p / ".write_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            return p
        except OSError:
            continue
    raise PermissionError("Unable to create a writable sessions directory")


@dataclass
class CaseState:
    session_id: str
    case_id: str
    case_title: str
    phase: str = "intake"  # intake -> investigation -> interrogation -> synthesis -> verdict
    step: int = 0
    max_steps: int = 18
    searched_locations: List[str] = field(default_factory=list)
    discovered_evidence: List[str] = field(default_factory=list)
    forensic_checked: Dict[str, Dict[str, str]] = field(default_factory=dict)
    interrogation_log: List[Dict[str, Any]] = field(default_factory=list)
    suspect_pressure: Dict[str, int] = field(default_factory=dict)
    suspect_cracked: List[str] = field(default_factory=list)
    suspect_contradictions: Dict[str, List[str]] = field(default_factory=dict)
    board_analyses: List[Dict[str, Any]] = field(default_factory=list)
    verdict: Optional[Dict[str, Any]] = None
    messages: List[Dict[str, Any]] = field(default_factory=list)
    events: List[Dict[str, Any]] = field(default_factory=list)
    metrics: Dict[str, Any] = field(
        default_factory=lambda: {
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "llm_calls": 0,
            "tool_calls": 0,
            "latency_ms_total": 0,
            "compactions": 0,
        }
    )
    harness_meta: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=_now_iso)
    updated_at: str = field(default_factory=_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CaseState":
        return cls(**data)

    def snapshot_summary(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "case_id": self.case_id,
            "phase": self.phase,
            "step": self.step,
            "max_steps": self.max_steps,
            "searched_locations": list(self.searched_locations),
            "discovered_evidence": list(self.discovered_evidence),
            "forensic_checked": sorted(self.forensic_checked.keys()),
            "suspect_pressure": dict(self.suspect_pressure),
            "suspect_cracked": list(self.suspect_cracked),
            "interrogation_turns": len(self.interrogation_log),
            "has_verdict": self.verdict is not None,
            "metrics": dict(self.metrics),
        }

    def compact_messages_if_needed(self, trigger_messages: int = 24, keep_recent: int = 10) -> bool:
        """Context compaction guardrail: summarize older turns into an authoritative CaseState digest."""
        if len(self.messages) <= trigger_messages:
            return False
        head = self.messages[:1]
        tail = self.messages[-keep_recent:]
        # Avoid breaking a tool_call / tool_result pair at the boundary
        while tail and tail[0].get("role") == "tool":
            tail = tail[1:]
        digest = {
            "role": "user",
            "content": (
                "[系统上下文压缩摘要 — 请严格以当前结构化案情板为准继续调查]\n"
                + json.dumps(
                    {
                        "searched_locations": self.searched_locations,
                        "discovered_evidence": self.discovered_evidence,
                        "forensic_checked": self.forensic_checked,
                        "suspect_pressure": self.suspect_pressure,
                        "suspect_cracked": self.suspect_cracked,
                        "suspect_contradictions": self.suspect_contradictions,
                        "recent_interrogations": self.interrogation_log[-4:],
                    },
                    ensure_ascii=False,
                )
            ),
        }
        self.messages = head + [digest] + tail
        self.metrics["compactions"] = int(self.metrics.get("compactions", 0)) + 1
        return True


def save_checkpoint(state: CaseState, sessions_dir: Optional[Path] = None) -> Path:
    sdir = sessions_dir or get_sessions_dir()
    sdir.mkdir(parents=True, exist_ok=True)
    state.updated_at = _now_iso()
    path = sdir / f"{state.session_id}.json"
    path.write_text(json.dumps(state.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_checkpoint(session_id: str, sessions_dir: Optional[Path] = None) -> CaseState:
    sdir = sessions_dir or get_sessions_dir()
    path = sdir / f"{session_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Checkpoint session not found: {session_id} ({path})")
    data = json.loads(path.read_text(encoding="utf-8"))
    return CaseState.from_dict(data)
