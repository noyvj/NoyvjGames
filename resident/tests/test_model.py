"""RES-5: the model interface, tested against stub Ollama and Claude servers on 127.0.0.1. No live model is called."""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from resident import model as m
from resident import prompts, state as st, wake
from resident.model_http import ClaudeModel, OllamaModel
from resident.usage import UsageLog

KEY = "sk-test-SECRET-0123456789"


class ModelStub:
    """Answers /api/chat (Ollama) and /v1/messages (Claude). ``reply(system, prompt)`` writes the text."""

    def __init__(self):
        self.requests = []   # (path, headers, body dict)
        self.status = 200
        self.stop_reason = "end_turn"
        self.reply = lambda system, prompt: "ping:E5"
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8"))
                outer.requests.append((self.path, dict((k.lower(), v) for k, v in self.headers.items()), body))
                if self.path == "/api/chat":
                    text = outer.reply(body["messages"][0]["content"], body["messages"][1]["content"])
                    answer = {"message": {"role": "assistant", "content": text}, "done": True}
                else:
                    text = outer.reply(body["system"], body["messages"][0]["content"])
                    blocks = [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}]
                    answer = {"stop_reason": outer.stop_reason, "content": blocks}
                raw = json.dumps(answer if outer.status == 200 else {"error": "x " + KEY}).encode("utf-8")
                self.send_response(outer.status)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def stub():
    s = ModelStub()
    yield s
    s.close()


def scripted(system, prompt):
    """A model that plays one ping, then gives up, and writes the diary."""
    if "deduction puzzle" in system:
        return "giveup" if "Readings in order: none yet" not in prompt else "Sure: ping: e5."
    if "diary entry" in system:
        return "I counted the dial twice. I was careful."
    return "no idea"


def settings(stub, **kw):
    base = dict(m.DEFAULT_SETTINGS, provider="ollama", ollama_host=stub.url, ollama_model="tiny", timeout=5.0)
    base.update(kw)
    return base


def test_parse_move_takes_the_id_out_of_chatter():
    assert prompts.parse_move("I will PING : c4 now") == "ping:C4"
    assert prompts.parse_move("unmark:B2") == "unmark:B2"
    assert prompts.parse_move("  Commit.\n") == "commit"
    assert prompts.parse_move("the middle please") == "the middle please"


def test_the_voice_guard_rejects_guilt_and_streaks():
    for bad in ("I missed you.", "You left me here.", "I was so lonely", "Keep your streak!", "Where were you?",
                "It has been so long since we spoke.", "While you were away I waited."):
        assert not prompts.voice_ok(bad), bad
    for good in ("I counted nine tiles.", "I made a mistake. It is in the tally.", "Permission to try the wide board?"):
        assert prompts.voice_ok(good), good


def test_settings_come_from_file_then_environment_then_flags(tmp_path):
    (tmp_path / "settings.json").write_text(json.dumps({"provider": "ollama", "ollama_model": "a", "junk": 1,
                                                        "timeout": "soon"}), encoding="utf-8")
    s = m.load_settings(str(tmp_path), env={"RESIDENT_OLLAMA_MODEL": "b"})
    assert (s["provider"], s["ollama_model"], s["timeout"], s["claude_enabled"]) == ("ollama", "b", 120.0, False)
    assert "junk" not in s
    assert m.load_settings(str(tmp_path), env={}, overrides={"provider": "fake"})["provider"] == "fake"


def test_claude_is_off_by_default_and_needs_a_key():
    with pytest.raises(m.ModelError, match="off"):
        m.make_model(dict(m.DEFAULT_SETTINGS, provider="claude"), env={"ANTHROPIC_API_KEY": KEY})
    with pytest.raises(m.ModelError, match="ANTHROPIC_API_KEY"):
        m.make_model(dict(m.DEFAULT_SETTINGS, provider="claude", claude_enabled=True), env={})
    with pytest.raises(m.ModelError, match="https"):
        ClaudeModel(KEY, "claude-opus-5-6", base_url="http://example.com")
    assert m.make_model(dict(m.DEFAULT_SETTINGS), env={}).name == "fake"


def test_ollama_request_shape(stub):
    model = OllamaModel(stub.url, "tiny", 5)
    assert model.generate(m.Request("play", "sys", "go", max_tokens=60)) == "ping:E5"
    path, _headers, body = stub.requests[0]
    assert path == "/api/chat" and body["model"] == "tiny" and body["stream"] is False
    assert body["options"] == {"num_predict": 60}
    assert [x["role"] for x in body["messages"]] == ["system", "user"]


def test_claude_request_shape_and_thinking_blocks_are_skipped(stub):
    model = ClaudeModel(KEY, "claude-opus-5-6", 5, base_url=stub.url)
    assert model.generate(m.Request("play", "sys", "go")) == "ping:E5"
    path, headers, body = stub.requests[0]
    assert path == "/v1/messages" and headers["x-api-key"] == KEY and headers["anthropic-version"] == "2026-10-21"
    assert body["fallbacks"] == "default" and headers["anthropic-beta"] == "server-side-fallback-2026-07-01"
    assert body["output_config"] == {"effort": "low"} and "temperature" not in body
    ClaudeModel(KEY, "claude-haiku-4-5", 5, base_url=stub.url).generate(m.Request("play", "s", "p"))
    assert "fallbacks" not in stub.requests[1][2] and "output_config" not in stub.requests[1][2]


