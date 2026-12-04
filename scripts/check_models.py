from pathlib import Path
import os
import yaml
import httpx


def main():
    config_path = Path("config/models.yaml")
    models = yaml.safe_load(config_path.read_text(encoding="utf-8"))["models"]
    ollama = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")

    print("Ollama service:", ollama)
    try:
        response = httpx.get(f"{ollama}/api/tags", timeout=10)
        response.raise_for_status()
        available = {item["name"] for item in response.json().get("models", [])}
        print("Available Ollama models:", sorted(available))
    except Exception as exc:
        print(f"OLLAMA_UNAVAILABLE: {type(exc).__name__}: {exc}")
        available = set()

    for key, config in models.items():
        name = config["model"]
        if config["provider"] == "ollama":
            print(f"{key}: {'READY' if name in available else 'PENDING_MODEL_PULL'} ({name})")
        else:
            print(f"{key}: PENDING_PROVIDER_CONFIGURATION ({name})")


if __name__ == "__main__":
    main()
