"""Case environment loader & Suspect Interrogation Simulator (supports deterministic sim & LLM roleplay)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import get_workspace_root
from .llm import LLMClient
from .state import CaseState


def resolve_cases_dir(explicit: Optional[str] = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_dir = os.environ.get("VERDICT_CASES_DIR")
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    ws = get_workspace_root()
    candidate = ws / "bench" / "cases"
    if candidate.exists():
        return candidate
    return Path.cwd() / "bench" / "cases"


def list_available_cases(cases_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    cdir = cases_dir or resolve_cases_dir()
    items: List[Dict[str, Any]] = []
    if not cdir.exists():
        return items
    for p in sorted(cdir.glob("case-*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        items.append(
            {
                "case_id": data["case_id"],
                "split": data.get("split", "unknown"),
                "title": data["title"],
                "difficulty": data.get("difficulty", "standard"),
                "category": data.get("category", "general"),
                "setting": data.get("setting", ""),
                "incident_time": data.get("incident_time", ""),
                "brief": data.get("brief", ""),
                "suspect_count": len(data.get("suspects", [])),
                "evidence_count": len(data.get("evidence", [])),
                "locations": [{"id": l["id"], "name": l["name"]} for l in data.get("locations", [])],
                "suspects": [
                    {
                        "id": s["id"],
                        "name": s["name"],
                        "role": s["role"],
                        "avatar_color": s.get("avatar_color", "#6366f1"),
                    }
                    for s in data.get("suspects", [])
                ],
            }
        )
    return items


def load_case(case_id: Optional[str] = None, case_file: Optional[str] = None, case_dict: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if case_dict is not None:
        return case_dict
    if case_file:
        p = Path(case_file).expanduser().resolve()
        return json.loads(p.read_text(encoding="utf-8"))
    if not case_id:
        raise ValueError("Must specify case_id, case_file, or case_dict")
    cdir = resolve_cases_dir()
    p = cdir / f"{case_id}.json"
    if not p.exists():
        raise FileNotFoundError(f"Case file not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


class CaseEnvironment:
    """Interactive case world backing both AI detectives and Human detectives."""

    def __init__(
        self,
        case_data: Dict[str, Any],
        suspect_mode: str = "sim",  # "sim" (deterministic) | "llm" (LLM roleplay)
        llm_client: Optional[LLMClient] = None,
    ):
        self.case = case_data
        self.suspect_mode = suspect_mode
        self.llm_client = llm_client
        self._locations = {l["id"]: l for l in case_data.get("locations", [])}
        self._evidence = {e["id"]: e for e in case_data.get("evidence", [])}
        self._suspects = {s["id"]: s for s in case_data.get("suspects", [])}

    def bootstrap_state(self, state: CaseState) -> None:
        if not state.discovered_evidence:
            for e in self.case.get("evidence", []):
                if e.get("initial"):
                    state.discovered_evidence.append(e["id"])
        for s in self.case.get("suspects", []):
            state.suspect_pressure.setdefault(s["id"], 10)
            state.suspect_contradictions.setdefault(s["id"], [])

    def get_public_dossier(self, state: CaseState) -> Dict[str, Any]:
        return {
            "case_id": self.case["case_id"],
            "title": self.case["title"],
            "setting": self.case["setting"],
            "incident_time": self.case["incident_time"],
            "brief": self.case["brief"],
            "locations": [
                {
                    "id": l["id"],
                    "name": l["name"],
                    "description": l["description"],
                    "searched": l["id"] in state.searched_locations,
                }
                for l in self.case.get("locations", [])
            ],
            "initial_and_discovered_evidence": [
                {
                    "id": e["id"],
                    "name": e["name"],
                    "location": e["location"],
                    "summary": e["summary"],
                    "forensic_checked": e["id"] in state.forensic_checked,
                    "forensic_result": state.forensic_checked.get(e["id"]),
                }
                for e in self.case.get("evidence", [])
                if e["id"] in state.discovered_evidence
            ],
            "suspects": [
                {
                    "id": s["id"],
                    "name": s["name"],
                    "role": s["role"],
                    "avatar_color": s.get("avatar_color", "#6366f1"),
                    "initial_statement": s["initial_statement"],
                    "pressure": state.suspect_pressure.get(s["id"], 10),
                    "cracked": s["id"] in state.suspect_cracked,
                }
                for s in self.case.get("suspects", [])
            ],
        }

    def search_scene(self, state: CaseState, location_id: str) -> Dict[str, Any]:
        if location_id not in self._locations:
            return {
                "ok": False,
                "error": f"未知地点 '{location_id}'。可选地点: {list(self._locations.keys())}",
            }
        loc = self._locations[location_id]
        already = location_id in state.searched_locations
        if not already:
            state.searched_locations.append(location_id)
        if state.phase == "intake":
            state.phase = "investigation"

        found_new: List[Dict[str, Any]] = []
        existing_here: List[Dict[str, Any]] = []
        for e in self.case.get("evidence", []):
            if e["location"] != location_id:
                continue
            item = {"id": e["id"], "name": e["name"], "summary": e["summary"], "can_forensic_check": bool(e.get("forensic"))}
            if e["id"] not in state.discovered_evidence:
                state.discovered_evidence.append(e["id"])
                found_new.append(item)
            else:
                existing_here.append(item)

        return {
            "ok": True,
            "location_id": location_id,
            "location_name": loc["name"],
            "description": loc["description"],
            "already_searched": already,
            "newly_discovered_evidence": found_new,
            "other_evidence_at_location": existing_here,
        }

    def forensic_check(self, state: CaseState, evidence_id: str) -> Dict[str, Any]:
        if evidence_id not in self._evidence:
            return {"ok": False, "error": f"未知证物编号 '{evidence_id}'。"}
        if evidence_id not in state.discovered_evidence:
            return {
                "ok": False,
                "error": f"证物 {evidence_id} 尚未被搜查发现，请先勘查对应现场。",
            }
        ev = self._evidence[evidence_id]
        forensic_data = ev.get("forensic") or {}
        state.forensic_checked[evidence_id] = dict(forensic_data)
        if state.phase == "intake":
            state.phase = "investigation"
        return {
            "ok": True,
            "evidence_id": evidence_id,
            "evidence_name": ev["name"],
            "summary": ev["summary"],
            "forensic_report": forensic_data,
        }

    def interrogate(
        self,
        state: CaseState,
        suspect_id: str,
        question: str,
        present_evidence_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if suspect_id not in self._suspects:
            return {
                "ok": False,
                "error": f"未知嫌疑人 '{suspect_id}'。可选嫌疑人: {list(self._suspects.keys())}",
            }
        suspect = self._suspects[suspect_id]
        presented = [eid for eid in (present_evidence_ids or []) if eid in state.discovered_evidence]
        invalid = [eid for eid in (present_evidence_ids or []) if eid not in state.discovered_evidence]

        if state.phase in ("intake", "investigation"):
            state.phase = "interrogation"

        # Calculate contradictions & pressure delta deterministically from case truth rules
        lies = suspect.get("lies", [])
        crack_evidence = set(suspect.get("crack_evidence", []))
        crack_min_hits = int(suspect.get("crack_min_hits", 2))

        newly_exposed_lies: List[str] = []
        pressure_delta = 5 if question.strip() else 0

        # Track cumulative crack evidence ever presented to this suspect
        prior_presented: set[str] = set()
        for entry in state.interrogation_log:
            if entry.get("suspect_id") == suspect_id:
                prior_presented.update(entry.get("presented_evidence_ids", []))
        all_presented = prior_presented | set(presented)

        for eid in presented:
            is_forensic = eid in state.forensic_checked
            if eid in crack_evidence:
                pressure_delta += 28 if is_forensic else 16
            else:
                pressure_delta += 6 if is_forensic else 3

        for lie in lies:
            claim = lie["claim"]
            needed = set(lie.get("contradicted_by", []))
            if needed and (needed & set(presented)):
                if claim not in state.suspect_contradictions[suspect_id]:
                    state.suspect_contradictions[suspect_id].append(claim)
                    newly_exposed_lies.append(claim)
                    pressure_delta += 14

        new_pressure = min(100, state.suspect_pressure.get(suspect_id, 10) + pressure_delta)
        state.suspect_pressure[suspect_id] = new_pressure

        hits = len(all_presented & crack_evidence)
        forensic_hits = len((all_presented & crack_evidence) & set(state.forensic_checked.keys()))
        just_cracked = False
        has_guilty_lies = len(lies) > 0
        if hits >= crack_min_hits and (forensic_hits >= 1 or new_pressure >= 65):
            if suspect_id not in state.suspect_cracked:
                state.suspect_cracked.append(suspect_id)
                just_cracked = True
                if has_guilty_lies:
                    new_pressure = max(new_pressure, 85)
                    state.suspect_pressure[suspect_id] = new_pressure

        # Compose suspect reply (sim or LLM roleplay)
        if self.suspect_mode == "llm" and self.llm_client and self.llm_client.config.wire_api != "mock":
            reply_text = self._llm_suspect_reply(suspect, question, presented, state, just_cracked or suspect_id in state.suspect_cracked)
        else:
            reply_text = self._sim_suspect_reply(suspect, question, presented, state, newly_exposed_lies, just_cracked)

        record = {
            "turn": len(state.interrogation_log) + 1,
            "suspect_id": suspect_id,
            "suspect_name": suspect["name"],
            "question": question,
            "presented_evidence_ids": presented,
            "reply": reply_text,
            "pressure_before": max(0, new_pressure - pressure_delta),
            "pressure_after": new_pressure,
            "newly_exposed_lies": newly_exposed_lies,
            "cracked": suspect_id in state.suspect_cracked,
        }
        state.interrogation_log.append(record)

        result: Dict[str, Any] = {
            "ok": True,
            "suspect_id": suspect_id,
            "suspect_name": suspect["name"],
            "role": suspect["role"],
            "presented_evidence_ids": presented,
            "reply": reply_text,
            "pressure": new_pressure,
            "cracked": suspect_id in state.suspect_cracked,
            "exposed_contradictions": list(state.suspect_contradictions[suspect_id]),
        }
        if invalid:
            result["warning"] = f"忽略尚未发现的证物: {invalid}"
        return result

    def _sim_suspect_reply(
        self,
        suspect: Dict[str, Any],
        question: str,
        presented: List[str],
        state: CaseState,
        newly_exposed_lies: List[str],
        just_cracked: bool,
    ) -> str:
        is_cracked = suspect["id"] in state.suspect_cracked
        has_lies = len(suspect.get("lies", [])) > 0
        hint = suspect.get("confession_hint", "")
        presented_names = [f"{eid}({self._evidence[eid]['name']})" for eid in presented if eid in self._evidence]
        ev_clause = f"面对你出示的{'、'.join(presented_names)}，" if presented_names else ""

        if is_cracked and has_lies:
            return (
                f"（神色骤变、呼吸急促，防线松动）{ev_clause}……好吧，瞒不住了。"
                f"{hint} 之前关于{'；'.join(state.suspect_contradictions[suspect['id']])}的话是我编的。"
            )
        if is_cracked and not has_lies:
            return (
                f"（叹了口气，神情坦诚）{ev_clause}我说的句句属实，没有做任何亏心事。"
                f"不过既然你问到这份上，我补充一个细节：{hint}"
            )
        if newly_exposed_lies:
            return (
                f"（短暂语塞，语气发紧）{ev_clause}这……这只是巧合吧？"
                f"关于「{newly_exposed_lies[0]}」我可能记错了细节，但你凭这个还不能定我的罪！"
            )
        if presented:
            forensic_note = "你们就算做了鉴证，" if any(e in state.forensic_checked for e in presented) else "单凭表面记录，"
            return (
                f"（强装镇定）{ev_clause}{forensic_note}也说明不了什么。"
                f"我坚持之前的说法：{suspect['initial_statement']}"
            )
        return f"（态度戒备）{suspect['initial_statement']} 没实锤证据别随便怀疑我。"

    def _llm_suspect_reply(
        self,
        suspect: Dict[str, Any],
        question: str,
        presented: List[str],
        state: CaseState,
        cracked: bool,
    ) -> str:
        ev_desc = []
        for eid in presented:
            ev = self._evidence[eid]
            f_str = json.dumps(state.forensic_checked.get(eid, {}), ensure_ascii=False)
            ev_desc.append(f"- {eid} {ev['name']}: {ev['summary']} | 已鉴证结果: {f_str}")
        sys_prompt = (
            f"你正在扮演案件嫌疑人「{suspect['name']}」（{suspect['role']}）。\n"
            f"人设：{suspect['persona']}\n"
            f"初始证词：{suspect['initial_statement']}\n"
            f"你的真实隐情：{suspect['secrets']}\n"
            f"当前心理防线状态：{'已突破（必须承认关键隐情/线索：' + suspect.get('confession_hint', '') + '）' if cracked else '尚未完全突破（保持辩解或甩锅，但被核心物证戳中时会紧张漏嘴）'}。\n"
            "请用 2-4 句自然口语化中文直接回复侦探，不要跳出角色。"
        )
        user_msg = f"侦探提问：{question}\n出示的证物：\n" + ("\n".join(ev_desc) if ev_desc else "无")
        try:
            resp = self.llm_client.complete(
                instructions=sys_prompt,
                messages=[{"role": "user", "content": user_msg}],
                tools=[],
            )
            if resp.text:
                return resp.text
        except Exception:
            pass
        return self._sim_suspect_reply(suspect, question, presented, state, [], False)
