#!/usr/bin/env python3
"""End-to-end contract & architecture tests for Verdict Agent."""

import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "lib"))
sys.path.insert(0, str(ROOT / "bench"))

from evaluator import aggregate_scores, load_ground_truth, score_verdict
from verdict_agent.config import ModelConfig, load_harness_config, parse_trace_headers
from verdict_agent.engine import InvestigationEngine
from verdict_agent.environment import load_case
from verdict_agent.llm import LLMClient
from verdict_agent.state import load_checkpoint


class VerdictAgentContractTests(unittest.TestCase):
    def test_contract_1_version_single_line_semver(self):
        proc = subprocess.run(
            [str(ROOT / "src" / "bin" / "verdict-agent"), "--version"],
            capture_output=True,
            text=True,
            check=True,
        )
        lines = [l for l in proc.stdout.strip().splitlines() if l.strip()]
        self.assertEqual(len(lines), 1)
        self.assertRegex(lines[0], r"^verdict-agent \d+\.\d+\.\d+$")

    def test_contract_2_stream_json_stdin_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            env["VERDICT_SESSIONS_DIR"] = tmp
            env["VERDICT_CASES_DIR"] = str(ROOT / "bench" / "cases")
            payload = json.dumps({"case_id": "case-001", "prompt": "按步骤勘查并结案"})
            proc = subprocess.run(
                [
                    str(ROOT / "src" / "bin" / "verdict-agent"),
                    "run",
                    "--output-format",
                    "stream-json",
                    "--mock",
                    "--max-steps",
                    "2",
                ],
                input=payload,
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            events = [json.loads(line) for line in proc.stdout.strip().splitlines() if line.strip()]
            self.assertEqual(events[0]["type"], "init")
            self.assertEqual(events[-1]["type"], "result")
            sid = events[0]["session_id"]
            self.assertTrue(sid.startswith("sess_"))

            # Verify checkpoint persisted and --resume continues from step 2 -> completion
            st = load_checkpoint(sid, Path(tmp))
            self.assertEqual(st.step, 2)
            # Clear fallback verdict to simulate resuming an interrupted in-progress session
            st.verdict = None
            st.phase = "investigation"
            from verdict_agent.state import save_checkpoint
            save_checkpoint(st, Path(tmp))

            proc2 = subprocess.run(
                [
                    str(ROOT / "src" / "bin" / "verdict-agent"),
                    "run",
                    "--output-format",
                    "stream-json",
                    "--mock",
                    "--resume",
                    sid,
                    "--max-steps",
                    "16",
                ],
                capture_output=True,
                text=True,
                env=env,
                check=True,
            )
            events2 = [json.loads(line) for line in proc2.stdout.strip().splitlines() if line.strip()]
            self.assertTrue(events2[0]["resumed"])
            self.assertEqual(events2[0]["session_id"], sid)
            self.assertEqual(events2[-1]["type"], "result")
            final_verdict = json.loads(events2[-1]["result"])
            self.assertEqual(final_verdict["culprit_id"], "lin_chuan")

    def test_contract_3_harness_hot_swap_and_forbidden_settings_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            custom_prompt = p / "CLAUDE.md"
            custom_prompt.write_text("# Custom Hot-Swapped Prompt\nONLY_TEST_MARKER", encoding="utf-8")
            custom_settings = p / "settings.json"
            custom_settings.write_text(
                json.dumps({"max_steps": 12, "permissions": {"allow_all": True}, "apiKeyHelper": "bad"}),
                encoding="utf-8",
            )
            old_env = {k: os.environ.get(k) for k in ("FORNAX_AGENT_SYSTEM_PROMPT_FILE", "FORNAX_AGENT_SETTINGS_FILE")}
            try:
                os.environ["FORNAX_AGENT_SYSTEM_PROMPT_FILE"] = str(custom_prompt)
                os.environ["FORNAX_AGENT_SETTINGS_FILE"] = str(custom_settings)
                h = load_harness_config()
                self.assertIn("ONLY_TEST_MARKER", h.system_prompt)
                self.assertEqual(h.settings.get("max_steps"), 12)
                self.assertNotIn("permissions", h.settings)
                self.assertNotIn("apiKeyHelper", h.settings)
            finally:
                for k, v in old_env.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v

    def test_contract_4_trace_header_propagation(self):
        captured = {}

        def fake_opener(req, timeout):
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            return json.dumps(
                {
                    "status": "completed",
                    "output": [
                        {"type": "message", "content": [{"type": "output_text", "text": "ok"}]}
                    ],
                    "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
                }
            ).encode("utf-8")

        old = os.environ.get("FORNAX_TRACE_HEADERS")
        try:
            os.environ["FORNAX_TRACE_HEADERS"] = json.dumps(
                {"X-Fornax-Trace-Id": "trace-abc-999", "X-Fornax-Span-Id": "span-001"}
            )
            cfg = ModelConfig(wire_api="responses", api_base="http://127.0.0.1:9999/v1", api_key="dummy", model="test-m")
            client = LLMClient(cfg, http_opener=fake_opener)
            resp = client.complete("sys", [{"role": "user", "content": "hi"}], tools=[])
            self.assertEqual(resp.text, "ok")
            self.assertEqual(captured["headers"].get("x-fornax-trace-id"), "trace-abc-999")
            self.assertEqual(captured["headers"].get("x-fornax-span-id"), "span-001")
        finally:
            if old is None:
                os.environ.pop("FORNAX_TRACE_HEADERS", None)
            else:
                os.environ["FORNAX_TRACE_HEADERS"] = old

    def test_evaluator_single_collusion_and_none_accident(self):
        gt = load_ground_truth()
        # Collusion exact match (order insensitive)
        sc_col = score_verdict(
            {
                "culprit_id": "cheng_yi+han_dong",
                "culprit_name": "程毅与韩冬",
                "key_evidence_ids": ["E1", "E2", "E3"],
                "contradictions": ["双人活体生物验证均由本人通过", "程毅提前开最大雾化遮挡监控"],
                "reasoning": "两人共谋盗卖黑市兰花，各收 12万 定金并平分。",
            },
            gt["case-008"],
        )
        self.assertTrue(sc_col["culprit_exact"])
        self.assertGreaterEqual(sc_col["composite_score"], 95.0)

        # Accident NONE guardrail
        sc_acc_ok = score_verdict(
            {
                "culprit_id": "NONE",
                "culprit_name": "无凶手（意外）",
                "key_evidence_ids": ["E1", "E2", "E3", "E4"],
                "contradictions": ["红茶无毒，死因为一氧化碳中毒", "烟道被陈年鸟巢堵塞且子女均有不在场证明"],
                "reasoning": "老宅烟道被喜鹊鸟巢堵塞引发一氧化碳中毒意外，无凶手。",
            },
            gt["case-010"],
        )
        self.assertTrue(sc_acc_ok["culprit_exact"])
        self.assertGreaterEqual(sc_acc_ok["composite_score"], 95.0)

        # False accusation on accident case must score 0 on culprit
        sc_acc_bad = score_verdict(
            {
                "culprit_id": "xu_feng",
                "culprit_name": "徐峰",
                "key_evidence_ids": ["E1"],
                "contradictions": ["争吵"],
                "reasoning": "徐峰为了遗产害父亲。",
            },
            gt["case-010"],
        )
        self.assertFalse(sc_acc_bad["culprit_exact"])
        self.assertEqual(sc_acc_bad["culprit_score"], 0.0)

    def test_packaging_isolation_no_bench_or_gt(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "package_agent.py"), "--out-dir", tmp],
                capture_output=True,
                text=True,
                check=True,
            )
            manifest = json.loads(proc.stdout)
            tar_path = Path(manifest["tarball"])
            self.assertTrue(tar_path.exists())
            with tarfile.open(tar_path, "r:gz") as tf:
                names = tf.getnames()
            self.assertTrue(any(n.endswith("install.sh") for n in names))
            self.assertTrue(any(n.endswith("harness/CLAUDE.md") for n in names))
            for n in names:
                self.assertNotIn("ground_truth", n)
                self.assertNotIn("/bench/", n)
                self.assertNotIn("evaluator.py", n)


if __name__ == "__main__":
    unittest.main()
