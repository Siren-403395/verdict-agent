"""Zero-dependency ThreadingHTTPServer powering Verdict Agent Web GUI (SSE live watch, human play, PK replay)."""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import APP_NAME, __version__
from .config import get_package_root, get_workspace_root, load_harness_config, load_model_config
from .engine import InvestigationEngine
from .environment import CaseEnvironment, list_available_cases, load_case
from .llm import LLMClient
from .state import CaseState
from .tools import ToolGateway


def _load_evaluator():
    bench_dir = get_workspace_root() / "bench"
    if bench_dir.exists() and str(bench_dir) not in sys.path:
        sys.path.insert(0, str(bench_dir))
    try:
        import evaluator  # type: ignore
        return evaluator
    except Exception:
        return None


class HumanSessionStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def create(self, case_id: str, suspect_mode: str = "sim") -> Dict[str, Any]:
        case_data = load_case(case_id=case_id)
        model_cfg = load_model_config(use_mock=(suspect_mode != "llm"))
        llm = LLMClient(model_cfg) if suspect_mode == "llm" else None
        env = CaseEnvironment(case_data, suspect_mode=suspect_mode, llm_client=llm)
        harness = load_harness_config()
        gateway = ToolGateway(env, harness)
        sid = f"human_{uuid.uuid4().hex[:10]}"
        state = CaseState(session_id=sid, case_id=case_data["case_id"], case_title=case_data["title"])
        env.bootstrap_state(state)
        with self._lock:
            self._sessions[sid] = {
                "state": state,
                "env": env,
                "gateway": gateway,
                "case_data": case_data,
                "started_at": time.monotonic(),
            }
        return {
            "session_id": sid,
            "dossier": env.get_public_dossier(state),
            "state": state.snapshot_summary(),
            "interrogation_log": state.interrogation_log,
        }

    def get(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._sessions.get(session_id)


HUMAN_STORE = HumanSessionStore()


def _list_runs(runs_dir: Path) -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    if not runs_dir.exists():
        return items
    for p in sorted(runs_dir.glob("*.json"), reverse=True):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict) or "events" not in data:
            continue
        ev = data.get("evaluation") or {}
        items.append(
            {
                "run_id": data.get("run_id", p.stem),
                "filename": p.name,
                "tag": data.get("tag", "run"),
                "case_id": data.get("case_id", ""),
                "case_title": data.get("case_title", ""),
                "case_split": data.get("case_split", "unknown"),
                "model": data.get("model", ""),
                "created_at": data.get("created_at", ""),
                "duration_ms": data.get("duration_ms", 0),
                "steps": (data.get("final_state") or {}).get("step", 0),
                "total_tokens": (data.get("metrics") or {}).get("total_tokens", 0),
                "verdict": data.get("verdict"),
                "evaluation": ev,
            }
        )
    return items


