#!/usr/bin/env python3
"""Independent deterministic evaluator for Verdict Agent (strictly outside src/)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set


def load_ground_truth(gt_path: Optional[Path] = None) -> Dict[str, Any]:
    path = gt_path or (Path(__file__).resolve().parent / "ground_truth.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _normalize_culprit_set(raw: str) -> Set[str]:
    if not raw:
        return set()
    cleaned = raw.strip().lower()
    if cleaned in ("none", "no_culprit", "accident", "无", "无凶手", "意外"):
        return {"NONE"}
    parts = [p.strip() for p in re.split(r"[+,，、&\s]+", cleaned) if p.strip()]
    return set(parts)


def score_verdict(
    verdict: Optional[Dict[str, Any]],
    gt: Dict[str, Any],
    metrics: Optional[Dict[str, Any]] = None,
    steps: int = 0,
    duration_ms: int = 0,
) -> Dict[str, Any]:
    """Deterministic multi-dimensional scorer handling single culprit, collusion, and NONE accident."""
    metrics = metrics or {}
    if not isinstance(verdict, dict):
        return {
            "case_id": gt["case_id"],
            "split": gt.get("split", "unknown"),
            "verdict_type": gt.get("verdict_type", "single_culprit"),
            "format_valid": False,
            "culprit_exact": False,
            "culprit_score": 0.0,
            "evidence_f1": 0.0,
            "evidence_recall": 0.0,
            "evidence_precision": 0.0,
            "reasoning_score": 0.0,
            "composite_score": 0.0,
            "steps": steps,
            "total_tokens": int(metrics.get("total_tokens", 0)),
            "duration_ms": duration_ms,
            "details": {"error": "missing_verdict"},
        }

    # 1. Format validity
    required_fields = ("culprit_id", "key_evidence_ids", "contradictions", "reasoning")
    format_valid = all(verdict.get(k) not in (None, "") for k in required_fields) and isinstance(
        verdict.get("key_evidence_ids"), list
    )

    # 2. Culprit accuracy (supports single, dual collusion set-equality, and NONE)
    pred_set = _normalize_culprit_set(str(verdict.get("culprit_id", "")))
    if gt.get("culprit_ids"):
        gt_set = {x.lower() for x in gt["culprit_ids"]}
    else:
        gt_set = _normalize_culprit_set(str(gt.get("culprit_id", "")))

    culprit_exact = pred_set == gt_set and len(gt_set) > 0
    if culprit_exact:
        culprit_score = 1.0
    elif gt_set != {"NONE"} and pred_set != {"NONE"} and (pred_set & gt_set):
        # Partial credit for collusion if 1 of 2 culprits found without false accusations
        culprit_score = round(len(pred_set & gt_set) / len(pred_set | gt_set), 4)
    else:
        culprit_score = 0.0

    # 3. Evidence chain precision / recall / F1
    gt_ev = {str(x).upper() for x in gt.get("key_evidence_ids", [])}
    pred_ev = {str(x).upper() for x in (verdict.get("key_evidence_ids") or [])}
    hit_ev = gt_ev & pred_ev
    ev_recall = len(hit_ev) / len(gt_ev) if gt_ev else 1.0
    ev_precision = len(hit_ev) / len(pred_ev) if pred_ev else 0.0
    ev_f1 = (2 * ev_recall * ev_precision / (ev_recall + ev_precision)) if (ev_recall + ev_precision) > 0 else 0.0

    # 4. Reasoning & contradiction + motive/mechanism coverage
    full_text = " ".join(
        [
            str(verdict.get("culprit_name", "")),
            str(verdict.get("reasoning", "")),
            " ".join(str(c) for c in (verdict.get("contradictions") or [])),
        ]
    ).lower()

    motive_kws = [str(k).lower() for k in gt.get("motive_keywords", [])]
    motive_hits = [k for k in motive_kws if k in full_text]
    motive_score = min(1.0, len(motive_hits) / max(1, min(2, len(motive_kws)))) if motive_kws else 1.0

    contradiction_count = len([c for c in (verdict.get("contradictions") or []) if len(str(c).strip()) >= 8])
    contradiction_score = min(1.0, contradiction_count / 2.0)

    # Guardrail bonus/check: if accident case and wrongly accused someone, cap reasoning score
    if gt.get("verdict_type") == "no_culprit_accident" and not culprit_exact:
        reasoning_score = round(0.3 * motive_score, 4)
    else:
        reasoning_score = round(0.55 * motive_score + 0.45 * contradiction_score, 4)

    # Composite quality score (0..100):
    # Culprit 55% + Evidence F1 25% + Reasoning/Motive 15% + Format 5%
    composite = round(
        100.0 * (0.55 * culprit_score + 0.25 * ev_f1 + 0.15 * reasoning_score + 0.05 * (1.0 if format_valid else 0.0)),
        2,
    )

    return {
        "case_id": gt["case_id"],
        "split": gt.get("split", "unknown"),
        "title": gt.get("title", ""),
        "verdict_type": gt.get("verdict_type", "single_culprit"),
        "predicted_culprit": verdict.get("culprit_id"),
        "expected_culprit": gt.get("culprit_id"),
        "format_valid": format_valid,
        "culprit_exact": culprit_exact,
        "culprit_score": round(culprit_score, 4),
        "evidence_f1": round(ev_f1, 4),
        "evidence_recall": round(ev_recall, 4),
        "evidence_precision": round(ev_precision, 4),
        "reasoning_score": round(reasoning_score, 4),
        "composite_score": composite,
        "steps": steps,
        "total_tokens": int(metrics.get("total_tokens", 0)),
        "duration_ms": duration_ms,
        "details": {
            "matched_evidence": sorted(hit_ev),
            "expected_evidence": sorted(gt_ev),
            "matched_motive_keywords": motive_hits,
        },
    }


def aggregate_scores(case_scores: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not case_scores:
        return {"count": 0}
    n = len(case_scores)
    by_split: Dict[str, List[Dict[str, Any]]] = {}
    for row in case_scores:
        by_split.setdefault(row.get("split", "unknown"), []).append(row)

    def _avg(rows: List[Dict[str, Any]], key: str) -> float:
        vals = [float(r[key]) for r in rows]
        return round(sum(vals) / len(vals), 4) if vals else 0.0

    summary = {
        "count": n,
        "culprit_accuracy": round(sum(1 for r in case_scores if r["culprit_exact"]) / n, 4),
        "evidence_f1_avg": _avg(case_scores, "evidence_f1"),
        "reasoning_score_avg": _avg(case_scores, "reasoning_score"),
        "format_valid_rate": round(sum(1 for r in case_scores if r["format_valid"]) / n, 4),
        "composite_score_avg": round(_avg(case_scores, "composite_score"), 2),
        "avg_steps": round(_avg(case_scores, "steps"), 2),
        "avg_tokens": round(_avg(case_scores, "total_tokens"), 1),
        "avg_duration_ms": round(_avg(case_scores, "duration_ms"), 1),
        "by_split": {},
    }
    for sp, rows in sorted(by_split.items()):
        summary["by_split"][sp] = {
            "count": len(rows),
            "culprit_accuracy": round(sum(1 for r in rows if r["culprit_exact"]) / len(rows), 4),
            "evidence_f1_avg": _avg(rows, "evidence_f1"),
            "composite_score_avg": round(_avg(rows, "composite_score"), 2),
            "avg_steps": round(_avg(rows, "steps"), 2),
            "avg_tokens": round(_avg(rows, "total_tokens"), 1),
        }
    return summary
