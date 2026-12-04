# Architecture

Raw incident -> P1 extractor -> P2 classifier -> P3 technical validator -> P4 RCA report. The Prompt Registry owns versioned templates and model variants. Pydantic validates every model output. Failed outputs are repaired once and a fallback result is retained. Metrics, latency and model metadata are recorded by the evaluation framework.
