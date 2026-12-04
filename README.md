# Versioned IT Incident Prompt Registry

A production-shaped Python prototype for turning synthetic IT incident tickets into structured incident records. It demonstrates a file-based prompt registry, four-stage LLM workflow, Pydantic validation, a synthetic Golden Set, and repeatable evaluation across Qwen, DeepSeek, and gpt-oss models.

> **Data and evaluation note:** All example tickets are synthetic. Golden Set expected outputs are illustrative labels derived from the documented rules; they are not real incident records or independently verified operational ground truth. See [Data Statement](data/DATA_STATEMENT.md).

## Workflow

The registry provides versioned templates to each stage. The workflow renders a prompt, calls the configured model, parses the response as JSON, and validates it against that stage's Pydantic output model.

```mermaid
flowchart LR
    Ticket["Synthetic IT ticket"] --> Extract["P1: Extract facts"]
    Extract --> ExtractCheck["Parse JSON + validate ExtractedIncident"]
    ExtractCheck --> Classify["P2: Classify and route"]
    Classify --> ClassCheck["Parse JSON + validate Classification"]
    ClassCheck --> Validate["P3: Validate evidence and safe next steps"]
    Validate --> ValidateCheck["Parse JSON + validate TechnicalValidation"]
    ValidateCheck --> RCA["P4: Generate evidence-aware RCA"]
    RCA --> RCACheck["Parse JSON + validate RCAReport"]
    RCACheck --> Result["Structured incident record"]

    Registry["JSON Prompt Registry<br/>versions + model variants"] -. "render stage prompt" .-> Extract
    Registry -. "render stage prompt" .-> Classify
    Registry -. "render stage prompt" .-> Validate
    Registry -. "render stage prompt" .-> RCA
    Model["ModelRunner<br/>Ollama by default"] --> Extract
    Model --> Classify
    Model --> Validate
    Model --> RCA

    ExtractCheck -. "invalid: JSON cleanup, validate again,<br/>otherwise typed fallback" .-> ExtractFallback["Safe fallback"]
    ClassCheck -. "invalid: JSON cleanup, validate again,<br/>otherwise typed fallback" .-> ClassFallback["Safe fallback"]
    ValidateCheck -. "invalid: JSON cleanup, validate again,<br/>otherwise typed fallback" .-> ValidateFallback["Safe fallback"]
    RCACheck -. "invalid: JSON cleanup, validate again,<br/>otherwise typed fallback" .-> RCAFallback["Safe fallback"]
    ExtractFallback --> Classify
    ClassFallback --> Validate
    ValidateFallback --> RCA
    RCAFallback --> Result
```

The invalid-output path performs a **single deterministic JSON cleanup** (for example, removing code fences and extracting a JSON object) and validates again. It does **not** make a second LLM request. If validation still fails, the workflow uses a schema-valid fallback; evaluation records first-pass and post-cleanup validity separately.

## Registry and schemas

There are four distinct prompt roles. The latest active prompt templates contain **4,671 tokens in total**, counted with the `Qwen/Qwen3-1.7B` tokenizer. No active template is below the assignment's 500-token minimum.

| Prompt ID | Role | Active version | Tokens |
| --- | --- | ---: | ---: |
| `incident_extractor` | Extract and normalize ticket facts | 1.1.0 | 1,292 |
| `incident_classifier` | Assign category, severity, priority, and group | 1.0.0 | 1,167 |
| `technical_validator` | Check required information and safe escalation | 1.0.0 | 1,058 |
| `rca_generator` | Produce an evidence-aware RCA record | 1.0.0 | 1,154 |
| **Total** | **4 prompts** |  | **4,671** |

Prompt entries in `registry/prompts/` include an ID, semantic version, owner, task type, input/output schema names, template, model variants, generation parameters, changelog, and creation date. `PromptRegistry` retrieves an explicit version or the latest semantic version and renders Jinja-style variables. Model-specific hints are selected from the registry entry.

Pydantic models in `schemas/models.py` define input and output contracts for each stage. Enums and field constraints restrict values and lengths. Business validators enforce severity/priority consistency and require a root-cause statement when a confirmed root cause is returned.

## Evaluation snapshot

The checked-in configuration uses local Ollama models. The following results are from prompt version `1.1.0`, **three runs of the 20-case set (60 case-runs per model)**. Latencies are in seconds. Token counts are aggregate totals for all 60 case-runs, not per-ticket averages.

| Model | First-pass / post-cleanup schema-valid rate | Category macro-F1 | Classification accuracy | Extraction field accuracy | P50 / P95 | Total input / output tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen `qwen3:1.7b` | 0% / 0% | 46.1% | 50.0% | 55.0% | 7.43 / 7.93 | 319,779 / 35,412 |
| DeepSeek `deepseek-r1:1.5b` | 0% / 0% | 5.6% | 20.0% | 47.2% | 15.77 / 16.86 | 303,156 / 113,266 |
| gpt-oss `gpt-oss:20b` | 40% / 40% | 49.9% | 55.0% | 60.0% | 32.05 / 38.49 | 331,283 / 63,586 |

Root-cause status accuracy was 100% for all three model runs; no post-validation business-rule violations or root-cause false positives were recorded. Local Ollama inference has no hosted per-token cost in this evaluation.

