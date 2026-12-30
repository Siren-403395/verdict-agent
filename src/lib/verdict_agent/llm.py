"""Zero-dependency LLM client supporting /responses, /chat/completions, mock mode, and FORNAX_TRACE_HEADERS."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from .config import ModelConfig, parse_trace_headers


@dataclass
class ToolCall:
    call_id: str
    name: str
    arguments: Dict[str, Any]


@dataclass
class LLMResponse:
    text: str = ""
    tool_calls: List[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    latency_ms: int = 0
    raw_status: str = "completed"
    request_headers_sent: Dict[str, str] = field(default_factory=dict)


class LLMClient:
    def __init__(
        self,
        config: ModelConfig,
        http_opener: Optional[Callable[[urllib.request.Request, int], bytes]] = None,
    ):
        self.config = config
        self._http_opener = http_opener

    def _build_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "verdict-agent/0.1.0",
        }
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        headers.update(self.config.extra_headers)
        # Always re-check runtime FORNAX_TRACE_HEADERS to guarantee dynamic Contract #4 propagation
        headers.update(parse_trace_headers())
        return headers

    def _post_json(self, endpoint: str, payload: Dict[str, Any]) -> tuple[Dict[str, Any], Dict[str, str], int]:
        url = f"{self.config.api_base.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = self._build_headers()
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        t0 = time.monotonic()
        try:
            if self._http_opener is not None:
                raw_bytes = self._http_opener(req, self.config.timeout_sec)
            else:
                with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:
                    raw_bytes = resp.read()
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:800]
            except Exception:
                pass
            raise RuntimeError(f"LLM HTTP {e.code} at {url}: {body}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"LLM network error at {url}: {e}") from e
        latency_ms = int((time.monotonic() - t0) * 1000)
        parsed = json.loads(raw_bytes.decode("utf-8"))
        # Redact authorization in trace record
        safe_headers = {k: ("***" if k.lower() == "authorization" else v) for k, v in headers.items()}
        return parsed, safe_headers, latency_ms

    def complete(
        self,
        instructions: str,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        mock_state: Optional[Dict[str, Any]] = None,
    ) -> LLMResponse:
        if self.config.wire_api == "mock":
            return self._mock_complete(messages, tools or [], mock_state or {})
        if self.config.wire_api == "chat_completions":
            return self._call_chat_completions(instructions, messages, tools or [])
        return self._call_responses(instructions, messages, tools or [])

    def _call_responses(
        self,
        instructions: str,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> LLMResponse:
        input_items: List[Dict[str, Any]] = []
        for msg in messages:
            role = msg.get("role")
            if role == "user":
                input_items.append({"role": "user", "content": msg.get("content", "")})
            elif role == "assistant":
                text = msg.get("content")
                if text:
                    input_items.append({"role": "assistant", "content": text})
                for tc in msg.get("tool_calls", []):
                    input_items.append(
                        {
                            "type": "function_call",
                            "call_id": tc["call_id"],
                            "name": tc["name"],
                            "arguments": json.dumps(tc["arguments"], ensure_ascii=False),
                        }
                    )
            elif role == "tool":
                input_items.append(
                    {
                        "type": "function_call_output",
                        "call_id": msg["call_id"],
                        "output": msg.get("content", ""),
                    }
                )

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "instructions": instructions,
            "input": input_items,
            "max_output_tokens": self.config.max_output_tokens,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["parameters"],
                }
                for t in tools
            ]
            payload["tool_choice"] = "auto"

        parsed, safe_headers, latency_ms = self._post_json("responses", payload)
        text_parts: List[str] = []
        tool_calls: List[ToolCall] = []

        for item in parsed.get("output", []):
            itype = item.get("type")
            if itype == "message":
                for c in item.get("content", []):
                    if c.get("type") in ("output_text", "text") and c.get("text"):
                        text_parts.append(c["text"])
            elif itype == "function_call":
                raw_args = item.get("arguments", "{}")
                try:
                    args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                except json.JSONDecodeError:
                    args = {"_raw": raw_args}
                tool_calls.append(
                    ToolCall(
                        call_id=item.get("call_id") or item.get("id") or f"call_{len(tool_calls)+1}",
                        name=item.get("name", ""),
                        arguments=args,
                    )
                )

        if not text_parts and isinstance(parsed.get("output_text"), str):
            text_parts.append(parsed["output_text"])

        usage = parsed.get("usage", {}) or {}
        in_tok = int(usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0)
        out_tok = int(usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0)
        tot_tok = int(usage.get("total_tokens", in_tok + out_tok) or (in_tok + out_tok))
        return LLMResponse(
            text="\n".join(text_parts).strip(),
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=tot_tok,
            latency_ms=latency_ms,
            raw_status=str(parsed.get("status", "completed")),
            request_headers_sent=safe_headers,
        )

    def _call_chat_completions(
        self,
        instructions: str,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
    ) -> LLMResponse:
        chat_msgs: List[Dict[str, Any]] = [{"role": "system", "content": instructions}]
        for msg in messages:
            role = msg.get("role")
            if role == "user":
                chat_msgs.append({"role": "user", "content": msg.get("content", "")})
            elif role == "assistant":
                m: Dict[str, Any] = {"role": "assistant", "content": msg.get("content") or ""}
                if msg.get("tool_calls"):
                    m["tool_calls"] = [
                        {
                            "id": tc["call_id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["arguments"], ensure_ascii=False),
                            },
                        }
                        for tc in msg["tool_calls"]
                    ]
                chat_msgs.append(m)
            elif role == "tool":
                chat_msgs.append(
                    {
                        "role": "tool",
                        "tool_call_id": msg["call_id"],
                        "content": msg.get("content", ""),
                    }
                )

        payload: Dict[str, Any] = {
            "model": self.config.model,
            "messages": chat_msgs,
            "max_tokens": self.config.max_output_tokens,
            "temperature": self.config.temperature,
        }
        if tools:
            payload["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t["name"],
                        "description": t["description"],
                        "parameters": t["parameters"],
                    },
                }
                for t in tools
            ]
            payload["tool_choice"] = "auto"

        parsed, safe_headers, latency_ms = self._post_json("chat/completions", payload)
        choice = (parsed.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        text = (msg.get("content") or "").strip()
        tool_calls: List[ToolCall] = []
        for idx, tc in enumerate(msg.get("tool_calls") or []):
            fn = tc.get("function") or {}
            raw_args = fn.get("arguments", "{}")
            try:
                args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
            except json.JSONDecodeError:
                args = {"_raw": raw_args}
            tool_calls.append(
                ToolCall(
                    call_id=tc.get("id") or f"call_{idx+1}",
                    name=fn.get("name", ""),
                    arguments=args,
                )
            )
        usage = parsed.get("usage", {}) or {}
        in_tok = int(usage.get("prompt_tokens", 0) or 0)
        out_tok = int(usage.get("completion_tokens", 0) or 0)
        tot_tok = int(usage.get("total_tokens", in_tok + out_tok) or (in_tok + out_tok))
        return LLMResponse(
            text=text,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=tot_tok,
            latency_ms=latency_ms,
            raw_status=str(choice.get("finish_reason", "stop")),
            request_headers_sent=safe_headers,
        )

    def _mock_complete(
        self,
        messages: List[Dict[str, Any]],
        tools: List[Dict[str, Any]],
        mock_state: Dict[str, Any],
    ) -> LLMResponse:
        """Deterministic mock detective policy for unit tests & offline smoke verification."""
        step = int(mock_state.get("step", 0))
        case = mock_state.get("case", {})
        discovered = set(mock_state.get("discovered_evidence", []))
        forensic_done = set(mock_state.get("forensic_done", []))
        searched = set(mock_state.get("searched_locations", []))
        interrogated = set(mock_state.get("interrogated_suspects", []))

        # Step 1: search unsearched locations
        for loc in case.get("locations", []):
            if loc["id"] not in searched:
                return LLMResponse(
                    text=f"先勘查现场「{loc['name']}」，收集隐藏物证。",
                    tool_calls=[ToolCall(f"mock_call_{step}", "search_scene", {"location_id": loc["id"]})],
                    input_tokens=220,
                    output_tokens=45,
                    total_tokens=265,
                    latency_ms=8,
                )

        # Step 2: run forensic check on discovered evidence
        for ev in case.get("evidence", []):
            if ev["id"] in discovered and ev["id"] not in forensic_done:
                return LLMResponse(
                    text=f"对证物 {ev['id']}「{ev['name']}」进行鉴证核查。",
                    tool_calls=[ToolCall(f"mock_call_{step}", "forensic_check", {"evidence_id": ev["id"]})],
                    input_tokens=260,
                    output_tokens=45,
                    total_tokens=305,
                    latency_ms=8,
                )

        # Step 3: interrogate each suspect with top evidence
        for sus in case.get("suspects", []):
            if sus["id"] not in interrogated:
                ev_ids = sorted(discovered)
                return LLMResponse(
                    text=f"出示证物 {', '.join(ev_ids)} 质询嫌疑人 {sus['name']}。",
                    tool_calls=[
                        ToolCall(
                            f"mock_call_{step}",
                            "interrogate",
                            {
                                "suspect_id": sus["id"],
                                "question": "请你结合物证鉴证结果，解释你的时间线和异常点。",
                                "present_evidence_ids": ev_ids,
                            },
                        )
                    ],
                    input_tokens=310,
                    output_tokens=60,
                    total_tokens=370,
                    latency_ms=8,
                )

        # Step 4: analyze case board once
        if not mock_state.get("analyzed"):
            return LLMResponse(
                text="调用案件分析板交叉验证所有嫌疑人口供与物证。",
                tool_calls=[ToolCall(f"mock_call_{step}", "analyze_case_board", {})],
                input_tokens=340,
                output_tokens=40,
                total_tokens=380,
                latency_ms=8,
            )

        # Step 5: infer verdict from suspect contradictions & cracked state observed during session
        contradictions_map = mock_state.get("suspect_contradictions", {})
        cracked_list = mock_state.get("suspect_cracked", [])
        cracked = [sid for sid in cracked_list if contradictions_map.get(sid)]
        if not cracked:
            cracked = [sid for sid, lies in contradictions_map.items() if lies]
        if not cracked:
            # Check if any suspect has lies contradicted
            culprit_id = "NONE"
            culprit_name = "无凶手（意外事件）"
        elif len(cracked) >= 2:
            culprit_id = "+".join(sorted(cracked))
            names = [s["name"] for s in case.get("suspects", []) if s["id"] in cracked]
            culprit_name = "与".join(names) + "（共谋）"
        else:
            culprit_id = cracked[0]
            culprit_name = next((s["name"] for s in case.get("suspects", []) if s["id"] == culprit_id), culprit_id)

        key_ev = sorted(discovered)[:3]
        verdict_args = {
            "culprit_id": culprit_id,
            "culprit_name": culprit_name,
            "key_evidence_ids": key_ev,
            "contradictions": [
                "已通过现场搜查、物证鉴证与交叉质询锁定核心矛盾点。"
            ],
            "reasoning": f"结合全部鉴证记录与审讯突破情况，判定结论为 {culprit_name}（{culprit_id}）。",
            "confidence": 0.9,
        }
        return LLMResponse(
            text="证据链已经闭环，现在提交最终结案报告。",
            tool_calls=[ToolCall(f"mock_call_{step}", "submit_verdict", verdict_args)],
            input_tokens=380,
            output_tokens=110,
            total_tokens=490,
            latency_ms=8,
        )
