#!/usr/bin/env python3
"""Build a clean, content-addressed Fornax Eval Runtime tarball containing ONLY src/."""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"

FORBIDDEN_PARTS = ("bench", "ground_truth", "evaluator", "runs", "__pycache__", ".git", ".venv")


def build_package(out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Read version from src/lib/verdict_agent/__init__.py
    version = "0.1.0"
    init_py = (SRC_DIR / "lib" / "verdict_agent" / "__init__.py").read_text(encoding="utf-8")
    for line in init_py.splitlines():
        if line.startswith("__version__"):
            version = line.split("=", 1)[1].strip().strip('"').strip("'")

    included_files = []
    for path in sorted(SRC_DIR.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(SRC_DIR)
        if any(part in FORBIDDEN_PARTS for part in rel.parts) or path.suffix == ".pyc":
            continue
        included_files.append((path, rel))

    # Deterministic tarball content hash
    hasher = hashlib.sha256()
    for path, rel in included_files:
        hasher.update(str(rel).encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(path.read_bytes())
        hasher.update(b"\0")
    content_hash = hasher.hexdigest()[:12]

    tar_name = f"verdict-agent-{version}-{content_hash}.tar.gz"
    tar_path = out_dir / tar_name

    with tarfile.open(tar_path, "w:gz") as tf:
        for path, rel in included_files:
            arcname = f"verdict-agent-{version}/{rel}"
            # Safety assertion: never package ground truth or bench
            if "ground_truth" in arcname or "/bench/" in arcname:
                raise RuntimeError(f"Refusing to package forbidden file: {arcname}")
            tf.add(path, arcname=arcname)

    tar_sha256 = hashlib.sha256(tar_path.read_bytes()).hexdigest()
    manifest = {
        "name": "verdict-agent",
        "version": version,
        "content_hash": content_hash,
        "tarball": str(tar_path),
        "sha256": tar_sha256,
        "file_count": len(included_files),
        "files": [str(rel) for _, rel in included_files],
    }
    manifest_path = out_dir / f"verdict-agent-{version}-{content_hash}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Package verdict-agent src/ for Fornax Eval Runtime")
    parser.add_argument("--out-dir", default=str(ROOT / "dist"), help="Output directory")
    args = parser.parse_args()
    manifest = build_package(Path(args.out_dir))
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
