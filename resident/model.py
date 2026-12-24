"""The model interface: one small door with three providers.

    fake    templates and the seeded fake player. Free, no network, the default.
    ollama  a local model on an Ollama server (host and model are settings: this Mac or the laptop). Free.
    claude  optional and paid. Off unless it is switched on AND chosen; needs ANTHROPIC_API_KEY.

A provider has one method, ``generate(request) -> str``. Real providers live in model_http.py, which is only imported
when one of them is chosen, so a fake wake never loads a network library. Whatever a model writes is checked by code
before it is used (prompts.py): a move against the legal list, a dream against the memory ids, text against the voice.

Settings come from <state-dir>/settings.json (git-ignored), then environment variables, then command line flags:
    provider        RESIDENT_PROVIDER         fake
    ollama_host     RESIDENT_OLLAMA_HOST      http://127.0.0.1:11434
    ollama_model    RESIDENT_OLLAMA_MODEL     llama3.2
    claude_model    RESIDENT_CLAUDE_MODEL     claude-opus-5-6
    claude_enabled  RESIDENT_CLAUDE_ENABLED   false
    timeout         RESIDENT_TIMEOUT          120 (seconds per call)
The API key is read from the environment only; it is never put in a settings file, a log or a message.
"""

import json
import os

from resident.caps import CallBudget

PROVIDERS = ("fake", "ollama", "claude")
SETTINGS_FILE = "settings.json"
DEFAULT_SETTINGS = {
    "provider": "fake",
    "ollama_host": "http://127.0.0.1:11434",
    "ollama_model": "llama3.2",
    "claude_model": "claude-opus-5-6",
    "claude_enabled": False,
    "timeout": 120,
}
_ENV = {"provider": "RESIDENT_PROVIDER", "ollama_host": "RESIDENT_OLLAMA_HOST", "ollama_model": "RESIDENT_OLLAMA_MODEL",
        "claude_model": "RESIDENT_CLAUDE_MODEL", "claude_enabled": "RESIDENT_CLAUDE_ENABLED", "timeout": "RESIDENT_TIMEOUT"}


class ModelError(Exception):
    """A model could not be used or gave nothing usable. The message is safe to print (it never holds a key)."""


class Request:
    """One thing asked of a model. ``facts`` is plain data the fake provider writes from; real ones use system/prompt."""

    def __init__(self, purpose, system, prompt, facts=None, max_tokens=400):
        self.purpose = purpose
        self.system = system
        self.prompt = prompt
        self.facts = facts or {}
        self.max_tokens = int(max_tokens)


class FakeModel:
    """Templates. Play uses the seeded fake player; every writing job hands in its own template as facts["fake"]."""

    name = "fake"
    detail = "templates"

    def __init__(self, seed=0, player_factory=None):
        if player_factory is None:
            from resident.players import FakePlayer
            player_factory = FakePlayer
        self._factory = player_factory
        self._seed = int(seed)
        self._player = None

    def generate(self, request):
        if request.purpose == "play":
            if self._player is None:
                self._player = self._factory(seed=self._seed)
            return self._player.choose(request.facts["game"])
        template = request.facts.get("fake")
        if template is None:
            raise ModelError("the fake model has no template for %r" % request.purpose)
        return template()


def load_settings(state_dir, env=None, overrides=None):
    """The settings dict. A missing or broken settings file means the defaults; unknown keys are ignored."""
    env = os.environ if env is None else env
    settings = dict(DEFAULT_SETTINGS)
    try:
        with open(os.path.join(state_dir, SETTINGS_FILE), "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        data = {}
    if isinstance(data, dict):
        settings.update((k, v) for k, v in data.items() if k in DEFAULT_SETTINGS)
    for key, name in _ENV.items():
        if env.get(name):
            settings[key] = env[name]
    for key, value in (overrides or {}).items():
        if value:
            settings[key] = value
    settings["claude_enabled"] = settings["claude_enabled"] is True or str(settings["claude_enabled"]).strip().lower() in ("1", "true", "yes")
    try:
        settings["timeout"] = max(1.0, min(900.0, float(settings["timeout"])))
    except (TypeError, ValueError):
        settings["timeout"] = float(DEFAULT_SETTINGS["timeout"])
    return settings


def make_model(settings, seed=0, env=None, player_factory=None):
    """The provider named in the settings. Raises ModelError with a plain reason if it may not or cannot be used."""
    env = os.environ if env is None else env
    provider = str(settings.get("provider") or "fake").strip().lower()
    if provider == "fake":
        return FakeModel(seed, player_factory)
    if provider == "ollama":
        from resident.model_http import OllamaModel
        return OllamaModel(settings["ollama_host"], str(settings["ollama_model"]), settings["timeout"])
    if provider == "claude":
        if not settings.get("claude_enabled"):
            raise ModelError("the paid claude provider is off. Set RESIDENT_CLAUDE_ENABLED=1 (or claude_enabled in settings.json) to allow it.")
        key = (env.get("ANTHROPIC_API_KEY") or "").strip()
        if not key:
            raise ModelError("the claude provider needs ANTHROPIC_API_KEY in the environment")
        from resident.model_http import ClaudeModel
        return ClaudeModel(key, str(settings["claude_model"]), settings["timeout"],
                           env.get("RESIDENT_CLAUDE_BASE_URL") or None)
    raise ModelError("unknown provider %r (use one of %s)" % (provider, ", ".join(PROVIDERS)))


class Calls:
    """Every model call of one wake: counted against the cap, timed and logged."""

    def __init__(self, model, max_calls, timer):
        self.model = model
        self.budget = CallBudget(max_calls)
        self.timer = timer
        self.log = []      # [purpose, seconds] per call, failed ones too
        self.errors = []   # short safe lines

    def run(self, request):
        """Make a call that has already been counted (the game runner counts play calls itself)."""
        started = self.timer()
        try:
            text = self.model.generate(request)
        except ModelError as exc:
            self.errors.append("%s: %s" % (request.purpose, exc))
            raise
        finally:
            self.log.append([request.purpose, round(max(0.0, self.timer() - started), 3)])
        return text

    def ask(self, request, keep=0):
        """Count and make a call, unless fewer than ``keep`` + 1 calls are left or the model fails: then None."""
        if self.budget.remaining <= keep or not self.budget.spend():
            return None
        try:
            return self.run(request)
        except ModelError:
            return None

    def reserved(self, reserve):
        """A budget view for the game runner that leaves ``reserve`` calls for after the game."""
        return _Reserved(self.budget, reserve)


class _Reserved:
    def __init__(self, budget, reserve):
        self._budget = budget
        self._reserve = max(0, int(reserve))

    @property
    def max_calls(self):
        return self._budget.max_calls

    @property
    def used(self):
        return self._budget.used

    def spend(self, n=1):
        if self._budget.used + n > self._budget.max_calls - self._reserve:
            return False
        return self._budget.spend(n)
