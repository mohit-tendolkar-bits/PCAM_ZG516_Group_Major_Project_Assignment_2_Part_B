import httpx
import pytest

from src.model_runner import ModelRunner


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "message": {"content": '{"ok": true}'},
            "prompt_eval_count": 24,
            "eval_count": 4,
        }


def test_ollama_usage_counters_are_recorded(monkeypatch):
    request = {}

    def fake_post(url, **kwargs):
        request.update(kwargs["json"])
        return FakeResponse()

    monkeypatch.setattr("src.model_runner.httpx.post", fake_post)
    runner = ModelRunner({
        "provider": "ollama",
        "model": "qwen3:1.7b",
        "params": {"seed": 42},
    })
    text, elapsed = runner.generate("test prompt")

    assert text == '{"ok": true}'
    assert elapsed >= 0
    assert runner.last_usage == {"input_tokens": 24, "output_tokens": 4}
    assert request["think"] is False
    assert request["options"]["seed"] == 42


def test_ollama_connection_error_explains_server_requirement(monkeypatch):
    def fail_to_connect(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr("src.model_runner.httpx.post", fail_to_connect)
    runner = ModelRunner({"provider": "ollama", "model": "qwen3:1.7b"})

    with pytest.raises(RuntimeError, match="Cannot connect to Ollama.*Start Ollama"):
        runner.generate("test prompt")
