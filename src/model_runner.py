import os, time, httpx

class ModelRunner:
    def __init__(self, config):
        self.config = config
        self.last_usage = {"input_tokens": None, "output_tokens": None}

    def generate(self, prompt: str, params=None):
        parameters = {**self.config.get("params", {}), **(params or {})}
        provider = self.config.get("provider", "ollama")
        if provider == "ollama":
            base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            url = f"{base.rstrip('/')}/api/chat"
            payload = {
                "model": self.config["model"],
                "messages": [{"role": "user", "content": prompt}],
                "stream": False,
                "think": parameters.get("think", False),
                "options": {
                    "temperature": parameters.get("temperature", 0.2),
                    "top_p": parameters.get("top_p", 0.9),
                    "num_predict": parameters.get("max_tokens", 512),
                    "seed": parameters.get("seed", 42),
                },
            }
        else:
            base = os.getenv("OPENAI_COMPATIBLE_BASE_URL")
            if not base:
                raise RuntimeError("OPENAI_COMPATIBLE_BASE_URL is not configured")
            url = f"{base.rstrip('/')}/chat/completions"
            payload = {
                "model": self.config["model"],
                "messages": [{"role": "user", "content": prompt}],
                "temperature": parameters.get("temperature", 0.2),
                "top_p": parameters.get("top_p", 0.9),
                "max_tokens": parameters.get("max_tokens", 512),
                "seed": parameters.get("seed", 42),
            }
        started = time.perf_counter()
        try:
            response = httpx.post(
                url,
                json=payload,
                timeout=self.config.get("timeout_seconds", 300),
            )
        except httpx.ConnectError as exc:
            if provider == "ollama":
                raise RuntimeError(
                    f"Cannot connect to Ollama at {base}. Start Ollama and verify "
                    "that this URL is reachable from the current runtime."
                ) from exc
            raise RuntimeError(
                f"Cannot connect to the configured OpenAI-compatible endpoint at {base}."
            ) from exc
        response.raise_for_status()
        elapsed = time.perf_counter() - started
        data = response.json()
        if provider == "ollama":
            self.last_usage = {
                "input_tokens": data.get("prompt_eval_count"),
                "output_tokens": data.get("eval_count"),
            }
        else:
            usage = data.get("usage", {})
            self.last_usage = {
                "input_tokens": usage.get("prompt_tokens"),
                "output_tokens": usage.get("completion_tokens"),
            }
        text = (
            data.get("message", {}).get("content")
            or data.get("response")
            or data.get("choices", [{}])[0].get("message", {}).get("content", "")
            or ""
        )
        return text, elapsed
