"""Every test runs without the owner's real settings, tokens or keys: nothing here may reach a real server."""

import pytest

_ENV = ("RESIDENT_PROVIDER", "RESIDENT_OLLAMA_HOST", "RESIDENT_OLLAMA_MODEL", "RESIDENT_CLAUDE_MODEL",
        "RESIDENT_CLAUDE_ENABLED", "RESIDENT_CLAUDE_BASE_URL", "RESIDENT_TIMEOUT", "ANTHROPIC_API_KEY",
        "NOYVJ_ADMIN_TOKEN", "NOYVJ_OWNER_TOKEN", "NOYVJ_API_BASE")


@pytest.fixture(autouse=True)
def no_real_world(monkeypatch, tmp_path_factory):
    for name in _ENV:
        monkeypatch.delenv(name, raising=False)
    nowhere = tmp_path_factory.mktemp("nowhere")
    from resident import sync
    monkeypatch.setattr(sync, "ADMIN_TOKEN_FILE", str(nowhere / "no-admin-token"))
    monkeypatch.setenv("RESIDENT_ACCOUNT_FILE", str(nowhere / "no-account"))   # never the owner's real sign-in