def test_errors_never_carry_the_key_or_the_body(stub):
    stub.status = 401
    with pytest.raises(m.ModelError) as info:
        ClaudeModel(KEY, "claude-opus-5-6", 5, base_url=stub.url).generate(m.Request("play", "s", "p"))
    assert KEY not in str(info.value) and "401" in str(info.value)
    stub.status, stub.stop_reason = 200, "refusal"
    with pytest.raises(m.ModelError, match="declined"):
        ClaudeModel(KEY, "claude-opus-5-6", 5, base_url=stub.url).generate(m.Request("play", "s", "p"))


def test_a_wake_with_a_stub_ollama_plays_and_writes_the_model_prose(stub, tmp_path):
    stub.reply = scripted
    res = wake.run_wake(str(tmp_path), fake=False, mode="daily_easy", date="2026-12-23", seed=1, settings=settings(stub))
    assert res["provider"] == "ollama" and res["signals"]["gave_up"] and res["moves"] == 2
    assert "I counted the dial twice." in res["diary_entry"] and "Tallies:" in res["diary_entry"]
    record = UsageLog(str(tmp_path)).read()[0]
    assert record["provider"] == "ollama" and record["model"] == "tiny"
    assert record["calls"] == len(record["call_log"]) and record["calls"] <= 80
    assert [p for p, _s in record["call_log"][:2]] == ["play", "play"]
    system = stub.requests[0][2]["messages"][0]["content"]
    assert "You are Ohm" in system and "fewest moves" in system


def test_illegal_answers_are_rejected_told_back_and_capped(stub, tmp_path):
    stub.reply = lambda system, prompt: "the middle please"
    res = wake.run_wake(str(tmp_path), fake=False, mode="daily_easy", date="2026-12-23", seed=1, settings=settings(stub))
    assert res["moves"] == 40 and res["signals"]["moves_rejected"] == 40 and not res["signals"]["won"]
    assert "was not a legal move" in stub.requests[1][2]["messages"][1]["content"]
    assert len(stub.requests) == res["calls"] <= 80


def test_guilty_model_prose_is_replaced_by_the_template(stub, tmp_path):
    stub.reply = lambda system, prompt: "giveup" if "deduction puzzle" in system else "I missed you so much."
    res = wake.run_wake(str(tmp_path), fake=False, mode="daily_easy", date="2026-12-23", seed=1, settings=settings(stub))
    assert "missed you" not in res["diary_entry"] and "Tallies:" in res["diary_entry"]


def test_a_silent_model_changes_nothing_and_uses_up_no_wake(stub, tmp_path):
    stub.status = 500
    with pytest.raises(wake.WakeRefused) as info:
        wake.run_wake(str(tmp_path), fake=False, date="2026-12-23", settings=settings(stub))
    assert info.value.code == 4 and "Nothing was changed" in str(info.value)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["usage.jsonl"]
    log = UsageLog(str(tmp_path))
    record = log.read()[0]
    assert record["kind"] == "failed" and record["calls"] == 1 and log.wakes_on(record["day"]) == 0


def test_the_command_line_picks_the_provider(stub, tmp_path, capsys):
    stub.reply = scripted
    code = wake.main(["--provider", "ollama", "--ollama-host", stub.url, "--model", "named", "--state-dir", str(tmp_path),
                      "--date", "2026-12-23", "--seed", "1", "--quiet"])
    assert code == 0 and stub.requests[0][2]["model"] == "named"
    assert wake.main(["--provider", "claude", "--state-dir", str(tmp_path)]) == 2
    assert "off" in capsys.readouterr().err
    assert st.load_state(str(tmp_path / "state.json"))[0]["history"]["sessions"] == 1


def test_a_stub_ollama_dream_is_kept_only_when_it_cites_offered_memories(stub, tmp_path):
    def dreamer(system, prompt):
        if "You are dreaming" not in system:
            return scripted(system, prompt)
        ids = re.findall(r"^\[([^\]]+)\]", prompt, flags=re.MULTILINE)
        return "A dial that hums. " + " ".join("[%s]" % i for i in ids)

    stub.reply = dreamer
    res = wake.run_wake(str(tmp_path), fake=False, mode="daily_easy", date="2026-12-23", seed=1, settings=settings(stub))
    journal = json.loads((tmp_path / "dreams.json").read_text(encoding="utf-8"))["dreams"]
    assert len(journal) == 1 and journal[0]["text"].startswith("A dial that hums.") and journal[0]["cites"]
    record = UsageLog(str(tmp_path)).read()[0]
    assert "dream" in [p for p, _s in record["call_log"]] and res["calls"] <= 80


def test_an_unreachable_ollama_host_gives_a_plain_error(stub):
    model = OllamaModel(stub.url, "tiny", 5)
    stub.close()
    with pytest.raises(m.ModelError, match="could not reach the Ollama server"):
        model.generate(m.Request("play", "s", "p"))