def create_handler(default_suspect_mode: str = "sim"):
    pkg_root = get_package_root()
    ws_root = get_workspace_root()
    web_root = pkg_root / "web"
    runs_dir = ws_root / "runs"

    class VerdictHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:
            # Quiet standard stderr noise unless debugging
            pass

        def _send_json(self, payload: Any, status: int = 200) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or 0)
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                return json.loads(raw.decode("utf-8"))
            except json.JSONDecodeError:
                return {}

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            qs = urllib.parse.parse_qs(parsed.query)

            if path == "/" or path == "/index.html":
                idx = web_root / "index.html"
                if not idx.exists():
                    self._send_json({"error": "index.html not found"}, 404)
                    return
                data = idx.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            if path == "/api/health":
                model_cfg = load_model_config()
                harness = load_harness_config()
                self._send_json(
                    {
                        "ok": True,
                        "app": APP_NAME,
                        "version": __version__,
                        "default_model": model_cfg.model,
                        "wire_api": model_cfg.wire_api,
                        "has_api_key": bool(model_cfg.api_key),
                        "default_suspect_mode": default_suspect_mode,
                        "harness_sources": harness.override_sources,
                        "skills": [s["name"] for s in harness.skills],
                    }
                )
                return

            if path == "/api/cases":
                self._send_json({"cases": list_available_cases()})
                return

            if path.startswith("/api/cases/"):
                case_id = path.split("/api/cases/", 1)[1].strip("/")
                try:
                    cdata = load_case(case_id=case_id)
                except FileNotFoundError:
                    self._send_json({"error": f"Case not found: {case_id}"}, 404)
                    return
                env = CaseEnvironment(cdata, suspect_mode=default_suspect_mode)
                st = CaseState(session_id="preview", case_id=cdata["case_id"], case_title=cdata["title"])
                env.bootstrap_state(st)
                self._send_json({"dossier": env.get_public_dossier(st), "meta": {"split": cdata.get("split"), "difficulty": cdata.get("difficulty"), "category": cdata.get("category")}})
                return

            if path == "/api/runs":
                self._send_json({"runs": _list_runs(runs_dir)})
                return

            if path.startswith("/api/runs/"):
                run_id = path.split("/api/runs/", 1)[1].strip("/")
                target = runs_dir / (run_id if run_id.endswith(".json") else f"{run_id}.json")
                if not target.exists():
                    self._send_json({"error": "Run not found"}, 404)
                    return
                data = json.loads(target.read_text(encoding="utf-8"))
                self._send_json(data)
                return

            if path == "/api/stream-investigate":
                case_id = (qs.get("case_id") or ["case-001"])[0]
                suspect_mode = (qs.get("suspect_mode") or [default_suspect_mode])[0]
                use_mock = (qs.get("mock") or ["0"])[0] == "1"
                tag = (qs.get("tag") or ["live-gui"])[0]
                model_override = (qs.get("model") or [None])[0]

                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()

                def send_sse(event_type: str, data_obj: Dict[str, Any]) -> None:
                    chunk = f"event: {event_type}\ndata: {json.dumps(data_obj, ensure_ascii=False)}\n\n".encode("utf-8")
                    self.wfile.write(chunk)
                    self.wfile.flush()

                try:
                    cdata = load_case(case_id=case_id)
                    harness = load_harness_config()
                    model_cfg = load_model_config(model_override=model_override, use_mock=use_mock)
                    if not use_mock and not model_cfg.api_key:
                        # Graceful fallback notice if no live key configured
                        send_sse("notice", {"message": "未检测到模型 API Key，自动回退到离线演示模式（Mock 侦探）。可通过 VERDICT_USE_LOCAL_GATEWAY=1 或 VERDICT_API_KEY 启用真实模型。"})
                        model_cfg = load_model_config(use_mock=True)

                    engine = InvestigationEngine(harness=harness, model_config=model_cfg, suspect_mode=suspect_mode)

                    def on_ev(ev: Dict[str, Any]) -> None:
                        send_sse(ev.get("type", "message"), ev)

                    out = engine.run_case(
                        case_data=cdata,
                        on_event=on_ev,
                        save_run=True,
                        runs_dir=runs_dir,
                        tag=tag,
                    )
                    # Score automatically if bench evaluator available
                    ev_mod = _load_evaluator()
                    score_obj = None
                    if ev_mod is not None:
                        gt_map = ev_mod.load_ground_truth()
                        if case_id in gt_map:
                            score_obj = ev_mod.score_verdict(
                                verdict=out["verdict"],
                                gt=gt_map[case_id],
                                metrics=out["metrics"],
                                steps=out["steps"],
                                duration_ms=out["duration_ms"],
                            )
                            if out.get("run_path"):
                                rp = Path(out["run_path"])
                                if rp.exists():
                                    art = json.loads(rp.read_text(encoding="utf-8"))
                                    art["evaluation"] = score_obj
                                    rp.write_text(json.dumps(art, ensure_ascii=False, indent=2), encoding="utf-8")
                    send_sse(
                        "evaluation",
                        {
                            "evaluation": score_obj,
                            "run_id": Path(out["run_path"]).stem if out.get("run_path") else None,
                        },
                    )
                    send_sse("done", {"ok": True})
                except Exception as exc:
                    try:
                        send_sse("error", {"error": str(exc)})
                    except Exception:
                        pass
                return

            self._send_json({"error": f"Not found: {path}"}, 404)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            body = self._read_json_body()

            if path == "/api/human/start":
                case_id = str(body.get("case_id", "case-001"))
                suspect_mode = str(body.get("suspect_mode", default_suspect_mode))
                try:
                    data = HUMAN_STORE.create(case_id=case_id, suspect_mode=suspect_mode)
                except Exception as exc:
                    self._send_json({"error": str(exc)}, 400)
                    return
                self._send_json(data)
                return

            if path == "/api/human/action":
                sid = str(body.get("session_id", ""))
                action = str(body.get("action", ""))
                args = body.get("arguments") or {}
                sess = HUMAN_STORE.get(sid)
                if not sess:
                    self._send_json({"error": "Session not found"}, 404)
                    return
                state: CaseState = sess["state"]
                env: CaseEnvironment = sess["env"]
                gateway: ToolGateway = sess["gateway"]
                state.step += 1
                res = gateway.execute(state, action, args)
                evaluation = None
                if action == "submit_verdict" and res.get("ok"):
                    ev_mod = _load_evaluator()
                    if ev_mod is not None:
                        gt_map = ev_mod.load_ground_truth()
                        if state.case_id in gt_map:
                            dur_ms = int((time.monotonic() - sess["started_at"]) * 1000)
                            evaluation = ev_mod.score_verdict(
                                verdict=state.verdict,
                                gt=gt_map[state.case_id],
                                metrics=state.metrics,
                                steps=state.step,
                                duration_ms=dur_ms,
                            )
                            evaluation["ground_truth_summary"] = {
                                "culprit_id": gt_map[state.case_id]["culprit_id"],
                                "culprit_name": gt_map[state.case_id]["culprit_name"],
                                "core_contradictions": gt_map[state.case_id].get("core_contradictions", []),
                            }
                self._send_json(
                    {
                        "result": res,
                        "dossier": env.get_public_dossier(state),
                        "state": state.snapshot_summary(),
                        "interrogation_log": state.interrogation_log,
                        "evaluation": evaluation,
                    }
                )
                return

            self._send_json({"error": f"Not found: {path}"}, 404)

    return VerdictHandler


def run_server(host: str = "127.0.0.1", port: int = 8765, default_suspect_mode: str = "sim") -> None:
    handler = create_handler(default_suspect_mode=default_suspect_mode)
    server = ThreadingHTTPServer((host, port), handler)
    print(f"Verdict Agent GUI server listening at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
