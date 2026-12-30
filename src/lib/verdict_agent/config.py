"""Configuration & hot-swappable Harness resolution (Fornax Contract #3)."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


FORBIDDEN_SETTINGS_KEYS = {
    "permissions",
    "env",
    "model",
    "apiKeyHelper",
    "api_key",
    "apiKey",
    "openai_api_key",
}


def get_package_root() -> Path:
    env_home = os.environ.get("VERDICT_AGENT_HOME")
    if env_home and (Path(env_home) / "harness").exists():
        return Path(env_home).resolve()
    # src/lib/verdict_agent/config.py -> src/
    return Path(__file__).resolve().parents[2]


def get_workspace_root() -> Path:
    pkg = get_package_root()
    if (pkg.parent / "bench").exists():
        return pkg.parent
    return Path.cwd()


@dataclass
class HarnessConfig:
    system_prompt: str
    system_prompt_path: Path
    plugin_dirs: List[Path]
    skills: List[Dict[str, Any]]
    settings: Dict[str, Any]
    settings_path: Path
    analyzer_script: Optional[Path] = None
    override_sources: Dict[str, str] = field(default_factory=dict)


@dataclass
class ModelConfig:
    provider: str = "openai_compatible"
    wire_api: str = "responses"  # "responses" | "chat_completions" | "mock"
    api_base: str = "https://api.openai.com/v1"
    api_key: str = ""
    model: str = "gpt-4.1-mini"
    temperature: float = 0.2
    max_output_tokens: int = 2400
    timeout_sec: int = 90
    extra_headers: Dict[str, str] = field(default_factory=dict)


def parse_trace_headers(raw: Optional[str] = None) -> Dict[str, str]:
    """Parse FORNAX_TRACE_HEADERS (JSON object or comma/semicolon-separated key:value pairs)."""
    text = raw if raw is not None else os.environ.get("FORNAX_TRACE_HEADERS", "").strip()
    if not text:
        return {}
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return {str(k): str(v) for k, v in parsed.items() if v is not None}
    except json.JSONDecodeError:
        pass
    headers: Dict[str, str] = {}
    for part in re.split(r"[;\n,]+", text):
        if ":" in part:
            k, v = part.split(":", 1)
            k, v = k.strip(), v.strip()
            if k:
                headers[k] = v
        elif "=" in part:
            k, v = part.split("=", 1)
            k, v = k.strip(), v.strip()
            if k:
                headers[k] = v
    return headers


def _parse_frontmatter(md_text: str) -> Dict[str, str]:
    meta: Dict[str, str] = {}
    if not md_text.startswith("---"):
        return meta
    parts = md_text.split("---", 2)
    if len(parts) < 3:
        return meta
    for line in parts[1].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def _discover_skills(plugin_dirs: List[Path]) -> tuple[List[Dict[str, Any]], Optional[Path]]:
    skills: List[Dict[str, Any]] = []
    analyzer_script: Optional[Path] = None
    seen: set[str] = set()
    for pdir in plugin_dirs:
        if not pdir.exists():
            continue
        for skill_md in sorted(pdir.rglob("SKILL.md")):
            resolved = str(skill_md.resolve())
            if resolved in seen:
                continue
            seen.add(resolved)
            text = skill_md.read_text(encoding="utf-8")
            meta = _parse_frontmatter(text)
            skill_dir = skill_md.parent
            refs: List[str] = []
            ref_dir = skill_dir / "references"
            if ref_dir.exists():
                for rf in sorted(ref_dir.glob("*.md")):
                    refs.append(rf.read_text(encoding="utf-8"))
            candidate_script = skill_dir / "scripts" / "case_analyzer.py"
            if candidate_script.exists():
                analyzer_script = candidate_script
            skills.append(
                {
                    "name": meta.get("name", skill_dir.name),
                    "description": meta.get("description", ""),
                    "path": str(skill_md),
                    "content": text,
                    "references": refs,
                }
            )
    return skills, analyzer_script


def _sanitize_settings(raw: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in raw.items() if k not in FORBIDDEN_SETTINGS_KEYS}


def load_harness_config(
    system_prompt_file: Optional[str] = None,
    plugin_dirs_override: Optional[List[str]] = None,
    settings_file: Optional[str] = None,
) -> HarnessConfig:
    pkg = get_package_root()
    default_prompt = pkg / "harness" / "CLAUDE.md"
    default_plugin = pkg / "harness" / "plugin"
    default_settings = pkg / "harness" / "settings.json"

    sources: Dict[str, str] = {}

    env_prompt = os.environ.get("FORNAX_AGENT_SYSTEM_PROMPT_FILE", "").strip()
    if system_prompt_file:
        prompt_path = Path(system_prompt_file).expanduser().resolve()
        sources["system_prompt"] = f"cli:{prompt_path}"
    elif env_prompt:
        prompt_path = Path(env_prompt).expanduser().resolve()
        sources["system_prompt"] = f"env:FORNAX_AGENT_SYSTEM_PROMPT_FILE={prompt_path}"
    else:
        prompt_path = default_prompt
        sources["system_prompt"] = "bundled"

    env_plugins = os.environ.get("FORNAX_AGENT_PLUGIN_DIRS", "").strip()
    if plugin_dirs_override:
        pdirs = [Path(p).expanduser().resolve() for p in plugin_dirs_override if p.strip()]
        sources["plugin_dirs"] = "cli"
    elif env_plugins:
        sep = os.pathsep if os.pathsep in env_plugins else ","
        pdirs = [Path(p.strip()).expanduser().resolve() for p in env_plugins.split(sep) if p.strip()]
        sources["plugin_dirs"] = f"env:FORNAX_AGENT_PLUGIN_DIRS"
    else:
        pdirs = [default_plugin]
        sources["plugin_dirs"] = "bundled"

    env_settings = os.environ.get("FORNAX_AGENT_SETTINGS_FILE", "").strip()
    if settings_file:
        settings_path = Path(settings_file).expanduser().resolve()
        sources["settings"] = f"cli:{settings_path}"
    elif env_settings:
        settings_path = Path(env_settings).expanduser().resolve()
        sources["settings"] = f"env:FORNAX_AGENT_SETTINGS_FILE={settings_path}"
    else:
        settings_path = default_settings
        sources["settings"] = "bundled"

    system_prompt = prompt_path.read_text(encoding="utf-8") if prompt_path.exists() else ""
    raw_settings: Dict[str, Any] = {}
    if settings_path.exists():
        raw_settings = json.loads(settings_path.read_text(encoding="utf-8"))
    settings = _sanitize_settings(raw_settings)
    skills, analyzer_script = _discover_skills(pdirs)

    return HarnessConfig(
        system_prompt=system_prompt,
        system_prompt_path=prompt_path,
        plugin_dirs=pdirs,
        skills=skills,
        settings=settings,
        settings_path=settings_path,
        analyzer_script=analyzer_script,
        override_sources=sources,
    )


def _read_local_codex_gateway() -> Optional[Dict[str, Any]]:
    """Opt-in reader for local developer loopback proxy (never bundled or committed)."""
    cfg_path = Path.home() / ".codex" / "config.toml"
    auth_path = Path.home() / ".codex" / "auth.json"
    if not cfg_path.exists() or not auth_path.exists():
        return None
    try:
        raw_toml = cfg_path.read_text(encoding="utf-8")
        auth = json.loads(auth_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    api_key = auth.get("OPENAI_API_KEY", "")
    if not api_key:
        return None
    try:
        import tomllib  # Python 3.11+
        cfg = tomllib.loads(raw_toml)
        provider_name = cfg.get("model_provider", "litellm")
        provider_cfg = cfg.get("model_providers", {}).get(provider_name, {})
        base_url = provider_cfg.get("base_url")
        if not base_url:
            return None
        headers = {str(k): str(v) for k, v in provider_cfg.get("http_headers", {}).items()}
        return {
            "api_base": str(base_url).rstrip("/"),
            "api_key": str(api_key),
            "model": str(cfg.get("model", "gw/gemini-4-neon")),
            "wire_api": str(provider_cfg.get("wire_api", "responses")),
            "extra_headers": headers,
        }
    except ModuleNotFoundError:
        # Minimal stdlib fallback parser for Python 3.9/3.10
        m_model = re.search(r'^model\s*=\s*"([^"]+)"', raw_toml, re.M)
        m_base = re.search(r'^base_url\s*=\s*"([^"]+)"', raw_toml, re.M)
        m_wire = re.search(r'^wire_api\s*=\s*"([^"]+)"', raw_toml, re.M)
        if not m_base:
            return None
        headers = {}
        in_hdr = False
        for line in raw_toml.splitlines():
            s = line.strip()
            if s.startswith("["):
                in_hdr = s.endswith(".http_headers]")
                continue
            if in_hdr and "=" in s:
                k, v = s.split("=", 1)
                k = k.strip().strip('"').strip("'")
                v = v.strip()
                try:
                    v = json.loads(v)
                except Exception:
                    v = v.strip('"').strip("'")
                headers[str(k)] = str(v)
        return {
            "api_base": m_base.group(1).rstrip("/"),
            "api_key": str(api_key),
            "model": m_model.group(1) if m_model else "gw/gemini-4-neon",
            "wire_api": m_wire.group(1) if m_wire else "responses",
            "extra_headers": headers,
        }


def load_model_config(
    model_override: Optional[str] = None,
    wire_api_override: Optional[str] = None,
    use_mock: bool = False,
) -> ModelConfig:
    if use_mock or os.environ.get("VERDICT_MOCK_LLM") == "1":
        return ModelConfig(
            provider="mock",
            wire_api="mock",
            api_base="mock://local",
            api_key="",
            model=model_override or os.environ.get("FORNAX_AGENT_MODEL") or "mock-detective-v1",
        )

    cfg = ModelConfig()
    # Optional developer local loopback gateway when explicitly opted-in
    if os.environ.get("VERDICT_USE_LOCAL_GATEWAY") == "1":
        gw = _read_local_codex_gateway()
        if gw:
            cfg.provider = "local_gateway"
            cfg.api_base = gw["api_base"]
            cfg.api_key = gw["api_key"]
            cfg.model = gw["model"]
            cfg.wire_api = gw["wire_api"]
            cfg.extra_headers.update(gw["extra_headers"])

    # Standard OpenAI-compatible env vars take precedence over local gateway defaults
    if os.environ.get("VERDICT_API_BASE") or os.environ.get("OPENAI_BASE_URL"):
        cfg.api_base = (os.environ.get("VERDICT_API_BASE") or os.environ.get("OPENAI_BASE_URL", "")).rstrip("/")
    if os.environ.get("VERDICT_API_KEY") or os.environ.get("OPENAI_API_KEY"):
        cfg.api_key = os.environ.get("VERDICT_API_KEY") or os.environ.get("OPENAI_API_KEY", "")
    if os.environ.get("VERDICT_WIRE_API"):
        cfg.wire_api = os.environ["VERDICT_WIRE_API"].strip()
    if wire_api_override:
        cfg.wire_api = wire_api_override

    # Model priority: CLI > FORNAX_AGENT_MODEL > VERDICT_MODEL > config default
    resolved_model = (
        model_override
        or os.environ.get("FORNAX_AGENT_MODEL")
        or os.environ.get("VERDICT_MODEL")
        or cfg.model
    )
    cfg.model = resolved_model

    if os.environ.get("VERDICT_MAX_OUTPUT_TOKENS"):
        try:
            cfg.max_output_tokens = int(os.environ["VERDICT_MAX_OUTPUT_TOKENS"])
        except ValueError:
            pass

    # Merge FORNAX_TRACE_HEADERS (Contract #4)
    cfg.extra_headers.update(parse_trace_headers())
    return cfg
