"""
LLM client execution for job application automation.
Supports direct HTTP API calls (Anthropic, OpenAI, Gemini, DeepSeek, Kimi, Custom)
and local CLI fallbacks (Agy, Claude, Codex) with configurable models per provider.
"""

import os
import shutil
import asyncio
import urllib.parse
from pathlib import Path
import json
from typing import Optional

DEFAULT_MODELS = {
    "anthropic_api": "claude-3-5-sonnet-20241022",
    "openai_api": "gpt-4o",
    "gemini_api": "gemini-2.5-flash",
    "deepseek_api": "deepseek-chat",
    "kimi_api": "moonshot-v1-8k",
    "custom_openai_api": "gpt-4o",
    "agy": "",
    "claude": "",
    "codex": "",
}


def read_ai_settings() -> dict:
    """Read AI settings from config/ai_settings.json if present."""
    try:
        cfg_path = Path(__file__).resolve().parent.parent.parent / "config" / "ai_settings.json"
        if cfg_path.exists():
            return json.loads(cfg_path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def resolve_provider_model(provider: str, settings: dict) -> str:
    """Resolve the configured model name for a provider, falling back to its default."""
    key_map = {
        "anthropic_api": "anthropicModel",
        "openai_api": "openaiModel",
        "gemini_api": "geminiModel",
        "deepseek_api": "deepseekModel",
        "kimi_api": "kimiModel",
        "custom_openai_api": "customOpenAiModel",
        "agy": "agyModel",
        "claude": "claudeModel",
        "codex": "codexModel",
    }
    env_map = {
        "anthropic_api": "ANTHROPIC_MODEL",
        "openai_api": "OPENAI_MODEL",
        "gemini_api": "GEMINI_MODEL",
        "deepseek_api": "DEEPSEEK_MODEL",
        "kimi_api": "KIMI_MODEL",
        "custom_openai_api": "CUSTOM_OPENAI_MODEL",
        "agy": "AGY_MODEL",
        "claude": "CLAUDE_MODEL",
        "codex": "CODEX_MODEL",
    }
    cfg_key = key_map.get(provider, "")
    raw = (settings.get(cfg_key) if cfg_key else "") or os.environ.get(env_map.get(provider, ""), "")
    cleaned = str(raw).strip() if raw else ""
    return cleaned or DEFAULT_MODELS.get(provider, "")


def _should_disable_gemini_thinking(model: str, settings: dict) -> bool:
    """
    Gemini 2.5 Flash models enable thinking by default, which adds high latency on short form answers.
    Only disable thinking on Gemini 2.5 Flash variants (Gemini 2.5 Pro rejects thinkingBudget=0).
    """
    if settings.get("geminiDisableThinking") is False:
        return False
    m_low = (model or "").lower()
    return "2.5" in m_low and "flash" in m_low


def _query_anthropic_sync(prompt: str, api_key: str, model: str) -> str:
    import urllib.request

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({
            "model": model or DEFAULT_MODELS["anthropic_api"],
            "max_tokens": 1024,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("content", [{}])[0].get("text", "").strip()


def _query_openai_compatible_sync(prompt: str, base_url: str, api_key: str, model: str) -> str:
    import urllib.request

    endpoint = (base_url or "https://api.openai.com/v1").rstrip("/")
    if not endpoint.endswith("/chat/completions"):
        endpoint = f"{endpoint}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        endpoint,
        data=json.dumps({
            "model": model or "gpt-4o",
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8"),
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("choices", [{}])[0].get("message", {}).get("content", "").strip()


def _query_gemini_sync(prompt: str, api_key: str, model: str, disable_thinking: bool = True) -> str:
    import urllib.request

    clean_model = (model or DEFAULT_MODELS["gemini_api"]).strip()
    encoded_model = urllib.parse.quote(clean_model, safe="")
    encoded_key = urllib.parse.quote(api_key, safe="")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{encoded_model}:generateContent?key={encoded_key}"
    payload: dict = {
        "contents": [{"parts": [{"text": prompt}]}],
    }
    if disable_thinking:
        payload["generationConfig"] = {"thinkingConfig": {"thinkingBudget": 0}}

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates", [])
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            for part in parts:
                if not part.get("thought") and part.get("text"):
                    return part.get("text", "").strip()
            if parts:
                return parts[0].get("text", "").strip()
    return ""


def _call_single_api_sync(provider: str, prompt: str, settings: dict) -> str:
    """Attempt a single direct HTTP API provider."""
    try:
        if provider == "anthropic_api":
            key = settings.get("anthropicApiKey") or os.environ.get("ANTHROPIC_API_KEY", "")
            if key and key.startswith("sk-ant-"):
                return _query_anthropic_sync(prompt, key, resolve_provider_model("anthropic_api", settings))
        elif provider == "openai_api":
            key = settings.get("openaiApiKey") or os.environ.get("OPENAI_API_KEY", "")
            if key and key.startswith("sk-"):
                return _query_openai_compatible_sync(
                    prompt, "https://api.openai.com/v1", key, resolve_provider_model("openai_api", settings)
                )
        elif provider == "gemini_api":
            key = settings.get("geminiApiKey") or os.environ.get("GEMINI_API_KEY", "")
            if key and len(key) > 15:
                model = resolve_provider_model("gemini_api", settings)
                return _query_gemini_sync(
                    prompt,
                    key,
                    model,
                    disable_thinking=_should_disable_gemini_thinking(model, settings),
                )
        elif provider == "deepseek_api":
            key = settings.get("deepseekApiKey") or os.environ.get("DEEPSEEK_API_KEY", "")
            if key and key.startswith("sk-"):
                return _query_openai_compatible_sync(
                    prompt, "https://api.deepseek.com/v1", key, resolve_provider_model("deepseek_api", settings)
                )
        elif provider == "kimi_api":
            key = settings.get("kimiApiKey") or os.environ.get("KIMI_API_KEY", "")
            if key and key.startswith("sk-"):
                return _query_openai_compatible_sync(
                    prompt, "https://api.moonshot.cn/v1", key, resolve_provider_model("kimi_api", settings)
                )
        elif provider == "custom_openai_api":
            base_url = (settings.get("customOpenAiBaseUrl") or os.environ.get("CUSTOM_OPENAI_BASE_URL", "")).strip()
            key = (settings.get("customOpenAiApiKey") or os.environ.get("CUSTOM_OPENAI_API_KEY", "")).strip()
            if base_url:
                return _query_openai_compatible_sync(
                    prompt, base_url, key, resolve_provider_model("custom_openai_api", settings)
                )
    except Exception:
        return ""
    return ""


def query_api_sync(prompt: str, settings: dict, preferred_provider: str = "auto") -> str:
    """Execute direct HTTP API query respecting the preferred provider and configured models."""
    pref = (preferred_provider if preferred_provider != "auto" else (settings.get("provider") or "auto")).strip()
    api_order = ["deepseek_api", "kimi_api", "custom_openai_api", "anthropic_api", "openai_api", "gemini_api"]

    if pref in api_order:
        res = _call_single_api_sync(pref, prompt, settings)
        if res:
            return res
        # If explicit provider failed, fall through to remaining configured APIs
        api_order = [p for p in api_order if p != pref]

    for prov in api_order:
        res = _call_single_api_sync(prov, prompt, settings)
        if res:
            return res

    return ""


def find_cli_bin(name: str) -> Optional[str]:
    """Resolve executable path for local CLI tools."""
    env_var = f"{name.upper()}_BIN"
    if os.environ.get(env_var):
        return os.environ.get(env_var)
    return shutil.which(name)


def build_cli_command(cli: str, bin_path: str, prompt: str, model: str = "") -> tuple[list[str], Optional[bytes]]:
    """Build subprocess argv and optional stdin payload for local LLM CLIs."""
    clean_model = (model or "").strip()
    if cli == "agy":
        cmd = [bin_path, "--output-format", "text", "--disable-slash-commands", "--dangerously-skip-permissions"]
        if clean_model:
            cmd.extend(["--model", clean_model])
        cmd.extend(["-p", prompt])
        return cmd, None
    if cli == "claude":
        cmd = [bin_path, "-p", "--output-format", "text", "--tools", "", "--no-session-persistence"]
        if clean_model:
            cmd.extend(["--model", clean_model])
        return cmd, prompt.encode("utf-8")
    if cli == "codex":
        cmd = [bin_path, "exec", "--no-tools"]
        if clean_model:
            cmd.extend(["--model", clean_model])
        cmd.append(prompt)
        return cmd, None
    return [bin_path], None


async def _query_cli_async(cli: str, prompt: str, model: str = "", timeout: int = 35) -> str:
    bin_path = find_cli_bin(cli)
    if not bin_path:
        return ""
    try:
        cmd, stdin_bytes = build_cli_command(cli, bin_path, prompt, model=model)
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE if stdin_bytes is not None else None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(input=stdin_bytes), timeout=timeout)
        if proc.returncode == 0 and stdout:
            return stdout.decode("utf-8").strip()
    except Exception:
        return ""
    return ""


def _has_any_api_config(settings: dict) -> bool:
    return bool(
        settings.get("anthropicApiKey") or os.environ.get("ANTHROPIC_API_KEY")
        or settings.get("openaiApiKey") or os.environ.get("OPENAI_API_KEY")
        or settings.get("geminiApiKey") or os.environ.get("GEMINI_API_KEY")
        or settings.get("deepseekApiKey") or os.environ.get("DEEPSEEK_API_KEY")
        or settings.get("kimiApiKey") or os.environ.get("KIMI_API_KEY")
        or settings.get("customOpenAiBaseUrl") or os.environ.get("CUSTOM_OPENAI_BASE_URL")
    )


async def query_model(prompt: str, preferred_provider: str = "auto", timeout: int = 35) -> str:
    """Query direct API or local LLM CLI respecting config/ai_settings.json provider and model."""
    settings = read_ai_settings()
    provider = (
        preferred_provider
        if preferred_provider and preferred_provider != "auto"
        else (settings.get("provider") or os.environ.get("AGENT_PROVIDER") or "auto")
    ).strip()

    cli_providers = ("agy", "claude", "codex")
    api_providers = ("deepseek_api", "kimi_api", "custom_openai_api", "anthropic_api", "openai_api", "gemini_api")

    # 1. Explicit CLI provider selected in profile: try that CLI first before any API key
    if provider in cli_providers:
        cli_order = [provider] + [c for c in cli_providers if c != provider]
        for cli in cli_order:
            res = await _query_cli_async(cli, prompt, model=resolve_provider_model(cli, settings), timeout=timeout)
            if res:
                return res
        if _has_any_api_config(settings):
            try:
                api_res = await asyncio.to_thread(query_api_sync, prompt, settings, "auto")
                if api_res:
                    return api_res
            except Exception:
                pass
        return ""

    # 2. Explicit API provider or 'auto': try direct APIs first (honoring preferred API), then CLIs
    if provider in api_providers or _has_any_api_config(settings):
        try:
            api_res = await asyncio.to_thread(query_api_sync, prompt, settings, provider)
            if api_res:
                return api_res
        except Exception:
            pass

    for cli in cli_providers:
        res = await _query_cli_async(cli, prompt, model=resolve_provider_model(cli, settings), timeout=timeout)
        if res:
            return res

    return ""