**Interpretation:** gpt-oss-20b had the strongest measured classification metrics, but its 40% schema-valid rate is not production-ready. Qwen was fastest but had no valid structured outputs in this run. The fallback keeps the pipeline's output shape valid; task metrics include those fallback values, so they should not be read as evidence that the underlying model response was valid. These are engineering measurements on a small synthetic set, not a production reliability guarantee.

The [submission report](PCAM_ZG516_Part_B_Submission_Report.pdf) compares extractor versions 1.0.0 and 1.1.0. Version 1.1.0 strengthens missing-information and prompt-injection handling. To regenerate either version's per-case CSVs, category CSVs, and JSON summaries, run the evaluation command below with `--prompt-version 1.0.0` or `1.1.0`.

## Requirements

- 64-bit Python **3.10–3.12** (`pyproject.toml` specifies `>=3.10,<3.13`)
- Ollama for the default local inference configuration
- Internet access on first use of `scripts/token_count.py` to download the Qwen tokenizer, unless it is already cached

The configured models are `qwen3:1.7b`, `deepseek-r1:1.5b`, and `gpt-oss:20b`. Model size, hardware needs, availability, and inference speed vary.

## Setup on Windows

Run these commands from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation for the current session:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```

Install Ollama, start its service, and pull the models you intend to evaluate:

```powershell
ollama pull qwen3:1.7b
ollama pull deepseek-r1:1.5b
ollama pull gpt-oss:20b
python scripts/check_models.py
```

`check_models.py` reports whether Ollama is reachable and whether configured model tags are available. Model downloads are not started automatically by the project.

Run the unit and workflow tests:

```powershell
python -m pytest -q
```

Count active prompt-template tokens with the configured Qwen tokenizer:

```powershell
python scripts/token_count.py
```

The script selects the newest semantic version for each prompt ID and prints per-prompt and combined template-token counts.

## Run the evaluation

Run from the repository root:

```powershell
python eval/evaluate.py --model qwen --prompt-version 1.1.0 --runs 3
python eval/evaluate.py --model deepseek --prompt-version 1.1.0 --runs 3
python eval/evaluate.py --model gpt_oss --prompt-version 1.1.0 --runs 3
```

- `--model` selects an alias from `config/models.yaml`.
- `--prompt-version` selects the extractor version being compared. The classifier, validator, and RCA generator use the latest registered version for their respective IDs.
- `--runs` repeats every Golden Set case; the default is one run.
- Inference parameters, provider, model identifier, timeout, size, and quantisation metadata are defined in `config/models.yaml`.

For each model and prompt version, the evaluator writes:

- `eval/results/per_case_<model>_<version>.csv` — predictions, expected labels, stage validity, metrics, token counts, latency, and execution status for each case-run.
- `eval/results/category_analysis_<model>_<version>.csv` — aggregate results by case category.
- `eval/results/summary_<model>_<version>.json` — model/runtime metadata and aggregate metrics, including schema validity, task scores, latency, token usage, business-rule violations, and RCA false positives.

Service failures are recorded with an explicit case status and are not represented as measured predictions. Result files are ignored by the current `.gitignore`; if these artifacts are required in a submitted Git repository, remove or override that ignore rule before staging them.

## Model and endpoint configuration

Edit `config/models.yaml` to change model aliases, provider, model ID, timeout, or inference parameters. The default provider is local Ollama, using `OLLAMA_BASE_URL` or `http://localhost:11434`.

The runner also supports an OpenAI-compatible chat-completions base URL through `OPENAI_COMPATIBLE_BASE_URL`. **Authentication is not currently attached to requests by `ModelRunner`**; do not assume the `OPENAI_COMPATIBLE_API_KEY` example variable is being used. Add and test authentication handling before using a protected hosted endpoint. Keep credentials out of source control and reports. `.env` is ignored by Git; `.env.example` lists the expected variable names.

## Notebook and submission report

- [Assignment notebook](notebooks/Gen_AI_Assignment_1_Part_B_IT_Incident_Prompt_Registry.ipynb) — project workflow and evaluation notebook.
- [Part B submission report (PDF)](PCAM_ZG516_Part_B_Submission_Report.pdf)
- [Part B submission report (editable DOCX)](PCAM_ZG516_Part_B_Submission_Report.docx)
- [Assignment instructions](PCAM_ZG516_Group_Major_Project_Assignment_2_Complete_Document.docx)

To run the notebook locally, install the requirements and start Jupyter from the repository root. The notebook kernel must be able to reach the configured model service; a browser interface does not provide inference access by itself.

## Repository layout

```text
config/             Model aliases, provider settings, and inference parameters
data/               Synthetic 20-case Golden Set and data statement
docs/               Architecture, implementation, model setup, and report guidance
eval/               Evaluation CLI, metric helpers, and generated result directory
notebooks/          Assignment workflow notebook
registry/prompts/   Four stage prompts and extractor version history (JSON)
registry/           PromptRegistry lookup and rendering API
schemas/             Pydantic input/output models and business validators
scripts/              Model availability and prompt-token utilities
src/                  Model runner, workflow, output validation, and migration helper
tests/                Unit tests for schemas, registry, workflow, metrics, and notebook
```

## Further documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Implementation guide](docs/IMPLEMENTATION_GUIDE.md)
- [Model setup guide](docs/MODEL_SETUP_GUIDE.md)
- [Data Statement](data/DATA_STATEMENT.md)
- [Report template](docs/REPORT_TEMPLATE.md)
