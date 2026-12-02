"""
Tests for configurable AI provider and model selection in src/automation/ai_client.py.
"""

from unittest.mock import patch, AsyncMock
from src.automation import ai_client


def test_resolve_provider_model_defaults_and_overrides():
    assert ai_client.resolve_provider_model("gemini_api", {}) == "gemini-2.5-flash"
    assert ai_client.resolve_provider_model("gemini_api", {"geminiModel": "gemini-2.5-pro"}) == "gemini-2.5-pro"
    assert ai_client.resolve_provider_model("openai_api", {"openaiModel": "gpt-4.1"}) == "gpt-4.1"
    assert ai_client.resolve_provider_model("anthropic_api", {"anthropicModel": "claude-sonnet-4-20250514"}) == "claude-sonnet-4-20250514"
    assert ai_client.resolve_provider_model("deepseek_api", {"deepseekModel": "deepseek-reasoner"}) == "deepseek-reasoner"
    assert ai_client.resolve_provider_model("agy", {"agyModel": "gemini-4-neon-medium"}) == "gemini-4-neon-medium"
    assert ai_client.resolve_provider_model("claude", {"claudeModel": "sonnet"}) == "sonnet"
    assert ai_client.resolve_provider_model("codex", {"codexModel": "gpt-5-codex"}) == "gpt-5-codex"


def test_gemini_thinking_disable_only_applies_to_25_flash():
    assert ai_client._should_disable_gemini_thinking("gemini-2.5-flash", {}) is True
    assert ai_client._should_disable_gemini_thinking("gemini-2.5-flash-lite", {}) is True
    assert ai_client._should_disable_gemini_thinking("gemini-2.5-flash", {"geminiDisableThinking": False}) is False
    # Gemini 2.5 Pro rejects thinkingBudget=0, so it must stay False
    assert ai_client._should_disable_gemini_thinking("gemini-2.5-pro", {"geminiDisableThinking": True}) is False
    assert ai_client._should_disable_gemini_thinking("gemini-2.0-flash", {"geminiDisableThinking": True}) is False


def test_build_cli_command_includes_model_flag_when_configured():
    cmd, stdin = ai_client.build_cli_command("agy", "/usr/bin/agy", "hello", model="gemini-4-neon-medium")
    assert "--model" in cmd
    assert cmd[cmd.index("--model") + 1] == "gemini-4-neon-medium"
    assert cmd[-2:] == ["-p", "hello"]
    assert stdin is None

    cmd_default, _ = ai_client.build_cli_command("agy", "/usr/bin/agy", "hello", model="")
    assert "--model" not in cmd_default

    cmd_claude, stdin_claude = ai_client.build_cli_command("claude", "/usr/bin/claude", "hello", model="sonnet")
    assert "--model" in cmd_claude
    assert cmd_claude[cmd_claude.index("--model") + 1] == "sonnet"
    assert stdin_claude == b"hello"

    cmd_codex, stdin_codex = ai_client.build_cli_command("codex", "/usr/bin/codex", "hello", model="gpt-5-codex")
    assert "--model" in cmd_codex
    assert cmd_codex[cmd_codex.index("--model") + 1] == "gpt-5-codex"
    assert cmd_codex[-1] == "hello"
    assert stdin_codex is None


def test_query_api_sync_respects_preferred_provider_and_model():
    settings = {
        "provider": "gemini_api",
        "openaiApiKey": "sk-openai-1234567890",
        "geminiApiKey": "AIzaSyExampleKey1234567890",
        "geminiModel": "gemini-2.5-pro",
        "geminiDisableThinking": True,
    }
    captured = {}

    def fake_gemini(prompt, api_key, model, disable_thinking=True):
        captured["model"] = model
        captured["disable_thinking"] = disable_thinking
        return "Gemini Pro response"

    with patch.object(ai_client, "_query_gemini_sync", side_effect=fake_gemini), \
         patch.object(ai_client, "_query_openai_compatible_sync", side_effect=AssertionError("Should not call OpenAI first")):
        res = ai_client.query_api_sync("Why this role?", settings)
        assert res == "Gemini Pro response"
        assert captured["model"] == "gemini-2.5-pro"
        assert captured["disable_thinking"] is False


async def test_query_model_respects_explicit_cli_provider_and_deepseek_api():
    # 1. Explicit CLI provider 'claude' with model 'sonnet' runs before API keys
    cli_settings = {
        "provider": "claude",
        "claudeModel": "sonnet",
        "geminiApiKey": "AIzaSyExampleKey1234567890",
    }
    mock_cli = AsyncMock(return_value="Claude CLI answer")
    with patch.object(ai_client, "read_ai_settings", return_value=cli_settings), \
         patch.object(ai_client, "_query_cli_async", mock_cli), \
         patch.object(ai_client, "query_api_sync", side_effect=AssertionError("Should prefer selected CLI")):
        res = await ai_client.query_model("Why this role?")
        assert res == "Claude CLI answer"
        mock_cli.assert_awaited_once_with("claude", "Why this role?", model="sonnet", timeout=35)

    # 2. DeepSeek API key in settings is now detected by _has_any_api_config and invoked
    ds_settings = {
        "provider": "deepseek_api",
        "deepseekApiKey": "sk-deepseek-1234567890",
        "deepseekModel": "deepseek-reasoner",
    }
    with patch.object(ai_client, "read_ai_settings", return_value=ds_settings), \
         patch.object(ai_client, "_query_openai_compatible_sync", return_value="DeepSeek answer") as mock_oai:
        res = await ai_client.query_model("Why this role?")
        assert res == "DeepSeek answer"
        mock_oai.assert_called_once_with(
            "Why this role?",
            "https://api.deepseek.com/v1",
            "sk-deepseek-1234567890",
            "deepseek-reasoner",
        )
