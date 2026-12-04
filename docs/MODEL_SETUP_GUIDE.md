# Model Setup Guide

Install Ollama for local open-weight models. The checked-in configuration uses:
`ollama pull qwen3:1.7b`
`ollama pull deepseek-r1:1.5b`
`ollama pull gpt-oss:20b`
gpt-oss availability depends on Ollama/runtime support; configure `gpt-oss:20b` only if it is available.
Do not download weights automatically. Configure hosted OpenAI-compatible endpoints through `.env` and `config/models.yaml`.

### Google Colab

Open `notebooks/Part_B_IT_Incident_Prompt_Registry.ipynb` in Colab first. When the notebook bootstrap cell opens its upload prompt, select `Part_B_Versioned_Prompt_Registry_Individual_Project.zip`; that ZIP contains the project source and a copy of the notebook. The notebook and project ZIP are two separate uploads/steps.

The notebook setup installs `zstd` with `apt-get` when it is missing, because the official Ollama installer requires it to extract its runtime. If the package installation cannot complete (for example, because Colab has no network access), Ollama is not installed and model downloads are skipped with a diagnostic.
