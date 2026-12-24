"""The two real providers, over plain HTTP with the standard library (this folder installs nothing).

OllamaModel  POST <host>/api/chat on an Ollama server. No key; plain http is fine on your own network.
ClaudeModel  POST https://api.anthropic.com/v1/messages (paid). The key goes only in the x-api-key header, only over
             https (plain http is accepted for localhost, which is how the tests stub it).

Imported only when one of these providers is chosen (model.make_model).
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request

from resident.model import ModelError

CLAUDE_URL = "https://api.anthropic.com"
CLAUDE_VERSION = "2026-10-21"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
CLAUDE_MAX_TOKENS = 4000     # thinking counts against max_tokens on the current models, so this is a ceiling, not a length
_FALLBACK_MODELS = re.compile(r"^claude-(opus-5(-[56])?|sonnet-5-[56]|fable-5-[12])$")
_EFFORT_MODELS = re.compile(r"^claude-(opus|sonnet|haiku|fable)-5(-\d)?$")
_LOOPBACK = ("127.0.0.1", "localhost", "::1")


def _post(url, body, headers, timeout, what):
    """POST JSON, return the parsed JSON answer. Errors become ModelError without any header or body text."""
    request = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers=dict(headers, **{"Content-Type": "application/json"}))
    if (urllib.parse.urlsplit(url).hostname or "") in _LOOPBACK:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    else:
        opener = urllib.request.build_opener()
    try:
        with opener.open(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        status = exc.code
        exc.close()
        raise ModelError("%s answered %d" % (what, status))
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        raise ModelError("could not reach %s (%s)" % (what, reason.__class__.__name__ if not isinstance(reason, str) else reason))
    try:
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise ModelError("%s did not answer with JSON" % what)
    if not isinstance(data, dict):
        raise ModelError("%s answered with something unexpected" % what)
    return data


def _clean(text, what):
    text = re.sub(r"<think>.*?</think>", "", str(text), flags=re.DOTALL).strip()   # some local models think out loud
    if not text:
        raise ModelError("%s answered with no text" % what)
    return text[:8000]


class OllamaModel:
    name = "ollama"

    def __init__(self, host, model, timeout=120):
        host = str(host).strip().rstrip("/")
        if "://" not in host:
            host = "http://" + host
        parts = urllib.parse.urlsplit(host)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            raise ModelError("the Ollama host must be an http or https address")
        self.host = host
        self.model = model
        self.timeout = timeout
        self.detail = model

    def generate(self, request):
        body = {"model": self.model, "stream": False, "options": {"num_predict": request.max_tokens},
                "messages": [{"role": "system", "content": request.system}, {"role": "user", "content": request.prompt}]}
        data = _post(self.host + "/api/chat", body, {}, self.timeout, "the Ollama server")
        message = data.get("message")
        return _clean(message.get("content", "") if isinstance(message, dict) else "", "the Ollama server")


class ClaudeModel:
    name = "claude"

    def __init__(self, api_key, model, timeout=120, base_url=None):
        base = (base_url or CLAUDE_URL).rstrip("/")
        parts = urllib.parse.urlsplit(base)
        if not (parts.scheme == "https" and parts.hostname) and not (parts.scheme == "http" and parts.hostname in _LOOPBACK):
            raise ModelError("the Claude API address must start with https://")
        self.base = base
        self._key = api_key
        self.model = model
        self.timeout = timeout
        self.detail = model

    def generate(self, request):
        body = {"model": self.model, "max_tokens": CLAUDE_MAX_TOKENS, "system": request.system,
                "messages": [{"role": "user", "content": request.prompt}]}
        headers = {"x-api-key": self._key, "anthropic-version": CLAUDE_VERSION}
        if _EFFORT_MODELS.match(self.model):
            body["output_config"] = {"effort": "low"}   # one move or a few sentences: keep it cheap
        if _FALLBACK_MODELS.match(self.model):
            body["fallbacks"] = "default"               # a declined request is retried on a fallback model
            headers["anthropic-beta"] = FALLBACK_BETA
        data = _post(self.base + "/v1/messages", body, headers, self.timeout, "the Claude API")
        if data.get("stop_reason") == "refusal":
            raise ModelError("the Claude API declined the request")
        blocks = data.get("content") if isinstance(data.get("content"), list) else []
        return _clean("\n".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"), "the Claude API")
