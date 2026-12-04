# Versioned IT Incident Prompt Registry

A Python framework for transforming IT incident tickets into validated, structured incident records. The project combines version-controlled prompts, schema validation, a four-stage incident workflow, and a repeatable evaluation harness for local open-weight language models.

## Overview

The workflow processes each ticket through four stages:

| Stage | Purpose |
| --- | --- |
| **Extract** | Identify incident details such as application, environment, impact, affected users, and missing information. |
| **Classify** | Assign a category, severity, priority, confidence, rationale, and support group. |
| **Validate** | Check required information, identify assumptions, and provide safe troubleshooting and escalation guidance. |
| **Generate RCA** | Produce a structured incident summary, symptoms, evidence-aware root-cause status, and corrective and preventive actions. |

Prompt templates are stored as JSON in `registry/prompts/`. The `PromptRegistry` loads and renders templates, supports explicit prompt versions, and can apply model-specific variants. Pydantic models in `schemas/` define the input and output contracts. The workflow parses and validates model responses, attempts one JSON repair when needed, and uses a schema-valid fallback if the response still cannot be validated.

## Project capabilities

- Versioned prompts with per-stage generation parameters and model-specific variants
- Typed input and output contracts, including severity/priority consistency and root-cause evidence rules
- Ollama inference and support for configured OpenAI-compatible endpoints
- Per-stage latency and token-usage capture where provided by the model service
- Evaluation over the included synthetic Golden Set, with configurable model, prompt version, and repeat count
- CSV and JSON reports covering schema validity, classification and extraction metrics, business-rule violations, root-cause false positives, latency, and token usage
- Interactive notebooks for local, virtual-machine, and hosted notebook environments

The Golden Set contains synthetic illustrative incidents; it does not contain real employee, customer, or company incident records.

## Requirements

- 64-bit Python **3.10–3.12** (`pyproject.toml` declares `>=3.10,<3.13`)
- Ollama running locally for the configured default models
- Internet access on first use of the Qwen tokenizer, which is loaded by the token-count utility

The configured models are `qwen3:1.7b`, `deepseek-r1:1.5b`, and `gpt-oss:20b`. Model availability, download size, inference speed, and hardware requirements vary; select models that are supported by your Ollama installation and machine.

## Setup on Windows

Run these commands from the project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell prevents activation for the current session, run `Set-ExecutionPolicy -Scope Process Bypass` and activate the environment again.

To confirm the test suite:

```powershell
python -m pytest -q
```

To count the active prompt tokens using the configured Qwen tokenizer:

```powershell
python scripts/token_count.py
```

The tokenizer is downloaded on first use; this command does not download model weights.

## Run a model evaluation

Install Ollama, start its service, and pull the model or models you intend to use:

```powershell
ollama pull qwen3:1.7b
ollama pull deepseek-r1:1.5b
ollama pull gpt-oss:20b
python scripts/check_models.py
```

Run the evaluation CLI from the project root:

```powershell
python eval/evaluate.py --model qwen --prompt-version 1.1.0 --runs 5
python eval/evaluate.py --model deepseek --prompt-version 1.1.0 --runs 5
python eval/evaluate.py --model gpt_oss --prompt-version 1.1.0 --runs 5
```

`--model` selects an alias from `config/models.yaml`; `--prompt-version` selects the extractor prompt version; and `--runs` repeats the cases to observe consistency. A single run is the default. The other workflow stages use the latest registered version for their prompts.

Results are written under `eval/results/`:

- `per_case_<model>_<version>.csv` — case-level predictions, expected values, validation status, timing, token counts, and execution status
- `category_analysis_<model>_<version>.csv` — aggregated results by case category
- `summary_<model>_<version>.json` — run configuration and aggregate evaluation metrics

Model service errors are recorded with an explicit case status in the per-case report; unavailable predictions are not represented as measured scores.

## Model and endpoint configuration

Edit `config/models.yaml` to change model aliases, provider, model identifiers, timeout, or generation parameters. The default configuration uses Ollama. For an OpenAI-compatible service, configure its base URL and provider details as appropriate for that service.

Environment variables can be placed in a local `.env` file when needed. `.env` is excluded from version control; `.env.example` documents the available settings. Do not put credentials in the repository or evaluation reports.

## Notebooks

The `notebooks/` directory contains:

- `Part_B_IT_Incident_Prompt_Registry.ipynb` — assignment workflow and evaluation notebook
- `Part_B_IT_Incident_Prompt_Registry_Local_Machine.ipynb` — local-machine setup and execution
- `Part_B_IT_Incident_Prompt_Registry_Jupyter_VM.ipynb` — virtual-machine setup and runtime diagnostics

For local Windows execution, the project also includes a launcher:

```powershell
.\scripts\start_local_jupyter.ps1
```

The notebook kernel must be able to reach the configured inference service. A browser-based notebook interface does not itself provide access to the computer hosting the browser; inference runs wherever the selected kernel and model service are available.

## Repository layout

```text
config/             Model and inference configuration
data/               Synthetic incident examples and data statement
docs/               Architecture, setup, implementation, and report guidance
eval/               Evaluation CLI and metric generation
notebooks/          Interactive assignment and runtime notebooks
registry/prompts/   Versioned prompt templates
schemas/            Pydantic input and output models
scripts/            Setup, model-checking, and token-count utilities
src/                Prompt rendering, model runner, workflow, validation, migration
tests/              Automated unit and workflow tests
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation guide](docs/IMPLEMENTATION_GUIDE.md)
- [Model setup guide](docs/MODEL_SETUP_GUIDE.md)
- [Data statement](data/DATA_STATEMENT.md)
- [Report template](docs/REPORT_TEMPLATE.md)
