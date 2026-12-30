#!/usr/bin/env python3
"""Deterministic Case Board Analyzer invoked by analyze_case_board tool (evolvable by RSI)."""

import json
import sys


def analyze(payload: dict) -> dict:
    dossier = payload.get("dossier", {})
    contradictions_map = payload.get("suspect_contradictions", {})
    interrogation_log = payload.get("interrogation_log", [])

    locations = dossier.get("locations", [])
    evidence = dossier.get("initial_and_discovered_evidence", [])
    suspects = dossier.get("suspects", [])

    unsearched = [l["id"] for l in locations if not l.get("searched")]
    unchecked = [e["id"] for e in evidence if not e.get("forensic_checked")]

    interrogated_counts = {}
    for row in interrogation_log:
        sid = row.get("suspect_id")
        interrogated_counts[sid] = interrogated_counts.get(sid, 0) + 1

    suspect_matrix = []
    for s in suspects:
        sid = s["id"]
        suspect_matrix.append(
            {
                "suspect_id": sid,
                "name": s["name"],
                "role": s["role"],
                "pressure": s.get("pressure", 0),
                "cracked": bool(s.get("cracked")),
                "interrogation_turns": interrogated_counts.get(sid, 0),
                "exposed_contradictions": contradictions_map.get(sid, []),
            }
        )

    suspect_matrix.sort(key=lambda x: (x["cracked"], len(x["exposed_contradictions"]), x["pressure"]), reverse=True)

    recommendations = []
    if unsearched:
        recommendations.append(f"仍有未勘查现场: {', '.join(unsearched)}，建议先搜查以免遗漏隐藏关键物证。")
    if unchecked:
        recommendations.append(f"仍有未鉴证物证: {', '.join(unchecked)}，表面记录可能存在伪造或隐蔽真相。")
    cracked_with_lies = [x for x in suspect_matrix if x["cracked"] and x["exposed_contradictions"]]
    if len(cracked_with_lies) >= 2:
        recommendations.append("检测到多名嫌疑人存在被击穿的谎言且防线突破，请重点评估是否存在多人共谋（用 '+' 连接 culprit_id）。")
    if not unsearched and not unchecked and not any(x["exposed_contradictions"] for x in suspect_matrix):
        recommendations.append("所有物证已核查且未发现任何嫌疑人存在直接说谎记录，请审慎核验是否为无凶手意外事件（NONE）。")

    return {
        "coverage": {
            "locations_searched": len(locations) - len(unsearched),
            "locations_total": len(locations),
            "evidence_discovered": len(evidence),
            "evidence_forensic_checked": len(evidence) - len(unchecked),
        },
        "unsearched_locations": unsearched,
        "unchecked_evidence": unchecked,
        "suspect_matrix": suspect_matrix,
        "recommendations": recommendations,
    }


def main() -> int:
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}
    result = analyze(payload)
    sys.stdout.write(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
