# Part B Build Status

## Completed
- Four versioned core prompts (4,671 active Qwen-tokenizer tokens) and a retrieval/render API
- Pydantic v2 input and output schemas
- Business-rule validation
- Ollama-compatible model runner with per-prompt generation parameters, fixed seed, JSON-oriented non-thinking mode and token usage capture
- JSON parsing, repair and fallback pipeline
- 20 distinct, Pydantic-validated illustrative synthetic Golden Set cases
- Evaluation CLI, per-case CSV, category analysis and JSON summary reports
- Model configuration for Qwen, DeepSeek and gpt-oss
- Migration and rollback framework
- Concise 21-cell local/Colab notebook focused on assignment evidence and results
- Separate Jupyter VM notebook with kernel/GPU visibility diagnostics, Google Drive/local project ZIP/folder setup, and early rejection of unsupported browser-only WebAssembly kernels; assignment notebook retained unchanged
- Local Windows Jupyter launcher and hardware-appropriate notebook preset; local execution uses Ollama on the host rather than the remote Virtual Lab kernel
- Notebook project discovery and Colab project-ZIP upload (separate from opening/uploading the notebook itself)
- Colab zstd prerequisite installation, Ollama installer diagnostics, server startup/readiness check, registry-size/disk preflight, sequential model-pull verification, and clear partial-failure reporting

## Tested
- Unit suite: 9 passed
- Notebook safe-path execution: all code cells execute with model pulls and live inference disabled
- Mocked Colab setup path verified: server readiness, registry sizing, disk preflight, sequential pulls and installed-tag checks
- Notebook code-cell syntax and Golden Set output schema validation
- Active prompt token counting using Qwen/Qwen3-1.7B tokenizer (4,671 total)
- Ollama endpoint and configured model tags detected
- Direct Qwen chat in JSON mode returned valid JSON

## Not tested
- Full four-stage inference after the final timeout/token-limit adjustments
- Actual Ollama installation and all-model downloads in a hosted Colab runtime (hosted runtime networking, storage, policy and hardware are external)
- Python 3.13 compatibility certification; `pyproject.toml` currently declares `>=3.10,<3.13`
- OpenAI-compatible endpoint behavior
- 20-case model execution across all three families
- Cross-model metrics

## External dependencies
- Ollama service and the configured open-weight models
- Hugging Face access on first use to download the Qwen tokenizer files
- Credentials for hosted endpoints if used

## Pending
- Final human review of all 20 illustrative Golden Set expected outputs
- Actual model executions
- First-pass and repair metrics
- Classification/F1/RCA quality measurements
- Evidence-based migration recommendation
- Student-authored report PDF (maximum eight pages) with reviewed findings

## Known limitation
- An earlier live Qwen four-stage smoke run exceeded the previous 120-second request timeout during classification. The runner now uses per-prompt output limits and a longer configurable timeout; rerun inference to confirm timings on the target machine.
